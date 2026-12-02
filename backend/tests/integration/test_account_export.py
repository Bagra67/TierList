from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.constants.auth import GOOGLE_PROVIDER
from app.models.account_ban import AccountBan
from app.models.game import Game
from app.models.image import Image, ImageStatus
from app.models.oauth_account import OAuthAccount
from app.models.user import User
from tests.integration.conftest import FAKE_IMAGE_BASE_URL
from tests.integration.helpers import (
    JsonObject,
    add_tile_with_image,
    confirm_email,
    counted_queries,
    create_public_template,
    create_room,
    create_template,
    delete_template,
    join_room,
    place_current_in_first_tier,
    play_and_close,
    register,
    send_report,
    start_game,
    stored_user,
)

pytestmark = pytest.mark.integration

ALICE_EMAIL = "alice@example.com"
BOB_EMAIL = "bob@example.com"


@pytest.fixture
def alice(auth_client: TestClient) -> dict[str, str]:
    return register(auth_client, ALICE_EMAIL)


@pytest.fixture
def bob(auth_client: TestClient) -> dict[str, str]:
    return register(auth_client, BOB_EMAIL)


def export(client: TestClient, headers: dict[str, str]) -> Response:
    return client.get("/auth/me/export", headers=headers)


def end_export_cooldown(db_session: Session, email: str) -> None:
    user: User = stored_user(db_session, email)
    if user.data_exported_at is not None:
        user.data_exported_at -= timedelta(hours=1)
        db_session.flush()


def play_a_game(
    client: TestClient, admin: dict[str, str], players: list[dict[str, str]], room: JsonObject
) -> str:
    started: JsonObject = start_game(client, room["code"], admin)
    for player in players:
        place_current_in_first_tier(client, started, player)
    closed: JsonObject = play_and_close(client, room["code"], admin)
    return closed["past_games"][0]["public_token"]


def test_the_export_requires_a_signed_in_account(auth_client: TestClient):
    response: Response = auth_client.get("/auth/me/export")

    assert response.status_code == 401


def test_the_export_is_a_json_attachment_with_the_account(
    auth_client: TestClient, alice: dict[str, str]
):
    response: Response = export(auth_client, alice)

    assert response.status_code == 200
    assert response.headers["content-disposition"] == 'attachment; filename="tierlist-data.json"'
    assert response.headers["cache-control"] == "no-store"
    assert response.text.startswith('{\n  "exported_at": ')
    body: JsonObject = response.json()
    assert body["account"]["email"] == ALICE_EMAIL
    assert body["account"]["has_password"] is True
    assert body["account"]["google_emails"] == []
    assert body["templates"] == []
    assert body["rooms"] == []
    assert body["games"] == []
    for kind in ("images", "likes", "favorites", "reports", "bans"):
        assert body[kind] == []


def test_the_export_never_contains_a_password_or_a_token(
    auth_client: TestClient, alice: dict[str, str]
):
    text: str = export(auth_client, alice).text

    assert "password_hash" not in text
    assert "token_version" not in text
    assert alice["Authorization"].removeprefix("Bearer ") not in text


def test_the_export_gives_the_emails_of_the_linked_google_identities(
    auth_client: TestClient, db_session: Session, alice: dict[str, str]
):
    db_session.add(
        OAuthAccount(
            user_id=stored_user(db_session, ALICE_EMAIL).id,
            provider=GOOGLE_PROVIDER,
            provider_subject="google-subject",
            email="alice@gmail.com",
        )
    )
    db_session.flush()
    db_session.add(
        OAuthAccount(
            user_id=stored_user(db_session, ALICE_EMAIL).id,
            provider=GOOGLE_PROVIDER,
            provider_subject="second-google-subject",
            email="alice@example.com",
        )
    )
    db_session.flush()

    body: JsonObject = export(auth_client, alice).json()

    assert body["account"]["google_emails"] == ["alice@gmail.com", "alice@example.com"]


def test_the_export_contains_the_templates_deleted_ones_included(
    auth_client: TestClient, db_session: Session, alice: dict[str, str]
):
    kept_id: str = create_template(auth_client, db_session, alice, tile_count=2)
    deleted_id: str = create_template(auth_client, db_session, alice, tile_count=1)
    delete_template(auth_client, deleted_id, alice)

    templates: list[JsonObject] = export(auth_client, alice).json()["templates"]

    assert [template["id"] for template in templates] == [kept_id, deleted_id]
    kept: JsonObject = templates[0]
    assert kept["deleted_at"] is None
    assert [tile["text"] for tile in kept["tiles"]] == ["Tile 0", "Tile 1"]
    assert len(kept["tiers"]) > 0
    assert {"name", "color"} <= kept["tiers"][0].keys()
    assert templates[1]["deleted_at"] is not None


