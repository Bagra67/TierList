from collections.abc import Sequence

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.constants.error_codes import ErrorCode
from app.constants.games import PUBLIC_RESULTS_TOKEN_MAX_LENGTH
from app.models.image import Image, ImageStatus
from app.models.snapshot_tile import SnapshotTile
from app.services import games as games_module
from tests.integration.helpers import (
    PASSWORD,
    JsonObject,
    create_room,
    create_template,
    next_item,
    place,
    place_current_in_first_tier,
    play_and_close,
    register,
    start_game,
)

pytestmark = pytest.mark.integration

TILE_COUNT = 3


@pytest.fixture
def alice(auth_client: TestClient) -> dict[str, str]:
    return register(auth_client, "alice@example.com")


@pytest.fixture
def bob(auth_client: TestClient) -> dict[str, str]:
    return register(auth_client, "bob@example.com")


@pytest.fixture
def alice_room(
    auth_client: TestClient, db_session: Session, alice: dict[str, str], bob: dict[str, str]
) -> JsonObject:
    template_id: str = create_template(auth_client, db_session, alice, tile_count=TILE_COUNT)
    room: JsonObject = create_room(auth_client, alice, template_id)
    assert auth_client.post(f"/rooms/{room['code']}/join", headers=bob).status_code == 200
    return room


@pytest.fixture
def public_token(
    auth_client: TestClient, alice: dict[str, str], bob: dict[str, str], alice_room: JsonObject
) -> str:
    code: str = alice_room["code"]
    assert auth_client.post(f"/rooms/{code}/guests", json={"nickname": "Lou"}).status_code == 201
    first: JsonObject = start_game(auth_client, code, alice)
    tiers: list[JsonObject] = first["game"]["tiers"]
    place_current_in_first_tier(auth_client, first, alice)
    bob_place: Response = place(
        auth_client, code, first["game"]["current_item"]["id"], tiers[1]["id"], 0, bob
    )
    assert bob_place.status_code == 200
    second: JsonObject = next_item(auth_client, code, alice)
    tile_1_id: str = second["game"]["current_item"]["id"]
    place_current_in_first_tier(auth_client, second, alice)
    next_item(auth_client, code, alice)
    next_item(auth_client, code, alice)
    caught_up: Response = place(auth_client, code, tile_1_id, tiers[2]["id"], 0, bob)
    assert caught_up.status_code == 200
    closed: JsonObject = play_and_close(auth_client, code, alice)
    return closed["past_games"][0]["public_token"]


def results(client: TestClient, token: str, include_absent_votes: bool = True) -> Response:
    return client.get(
        f"/results/{token}", params={"include_absent_votes": str(include_absent_votes).lower()}
    )


def names(body: JsonObject) -> tuple[dict[str, str], dict[str, str]]:
    tier_names: dict[str, str] = {tier["id"]: tier["name"] for tier in body["tiers"]}
    item_texts: dict[str, str] = {item["id"]: item["text"] for item in body["items"]}
    return tier_names, item_texts


def distribution(body: JsonObject) -> dict[str, tuple[list[int], int, str | None]]:
    tier_names, item_texts = names(body)
    return {
        item_texts[entry["item_id"]]: (
            entry["votes_per_tier"],
            entry["absent_count"],
            tier_names.get(entry["median_tier_id"]) if entry["median_tier_id"] else None,
        )
        for entry in body["distribution"]
    }


def voters(body: JsonObject) -> dict[str, tuple[dict[str, list[str]], list[str]]]:
    tier_names, item_texts = names(body)
    player_names: list[str] = [player["display_name"] for player in body["players"]]
    return {
        item_texts[entry["item_id"]]: (
            {
                tier_names[tier["id"]]: [player_names[index] for index in indexes]
                for tier, indexes in zip(
                    body["tiers"], entry["player_indexes_per_tier"], strict=True
                )
                if indexes
            },
            [player_names[index] for index in entry["absent_player_indexes"]],
        )
        for entry in body["distribution"]
    }


