import uuid
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.constants.error_codes import ErrorCode
from app.constants.templates import FREE_PLAN_MAX_TILES, LINEAGE_MAX_ANCESTORS
from app.models.image import ImageStatus
from app.models.template import Template
from app.models.template_ancestor import TemplateAncestor
from tests.integration.helpers import (
    PASSWORD,
    JsonObject,
    add_tile_with_image,
    add_tiles,
    ban_account,
    confirm_email,
    counted_queries,
    create_official,
    create_public_template,
    delete_template,
    make_private,
    register,
    register_super_admin,
    set_hidden,
    stored_template,
)

pytestmark = pytest.mark.integration

ALICE_EMAIL = "alice@example.com"
BOB_EMAIL = "bob@example.com"
CAROL_EMAIL = "carol@example.com"


@pytest.fixture
def alice(auth_client: TestClient) -> dict[str, str]:
    return register(auth_client, ALICE_EMAIL)


@pytest.fixture
def bob(auth_client: TestClient) -> dict[str, str]:
    return register(auth_client, BOB_EMAIL)


@pytest.fixture
def carol(auth_client: TestClient) -> dict[str, str]:
    return register(auth_client, CAROL_EMAIL)


def allow_copies(
    client: TestClient, template_id: str, owner: dict[str, str], allowed: bool = True
) -> Response:
    return client.put(
        f"/templates/{template_id}/forks-allowed", json={"forks_allowed": allowed}, headers=owner
    )


@pytest.fixture
def template_id(auth_client: TestClient, db_session: Session, alice: dict[str, str]) -> str:
    created_id: str = create_public_template(auth_client, db_session, alice, ALICE_EMAIL)
    assert allow_copies(auth_client, created_id, alice).status_code == 200
    return created_id


def copy(client: TestClient, template_id: str, headers: dict[str, str]) -> Response:
    return client.post(f"/marketplace/templates/{template_id}/copy", headers=headers)


def copied_id(client: TestClient, template_id: str, headers: dict[str, str]) -> str:
    response: Response = copy(client, template_id, headers)
    assert response.status_code == 201
    return response.json()["id"]


def can_copy(client: TestClient, template_id: str, headers: dict[str, str]) -> Response:
    return client.get(f"/marketplace/templates/{template_id}/copy", headers=headers)


def publish_with_copies(
    client: TestClient, db_session: Session, template_id: str, owner: dict[str, str], email: str
) -> None:
    confirm_email(db_session, email)
    response: Response = client.put(
        f"/templates/{template_id}/visibility", json={"visibility": "public"}, headers=owner
    )
    assert response.status_code == 200
    assert allow_copies(client, template_id, owner).status_code == 200


def lineage(client: TestClient, template_id: str) -> list[JsonObject]:
    page: JsonObject = client.get(f"/marketplace/templates/{template_id}").json()
    return page["lineage"]


def template_count(db_session: Session) -> int:
    return db_session.scalar(select(func.count()).select_from(Template)) or 0


def test_copies_are_not_allowed_by_default(
    auth_client: TestClient, db_session: Session, alice: dict[str, str], bob: dict[str, str]
):
    source_id: str = create_public_template(auth_client, db_session, alice, ALICE_EMAIL)

    response: Response = copy(auth_client, source_id, bob)

    assert response.status_code == 409
    assert response.json()["code"] == ErrorCode.COPY_NOT_ALLOWED
    assert auth_client.get(f"/marketplace/templates/{source_id}").json()["copy_allowed"] is False


