import logging
import uuid
from collections import Counter
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.constants.error_codes import ErrorCode
from app.constants.templates import OFFICIAL_ACCOUNT_ID
from app.core.config import get_settings
from app.models.account_ban import AccountBan
from app.models.enums import (
    GameStatus,
    ModerationActionKind,
    ModerationTargetType,
    PlacementPhase,
    ReportStatus,
    RoomStatus,
    TemplateModeration,
    TemplateVisibility,
    UserRole,
)
from app.models.game import Game
from app.models.image import Image, ImageStatus
from app.models.moderation_action import ModerationAction
from app.models.placement import Placement
from app.models.report import Report
from app.models.room import Room
from app.models.room_ban import RoomBan
from app.models.template import Template
from app.models.template_ancestor import TemplateAncestor
from app.models.template_favorite import TemplateFavorite
from app.models.template_like import TemplateLike
from app.models.template_snapshot import TemplateSnapshot
from app.models.tile import Tile
from app.models.user import User
from app.repositories.templates import (
    LineageAncestor,
    list_lineages,
    listed_templates_condition,
)
from app.seed.accounts import seed_email
from app.seed.official_templates import create_official_templates
from app.seed.run import SeedSummary, run_seed
from app.seed.sizes import SMALL_SIZE
from app.services.image_storage import quarantine_key
from app.services.templates import TemplateService
from tests.integration.conftest import FakeImageStorage
from tests.integration.helpers import JsonObject, counted_queries, select_accounts

pytestmark = pytest.mark.integration

SEED_PASSWORD = "seed-test-password"
SMALL_SEED_MAX_QUERIES = 780
COPIES_HIDDEN_BY_MODERATION = SMALL_SIZE.chained_copies - 2
MODERATION_ACTIONS = (
    SMALL_SIZE.moderation_actions
    + SMALL_SIZE.hidden_images
    + SMALL_SIZE.deleted_images
    + SMALL_SIZE.hidden_templates
    + COPIES_HIDDEN_BY_MODERATION
    + SMALL_SIZE.templates_deleted_by_moderation
    + SMALL_SIZE.temporarily_banned_accounts
    + SMALL_SIZE.permanently_banned_accounts
    + 2 * SMALL_SIZE.accounts_with_a_lifted_ban
    + 2
    + 2 * SMALL_SIZE.official_templates
)
REPORTED_CONTENTS = (
    SMALL_SIZE.reported_images
    + SMALL_SIZE.reported_nicknames
    + SMALL_SIZE.reported_templates
    + SMALL_SIZE.reported_games
    + 1
)
REPORTS = REPORTED_CONTENTS - 1 + SMALL_SIZE.reports_on_most_reported_content


def seed(db_session: Session, stored_images: dict[str, bytes]) -> SeedSummary:
    return run_seed(
        db_session, get_settings(), FakeImageStorage(stored_images), SMALL_SIZE, SEED_PASSWORD
    )


def count(db_session: Session, model: type) -> int:
    return db_session.scalar(select(func.count()).select_from(model)) or 0


def count_accounts(db_session: Session) -> int:
    return db_session.scalar(select(func.count()).select_from(select_accounts().subquery())) or 0