def boards(body: JsonObject) -> dict[str, tuple[dict[str, list[str]], list[str]]]:
    tier_names, item_texts = names(body)
    return {
        player["display_name"]: (
            {
                tier_names[tier["tier_id"]]: [item_texts[item_id] for item_id in tier["item_ids"]]
                for tier in player["tiers"]
                if tier["item_ids"]
            },
            [item_texts[item_id] for item_id in player["unplaced_item_ids"]],
        )
        for player in body["players"]
    }


def test_the_results_show_every_ranking_the_distribution_and_the_median(
    auth_client: TestClient, public_token: str
):
    response: Response = results(auth_client, public_token)

    assert response.status_code == 200
    body: JsonObject = response.json()
    assert body["template_name"] == "Food"
    assert body["include_absent_votes"] is True
    assert [tier["name"] for tier in body["tiers"]] == ["S", "A", "B", "C", "D", "E"]
    assert [item["text"] for item in body["items"]] == ["Tile 0", "Tile 1", "Tile 2"]
    assert boards(body) == {
        "alice": ({"S": ["Tile 1", "Tile 0"]}, ["Tile 2"]),
        "bob": ({"A": ["Tile 0"], "B": ["Tile 1"]}, ["Tile 2"]),
        "Lou": ({}, ["Tile 0", "Tile 1", "Tile 2"]),
    }
    assert distribution(body) == {
        "Tile 0": ([1, 1, 0, 0, 0, 0], 1, "A"),
        "Tile 1": ([1, 0, 1, 0, 0, 0], 1, "B"),
        "Tile 2": ([0, 0, 0, 0, 0, 0], 3, None),
    }
    assert voters(body) == {
        "Tile 0": ({"S": ["alice"], "A": ["bob"]}, ["Lou"]),
        "Tile 1": ({"S": ["alice"], "B": ["bob"]}, ["Lou"]),
        "Tile 2": ({}, ["alice", "bob", "Lou"]),
    }
    _, item_texts = names(body)
    median: dict[str, list[str]] = {
        tier["tier_id"]: [item_texts[item_id] for item_id in tier["item_ids"]]
        for tier in body["median_ranking"]
    }
    tier_ids: dict[str, str] = {tier["name"]: tier["id"] for tier in body["tiers"]}
    assert median[tier_ids["A"]] == ["Tile 0"]
    assert median[tier_ids["B"]] == ["Tile 1"]
    assert [item_texts[item_id] for item_id in body["unranked_item_ids"]] == ["Tile 2"]


def test_without_absent_votes_the_caught_up_votes_and_the_absents_are_ignored(
    auth_client: TestClient, public_token: str
):
    response: Response = results(auth_client, public_token, include_absent_votes=False)

    assert response.status_code == 200
    body: JsonObject = response.json()
    assert body["include_absent_votes"] is False
    assert distribution(body) == {
        "Tile 0": ([1, 1, 0, 0, 0, 0], 0, "A"),
        "Tile 1": ([1, 0, 0, 0, 0, 0], 0, "S"),
        "Tile 2": ([0, 0, 0, 0, 0, 0], 0, None),
    }
    for entry in body["distribution"]:
        assert entry["player_indexes_per_tier"] is None
        assert entry["absent_player_indexes"] is None
    assert boards(body)["bob"] == ({"A": ["Tile 0"], "B": ["Tile 1"]}, ["Tile 2"])


def item_ids_by_text(body: JsonObject) -> dict[str, str]:
    return {item["text"]: item["id"] for item in body["items"]}


def player_ids_by_name(body: JsonObject) -> dict[str, str]:
    return {player["display_name"]: player["id"] for player in body["players"]}