def test_the_export_gives_the_image_url_of_a_tile_unless_moderation_removed_it(
    auth_client: TestClient, db_session: Session, alice: dict[str, str]
):
    template_id: str = create_template(auth_client, db_session, alice, tile_count=0)
    _, visible_image = add_tile_with_image(auth_client, db_session, alice, template_id, "Shown")
    _, hidden_image = add_tile_with_image(auth_client, db_session, alice, template_id, "Hidden")
    hidden_image.status = ImageStatus.HIDDEN
    db_session.flush()

    tiles: list[JsonObject] = export(auth_client, alice).json()["templates"][0]["tiles"]

    assert tiles == [
        {"text": "Shown", "image_url": image_url(visible_image)},
        {"text": "Hidden", "image_url": None},
    ]


def image_url(image: Image) -> str:
    return f"{FAKE_IMAGE_BASE_URL}/{image.storage_key}"


def test_the_export_contains_the_images_uploaded_by_the_account(
    auth_client: TestClient, db_session: Session, alice: dict[str, str]
):
    template_id: str = create_template(auth_client, db_session, alice, tile_count=0)
    _, visible_image = add_tile_with_image(auth_client, db_session, alice, template_id, "Shown")
    _, hidden_image = add_tile_with_image(auth_client, db_session, alice, template_id, "Hidden")
    hidden_image.status = ImageStatus.HIDDEN
    hidden_image.moderation_reason = "Violence"
    db_session.flush()

    images: list[JsonObject] = export(auth_client, alice).json()["images"]

    assert [(image["url"], image["status"], image["moderation_reason"]) for image in images] == [
        (image_url(visible_image), "visible", None),
        (None, "hidden", "Violence"),
    ]


def test_the_export_contains_the_likes_favorites_and_reports_of_the_account(
    auth_client: TestClient, db_session: Session, alice: dict[str, str], bob: dict[str, str]
):
    template_id: str = create_public_template(auth_client, db_session, bob, BOB_EMAIL)
    confirm_email(db_session, ALICE_EMAIL)
    marketplace_template: str = f"/marketplace/templates/{template_id}"
    assert auth_client.put(f"{marketplace_template}/like", headers=alice).status_code == 200
    assert auth_client.put(f"{marketplace_template}/favorite", headers=alice).status_code == 200
    assert send_report(auth_client, "template", template_id, alice, "spam").status_code == 201

    body: JsonObject = export(auth_client, alice).json()

    for kind in ("likes", "favorites"):
        assert [(entry["template_id"], entry["template_name"]) for entry in body[kind]] == [
            (template_id, "Food")
        ]
    assert [
        (report["target_type"], report["target_id"], report["reason"], report["status"])
        for report in body["reports"]
    ] == [("template", template_id, "spam", "open")]


def test_the_export_contains_the_bans_of_the_account_without_the_super_admin(
    auth_client: TestClient, db_session: Session, alice: dict[str, str]
):
    now: datetime = datetime.now(UTC)
    db_session.add(
        AccountBan(
            user_id=stored_user(db_session, ALICE_EMAIL).id,
            actor_name="Nina",
            reason="Spam",
            ends_at=now + timedelta(days=7),
            lifted_at=now,
        )
    )
    db_session.flush()

    response: Response = export(auth_client, alice)

    bans: list[JsonObject] = response.json()["bans"]
    assert [(ban["reason"], ban["lifted_at"] is not None) for ban in bans] == [("Spam", True)]
    assert "Nina" not in response.text
    assert "actor" not in response.text


def test_the_export_contains_the_rooms_where_the_account_has_a_seat(
    auth_client: TestClient, db_session: Session, alice: dict[str, str], bob: dict[str, str]
):
    template_id: str = create_template(auth_client, db_session, alice, tile_count=1)
    room: JsonObject = create_room(auth_client, alice, template_id)
    assert join_room(auth_client, room["code"], bob).status_code == 200

    alice_rooms: list[JsonObject] = export(auth_client, alice).json()["rooms"]
    bob_rooms: list[JsonObject] = export(auth_client, bob).json()["rooms"]

    assert [(entry["code"], entry["is_host"]) for entry in alice_rooms] == [(room["code"], True)]
    assert [(entry["code"], entry["is_host"]) for entry in bob_rooms] == [(room["code"], False)]
    assert bob_rooms[0]["url"].endswith(f"/r/{room['code']}")
    assert bob_rooms[0]["template_name"] == "Food"