def test_a_user_copies_a_public_template_into_a_private_template_of_their_own(
    auth_client: TestClient,
    db_session: Session,
    alice: dict[str, str],
    bob: dict[str, str],
    template_id: str,
):
    _, image = add_tile_with_image(auth_client, db_session, alice, template_id, "Photo")
    tags: Response = auth_client.put(
        f"/templates/{template_id}/tags", json={"tags": ["Apéro"]}, headers=alice
    )
    assert tags.status_code == 200

    response: Response = copy(auth_client, template_id, bob)

    assert response.status_code == 201
    body: JsonObject = response.json()
    assert body["visibility"] == "private"
    assert body["forks_allowed"] is False
    assert body["first_made_public_at"] is None
    assert (body["copied_from"], body["copied_from_removed_by_moderation"]) == ("Food", False)
    assert body["tags"] == ["Apéro"]
    assert [tier["name"] for tier in body["tiers"]] == ["S", "A", "B", "C", "D", "E"]
    assert [tile["text"] for tile in body["tiles"]] == ["Tile 0", "Tile 1", "Tile 2", "Photo"]
    copy_template: Template = stored_template(db_session, body["id"])
    assert copy_template.owner_id != stored_template(db_session, template_id).owner_id
    assert copy_template.tiles[3].image_id == image.id
    assert copy_template.search_text == "food apero"
    assert auth_client.get(f"/templates/{body['id']}", headers=bob).status_code == 200


def test_a_user_cannot_copy_their_own_template(
    auth_client: TestClient, db_session: Session, alice: dict[str, str], template_id: str
):
    before: int = template_count(db_session)

    response: Response = copy(auth_client, template_id, alice)

    assert response.status_code == 409
    assert response.json()["code"] == ErrorCode.CANNOT_COPY_OWN_TEMPLATE
    assert template_count(db_session) == before
    assert can_copy(auth_client, template_id, alice).json() == {"can_copy": False}


def test_copies_count_in_the_templates_an_account_creates_per_hour(
    auth_client: TestClient,
    bob: dict[str, str],
    template_id: str,
    override_settings: Callable[..., None],
):
    override_settings(templates_created_per_hour_max=2)
    created: Response = auth_client.post("/templates", json={"name": "Mine"}, headers=bob)
    assert created.status_code == 201
    copied_id(auth_client, template_id, bob)

    refused: Response = copy(auth_client, template_id, bob)

    assert refused.status_code == 429
    body: JsonObject = refused.json()
    assert body["code"] == ErrorCode.TEMPLATE_CREATION_LIMIT_REACHED
    assert body["params"] == {"max_templates": 2}


def test_copying_requires_an_account(auth_client: TestClient, template_id: str):
    assert auth_client.post(f"/marketplace/templates/{template_id}/copy").status_code == 401


@pytest.fixture(params=["private", "hidden", "deleted", "owner-banned"])
def make_unavailable(
    request: pytest.FixtureRequest,
    auth_client: TestClient,
    db_session: Session,
    alice: dict[str, str],
    template_id: str,
) -> Callable[[], None]:
    def make_it_unavailable() -> None:
        match request.param:
            case "private":
                make_private(auth_client, template_id, alice)
            case "hidden":
                set_hidden(db_session, template_id)
            case "deleted":
                delete_template(auth_client, template_id, alice)
            case _:
                ban_account(db_session, ALICE_EMAIL)

    return make_it_unavailable


def test_a_template_that_is_not_listed_cannot_be_copied(
    auth_client: TestClient,
    bob: dict[str, str],
    template_id: str,
    make_unavailable: Callable[[], None],
):
    make_unavailable()

    response: Response = copy(auth_client, template_id, bob)

    assert response.status_code == 404
    assert response.json()["code"] == ErrorCode.TEMPLATE_NOT_FOUND
    assert can_copy(auth_client, template_id, bob).status_code == 404


def test_stopping_the_copies_keeps_the_copies_already_made(
    auth_client: TestClient,
    db_session: Session,
    alice: dict[str, str],
    bob: dict[str, str],
    template_id: str,
):
    existing_copy_id: str = copied_id(auth_client, template_id, bob)
    assert can_copy(auth_client, template_id, bob).json() == {"can_copy": True}

    response: Response = allow_copies(auth_client, template_id, alice, allowed=False)

    assert response.json()["forks_allowed"] is False
    assert copy(auth_client, template_id, bob).json()["code"] == ErrorCode.COPY_NOT_ALLOWED
    assert can_copy(auth_client, template_id, bob).json() == {"can_copy": False}
    assert auth_client.get(f"/templates/{existing_copy_id}", headers=bob).status_code == 200