def test_the_results_include_the_statistics_of_the_game(auth_client: TestClient, public_token: str):
    body: JsonObject = results(auth_client, public_token).json()
    statistics: JsonObject = body["statistics"]
    items: dict[str, str] = item_ids_by_text(body)
    players: dict[str, str] = player_ids_by_name(body)
    tier_ids: dict[str, str] = {tier["name"]: tier["id"] for tier in body["tiers"]}

    mean_tier_a: JsonObject = next(
        tier for tier in statistics["mean_ranking"] if tier["tier_id"] == tier_ids["A"]
    )
    assert mean_tier_a["item_ids"] == [items["Tile 0"], items["Tile 1"]]
    assert statistics["mean_unranked_item_ids"] == [items["Tile 2"]]
    assert statistics["most_consensual_item_id"] == items["Tile 0"]
    assert statistics["most_divisive_item_id"] == items["Tile 1"]
    assert statistics["closest_pair"] == {
        "player_ids": [players["alice"], players["bob"]],
        "agreement_percent": 75,
    }
    assert statistics["most_opposite_pair"] is None
    assert statistics["mainstream_player_id"] is None
    assert statistics["hot_takes"] == [
        {
            "player_id": players["alice"],
            "item_id": items["Tile 1"],
            "player_tier_id": tier_ids["S"],
            "others_tier_id": tier_ids["B"],
        },
        {
            "player_id": players["bob"],
            "item_id": items["Tile 1"],
            "player_tier_id": tier_ids["B"],
            "others_tier_id": tier_ids["S"],
        },
    ]
    assert statistics["changes_of_mind"] == []
    assert {
        statistics["fastest_player"]["player_id"],
        statistics["slowest_player"]["player_id"],
    } <= {
        players["alice"],
        players["bob"],
    }
    assert statistics["fastest_player"]["median_seconds"] >= 0
    assert statistics["move_counts_recorded"] is True
    assert statistics["most_hesitant_player"] is None


def test_the_statistics_show_a_round_re_drop_and_a_change_made_in_the_final_touches(
    auth_client: TestClient, alice: dict[str, str], bob: dict[str, str], alice_room: JsonObject
):
    code: str = alice_room["code"]
    first: JsonObject = start_game(auth_client, code, alice)
    tiers: list[JsonObject] = first["game"]["tiers"]
    tile_0: str = first["game"]["current_item"]["id"]
    assert place(auth_client, code, tile_0, tiers[0]["id"], 0, alice).status_code == 200
    assert place(auth_client, code, tile_0, tiers[1]["id"], 0, bob).status_code == 200
    assert place(auth_client, code, tile_0, tiers[2]["id"], 0, bob).status_code == 200
    for _ in range(TILE_COUNT):
        next_item(auth_client, code, alice)
    assert place(auth_client, code, tile_0, tiers[4]["id"], 0, alice).status_code == 200
    closed: JsonObject = play_and_close(auth_client, code, alice)

    body: JsonObject = results(auth_client, closed["past_games"][0]["public_token"]).json()
    statistics: JsonObject = body["statistics"]
    players: dict[str, str] = player_ids_by_name(body)

    assert statistics["changes_of_mind"] == [
        {
            "player_id": players["alice"],
            "item_id": tile_0,
            "round_tier_id": tiers[0]["id"],
            "final_tier_id": tiers[4]["id"],
            "kind": "down",
        }
    ]
    assert statistics["most_hesitant_player"] == {"player_id": players["bob"], "move_count": 1}
    assert statistics["most_hesitated_item"] == {"item_id": tile_0, "move_count": 1}


def test_the_results_keep_the_template_order_after_a_random_game(
    auth_client: TestClient,
    alice: dict[str, str],
    alice_room: JsonObject,
    monkeypatch: pytest.MonkeyPatch,
):
    def reverse(tiles: Sequence[SnapshotTile]) -> list[SnapshotTile]:
        return list(reversed(tiles))

    monkeypatch.setattr(games_module, "shuffle_items", reverse)
    code: str = alice_room["code"]
    auth_client.patch(f"/rooms/{code}/settings", json={"item_order": "random"}, headers=alice)
    started: JsonObject = start_game(auth_client, code, alice)
    assert started["game"]["current_item"]["text"] == "Tile 2"
    closed: JsonObject = play_and_close(auth_client, code, alice)

    body: JsonObject = results(
        auth_client, closed["past_games"][0]["public_token"], include_absent_votes=False
    ).json()

    assert [item["text"] for item in body["items"]] == ["Tile 0", "Tile 1", "Tile 2"]
    template_order: list[str] = [item["id"] for item in body["items"]]
    assert body["unranked_item_ids"] == template_order
    assert [item["item_id"] for item in body["distribution"]] == template_order
    assert [player["unplaced_item_ids"] for player in body["players"]] == [template_order] * 2