def sign_in(client: TestClient, email: str) -> dict[str, str]:
    response: Response = client.post(
        "/auth/login", json={"email": email, "password": SEED_PASSWORD}
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_the_seed_creates_every_kind_of_data(db_session: Session, stored_images: dict[str, bytes]):
    summary: SeedSummary = seed(db_session, stored_images)

    accounts: int = (
        SMALL_SIZE.super_admins
        + SMALL_SIZE.players
        + SMALL_SIZE.unverified_accounts
        + SMALL_SIZE.google_accounts
    )
    assert count_accounts(db_session) == accounts == summary.accounts
    assert (
        db_session.scalar(
            select(func.count()).select_from(User).where(User.role == UserRole.SUPER_ADMIN)
        )
        == SMALL_SIZE.super_admins
    )
    assert db_session.scalar(
        select(func.count())
        .select_from(select_accounts().subquery())
        .where(text("email_verified_at IS NULL"))
    ) == (SMALL_SIZE.unverified_accounts)
    assert count(db_session, Template) == summary.templates
    pizzas: Template = db_session.scalars(
        select(Template).where(Template.name == "Pizzas", ~Template.ancestors.any())
    ).one()
    assert [tag.label for tag in pizzas.tags] == ["Cuisine", "italie", "soirée entre amis"]
    assert pizzas.search_text == "pizzas cuisine italie soiree entre amis"
    assert (
        db_session.scalar(
            select(func.count()).select_from(Template).where(Template.search_text == "")
        )
        == 0
    )
    assert (
        db_session.scalar(
            select(func.count()).select_from(Template).where(Template.deleted_at.is_not(None))
        )
        == SMALL_SIZE.deleted_templates + SMALL_SIZE.templates_deleted_by_moderation
    )
    assert count(db_session, Image) == summary.images
    hidden_keys: list[str] = list(
        db_session.scalars(
            select(Image.storage_key).where(Image.status == ImageStatus.HIDDEN)
        ).all()
    )
    assert len(hidden_keys) == SMALL_SIZE.hidden_images
    assert all(quarantine_key(key) in stored_images for key in hidden_keys)
    assert (
        db_session.scalar(
            select(func.count()).select_from(Image).where(Image.status == ImageStatus.DELETED)
        )
        == SMALL_SIZE.deleted_images
    )
    assert len(stored_images) == summary.images - SMALL_SIZE.deleted_images
    first_upload, last_upload = db_session.execute(
        select(func.min(Image.created_at), func.max(Image.created_at))
    ).one()
    assert last_upload - first_upload > timedelta(days=1)
    assert count(db_session, Game) == SMALL_SIZE.closed_games
    assert (
        db_session.scalar(
            select(func.count()).select_from(Game).where(Game.status != GameStatus.CLOSED)
        )
        == 0
    )
    absent_votes: int | None = db_session.scalar(
        select(func.count())
        .select_from(Placement)
        .where(Placement.phase == PlacementPhase.ROUND, Placement.snapshot_tier_id.is_(None))
    )
    assert absent_votes
    round_rows: list[Placement] = list(
        db_session.scalars(
            select(Placement).where(
                Placement.phase == PlacementPhase.ROUND, Placement.snapshot_tier_id.is_not(None)
            )
        ).all()
    )
    assert any(row.round_move_count for row in round_rows)
    round_tiers: dict[tuple[uuid.UUID | None, uuid.UUID], uuid.UUID | None] = {
        (row.player_id, row.snapshot_tile_id): row.snapshot_tier_id for row in round_rows
    }
    final_rows: list[Placement] = list(
        db_session.scalars(select(Placement).where(Placement.phase == PlacementPhase.FINAL)).all()
    )
    final_keys: list[tuple[uuid.UUID | None, uuid.UUID]] = [
        (row.player_id, row.snapshot_tile_id) for row in final_rows
    ]
    assert any(key not in round_tiers for key in final_keys)
    assert any(
        round_tiers.get((row.player_id, row.snapshot_tile_id)) not in (None, row.snapshot_tier_id)
        for row in final_rows
    )
    open_rooms: int = (
        SMALL_SIZE.open_rooms_with_past_games
        + SMALL_SIZE.full_rooms
        + SMALL_SIZE.rooms_with_bans
        + SMALL_SIZE.rooms_on_public_templates_of_others
    )
    assert (
        db_session.scalar(
            select(func.count()).select_from(Room).where(Room.status == RoomStatus.OPEN)
        )
        == open_rooms
        == summary.open_rooms
    )
    assert count(db_session, RoomBan) == 2 * SMALL_SIZE.rooms_with_bans
    assert count(db_session, ModerationAction) == MODERATION_ACTIONS == summary.moderation_actions
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(ModerationAction)
            .where(ModerationAction.target_id.in_(select(Image.id)))
        )
        == SMALL_SIZE.hidden_images + SMALL_SIZE.deleted_images
    )
    hidden_template_ids: list[uuid.UUID] = list(
        db_session.scalars(
            select(Template.id).where(Template.moderation == TemplateModeration.HIDDEN)
        ).all()
    )
    assert len(hidden_template_ids) == SMALL_SIZE.hidden_templates + COPIES_HIDDEN_BY_MODERATION
    public_templates: list[Template] = list(
        db_session.scalars(
            select(Template).where(
                Template.visibility == TemplateVisibility.PUBLIC,
                Template.owner_id != OFFICIAL_ACCOUNT_ID,
            )
        ).all()
    )
    assert len(public_templates) == SMALL_SIZE.public_templates
    ancestors: list[tuple[int, TemplateVisibility]] = list(
        db_session.execute(
            select(TemplateAncestor.depth, Template.visibility).join(
                Template, Template.id == TemplateAncestor.ancestor_id
            )
        ).all()
    )
    assert (1, TemplateVisibility.PRIVATE) in ancestors
    assert (2, TemplateVisibility.PUBLIC) in ancestors
    last_copy_id, original_id = db_session.execute(
        select(TemplateAncestor.template_id, TemplateAncestor.ancestor_id).where(
            TemplateAncestor.depth == SMALL_SIZE.chained_copies
        )
    ).one()
    lineage: list[LineageAncestor] = list_lineages(db_session, [last_copy_id], datetime.now(UTC))[
        last_copy_id
    ]
    assert [(ancestor.template_id, ancestor.removed_by_moderation) for ancestor in lineage] == [
        (None, True),
        (None, False),
        (original_id, False),
    ]
    for model in (TemplateLike, TemplateFavorite):
        owner_and_user_ids: list[tuple[uuid.UUID, uuid.UUID]] = [
            (template_owner_id, user_id)
            for template_owner_id, user_id in db_session.execute(
                select(Template.owner_id, model.user_id).join(
                    Template, Template.id == model.template_id
                )
            ).all()
        ]
        assert owner_and_user_ids
        assert all(owner_id != user_id for owner_id, user_id in owner_and_user_ids)
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(Room)
            .join(Template, Template.id == Room.template_id)
            .where(
                Template.visibility == TemplateVisibility.PUBLIC,
                Room.admin_id != Template.owner_id,
            )
        )
        == SMALL_SIZE.rooms_on_public_templates_of_others
    )
    assert all(template.first_made_public_at is not None for template in public_templates)
    assert {template.moderation for template in public_templates} == {
        TemplateModeration.NONE,
        TemplateModeration.HIDDEN,
    }
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(Template)
            .join(ModerationAction, ModerationAction.target_id == Template.id)
            .where(
                Template.deleted_at.is_not(None),
                ModerationAction.action == ModerationActionKind.DELETE,
            )
        )
        == SMALL_SIZE.templates_deleted_by_moderation
    )
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(Image)
            .where(Image.status != ImageStatus.VISIBLE, Image.moderation_reason.is_(None))
        )
        == 0
    )
    assert db_session.scalar(
        select(func.count())
        .select_from(Room)
        .where(Room.status == RoomStatus.OPEN, Room.template_id.in_(hidden_template_ids))
    )


