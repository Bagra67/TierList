import logging
import random
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import generate_public_results_token
from app.models.enums import GameStatus, ItemOrder, PlacementPhase
from app.models.game import Game
from app.models.game_player import GamePlayer
from app.models.placement import Placement
from app.models.room import Room
from app.models.round import Round
from app.models.snapshot_tier import SnapshotTier
from app.models.snapshot_tile import SnapshotTile
from app.models.template import Template
from app.models.template_snapshot import TemplateSnapshot
from app.models.user import User
from app.seed.seats import GUEST_NICKNAMES, Seats, seat
from app.seed.sizes import SeedSize
from app.services.rooms import RoomService

logger = logging.getLogger(__name__)

ABSENT_RATE = 0.12
NOBODY_PLACES_RATE = 0.04
CATCH_UP_RATE = 0.5
CHANGE_OF_MIND_RATE = 0.12
REORDER_RATE = 0.08
FASTEST_DECISION_SECONDS = 1.5
SLOWEST_DECISION_SECONDS = 25.0
RE_DROP_WEIGHTS = (70, 20, 7, 3)
HISTORY_SPAN_DAYS = 90
ROUND_SECONDS = 30
COOLDOWN_SECONDS = 60
GAMES_PER_LOBBY_ROOM = 2
GAMES_PER_COMMIT = 10


@dataclass(frozen=True)
class SeedGames:
    closed: list[Game]
    open_rooms_with_past_games: list[Room]


@dataclass(frozen=True)
class _Account:
    user: User
    id: uuid.UUID
    name: str


@dataclass(frozen=True)
class _Player:
    account: _Account | None
    name: str


@dataclass(frozen=True)
class _FrozenTier:
    name: str
    color: str
    position: int


@dataclass(frozen=True)
class _FrozenTile:
    text: str | None
    image_id: uuid.UUID | None
    position: int


@dataclass(frozen=True)
class _Playable:
    template: Template
    id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    tiers: tuple[_FrozenTier, ...]
    tiles: tuple[_FrozenTile, ...]


@dataclass(frozen=True)
class _OpenRoom:
    room: Room
    id: uuid.UUID
    code: str


def create_closed_games(
    session: Session,
    settings: Settings,
    rooms: RoomService,
    size: SeedSize,
    players: list[User],
    playable: list[Template],
    rng: random.Random,
) -> SeedGames:
    accounts: list[_Account] = [
        _Account(user=player, id=player.id, name=player.display_name) for player in players
    ]
    playable_templates: list[_Playable] = [_playable(template) for template in playable]
    closed: list[Game] = []
    open_rooms_with_past_games: list[Room] = []
    lobby_games: int = size.open_rooms_with_past_games * GAMES_PER_LOBBY_ROOM
    room: _OpenRoom | None = None
    admin: _Account = accounts[0]
    template: _Playable = playable_templates[0]
    game_players: list[_Player] = []
    for index in range(size.closed_games):
        in_lobby_room: bool = index < lobby_games
        starts_new_room: bool = not in_lobby_room or index % GAMES_PER_LOBBY_ROOM == 0
        if starts_new_room:
            template = playable_templates[index % len(playable_templates)]
            admin = next(account for account in accounts if account.id == template.owner_id)
            game_players = _pick_players(
                admin, accounts, with_history_player=index < size.history_games, rng=rng
            )
            room = None
            if in_lobby_room:
                room = _seat_in_new_room(session, settings, rooms, admin, template, game_players)
                open_rooms_with_past_games.append(room.room)
        days_ago: float = HISTORY_SPAN_DAYS * (size.closed_games - 1 - index) / size.closed_games
        closed_at: datetime = datetime.now(UTC) - timedelta(
            days=days_ago, minutes=rng.randint(0, 600)
        )
        snapshot: TemplateSnapshot = _snapshot(template)
        game: Game = _closed_game(
            session,
            None if room is None else room.id,
            admin,
            snapshot,
            game_players,
            closed_at,
            rng,
        )
        logger.info(
            "Partie terminée %d/%d : %s, %d joueurs, %d tours, le %s%s",
            index + 1,
            size.closed_games,
            snapshot.name,
            len(game_players),
            len(game.rounds),
            closed_at.date().isoformat(),
            "" if room is None else f" (salle ouverte {room.code})",
        )
        if (index + 1) % GAMES_PER_COMMIT == 0 or index + 1 == size.closed_games:
            session.commit()
        closed.append(game)
    return SeedGames(closed=closed, open_rooms_with_past_games=open_rooms_with_past_games)