def test_only_the_owner_allows_the_copies(
    auth_client: TestClient, bob: dict[str, str], template_id: str
):
    assert allow_copies(auth_client, template_id, bob).status_code == 404


def test_the_lineage_credits_every_ancestor_up_to_the_original(
    auth_client: TestClient,
    db_session: Session,
    bob: dict[str, str],
    carol: dict[str, str],
    template_id: str,
):
    bob_copy_id: str = copied_id(auth_client, template_id, bob)
    publish_with_copies(auth_client, db_session, bob_copy_id, bob, BOB_EMAIL)
    carol_copy_id: str = copied_id(auth_client, bob_copy_id, carol)
    publish_with_copies(auth_client, db_session, carol_copy_id, carol, CAROL_EMAIL)

    assert lineage(auth_client, carol_copy_id) == [
        {
            "template_id": bob_copy_id,
            "name": "Food",
            "owner_name": "bob",
            "removed_by_moderation": False,
        },
        {
            "template_id": template_id,
            "name": "Food",
            "owner_name": "alice",
            "removed_by_moderation": False,
        },
    ]
    assert lineage(auth_client, template_id) == []


def test_an_ancestor_that_is_no_longer_listed_keeps_its_name_without_a_link(
    auth_client: TestClient,
    db_session: Session,
    alice: dict[str, str],
    bob: dict[str, str],
    template_id: str,
):
    bob_copy_id: str = copied_id(auth_client, template_id, bob)
    publish_with_copies(auth_client, db_session, bob_copy_id, bob, BOB_EMAIL)
    rename_response: Response = auth_client.patch(
        f"/templates/{template_id}", json={"name": "Secret name"}, headers=alice
    )
    assert rename_response.status_code == 200
    make_private(auth_client, template_id, alice)

    assert lineage(auth_client, bob_copy_id) == [
        {"template_id": None, "name": "Food", "owner_name": "alice", "removed_by_moderation": False}
    ]


def test_a_listed_ancestor_shows_its_current_name(
    auth_client: TestClient,
    db_session: Session,
    alice: dict[str, str],
    bob: dict[str, str],
    template_id: str,
):
    bob_copy_id: str = copied_id(auth_client, template_id, bob)
    publish_with_copies(auth_client, db_session, bob_copy_id, bob, BOB_EMAIL)
    rename: Response = auth_client.patch(
        f"/templates/{template_id}", json={"name": "Snacks"}, headers=alice
    )

    assert rename.status_code == 200
    assert lineage(auth_client, bob_copy_id)[0]["name"] == "Snacks"


def test_the_lineage_outlives_the_purge_and_the_deletion_of_the_owner_account(
    auth_client: TestClient,
    db_session: Session,
    alice: dict[str, str],
    bob: dict[str, str],
    carol: dict[str, str],
    template_id: str,
):
    bob_copy_id: str = copied_id(auth_client, template_id, bob)
    publish_with_copies(auth_client, db_session, bob_copy_id, bob, BOB_EMAIL)
    carol_copy_id: str = copied_id(auth_client, bob_copy_id, carol)
    publish_with_copies(auth_client, db_session, carol_copy_id, carol, CAROL_EMAIL)

    db_session.execute(delete(Template).where(Template.id == uuid.UUID(bob_copy_id)))
    db_session.flush()
    response: Response = auth_client.request(
        "DELETE", "/auth/me", json={"password": PASSWORD}, headers=alice
    )

    assert response.status_code == 204
    db_session.expire_all()
    assert lineage(auth_client, carol_copy_id) == [
        {"template_id": None, "name": "Food", "owner_name": None, "removed_by_moderation": False},
        {"template_id": None, "name": "Food", "owner_name": None, "removed_by_moderation": False},
    ]


