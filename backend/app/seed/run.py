import logging
import random
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import cast

from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.room import Room
from app.models.template import Template
from app.models.user import User
from app.seed.accounts import SeedAccounts, create_accounts
from app.seed.cleanup import SeedCleanup, delete_seed_data
from app.seed.copies import SeedCopies, copy_public_templates
from app.seed.favorites import favorite_public_templates
from app.seed.games import SeedGames, create_closed_games
from app.seed.likes import like_public_templates
from app.seed.moderation import (
    ban_accounts,
    create_moderation_log,
    moderate_images,
    moderate_templates,
)
from app.seed.no_op import NoOpRoomEventPublisher
from app.seed.official_templates import create_official_templates
from app.seed.reports import SeedReports, create_reports
from app.seed.rooms import (
    SeedRooms,
    create_open_rooms,
    create_rooms_on_public_templates_of_others,
)
from app.seed.sizes import SeedSize
from app.seed.templates import SeedTemplates, create_templates, publish_templates
from app.services.image_storage import ImageStorage
from app.services.rooms import RoomService

logger = logging.getLogger(__name__)

SEED_RANDOM_SEED = 2026
LIKES_RANDOM_SEED = 276
FAVORITES_RANDOM_SEED = 278


@contextmanager
def _step(name: str) -> Iterator[None]:
    logger.info("Étape %s…", name)
    started: float = time.monotonic()
    yield
    logger.info("Étape %s terminée en %.1f s", name, time.monotonic() - started)


@dataclass(frozen=True)
class SeedSummary:
    removed: SeedCleanup
    accounts: int
    templates: int
    images: int
    closed_games: int
    open_rooms: int
    moderation_actions: int
    reports: int


def run_seed(
    session: Session, settings: Settings, storage: ImageStorage, size: SeedSize, password: str
) -> SeedSummary:
    rng: random.Random = random.Random(SEED_RANDOM_SEED)
    with _step("1/7 Suppression de l'ancien jeu de données"):
        removed: SeedCleanup = delete_seed_data(session, storage)
    with _step("2/7 Comptes"):
        accounts: SeedAccounts = create_accounts(session, settings, size, password)
        player_ids: list[uuid.UUID] = [_loaded_id(player) for player in accounts.players]
    with _step("3/7 Modèles et images"):
        templates: SeedTemplates = create_templates(
            session, settings, storage, size, accounts.players, rng
        )

    rooms: RoomService = RoomService(session, settings, NoOpRoomEventPublisher())
    with _step("4/7 Parties terminées"):
        played: SeedGames = create_closed_games(
            session,
            settings,
            rooms,
            size,
            accounts.players,
            templates.playable,
            rng,
        )
    with _step("5/7 Salles ouvertes"):
        open_rooms: SeedRooms = create_open_rooms(
            session, settings, rooms, size, accounts.players, templates.playable, rng
        )

    moderation_targets: list[User] = [*accounts.players, *accounts.unverified, *accounts.google]
    with _step("6/7 Journal de modération"):
        create_moderation_log(
            session,
            size.moderation_actions,
            accounts.super_admins,
            moderation_targets,
            templates.playable,
            rng,
        )
        moderated_images: int = moderate_images(
            session,
            settings,
            storage,
            accounts.super_admins,
            templates.images,
            size.hidden_images,
            size.deleted_images,
            rng,
        )
        templates_to_hide: list[uuid.UUID] = _templates_to_hide(
            played, templates, size.hidden_templates
        )
        published: list[uuid.UUID] = _templates_to_publish(
            templates_to_hide, templates, size.public_templates
        )
        publish_templates(session, settings, published)
        official_log_entries: int = create_official_templates(
            session, settings, accounts.super_admins, size.official_templates
        )
        like_public_templates(
            session,
            player_ids,
            published,
            size.max_likes_per_public_template,
            random.Random(LIKES_RANDOM_SEED),
        )
        favorite_public_templates(
            session,
            player_ids,
            published,
            size.max_favorites_per_public_template,
            random.Random(FAVORITES_RANDOM_SEED),
        )
        public_templates_not_hidden: list[Template] = _public_templates_not_hidden(
            templates, published, templates_to_hide
        )
        rooms_on_public_templates: list[Room] = create_rooms_on_public_templates_of_others(
            rooms,
            accounts.players,
            public_templates_not_hidden,
            size.rooms_on_public_templates_of_others,
        )
        copies: SeedCopies = copy_public_templates(
            session, settings, public_templates_not_hidden, accounts.players, size.chained_copies
        )
        moderated_templates: int = moderate_templates(
            session,
            settings,
            accounts.super_admins,
            [*templates_to_hide, *copies.to_hide],
            [template.id for template in templates.empty[: size.templates_deleted_by_moderation]],
            rng,
        )
        still_banned: int = size.temporarily_banned_accounts + size.permanently_banned_accounts
        banned_count: int = still_banned + size.accounts_with_a_lifted_ban
        banned: list[User] = accounts.players[len(accounts.players) - banned_count :]
        banned_accounts: int = ban_accounts(
            session,
            settings,
            accounts.super_admins,
            banned[: size.temporarily_banned_accounts],
            banned[size.temporarily_banned_accounts : still_banned],
            banned[still_banned:],
            rng,
        )
    with _step("7/7 Signalements"):
        reports: SeedReports = create_reports(
            session, settings, size, accounts.super_admins, accounts.players, rng
        )
    return SeedSummary(
        removed=removed,
        accounts=len(accounts.super_admins)
        + len(accounts.players)
        + len(accounts.unverified)
        + len(accounts.google),
        templates=len(templates.playable)
        + len(templates.empty)
        + len(templates.deleted)
        + size.official_templates
        + copies.count,
        images=size.image_templates * size.image_tiles_per_template,
        closed_games=len(played.closed),
        open_rooms=len(played.open_rooms_with_past_games)
        + len(open_rooms.full)
        + len(open_rooms.with_bans)
        + len(rooms_on_public_templates),
        moderation_actions=size.moderation_actions
        + moderated_images
        + moderated_templates
        + banned_accounts
        + reports.moderation_actions
        + official_log_entries,
        reports=reports.reports,
    )


def _templates_to_publish(
    templates_to_hide: list[uuid.UUID], templates: SeedTemplates, count: int
) -> list[uuid.UUID]:
    candidates: list[uuid.UUID] = templates_to_hide[:1]
    candidates.extend(template.id for template in templates.playable)
    return list(dict.fromkeys(candidates))[:count]


def _public_templates_not_hidden(
    templates: SeedTemplates, published: list[uuid.UUID], templates_to_hide: list[uuid.UUID]
) -> list[Template]:
    public_ids: set[uuid.UUID] = set(published) - set(templates_to_hide)
    return [template for template in templates.playable if template.id in public_ids]


def _templates_to_hide(played: SeedGames, templates: SeedTemplates, count: int) -> list[uuid.UUID]:
    candidates: list[uuid.UUID] = [
        room.template_id
        for room in played.open_rooms_with_past_games
        if room.template_id is not None
    ]
    candidates.extend(template.id for template in templates.playable)
    return list(dict.fromkeys(candidates))[:count]


def _loaded_id(user: User) -> uuid.UUID:
    identity: tuple[object, ...] | None = inspect(user).identity
    if identity is None:
        raise RuntimeError("A seed account is saved")
    return cast(uuid.UUID, identity[0])