def _playable(template: Template) -> _Playable:
    return _Playable(
        template=template,
        id=template.id,
        owner_id=template.owner_id,
        name=template.name,
        tiers=tuple(_FrozenTier(tier.name, tier.color, tier.position) for tier in template.tiers),
        tiles=tuple(
            _FrozenTile(tile.text, tile.image_id, tile.position) for tile in template.tiles
        ),
    )


def _snapshot(template: _Playable) -> TemplateSnapshot:
    return TemplateSnapshot(
        template_id=template.id,
        name=template.name,
        tiers=[
            SnapshotTier(id=uuid.uuid4(), name=tier.name, color=tier.color, position=tier.position)
            for tier in template.tiers
        ],
        tiles=[
            SnapshotTile(
                id=uuid.uuid4(), text=tile.text, image_id=tile.image_id, position=tile.position
            )
            for tile in template.tiles
        ],
    )


def _pick_players(
    admin: _Account, accounts: list[_Account], with_history_player: bool, rng: random.Random
) -> list[_Player]:
    picked: list[_Account] = []
    if rng.random() < 0.8:
        picked.append(admin)
    history_player: _Account = accounts[0]
    if with_history_player and history_player.id != admin.id:
        picked.append(history_player)
    others: list[_Account] = [
        account for account in accounts if account not in picked and account.id != admin.id
    ]
    picked += rng.sample(others, rng.randint(1, 5))
    taken: set[str] = {account.name.lower() for account in [admin, *picked]}
    guests: list[str] = [
        nickname
        for nickname in rng.sample(GUEST_NICKNAMES, rng.randint(0, 2))
        if nickname.lower() not in taken
    ]
    return [_Player(account=account, name=account.name) for account in picked] + [
        _Player(account=None, name=nickname) for nickname in guests
    ]


def _seat_in_new_room(
    session: Session,
    settings: Settings,
    rooms: RoomService,
    admin: _Account,
    template: _Playable,
    game_players: list[_Player],
) -> _OpenRoom:
    room: Room = rooms.create(admin.user, template.id)
    code: str = room.code
    room_id: uuid.UUID = room.id
    seat(
        session,
        settings,
        room,
        Seats(
            accounts=[
                player.account.user
                for player in game_players
                if player.account is not None and player.account.id != admin.id
            ],
            guest_nicknames=[player.name for player in game_players if player.account is None],
        ),
    )
    return _OpenRoom(room=room, id=room_id, code=code)


def _closed_game(
    session: Session,
    room_id: uuid.UUID | None,
    admin: _Account,
    snapshot: TemplateSnapshot,
    game_players: list[_Player],
    closed_at: datetime,
    rng: random.Random,
) -> Game:
    tiers: list[SnapshotTier] = sorted(snapshot.tiers, key=lambda tier: tier.position)
    item_order: ItemOrder = rng.choice(list(ItemOrder))
    tiles: list[SnapshotTile] = sorted(snapshot.tiles, key=lambda tile: tile.position)
    if item_order == ItemOrder.RANDOM:
        rng.shuffle(tiles)
    started_at: datetime = closed_at - timedelta(
        seconds=len(tiles) * ROUND_SECONDS + COOLDOWN_SECONDS
    )
    snapshot.taken_at = started_at
    admin_plays: bool = any(
        player.account is not None and player.account.id == admin.id for player in game_players
    )
    game: Game = Game(
        room_id=room_id,
        snapshot=snapshot,
        admin_id=admin.id,
        status=GameStatus.CLOSED,
        item_order=item_order,
        admin_plays=admin_plays,
        current_round_number=len(tiles),
        started_at=started_at,
        cooldown_ends_at=closed_at,
        closed_at=closed_at,
        public_token=generate_public_results_token(),
    )
    session.add(game)
    for number, tile in enumerate(tiles, start=1):
        round_start: datetime = started_at + timedelta(seconds=(number - 1) * ROUND_SECONDS)
        game.rounds.append(
            Round(
                number=number,
                snapshot_tile_id=tile.id,
                started_at=round_start,
                ended_at=round_start + timedelta(seconds=ROUND_SECONDS),
            )
        )
    nobody_places: set[uuid.UUID] = {tile.id for tile in tiles if rng.random() < NOBODY_PLACES_RATE}
    round_starts: dict[uuid.UUID, datetime] = {
        game_round.snapshot_tile_id: game_round.started_at
        for game_round in game.rounds
        if game_round.started_at is not None
    }
    for player in game_players:
        frozen: GamePlayer = GamePlayer(
            user_id=None if player.account is None else player.account.id, display_name=player.name
        )
        game.players.append(frozen)
        _place_every_item(game, frozen, tiles, tiers, nobody_places, round_starts, rng)
    return game