def test_the_cards_name_the_template_a_copy_comes_from(
    auth_client: TestClient,
    db_session: Session,
    bob: dict[str, str],
    template_id: str,
):
    bob_copy_id: str = copied_id(auth_client, template_id, bob)
    publish_with_copies(auth_client, db_session, bob_copy_id, bob, BOB_EMAIL)

    cards: list[JsonObject] = auth_client.get(
        "/marketplace/templates", params={"sort": "newest"}
    ).json()["items"]

    copied_from: dict[str, JsonObject | None] = {card["id"]: card["copied_from"] for card in cards}
    assert copied_from == {
        bob_copy_id: {
            "template_id": template_id,
            "name": "Food",
            "owner_name": "alice",
            "removed_by_moderation": False,
        },
        template_id: None,
    }


def test_a_page_of_cards_needs_the_same_queries_with_copies(
    auth_client: TestClient,
    db_session: Session,
    bob: dict[str, str],
    template_id: str,
):
    with counted_queries(db_session) as without_copies:
        auth_client.get("/marketplace/templates")
    for _ in range(3):
        publish_with_copies(
            auth_client, db_session, copied_id(auth_client, template_id, bob), bob, BOB_EMAIL
        )
    with counted_queries(db_session) as with_copies:
        auth_client.get("/marketplace/templates")

    assert len(with_copies) == len(without_copies)


def published_official(client: TestClient, db_session: Session, tile_count: int) -> str:
    nina: dict[str, str] = register_super_admin(client, db_session, "nina@example.com")
    official_id: str = create_official(client, nina)
    add_tiles(db_session, official_id, tile_count)
    client.post(f"/moderation/official-templates/{official_id}/lock", headers=nina)
    assert allow_copies(client, official_id, nina).status_code == 200
    publish: Response = client.post(
        f"/moderation/official-templates/{official_id}/publish", headers=nina
    )
    assert publish.status_code == 200
    return official_id


def test_a_template_larger_than_a_copy_can_keep_cannot_be_copied(
    auth_client: TestClient, db_session: Session, bob: dict[str, str]
):
    official_id: str = published_official(auth_client, db_session, FREE_PLAN_MAX_TILES + 1)

    response: Response = copy(auth_client, official_id, bob)

    assert response.status_code == 409
    assert response.json()["code"] == ErrorCode.TEMPLATE_TOO_LARGE_TO_COPY
    assert response.json()["params"] == {"max_tiles": FREE_PLAN_MAX_TILES, "max_tags": 5}
    assert auth_client.get(f"/marketplace/templates/{official_id}").json()["copy_allowed"] is False


def test_an_official_template_within_the_limits_becomes_a_template_of_the_player(
    auth_client: TestClient, db_session: Session, bob: dict[str, str]
):
    official_id: str = published_official(auth_client, db_session, 3)

    response: Response = copy(auth_client, official_id, bob)

    assert response.status_code == 201
    assert response.json()["official"] is False
    assert response.json()["max_tiles"] == FREE_PLAN_MAX_TILES


def test_a_copy_never_shows_the_moderation_reason_of_an_image_of_another_account(
    auth_client: TestClient,
    db_session: Session,
    alice: dict[str, str],
    bob: dict[str, str],
    template_id: str,
):
    _, image = add_tile_with_image(auth_client, db_session, alice, template_id, "Photo")
    copy_id: str = copied_id(auth_client, template_id, bob)
    image.status = ImageStatus.DELETED
    image.moderation_reason = "Nudity"
    db_session.flush()

    tile: JsonObject = auth_client.get(f"/templates/{copy_id}", headers=bob).json()["tiles"][-1]
    summaries: list[JsonObject] = auth_client.get("/templates", headers=bob).json()["items"]

    assert tile["image_removed"] is True
    assert (tile["image_status"], tile["image_moderation_reason"]) == ("deleted", None)
    assert [summary["removed_images"] for summary in summaries] == [[]]
    owner_tile: JsonObject = auth_client.get(f"/templates/{template_id}", headers=alice).json()[
        "tiles"
    ][-1]
    assert owner_tile["image_moderation_reason"] == "Nudity"