def test_the_seed_creates_reports_from_accounts_and_browsers(
    db_session: Session, stored_images: dict[str, bytes]
):
    summary: SeedSummary = seed(db_session, stored_images)

    reports: list[Report] = list(db_session.scalars(select(Report)).all())
    assert len(reports) == REPORTS == summary.reports
    assert Counter(report.status for report in reports) == {
        ReportStatus.OPEN: REPORTS - 2,
        ReportStatus.ACTIONED: 1,
        ReportStatus.DISMISSED: 1,
    }
    hidden_game: Game = db_session.scalars(select(Game).where(Game.hidden_at.is_not(None))).one()
    assert any(
        report.target_id == hidden_game.id and report.status == ReportStatus.ACTIONED
        for report in reports
    )
    assert {report.target_type for report in reports} == {
        ModerationTargetType.IMAGE,
        ModerationTargetType.NICKNAME,
        ModerationTargetType.TEMPLATE,
        ModerationTargetType.GAME,
    }
    assert any(report.reporter_id is None for report in reports)
    assert any(report.reporter_id is not None for report in reports)
    assert all(report.reporter_id != report.owner_id for report in reports)
    targets: Counter[uuid.UUID] = Counter(report.target_id for report in reports)
    assert len(targets) == REPORTED_CONTENTS
    assert max(targets.values()) == SMALL_SIZE.reports_on_most_reported_content
    reported_images: list[uuid.UUID] = [
        report.target_id for report in reports if report.target_type == ModerationTargetType.IMAGE
    ]
    assert {db_session.get_one(Image, image_id).status for image_id in reported_images} == {
        ImageStatus.VISIBLE
    }