def _place_every_item(
    game: Game,
    player: GamePlayer,
    tiles: list[SnapshotTile],
    tiers: list[SnapshotTier],
    nobody_places: set[uuid.UUID],
    round_starts: dict[uuid.UUID, datetime],
    rng: random.Random,
) -> None:
    round_board: dict[uuid.UUID, list[uuid.UUID]] = {tier.id: [] for tier in tiers}
    final_touches_at: datetime = max(round_starts.values()) + timedelta(seconds=ROUND_SECONDS)
    caught_up_candidates: list[uuid.UUID] = []
    top_tiers_first_weights: range = range(len(tiers), 0, -1)
    for tile in tiles:
        if tile.id in nobody_places or rng.random() < ABSENT_RATE:
            game.placements.append(
                Placement(
                    player=player,
                    snapshot_tile_id=tile.id,
                    phase=PlacementPhase.ROUND,
                    created_at=round_starts[tile.id] + timedelta(seconds=ROUND_SECONDS),
                    round_move_count=0,
                )
            )
            if tile.id not in nobody_places:
                caught_up_candidates.append(tile.id)
            continue
        tier: SnapshotTier = rng.choices(tiers, weights=top_tiers_first_weights)[0]
        round_board[tier.id].append(tile.id)

    for tier_id, tile_ids in round_board.items():
        for position, tile_id in enumerate(tile_ids):
            dropped_after: float = rng.uniform(FASTEST_DECISION_SECONDS, SLOWEST_DECISION_SECONDS)
            game.placements.append(
                Placement(
                    player=player,
                    snapshot_tile_id=tile_id,
                    phase=PlacementPhase.ROUND,
                    snapshot_tier_id=tier_id,
                    position=position,
                    created_at=round_starts[tile_id] + timedelta(seconds=dropped_after),
                    round_move_count=rng.choices(range(len(RE_DROP_WEIGHTS)), RE_DROP_WEIGHTS)[0],
                )
            )
    final_board: dict[uuid.UUID, list[uuid.UUID]] = _final_board(
        round_board, [tier.id for tier in tiers], caught_up_candidates, rng
    )
    for tier_id, tile_ids in final_board.items():
        for position, tile_id in enumerate(tile_ids):
            game.placements.append(
                Placement(
                    player=player,
                    snapshot_tile_id=tile_id,
                    phase=PlacementPhase.FINAL,
                    snapshot_tier_id=tier_id,
                    position=position,
                    created_at=final_touches_at,
                    round_move_count=0,
                )
            )


def _final_board(
    round_board: dict[uuid.UUID, list[uuid.UUID]],
    tier_ids: list[uuid.UUID],
    caught_up_candidates: list[uuid.UUID],
    rng: random.Random,
) -> dict[uuid.UUID, list[uuid.UUID]]:
    final_board: dict[uuid.UUID, list[uuid.UUID]] = {
        tier_id: list(tile_ids) for tier_id, tile_ids in round_board.items()
    }
    for tier_index, tier_id in enumerate(tier_ids):
        for tile_id in round_board[tier_id]:
            if rng.random() >= CHANGE_OF_MIND_RATE:
                continue
            target_index: int = min(max(tier_index + rng.choice((-1, 1)), 0), len(tier_ids) - 1)
            if target_index != tier_index:
                final_board[tier_id].remove(tile_id)
                final_board[tier_ids[target_index]].append(tile_id)
    for tile_ids in final_board.values():
        if len(tile_ids) >= 2 and rng.random() < REORDER_RATE:
            swapped: int = rng.randrange(len(tile_ids) - 1)
            tile_ids[swapped], tile_ids[swapped + 1] = tile_ids[swapped + 1], tile_ids[swapped]
    for tile_id in caught_up_candidates:
        if rng.random() < CATCH_UP_RATE:
            final_board[rng.choice(tier_ids)].append(tile_id)
    return final_board
