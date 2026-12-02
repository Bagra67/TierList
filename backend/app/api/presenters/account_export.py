import uuid
from datetime import datetime

from app.api.presenters.images import optional_image_url
from app.constants.games import FRONTEND_RESULTS
from app.models.account_ban import AccountBan
from app.models.enums import PlacementPhase
from app.models.game import Game
from app.models.image import Image
from app.models.participant import Participant
from app.models.placement import Placement
from app.models.report import Report
from app.models.snapshot_tier import SnapshotTier
from app.models.snapshot_tile import SnapshotTile
from app.models.template import Template
from app.models.template_favorite import TemplateFavorite
from app.models.template_like import TemplateLike
from app.models.user import User
from app.schemas.account_export import (
    AccountExportResponse,
    ExportedAccount,
    ExportedBan,
    ExportedGame,
    ExportedImage,
    ExportedPlacement,
    ExportedReport,
    ExportedRoom,
    ExportedRoundPlacement,
    ExportedTemplate,
    ExportedTemplateReference,
    ExportedTier,
    ExportedTile,
)
from app.services.account_export import AccountExport
from app.services.game_results import decision_seconds, round_starts_of
from app.services.image_storage import ImageStorage
from app.services.rooms import room_link


def account_export_response(
    export: AccountExport, storage: ImageStorage, frontend_base_url: str
) -> AccountExportResponse:
    return AccountExportResponse(
        exported_at=export.exported_at,
        account=_account(export.user, export.google_emails),
        templates=[_template(template, storage) for template in export.templates],
        rooms=[_room(seat, frontend_base_url) for seat in export.seats],
        games=[_game(game, storage, frontend_base_url) for game in export.games],
        images=[_image(image, storage) for image in export.images],
        likes=[_template_reference(like, name) for like, name in export.likes],
        favorites=[_template_reference(favorite, name) for favorite, name in export.favorites],
        reports=[_report(report) for report in export.reports],
        bans=[_ban(ban) for ban in export.bans],
    )


def _account(user: User, google_emails: list[str]) -> ExportedAccount:
    return ExportedAccount(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        role=user.role,
        has_password=user.has_password,
        email_verified_at=user.email_verified_at,
        google_emails=google_emails,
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


def _room(seat: Participant, frontend_base_url: str) -> ExportedRoom:
    return ExportedRoom(
        code=seat.room.code,
        url=room_link(frontend_base_url, seat.room.code),
        status=seat.room.status,
        is_host=seat.room.admin_id == seat.user_id,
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
    placed: list[tuple[SnapshotTier | None, Placement]] = sorted(
        (
            (
                tiers_by_id[placement.snapshot_tier_id]
                if placement.snapshot_tier_id is not None
                else None,
                placement,
            )
            for placement in game.placements
            if placement.phase == PlacementPhase.FINAL
        ),
        key=lambda entry: (
            entry[0].position if entry[0] is not None else len(tiers_by_id),
            entry[1].position or 0,
        ),
    )
    return ExportedGame(
        template_name=game.snapshot.name,
        started_at=game.started_at,
        closed_at=game.closed_at,
        results_url=results_url,
        placements=[
            _placement(tiles_by_id[placement.snapshot_tile_id], tier, storage)
            for tier, placement in placed
        ],
        round_placements=_round_placements(game, tiers_by_id, tiles_by_id, storage),
    )


def _round_placements(
    game: Game,
    tiers_by_id: dict[uuid.UUID, SnapshotTier],
    tiles_by_id: dict[uuid.UUID, SnapshotTile],
    storage: ImageStorage,
) -> list[ExportedRoundPlacement]:
    round_numbers: dict[uuid.UUID, int] = {
        game_round.snapshot_tile_id: game_round.number for game_round in game.rounds
    }
    round_starts: dict[uuid.UUID, datetime] = round_starts_of(game)
    round_rows: list[Placement] = sorted(
        (placement for placement in game.placements if placement.phase == PlacementPhase.ROUND),
        key=lambda placement: round_numbers[placement.snapshot_tile_id],
    )
    exported: list[ExportedRoundPlacement] = []
    for placement in round_rows:
        tile: SnapshotTile = tiles_by_id[placement.snapshot_tile_id]
        tier: SnapshotTier | None = (
            tiers_by_id[placement.snapshot_tier_id]
            if placement.snapshot_tier_id is not None
            else None
        )
        round_start: datetime | None = round_starts.get(placement.snapshot_tile_id)
        exported.append(
            ExportedRoundPlacement(
                item_text=tile.text,
                item_image_url=optional_image_url(storage, tile.image),
                tier_name=tier.name if tier is not None else None,
                decision_seconds=(
                    decision_seconds(round_start, placement.created_at)
                    if tier is not None and round_start is not None
                    else None
                ),
                move_count=placement.round_move_count if tier is not None else None,
            )
        )
    return exported


def _placement(
    tile: SnapshotTile, tier: SnapshotTier | None, storage: ImageStorage
) -> ExportedPlacement:
    return ExportedPlacement(
        item_text=tile.text,
        item_image_url=optional_image_url(storage, tile.image),
        tier_name=tier.name if tier is not None else None,
    )


def _image(image: Image, storage: ImageStorage) -> ExportedImage:
    return ExportedImage(
        url=optional_image_url(storage, image),
        status=image.status,
        moderation_reason=image.moderation_reason,
        created_at=image.created_at,
    )


def _template_reference(
    reference: TemplateLike | TemplateFavorite, template_name: str
) -> ExportedTemplateReference:
    return ExportedTemplateReference(
        template_id=reference.template_id,
        template_name=template_name,
        created_at=reference.created_at,
    )


def _report(report: Report) -> ExportedReport:
    return ExportedReport(
        target_type=report.target_type,
        target_id=report.target_id,
        reason=report.reason,
        details=report.details,
        status=report.status,
        created_at=report.created_at,
        closed_at=report.closed_at,
    )


def _ban(ban: AccountBan) -> ExportedBan:
    return ExportedBan(
        reason=ban.reason, created_at=ban.created_at, ends_at=ban.ends_at, lifted_at=ban.lifted_at
    )