def test_the_seed_creates_official_templates_one_draft_and_one_featured(
    db_session: Session, stored_images: dict[str, bytes]
):
    seed(db_session, stored_images)

    official: list[Template] = list(
        db_session.scalars(
            select(Template)
            .where(Template.owner_id == OFFICIAL_ACCOUNT_ID)
            .order_by(Template.created_at)
        ).all()
    )
    assert len(official) == SMALL_SIZE.official_templates
    assert [template.visibility for template in official] == [
        TemplateVisibility.PUBLIC,
        TemplateVisibility.PUBLIC,
        TemplateVisibility.PRIVATE,
    ]
    assert [template.featured_at is not None for template in official] == [True, False, False]
    assert all(template.tiles for template in official)


def test_a_single_official_template_is_a_draft_and_not_featured(db_session: Session):
    super_admin: User = User(
        email="nina@example.com", display_name="Nina", role=UserRole.SUPER_ADMIN
    )
    db_session.add(super_admin)
    db_session.flush()

    create_official_templates(db_session, get_settings(), [super_admin], count=1)

    official: Template = db_session.scalars(
        select(Template).where(Template.owner_id == OFFICIAL_ACCOUNT_ID)
    ).one()
    assert official.visibility == TemplateVisibility.PRIVATE
    assert official.featured_at is None


def test_running_the_seed_again_replaces_its_data_only(
    db_session: Session, stored_images: dict[str, bytes]
):
    real_user: User = User(email="real@example.com", display_name="Real")
    db_session.add(real_user)
    db_session.flush()
    db_session.add(Template(owner_id=real_user.id, name="Mine"))
    db_session.commit()
    seed(db_session, stored_images)
    first_keys: set[str] = set(stored_images)
    first_snapshots: int = count(db_session, TemplateSnapshot)

    seed(db_session, stored_images)

    accounts: int = (
        SMALL_SIZE.super_admins
        + SMALL_SIZE.players
        + SMALL_SIZE.unverified_accounts
        + SMALL_SIZE.google_accounts
    )
    assert count_accounts(db_session) == accounts + 1
    assert count(db_session, Game) == SMALL_SIZE.closed_games
    assert count(db_session, TemplateSnapshot) == first_snapshots
    assert count(db_session, ModerationAction) == MODERATION_ACTIONS
    assert count(db_session, Report) == REPORTS
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(Template)
            .where(Template.owner_id == OFFICIAL_ACCOUNT_ID)
        )
        == SMALL_SIZE.official_templates
    )
    assert db_session.scalars(
        select(Template.name).where(Template.owner_id == real_user.id)
    ).all() == ["Mine"]
    assert count(db_session, Image) == len(stored_images) + SMALL_SIZE.deleted_images
    assert first_keys.isdisjoint(stored_images)


