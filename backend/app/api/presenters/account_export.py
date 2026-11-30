import uuid
from collections.abc import Callable

from app.api.presenters.images import optional_image_url
from app.constants.games import FRONTEND_RESULTS
from app.constants.rooms import FRONTEND_ROOM
from app.models.game import Game
from app.models.participant import Participant
from app.models.placement import Placement
from app.models.snapshot_tier import SnapshotTier
from app.models.snapshot_tile import SnapshotTile
from app.models.template import Template
from app.models.user import User
from app.schemas.account_export import (
    AccountExportResponse,
    ExportedAccount,
    ExportedGame,
    ExportedPlacement,
    ExportedRoom,
    ExportedTemplate,
    ExportedTier,
    ExportedTile,
)
from app.services.account_export import AccountExport
from app.services.image_storage import ImageStorage


def account_export_response(
    export: AccountExport, storage: ImageStorage, frontend_base_url: str
) -> AccountExportResponse:
    user: User = export.user
    if user.data_exported_at is None:
        raise RuntimeError("An export is recorded before it is presented")
    return AccountExportResponse(
        exported_at=user.data_exported_at,
        account=_account(user, export.google_email),
        templates=[_template(template, storage) for template in export.templates],
        rooms=[_room(seat, user, frontend_base_url) for seat in export.seats],
        games=[_game(game, storage, frontend_base_url) for game in export.games],
    )


def _account(user: User, google_email: str | None) -> ExportedAccount:
    return ExportedAccount(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        has_password=user.has_password,
        email_verified_at=user.email_verified_at,
        google_email=google_email,
        created_at=user.created_at,
    )


def _template(template: Template, storage: ImageStorage) -> ExportedTemplate:
    return ExportedTemplate(
        id=template.id,
        name=template.name,
        visibility=template.visibility,
        moderation=template.moderation,
        moderation_reason=template.moderation_reason,
        forks_allowed=template.forks_allowed,
        tags=[tag.label for tag in template.tags],
        tiers=[ExportedTier(name=tier.name, color=tier.color) for tier in template.tiers],
        tiles=[
            ExportedTile(text=tile.text, image_url=optional_image_url(storage, tile.image))
            for tile in template.tiles
        ],
        created_at=template.created_at,
        updated_at=template.updated_at,
        deleted_at=template.deleted_at,
        deletion_reason=template.deletion_reason,
    )


def _room(seat: Participant, user: User, frontend_base_url: str) -> ExportedRoom:
    return ExportedRoom(
        code=seat.room.code,
        url=f"{frontend_base_url}{FRONTEND_ROOM}/{seat.room.code}",
        status=seat.room.status,
        is_host=seat.room.admin_id == user.id,
        template_name=seat.room.template.name if seat.room.template is not None else None,
        joined_at=seat.created_at,
    )


def _game(game: Game, storage: ImageStorage, frontend_base_url: str) -> ExportedGame:
    tiers_by_id: dict[uuid.UUID, SnapshotTier] = {tier.id: tier for tier in game.snapshot.tiers}
    tiles_by_id: dict[uuid.UUID, SnapshotTile] = {tile.id: tile for tile in game.snapshot.tiles}
    results_url: str | None = (
        f"{frontend_base_url}{FRONTEND_RESULTS}/{game.public_token}"
        if game.public_token is not None and game.hidden_at is None
        else None
    )
    return ExportedGame(
        template_name=game.snapshot.name,
        started_at=game.started_at,
        closed_at=game.closed_at,
        results_url=results_url,
        placements=[
            _placement(placement, tiers_by_id, tiles_by_id, storage)
            for placement in sorted(game.placements, key=_board_order(tiers_by_id))
        ],
    )


def _board_order(
    tiers_by_id: dict[uuid.UUID, SnapshotTier],
) -> Callable[[Placement], tuple[int, int]]:
    def order(placement: Placement) -> tuple[int, int]:
        tier: SnapshotTier | None = (
            tiers_by_id.get(placement.snapshot_tier_id)
            if placement.snapshot_tier_id is not None
            else None
        )
        return (tier.position if tier is not None else len(tiers_by_id), placement.position or 0)

    return order


def _placement(
    placement: Placement,
    tiers_by_id: dict[uuid.UUID, SnapshotTier],
    tiles_by_id: dict[uuid.UUID, SnapshotTile],
    storage: ImageStorage,
) -> ExportedPlacement:
    tile: SnapshotTile = tiles_by_id[placement.snapshot_tile_id]
    tier: SnapshotTier | None = (
        tiers_by_id[placement.snapshot_tier_id] if placement.snapshot_tier_id is not None else None
    )
    return ExportedPlacement(
        item_text=tile.text,
        item_image_url=optional_image_url(storage, tile.image),
        tier_name=tier.name if tier is not None else None,
    )