def test_the_export_contains_only_the_own_placements_of_a_closed_game(
    auth_client: TestClient, db_session: Session, alice: dict[str, str], bob: dict[str, str]
):
    template_id: str = create_template(auth_client, db_session, alice, tile_count=1)
    room: JsonObject = create_room(auth_client, alice, template_id)
    assert join_room(auth_client, room["code"], bob).status_code == 200
    token: str = play_a_game(auth_client, alice, [bob], room)

    response: Response = export(auth_client, bob)

    games: list[JsonObject] = response.json()["games"]
    assert len(games) == 1
    assert games[0]["template_name"] == "Food"
    assert games[0]["results_url"].endswith(f"/results/{token}")
    assert len(games[0]["placements"]) == 1
    assert games[0]["placements"][0]["item_text"] == "Tile 0"
    assert games[0]["placements"][0]["tier_name"] is not None
    assert ALICE_EMAIL not in response.text


def test_the_export_contains_the_round_placements_of_the_account(
    auth_client: TestClient, db_session: Session, alice: dict[str, str], bob: dict[str, str]
):
    template_id: str = create_template(auth_client, db_session, alice, tile_count=1)
    room: JsonObject = create_room(auth_client, alice, template_id)
    assert join_room(auth_client, room["code"], bob).status_code == 200
    play_a_game(auth_client, alice, [bob], room)

    (round_placement,) = export(auth_client, bob).json()["games"][0]["round_placements"]

    assert round_placement["item_text"] == "Tile 0"
    assert round_placement["tier_name"] is not None
    assert round_placement["decision_seconds"] >= 0
    assert round_placement["move_count"] == 0


def test_an_absent_round_vote_is_exported_without_tier_time_or_moves(
    auth_client: TestClient, db_session: Session, alice: dict[str, str], bob: dict[str, str]
):
    template_id: str = create_template(auth_client, db_session, alice, tile_count=1)
    room: JsonObject = create_room(auth_client, alice, template_id)
    assert join_room(auth_client, room["code"], bob).status_code == 200
    play_a_game(auth_client, alice, [bob], room)

    games: list[JsonObject] = export(auth_client, alice).json()["games"]

    assert games[0]["round_placements"] == [
        {
            "item_text": "Tile 0",
            "item_image_url": None,
            "tier_name": None,
            "decision_seconds": None,
            "move_count": None,
        }
    ]


def test_the_export_gives_no_results_link_for_a_game_hidden_by_moderation(
    auth_client: TestClient, db_session: Session, alice: dict[str, str]
):
    template_id: str = create_template(auth_client, db_session, alice, tile_count=1)
    room: JsonObject = create_room(auth_client, alice, template_id)
    token: str = play_a_game(auth_client, alice, [alice], room)
    game: Game = db_session.scalars(select(Game).where(Game.public_token == token)).one()
    game.hidden_at = datetime.now(UTC)
    db_session.flush()

    games: list[JsonObject] = export(auth_client, alice).json()["games"]

    assert games[0]["results_url"] is None
    assert len(games[0]["placements"]) == 1


def test_a_second_export_too_soon_is_refused_until_the_delay_is_over(
    auth_client: TestClient, db_session: Session, alice: dict[str, str]
):
    assert export(auth_client, alice).status_code == 200

    response: Response = export(auth_client, alice)

    assert response.status_code == 429
    body: JsonObject = response.json()
    assert body["code"] == "account_export_too_soon"
    retry_at: datetime = datetime.fromisoformat(body["params"]["retry_at"])
    assert retry_at > datetime.now(UTC)

    end_export_cooldown(db_session, ALICE_EMAIL)

    assert export(auth_client, alice).status_code == 200


def test_the_number_of_queries_does_not_grow_with_the_templates_and_games(
    auth_client: TestClient, db_session: Session, alice: dict[str, str], bob: dict[str, str]
):
    template_id: str = create_template(auth_client, db_session, alice, tile_count=2)
    room: JsonObject = create_room(auth_client, alice, template_id)
    assert join_room(auth_client, room["code"], bob).status_code == 200
    counts: list[int] = []
    for _ in range(3):
        create_template(auth_client, db_session, alice, tile_count=2)
        play_a_game(auth_client, alice, [alice, bob], room)
        end_export_cooldown(db_session, ALICE_EMAIL)
        with counted_queries(db_session) as statements:
            assert export(auth_client, alice).status_code == 200
        counts.append(len(statements))

    assert counts[0] == counts[1] == counts[2], counts