def test_running_the_seed_again_keeps_the_images_a_real_copy_still_uses(
    db_session: Session, stored_images: dict[str, bytes]
):
    seed(db_session, stored_images)
    real_user: User = User(email="real@example.com", display_name="Real")
    db_session.add(real_user)
    source: Template = db_session.scalars(
        select(Template)
        .where(Template.tiles.any(Tile.image.has(Image.status == ImageStatus.VISIBLE)))
        .order_by(Template.name)
        .limit(1)
    ).one()
    source.visibility = TemplateVisibility.PUBLIC
    source.forks_allowed = True
    db_session.flush()
    assert db_session.scalar(
        select(Template.id).where(
            Template.id == source.id, listed_templates_condition(datetime.now(UTC))
        )
    )
    copy_id: uuid.UUID = TemplateService(db_session, get_settings()).copy(real_user, source.id).id
    kept_keys: set[str] = {
        image.storage_key
        for image in db_session.scalars(
            select(Image).join(Tile, Tile.image_id == Image.id).where(Tile.template_id == copy_id)
        )
    }

    seed(db_session, stored_images)

    copy_images: list[Image] = list(
        db_session.scalars(
            select(Image).join(Tile, Tile.image_id == Image.id).where(Tile.template_id == copy_id)
        ).all()
    )
    assert {image.storage_key for image in copy_images} == kept_keys
    assert all(image.owner_id is None for image in copy_images)
    assert {key for key in kept_keys if key in stored_images} == {
        image.storage_key for image in copy_images if image.status == ImageStatus.VISIBLE
    }


def test_the_seeded_games_keep_the_closure_rules(
    db_session: Session, stored_images: dict[str, bytes]
):
    seed(db_session, stored_images)

    for game in db_session.scalars(select(Game)).all():
        tile_ids: set[uuid.UUID] = {tile.id for tile in game.snapshot.tiles}
        assert {game_round.snapshot_tile_id for game_round in game.rounds} == tile_ids
        assert len(game.rounds) == len(tile_ids)
        assert all(placement.player is not None for placement in game.placements)
        for player in game.players:
            placements: list[Placement] = [p for p in game.placements if p.player_id == player.id]
            round_placements: list[Placement] = [
                p for p in placements if p.phase == PlacementPhase.ROUND
            ]
            final_placements: list[Placement] = [
                p for p in placements if p.phase == PlacementPhase.FINAL
            ]
            assert len(round_placements) == len(tile_ids)
            placed_in_round: set[uuid.UUID] = {
                p.snapshot_tile_id for p in round_placements if not p.is_absent
            }
            absent_in_round: set[uuid.UUID] = {
                p.snapshot_tile_id for p in round_placements if p.is_absent
            }
            placed_in_final: set[uuid.UUID] = {p.snapshot_tile_id for p in final_placements}
            assert placed_in_round <= placed_in_final <= placed_in_round | absent_in_round
            for board in (final_placements, [p for p in round_placements if not p.is_absent]):
                positions_per_tier: dict[uuid.UUID | None, list[int | None]] = {}
                for placement in board:
                    positions_per_tier.setdefault(placement.snapshot_tier_id, []).append(
                        placement.position
                    )
                for positions in positions_per_tier.values():
                    assert sorted(p for p in positions if p is not None) == list(
                        range(len(positions))
                    )


def test_the_seeded_snapshots_copy_their_template(
    db_session: Session, stored_images: dict[str, bytes]
):
    seed(db_session, stored_images)

    for snapshot in db_session.scalars(select(TemplateSnapshot)).all():
        template: Template | None = db_session.get(Template, snapshot.template_id)
        assert template is not None
        assert snapshot.name == template.name
        assert [(tier.name, tier.color, tier.position) for tier in snapshot.tiers] == [
            (tier.name, tier.color, tier.position) for tier in template.tiers
        ]
        assert [(tile.text, tile.image_id, tile.position) for tile in snapshot.tiles] == [
            (tile.text, tile.image_id, tile.position) for tile in template.tiles
        ]


