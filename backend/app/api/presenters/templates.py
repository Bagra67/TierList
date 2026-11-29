from datetime import UTC, datetime

from app.api.presenters.images import (
    image_url_for_super_admin,
    is_image_removed,
    optional_image_url,
)
from app.models.image import Image, ImageStatus
from app.models.template import Template
from app.models.tile import Tile
from app.models.user import User
from app.schemas.moderation import (
    DeletedTemplateResponse,
    ReviewedTemplateResponse,
    ReviewedTileResponse,
)
from app.schemas.templates import (
    OfficialTemplateSummaryResponse,
    TemplateResponse,
    TierResponse,
    TileResponse,
)
from app.services.image_storage import ImageStorage
from app.services.template_moderation import DeletedTemplate, ReviewedTemplate


def template_response(template: Template, storage: ImageStorage) -> TemplateResponse:
    editor: User | None = template.active_editor(datetime.now(UTC))
    return TemplateResponse(
        id=template.id,
        name=template.name,
        tags=[tag.label for tag in template.tags],
        created_at=template.created_at,
        updated_at=template.updated_at,
        tiers=[TierResponse.model_validate(tier) for tier in template.tiers],
        tiles=[_tile_response(tile, storage) for tile in template.tiles],
        max_tiles=template.max_tiles,
        max_tags=template.max_tags,
        moderation=template.moderation,
        moderation_reason=template.moderation_reason,
        visibility=template.visibility,
        first_made_public_at=template.first_made_public_at,
        official=template.is_official,
        featured=template.featured_at is not None,
        editing_by_name=None if editor is None else editor.display_name,
        editing_until=None if editor is None else template.editing_until,
        forks_allowed=template.forks_allowed,
        copied_from=_copied_from(template),
        copied_from_removed_by_moderation=_parent_removed_by_moderation(template),
    )


def _parent_removed_by_moderation(template: Template) -> bool:
    return bool(template.ancestors) and template.ancestors[0].removed_by_moderation


def _copied_from(template: Template) -> str | None:
    if not template.ancestors or _parent_removed_by_moderation(template):
        return None
    return template.ancestors[0].ancestor_name


def official_template_summary_response(
    template: Template, tile_count: int
) -> OfficialTemplateSummaryResponse:
    editor: User | None = template.active_editor(datetime.now(UTC))
    return OfficialTemplateSummaryResponse(
        id=template.id,
        name=template.name,
        tile_count=tile_count,
        updated_at=template.updated_at,
        visibility=template.visibility,
        featured=template.featured_at is not None,
        editing_by_name=None if editor is None else editor.display_name,
    )


def _tile_response(tile: Tile, storage: ImageStorage) -> TileResponse:
    own_image: Image | None = tile.image if tile.has_own_image else None
    return TileResponse(
        id=tile.id,
        text=tile.text,
        image_url=optional_image_url(storage, tile.image),
        image_removed=is_image_removed(tile.image),
        image_status=tile.image.status if tile.image is not None else None,
        image_moderation_reason=own_image.moderation_reason if own_image is not None else None,
        position=tile.position,
    )


def reviewed_template_response(
    reviewed: ReviewedTemplate, storage: ImageStorage
) -> ReviewedTemplateResponse:
    template: Template = reviewed.template
    return ReviewedTemplateResponse(
        id=template.id,
        name=template.name,
        updated_at=template.updated_at,
        owner_id=template.owner_id,
        owner_name=reviewed.owner_name,
        moderation=template.moderation,
        moderation_reason=template.moderation_reason,
        deleted_at=template.deleted_at,
        erase_at=reviewed.erase_at,
        deletion_reason=template.deletion_reason,
        tiers=[TierResponse.model_validate(tier) for tier in template.tiers],
        tiles=[_reviewed_tile_response(tile, storage) for tile in template.tiles],
    )


def _reviewed_tile_response(tile: Tile, storage: ImageStorage) -> ReviewedTileResponse:
    has_file: bool = tile.image is not None and tile.image.status != ImageStatus.DELETED
    return ReviewedTileResponse(
        id=tile.id,
        text=tile.text,
        image_url=image_url_for_super_admin(storage, tile.image)
        if has_file and tile.image is not None
        else None,
        image_status=tile.image.status if tile.image is not None else None,
    )


def deleted_template_response(deleted: DeletedTemplate) -> DeletedTemplateResponse:
    template: Template = deleted.template
    return DeletedTemplateResponse(
        id=template.id,
        name=template.name,
        owner_id=template.owner_id,
        owner_name=deleted.owner_name,
        tile_count=deleted.tile_count,
        moderation=template.moderation,
        deleted_at=deleted.deleted_at,
        erase_at=deleted.erase_at,
        deletion_reason=template.deletion_reason,
    )