def test_the_lineage_hides_the_name_of_a_banned_owner(
    auth_client: TestClient,
    db_session: Session,
    alice: dict[str, str],
    bob: dict[str, str],
    template_id: str,
):
    bob_copy_id: str = copied_id(auth_client, template_id, bob)
    publish_with_copies(auth_client, db_session, bob_copy_id, bob, BOB_EMAIL)

    ban_account(db_session, ALICE_EMAIL)

    assert lineage(auth_client, bob_copy_id) == [
        {"template_id": None, "name": "Food", "owner_name": None, "removed_by_moderation": False}
    ]


REMOVED_ANCESTOR: JsonObject = {
    "template_id": None,
    "name": None,
    "owner_name": None,
    "removed_by_moderation": True,
}


def moderate(client: TestClient, template_id: str, action: str, nina: dict[str, str]) -> None:
    response: Response = client.post(
        f"/moderation/templates/{template_id}/{action}", json={"reason": "Insult"}, headers=nina
    )
    assert response.status_code == 204


@pytest.fixture
def nina(auth_client: TestClient, db_session: Session) -> dict[str, str]:
    return register_super_admin(auth_client, db_session, "nina@example.com")


@pytest.fixture
def chain_of_copies(
    auth_client: TestClient,
    db_session: Session,
    bob: dict[str, str],
    carol: dict[str, str],
    template_id: str,
) -> tuple[str, str]:
    bob_copy_id: str = copied_id(auth_client, template_id, bob)
    publish_with_copies(auth_client, db_session, bob_copy_id, bob, BOB_EMAIL)
    carol_copy_id: str = copied_id(auth_client, bob_copy_id, carol)
    publish_with_copies(auth_client, db_session, carol_copy_id, carol, CAROL_EMAIL)
    return bob_copy_id, carol_copy_id


@pytest.mark.parametrize("action", ["hide", "delete"])
def test_an_ancestor_removed_by_moderation_loses_its_name_everywhere(
    auth_client: TestClient,
    carol: dict[str, str],
    nina: dict[str, str],
    template_id: str,
    chain_of_copies: tuple[str, str],
    action: str,
):
    bob_copy_id, carol_copy_id = chain_of_copies

    moderate(auth_client, bob_copy_id, action, nina)

    assert lineage(auth_client, carol_copy_id) == [
        REMOVED_ANCESTOR,
        {
            "template_id": template_id,
            "name": "Food",
            "owner_name": "alice",
            "removed_by_moderation": False,
        },
    ]
    cards: list[JsonObject] = auth_client.get(
        "/marketplace/templates", params={"sort": "newest"}
    ).json()["items"]
    carol_card: JsonObject = next(card for card in cards if card["id"] == carol_copy_id)
    assert carol_card["copied_from"] == REMOVED_ANCESTOR
    editor: JsonObject = auth_client.get(f"/templates/{carol_copy_id}", headers=carol).json()
    assert (editor["copied_from"], editor["copied_from_removed_by_moderation"]) == (None, True)


@pytest.mark.parametrize(("action", "undo"), [("hide", "unhide"), ("delete", "restore")])
def test_lifting_the_moderation_decision_brings_the_ancestor_name_back(
    auth_client: TestClient,
    carol: dict[str, str],
    nina: dict[str, str],
    chain_of_copies: tuple[str, str],
    action: str,
    undo: str,
):
    bob_copy_id, carol_copy_id = chain_of_copies
    moderate(auth_client, bob_copy_id, action, nina)

    moderate(auth_client, bob_copy_id, undo, nina)

    assert lineage(auth_client, carol_copy_id)[0] == {
        "template_id": bob_copy_id,
        "name": "Food",
        "owner_name": "bob",
        "removed_by_moderation": False,
    }
    editor: JsonObject = auth_client.get(f"/templates/{carol_copy_id}", headers=carol).json()
    assert (editor["copied_from"], editor["copied_from_removed_by_moderation"]) == ("Food", False)