def test_the_seeded_history_and_results_work_through_the_api(
    client: TestClient, db_session: Session, stored_images: dict[str, bytes]
):
    seed(db_session, stored_images)
    headers: dict[str, str] = sign_in(client, seed_email("player", 1))

    first_page: Response = client.get("/history", headers=headers)
    second_page: Response = client.get("/history?offset=20", headers=headers)

    assert first_page.status_code == 200
    assert len(first_page.json()["games"]) == 20
    assert first_page.json()["has_more"] is True
    assert second_page.json()["games"]
    token: str = first_page.json()["games"][0]["public_token"]
    results: Response = client.get(f"/results/{token}")
    assert results.status_code == 200
    body: JsonObject = results.json()
    assert body["players"]


def test_the_seeded_account_with_a_lifted_ban_signs_in_and_shows_it(
    client: TestClient, db_session: Session, stored_images: dict[str, bytes]
):
    seed(db_session, stored_images)
    lifted_ban: AccountBan = db_session.scalars(
        select(AccountBan).where(AccountBan.lifted_at.is_not(None))
    ).one()
    email: str = db_session.scalars(select(User.email).where(User.id == lifted_ban.user_id)).one()

    signed_in: Response = client.post(
        "/auth/login", json={"email": email, "password": SEED_PASSWORD}
    )
    super_admin: Response = client.post(
        "/auth/login", json={"email": seed_email("admin", 1), "password": SEED_PASSWORD}
    )
    page: Response = client.get(
        f"/moderation/accounts/{lifted_ban.user_id}",
        headers={"Authorization": f"Bearer {super_admin.json()['access_token']}"},
    )

    assert signed_in.status_code == 200
    assert page.json()["ban"] is None
    assert len(page.json()["past_bans"]) == 1


def test_the_seeded_banned_accounts_cannot_sign_in(
    client: TestClient, db_session: Session, stored_images: dict[str, bytes]
):
    seed(db_session, stored_images)
    banned: list[uuid.UUID] = list(
        db_session.scalars(select(AccountBan.user_id).where(AccountBan.lifted_at.is_(None))).all()
    )
    emails: list[str] = list(
        db_session.scalars(select(User.email).where(User.id.in_(banned))).all()
    )

    responses: list[Response] = [
        client.post("/auth/login", json={"email": email, "password": SEED_PASSWORD})
        for email in emails
    ]

    assert len(emails) == (
        SMALL_SIZE.temporarily_banned_accounts + SMALL_SIZE.permanently_banned_accounts
    )
    assert sorted(response.json()["code"] for response in responses) == [
        ErrorCode.ACCOUNT_BANNED,
        ErrorCode.ACCOUNT_BANNED_UNTIL,
    ]
    assert seed_email("player", 1) not in emails


def test_a_seeded_super_admin_reads_the_moderation_log(
    client: TestClient, db_session: Session, stored_images: dict[str, bytes]
):
    seed(db_session, stored_images)
    headers: dict[str, str] = sign_in(client, seed_email("admin", 1))

    response: Response = client.get("/moderation/log", headers=headers)

    assert response.status_code == 200
    assert len(response.json()["entries"]) == 50
    assert response.json()["has_more"] is True


def test_the_seed_logs_each_step_and_its_progress(
    db_session: Session, stored_images: dict[str, bytes], caplog: pytest.LogCaptureFixture
):
    caplog.set_level(logging.INFO, logger="app.seed")

    seed(db_session, stored_images)

    messages: list[str] = [record.getMessage() for record in caplog.records]
    for step in range(1, 8):
        assert any(message.startswith(f"Étape {step}/7") for message in messages)
        assert any(
            message.startswith(f"Étape {step}/7") and " terminée en " in message
            for message in messages
        )
    last_game: str = f"Partie terminée {SMALL_SIZE.closed_games}/{SMALL_SIZE.closed_games}"
    assert any(message.startswith(last_game) for message in messages)


def test_the_seed_needs_few_queries(db_session: Session, stored_images: dict[str, bytes]):
    with counted_queries(db_session) as statements:
        seed(db_session, stored_images)

    assert len(statements) <= SMALL_SEED_MAX_QUERIES
