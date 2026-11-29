import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TypedDict

from pydantic import BaseModel, ConfigDict
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.constants.templates import (
    DEFAULT_TIERS,
    FREE_PLAN_MAX_TILES,
    LINEAGE_MAX_ANCESTORS,
    NEW_TIER_COLOR,
    NEW_TIER_NAME,
    TEMPLATE_MAX_TAGS,
    TEMPLATES_PAGE_SIZE,
)
from app.core.config import Settings
from app.core.cursor import decode_cursor, encode_cursor, split_page
from app.core.search_text import normalize_search_text
from app.exceptions.auth import EmailNotVerifiedError
from app.exceptions.images import ImageNotFoundError
from app.exceptions.templates import (
    CannotCopyOwnTemplateError,
    CopyNotAllowedError,
    InvalidTagError,
    LastTierError,
    OfficialTemplateLockedError,
    TagLimitReachedError,
    TemplateCreationLimitReachedError,
    TemplateHasNoTilesError,
    TemplateHiddenError,
    TemplateNotFoundError,
    TemplateTooLargeToCopyError,
    TierNotFoundError,
    TileEmptyError,
    TileLimitReachedError,
    TileNotFoundError,
)
from app.models.enums import (
    ModerationActionKind,
    ModerationTargetType,
    TemplateModeration,
    TemplateVisibility,
)
from app.models.image import Image, ImageStatus
from app.models.snapshot_tier import SnapshotTier
from app.models.snapshot_tile import SnapshotTile
from app.models.template import Template
from app.models.template_ancestor import TemplateAncestor
from app.models.template_snapshot import TemplateSnapshot
from app.models.template_tag import TemplateTag
from app.models.tier import Tier
from app.models.tile import Tile
from app.models.user import User
from app.repositories import images as image_repository
from app.repositories import templates as template_repository
from app.repositories import users as user_repository
from app.services.moderation_log import ModerationLogService

logger = logging.getLogger(__name__)


def _renumber[Positioned: (Tier, Tile)](items: list[Positioned]) -> None:
    for position, item in enumerate(items):
        item.position = position


def _move[Positioned: (Tier, Tile)](
    items: list[Positioned], item: Positioned, position: int
) -> None:
    items.remove(item)
    items.insert(min(position, len(items)), item)
    _renumber(items)


def _ancestors_of_copy(
    source: Template, live_moderation: dict[uuid.UUID, bool]
) -> list[TemplateAncestor]:
    chain: list[tuple[uuid.UUID | None, str, bool]] = [(source.id, source.name, False)]
    for ancestor in source.ancestors:
        removed: bool = (
            ancestor.removed_by_moderation
            if ancestor.ancestor_id is None
            else live_moderation.get(ancestor.ancestor_id, ancestor.removed_by_moderation)
        )
        chain.append((ancestor.ancestor_id, ancestor.ancestor_name, removed))
    if len(chain) > LINEAGE_MAX_ANCESTORS:
        chain = [*chain[: LINEAGE_MAX_ANCESTORS - 1], chain[-1]]
    return [
        TemplateAncestor(
            depth=depth,
            ancestor_id=ancestor_id,
            ancestor_name=ancestor_name,
            removed_by_moderation=removed_by_moderation,
        )
        for depth, (ancestor_id, ancestor_name, removed_by_moderation) in enumerate(chain, start=1)
    ]


def _copy_refusal(user: User, source: Template) -> Exception | None:
    if source.owner_id == user.id:
        return CannotCopyOwnTemplateError()
    if not source.forks_allowed:
        return CopyNotAllowedError()
    if not source.fits_player_limits:
        return TemplateTooLargeToCopyError(
            max_tiles=FREE_PLAN_MAX_TILES, max_tags=TEMPLATE_MAX_TAGS
        )
    return None


def _refresh_search_text(template: Template) -> None:
    template.search_text = " ".join(
        [normalize_search_text(template.name), *(tag.normalized_label for tag in template.tags)]
    ).strip()


def check_publishable(template: Template) -> None:
    if template.moderation == TemplateModeration.HIDDEN:
        raise TemplateHiddenError
    if not template.tiles:
        raise TemplateHasNoTilesError


def mark_made_public(template: Template) -> None:
    template.visibility = TemplateVisibility.PUBLIC
    if template.first_made_public_at is None:
        template.first_made_public_at = func.clock_timestamp()