def test_unhiding_an_ancestor_also_deleted_by_moderation_keeps_its_name_hidden(
    auth_client: TestClient, nina: dict[str, str], chain_of_copies: tuple[str, str]
):
    bob_copy_id, carol_copy_id = chain_of_copies
    moderate(auth_client, bob_copy_id, "hide", nina)
    moderate(auth_client, bob_copy_id, "delete", nina)

    moderate(auth_client, bob_copy_id, "restore", nina)

    assert lineage(auth_client, carol_copy_id)[0] == REMOVED_ANCESTOR


def test_the_removal_of_an_ancestor_outlives_its_purge(
    auth_client: TestClient,
    db_session: Session,
    nina: dict[str, str],
    chain_of_copies: tuple[str, str],
):
    bob_copy_id, carol_copy_id = chain_of_copies
    moderate(auth_client, bob_copy_id, "delete", nina)

    moderate(auth_client, bob_copy_id, "purge", nina)

    db_session.expire_all()
    assert lineage(auth_client, carol_copy_id)[0] == REMOVED_ANCESTOR


def test_a_copy_of_a_copy_keeps_the_removal_of_its_ancestors(
    auth_client: TestClient,
    db_session: Session,
    nina: dict[str, str],
    chain_of_copies: tuple[str, str],
):
    bob_copy_id, carol_copy_id = chain_of_copies
    dave: dict[str, str] = register(auth_client, "dave@example.com")
    moderate(auth_client, bob_copy_id, "hide", nina)

    dave_copy_id: str = copied_id(auth_client, carol_copy_id, dave)

    copied: list[TemplateAncestor] = stored_template(db_session, dave_copy_id).ancestors
    assert [ancestor.removed_by_moderation for ancestor in copied] == [False, True, False]


def test_a_copy_reads_the_moderation_of_its_ancestors_from_the_templates(
    auth_client: TestClient,
    db_session: Session,
    template_id: str,
    chain_of_copies: tuple[str, str],
):
    _, carol_copy_id = chain_of_copies
    dave: dict[str, str] = register(auth_client, "dave@example.com")
    set_hidden(db_session, template_id)

    dave_copy_id: str = copied_id(auth_client, carol_copy_id, dave)

    copied: list[TemplateAncestor] = stored_template(db_session, dave_copy_id).ancestors
    assert [ancestor.removed_by_moderation for ancestor in copied] == [False, False, True]


def test_a_long_lineage_keeps_the_nearest_ancestors_and_the_original(
    auth_client: TestClient,
    db_session: Session,
    bob: dict[str, str],
    template_id: str,
):
    for depth in range(1, LINEAGE_MAX_ANCESTORS + 1):
        db_session.add(
            TemplateAncestor(
                template_id=uuid.UUID(template_id),
                depth=depth,
                ancestor_id=None,
                ancestor_name=f"Ancestor {depth}",
            )
        )
    db_session.flush()
    bob_copy_id: str = copied_id(auth_client, template_id, bob)
    publish_with_copies(auth_client, db_session, bob_copy_id, bob, BOB_EMAIL)

    names: list[str] = [ancestor["name"] for ancestor in lineage(auth_client, bob_copy_id)]

    assert len(names) == LINEAGE_MAX_ANCESTORS
    assert names[:2] == ["Food", "Ancestor 1"]
    assert names[-2:] == [
        f"Ancestor {LINEAGE_MAX_ANCESTORS - 2}",
        f"Ancestor {LINEAGE_MAX_ANCESTORS}",
    ]