def test_the_room_admin_who_does_not_play_is_not_in_the_results(
    auth_client: TestClient, alice: dict[str, str], bob: dict[str, str], alice_room: JsonObject
):
    code: str = alice_room["code"]
    auth_client.patch(f"/rooms/{code}/settings", json={"admin_plays": False}, headers=alice)
    started: JsonObject = start_game(auth_client, code, alice)
    place_current_in_first_tier(auth_client, started, bob)
    token: str = play_and_close(auth_client, code, alice)["past_games"][0]["public_token"]

    body: JsonObject = results(auth_client, token).json()

    assert [player["display_name"] for player in body["players"]] == ["bob"]
    assert distribution(body)["Tile 0"] == ([1, 0, 0, 0, 0, 0], 0, "S")


def test_the_results_link_replaces_an_image_removed_by_the_moderation(
    auth_client: TestClient, db_session: Session, public_token: str
):
    image: Image = Image(
        storage_key="tile-2.webp",
        width=512,
        height=512,
        size_bytes=4,
        sha256="0" * 64,
        status=ImageStatus.DELETED,
    )
    db_session.add(image)
    tile: SnapshotTile = db_session.scalars(
        select(SnapshotTile).where(SnapshotTile.text == "Tile 2")
    ).one()
    tile.image = image
    db_session.flush()

    body: JsonObject = results(auth_client, public_token).json()

    removed: JsonObject = next(item for item in body["items"] if item["text"] == "Tile 2")
    assert (removed["image_url"], removed["image_removed"]) == (None, True)


def test_an_unknown_results_link_is_not_found(auth_client: TestClient):
    response: Response = results(auth_client, "unknown-token")

    assert response.status_code == 404
    assert response.json()["code"] == ErrorCode.RESULTS_NOT_FOUND


def test_a_results_link_longer_than_any_token_is_refused_at_once(auth_client: TestClient):
    response: Response = results(auth_client, "x" * (PUBLIC_RESULTS_TOKEN_MAX_LENGTH + 1))

    assert response.status_code == 422


def test_the_lobby_lists_the_past_games_of_the_room(
    auth_client: TestClient, bob: dict[str, str], alice_room: JsonObject, public_token: str
):
    room: JsonObject = auth_client.get(f"/rooms/{alice_room['code']}", headers=bob).json()

    assert room["game"] is None
    assert len(room["past_games"]) == 1
    past_game: JsonObject = room["past_games"][0]
    assert past_game["public_token"] == public_token
    assert past_game["player_count"] == 3
    assert past_game["closed_at"] is not None


def test_the_results_link_keeps_working_after_the_room_is_closed(
    auth_client: TestClient, alice: dict[str, str], alice_room: JsonObject, public_token: str
):
    closed: Response = auth_client.delete(f"/rooms/{alice_room['code']}", headers=alice)
    assert closed.status_code == 204

    response: Response = results(auth_client, public_token)

    assert response.status_code == 200
    assert sorted(boards(response.json())) == ["Lou", "alice", "bob"]


def test_the_results_link_keeps_a_player_who_deleted_their_account(
    auth_client: TestClient, bob: dict[str, str], public_token: str
):
    deleted: Response = auth_client.request(
        "DELETE", "/auth/me", json={"password": PASSWORD}, headers=bob
    )
    assert deleted.status_code == 204

    response: Response = results(auth_client, public_token)

    assert response.status_code == 200
    assert boards(response.json())["bob"] == ({"A": ["Tile 0"], "B": ["Tile 1"]}, ["Tile 2"])


def test_a_room_answer_built_after_a_commit_still_counts_the_players_of_the_past_games(
    auth_client: TestClient, alice: dict[str, str], alice_room: JsonObject, public_token: str
):
    changed: Response = auth_client.patch(
        f"/rooms/{alice_room['code']}/settings", json={"admin_plays": False}, headers=alice
    )

    assert changed.status_code == 200
    assert changed.json()["past_games"][0]["player_count"] == 3