@dataclass(frozen=True)
class RemovedImage:
    tile_id: uuid.UUID
    tile_text: str | None
    tile_position: int
    status: ImageStatus
    reason: str | None


@dataclass(frozen=True)
class RemovedTemplate:
    id: uuid.UUID
    name: str
    removed_at: datetime
    reason: str


@dataclass(frozen=True)
class TemplateSummary:
    id: uuid.UUID
    name: str
    tags: list[str]
    tile_count: int
    updated_at: datetime
    moderation: TemplateModeration
    moderation_reason: str | None
    visibility: TemplateVisibility
    first_made_public_at: datetime | None
    removed_images: list[RemovedImage]


class TemplatePagePosition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    updated_at: datetime
    id: uuid.UUID


@dataclass(frozen=True)
class TemplatePage:
    items: list[TemplateSummary]
    next_cursor: str | None


class TierChanges(TypedDict, total=False):
    name: str
    color: str
    position: int


class TileChanges(TypedDict, total=False):
    text: str | None
    image_id: uuid.UUID | None
    position: int


class TemplateService:
    def __init__(
        self,
        session: Session,
        settings: Settings,
        moderation_log: ModerationLogService | None = None,
    ) -> None:
        self._session = session
        self._settings = settings
        self._moderation_log = moderation_log or ModerationLogService(session, settings)

    def create(self, owner: User, name: str) -> Template:
        self._check_creation_limit(owner)
        template: Template = self.add_new(owner, name)
        self._session.commit()
        logger.info("Template créé : template_id=%s owner_id=%s", template.id, owner.id)
        return template

    def add_new(self, owner: User, name: str) -> Template:
        template: Template = Template(
            owner_id=owner.id,
            name=name,
            tiers=[
                Tier(name=tier_name, color=color, position=position)
                for position, (tier_name, color) in enumerate(DEFAULT_TIERS)
            ],
        )
        self._add(template)
        return template

    def _lock_moderation_of_ancestors(self, source: Template) -> dict[uuid.UUID, bool]:
        ancestor_ids: list[uuid.UUID] = [
            ancestor.ancestor_id
            for ancestor in source.ancestors
            if ancestor.ancestor_id is not None
        ]
        return template_repository.lock_moderation_of_templates(self._session, ancestor_ids)

    def _check_creation_limit(self, owner: User) -> None:
        user_repository.get_user_for_update(self._session, owner.id)
        max_templates: int = self._settings.templates_created_per_hour_max
        since: datetime = datetime.now(UTC) - timedelta(hours=1)
        recent_templates: int = template_repository.count_templates_created_since(
            self._session, owner.id, since
        )
        if recent_templates >= max_templates:
            raise TemplateCreationLimitReachedError(max_templates)

    def _add(self, template: Template) -> None:
        _refresh_search_text(template)
        template_repository.add_template(self._session, template)
        self._session.flush()

    def copy(self, user: User, source_id: uuid.UUID) -> Template:
        self._check_creation_limit(user)
        source: Template | None = template_repository.get_listed_template_with_content(
            self._session, source_id, datetime.now(UTC), for_share=True
        )
        if source is None:
            raise TemplateNotFoundError
        refusal: Exception | None = _copy_refusal(user, source)
        if refusal is not None:
            raise refusal
        copy: Template = Template(
            owner_id=user.id,
            name=source.name,
            tiers=[
                Tier(name=tier.name, color=tier.color, position=tier.position)
                for tier in source.tiers
            ],
            tiles=[
                Tile(text=tile.text, image_id=tile.image_id, position=tile.position)
                for tile in source.tiles
            ],
            tags=[
                TemplateTag(
                    normalized_label=tag.normalized_label, label=tag.label, position=tag.position
                )
                for tag in source.tags
            ],
            ancestors=_ancestors_of_copy(source, self._lock_moderation_of_ancestors(source)),
        )
        self._add(copy)
        self._session.commit()
        logger.info(
            "Modèle copié : template_id=%s source_id=%s owner_id=%s", copy.id, source.id, user.id
        )
        return copy

    def can_copy(self, user: User, source_id: uuid.UUID) -> bool:
        source: Template | None = template_repository.get_listed_template_with_content(
            self._session, source_id, datetime.now(UTC)
        )
        if source is None:
            raise TemplateNotFoundError
        return _copy_refusal(user, source) is None

    def set_forks_allowed(self, user: User, template_id: uuid.UUID, allowed: bool) -> Template:
        template: Template = self._get_for_change(user, template_id)
        template.forks_allowed = allowed
        self._commit_change(user, template)
        logger.info(
            "Copies du modèle autorisées : template_id=%s forks_allowed=%s", template.id, allowed
        )
        return template

    def list_for_owner(self, owner: User) -> list[TemplateSummary]:
        return self._summaries(
            template_repository.list_owned_templates_with_tile_count(self._session, owner.id)
        )

    def page_for_owner(self, owner: User, cursor: str | None) -> TemplatePage:
        after: TemplatePagePosition | None = (
            None if cursor is None else decode_cursor(cursor, TemplatePagePosition)
        )
        rows: list[tuple[Template, int]] = template_repository.list_owned_templates_with_tile_count(
            self._session,
            owner.id,
            after=None if after is None else (after.updated_at, after.id),
            limit=TEMPLATES_PAGE_SIZE + 1,
        )
        page_rows, last_row = split_page(rows, TEMPLATES_PAGE_SIZE)
        next_cursor: str | None = (
            None
            if last_row is None
            else encode_cursor(
                TemplatePagePosition(updated_at=last_row[0].updated_at, id=last_row[0].id)
            )
        )
        return TemplatePage(items=self._summaries(page_rows), next_cursor=next_cursor)

    def _summaries(self, rows: list[tuple[Template, int]]) -> list[TemplateSummary]:
        template_ids: list[uuid.UUID] = [template.id for template, _ in rows]
        removed_images: dict[uuid.UUID, list[RemovedImage]] = self._removed_images_by_template(
            template_ids
        )
        tags: dict[uuid.UUID, list[str]] = self._tags_by_template(template_ids)

        summaries: list[TemplateSummary] = []
        for template, tile_count in rows:
            summary: TemplateSummary = TemplateSummary(
                id=template.id,
                name=template.name,
                tags=tags.get(template.id, []),
                tile_count=tile_count,
                updated_at=template.updated_at,
                moderation=template.moderation,
                moderation_reason=template.moderation_reason,
                visibility=template.visibility,
                first_made_public_at=template.first_made_public_at,
                removed_images=removed_images.get(template.id, []),
            )
            summaries.append(summary)
        return summaries

    def _tags_by_template(self, template_ids: list[uuid.UUID]) -> dict[uuid.UUID, list[str]]:
        tags: dict[uuid.UUID, list[str]] = {}
        for tag in template_repository.list_tags_of_templates(self._session, template_ids):
            tags.setdefault(tag.template_id, []).append(tag.label)
        return tags

    def _removed_images_by_template(
        self, template_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, list[RemovedImage]]:
        tiles_with_image: list[tuple[Tile, Image]] = (
            template_repository.list_tiles_with_removed_image_of_templates(
                self._session, template_ids
            )
        )

        removed_images: dict[uuid.UUID, list[RemovedImage]] = {}
        for tile, image in tiles_with_image:
            if not tile.has_own_image:
                continue
            removed_image: RemovedImage = RemovedImage(
                tile_id=tile.id,
                tile_text=tile.text,
                tile_position=tile.position,
                status=image.status,
                reason=image.moderation_reason,
            )
            removed_images.setdefault(tile.template_id, []).append(removed_image)
        return removed_images

    def list_removed_by_moderation(self, owner: User) -> list[RemovedTemplate]:
        deleted_templates: list[Template] = (
            template_repository.list_templates_deleted_by_moderation(self._session, owner.id)
        )
        removed_templates: list[RemovedTemplate] = []
        for template in deleted_templates:
            if template.deleted_at is None or template.deletion_reason is None:
                raise RuntimeError("A template deleted by the moderation has a date and a reason")
            removed_templates.append(
                RemovedTemplate(
                    id=template.id,
                    name=template.name,
                    removed_at=template.deleted_at,
                    reason=template.deletion_reason,
                )
            )
        return removed_templates

    def get(self, user: User, template_id: uuid.UUID) -> Template:
        template: Template | None = template_repository.get_editable_template(
            self._session, template_id, user.id
        )
        if template is None:
            raise TemplateNotFoundError
        return template

    def _get_owned(self, owner: User, template_id: uuid.UUID, for_update: bool) -> Template:
        template: Template | None = template_repository.get_owned_template(
            self._session, template_id, owner.id, for_update=for_update
        )
        if template is None:
            raise TemplateNotFoundError
        return template

    def rename(self, owner: User, template_id: uuid.UUID, name: str) -> Template:
        template: Template = self._get_for_change(owner, template_id)
        template.name = name
        _refresh_search_text(template)
        self._commit_change(owner, template)
        return template

    def set_tags(self, owner: User, template_id: uuid.UUID, labels: list[str]) -> Template:
        template: Template = self._get_for_change(owner, template_id)
        current_tags: dict[str, TemplateTag] = {tag.normalized_label: tag for tag in template.tags}
        new_tags: dict[str, TemplateTag] = {}
        for label in labels:
            normalized_label: str = normalize_search_text(label)
            if not normalized_label:
                raise InvalidTagError
            if normalized_label in new_tags:
                continue
            if len(new_tags) == template.max_tags:
                raise TagLimitReachedError(template.max_tags)
            tag: TemplateTag = current_tags.get(normalized_label) or TemplateTag(
                normalized_label=normalized_label
            )
            tag.label = label
            tag.position = len(new_tags)
            new_tags[normalized_label] = tag
        template.tags = list(new_tags.values())
        _refresh_search_text(template)
        self._save_change(owner, template)
        logger.info(
            "Étiquettes du modèle changées : template_id=%s tag_count=%s",
            template_id,
            len(new_tags),
        )
        return template

    def set_visibility(
        self, owner: User, template_id: uuid.UUID, visibility: TemplateVisibility
    ) -> Template:
        template: Template = self._get_owned(owner, template_id, for_update=True)
        if template.visibility == visibility:
            return template
        if visibility == TemplateVisibility.PUBLIC:
            if not owner.email_verified:
                raise EmailNotVerifiedError
            check_publishable(template)
            mark_made_public(template)
        template.visibility = visibility
        self._session.commit()
        logger.info(
            "Visibilité du modèle changée : template_id=%s visibility=%s", template.id, visibility
        )
        return template

    def add_tier(self, owner: User, template_id: uuid.UUID) -> Template:
        template: Template = self._get_for_change(owner, template_id)
        new_tier: Tier = Tier(
            name=NEW_TIER_NAME, color=NEW_TIER_COLOR, position=len(template.tiers)
        )
        template.tiers.append(new_tier)
        self._save_change(owner, template)
        return template

    def update_tier(
        self,
        owner: User,
        template_id: uuid.UUID,
        tier_id: uuid.UUID,
        changes: TierChanges,
    ) -> Template:
        template: Template = self._get_for_change(owner, template_id)
        tier: Tier = self._get_tier(template, tier_id)
        if not changes:
            self._session.commit()
            return template
        for field_name, value in changes.items():
            if field_name != "position":
                setattr(tier, field_name, value)
        if "position" in changes:
            _move(template.tiers, tier, changes["position"])
        self._save_change(owner, template)
        return template

    def delete_tier(self, owner: User, template_id: uuid.UUID, tier_id: uuid.UUID) -> Template:
        template: Template = self._get_for_change(owner, template_id)
        tier: Tier = self._get_tier(template, tier_id)
        if len(template.tiers) == 1:
            raise LastTierError
        template.tiers.remove(tier)
        _renumber(template.tiers)
        self._save_change(owner, template)
        return template

    def add_tile(
        self,
        owner: User,
        template_id: uuid.UUID,
        text: str | None,
        image_id: uuid.UUID | None,
    ) -> Template:
        if text is None and image_id is None:
            raise TileEmptyError
        template: Template = self._get_for_change(owner, template_id)
        if len(template.tiles) >= template.max_tiles:
            raise TileLimitReachedError(template.max_tiles)
        if image_id is not None:
            self._check_owned_image(owner, image_id)
        new_tile: Tile = Tile(text=text, image_id=image_id, position=len(template.tiles))
        template.tiles.append(new_tile)
        self._save_change(owner, template)
        return template

    def update_tile(
        self,
        owner: User,
        template_id: uuid.UUID,
        tile_id: uuid.UUID,
        changes: TileChanges,
    ) -> Template:
        template: Template = self._get_for_change(owner, template_id)
        tile: Tile = self._get_tile(template, tile_id)
        if not changes:
            self._session.commit()
            return template
        new_text: str | None = changes.get("text", tile.text)
        new_image_id: uuid.UUID | None = changes.get("image_id", tile.image_id)
        if new_text is None and new_image_id is None:
            raise TileEmptyError
        if "image_id" in changes and new_image_id is not None:
            self._check_owned_image(owner, new_image_id)
        for field_name, value in changes.items():
            if field_name != "position":
                setattr(tile, field_name, value)
        if "position" in changes:
            _move(template.tiles, tile, changes["position"])
        self._save_change(owner, template)
        return template

    def delete_tile(self, owner: User, template_id: uuid.UUID, tile_id: uuid.UUID) -> Template:
        template: Template = self._get_for_change(owner, template_id)
        tile: Tile = self._get_tile(template, tile_id)
        template.tiles.remove(tile)
        _renumber(template.tiles)
        self._save_change(owner, template)
        return template

    def take_snapshot(self, user: User, template_id: uuid.UUID) -> TemplateSnapshot:
        template: Template | None = template_repository.get_playable_template(
            self._session, template_id, user.id, datetime.now(UTC), for_share=True
        )
        if template is None:
            raise TemplateNotFoundError
        if template.moderation == TemplateModeration.HIDDEN:
            raise TemplateHiddenError
        if not template.tiles:
            raise TemplateHasNoTilesError
        snapshot: TemplateSnapshot = TemplateSnapshot(
            template_id=template.id,
            name=template.name,
            tiers=[
                SnapshotTier(name=tier.name, color=tier.color, position=tier.position)
                for tier in template.tiers
            ],
            tiles=[
                SnapshotTile(text=tile.text, image_id=tile.image_id, position=tile.position)
                for tile in template.tiles
            ],
        )
        template_repository.add_snapshot(self._session, snapshot)
        self._session.flush()
        logger.info("Snapshot prise : snapshot_id=%s template_id=%s", snapshot.id, template.id)
        return snapshot

    def _get_for_change(self, user: User, template_id: uuid.UUID) -> Template:
        template: Template | None = template_repository.get_editable_template(
            self._session, template_id, user.id, for_update=True
        )
        if template is None:
            raise TemplateNotFoundError
        if template.is_official:
            self._check_holds_lease(user, template)
        return template

    @staticmethod
    def _check_holds_lease(user: User, template: Template) -> None:
        editor: User | None = template.active_editor(datetime.now(UTC))
        if editor is None or editor.id != user.id:
            raise OfficialTemplateLockedError(None if editor is None else editor.display_name)

    def _log_first_edit_of_lease(self, user: User, template: Template) -> None:
        if not template.is_official or template.edit_logged:
            return
        self._moderation_log.record(
            user,
            ModerationActionKind.EDIT,
            ModerationTargetType.TEMPLATE,
            template.id,
            template.name,
            reason=None,
        )
        template.edit_logged = True

    def _save_change(self, user: User, template: Template) -> None:
        template.updated_at = func.clock_timestamp()
        self._commit_change(user, template)

    def _commit_change(self, user: User, template: Template) -> None:
        self._log_first_edit_of_lease(user, template)
        self._session.commit()

    def _check_owned_image(self, owner: User, image_id: uuid.UUID) -> None:
        image: Image | None = image_repository.get_owned_image(self._session, image_id, owner.id)
        if image is None:
            raise ImageNotFoundError

    @staticmethod
    def _get_tile(template: Template, tile_id: uuid.UUID) -> Tile:
        for tile in template.tiles:
            if tile.id == tile_id:
                return tile
        raise TileNotFoundError

    @staticmethod
    def _get_tier(template: Template, tier_id: uuid.UUID) -> Tier:
        for tier in template.tiers:
            if tier.id == tier_id:
                return tier
        raise TierNotFoundError

    def delete(self, owner: User, template_id: uuid.UUID) -> None:
        template: Template = self._get_owned(owner, template_id, for_update=False)
        template.deleted_at = datetime.now(UTC)
        self._session.commit()
        logger.info("Template supprimé : template_id=%s owner_id=%s", template.id, owner.id)

    def purge_deleted(self) -> int:
        limit: datetime = datetime.now(UTC) - self._settings.deleted_template_retention
        purged: int = template_repository.delete_templates_deleted_before(self._session, limit)
        self._session.commit()
        logger.info("Templates purgés : %d (supprimés avant %s)", purged, limit.isoformat())
        return purged
