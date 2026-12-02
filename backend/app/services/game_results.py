import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.exceptions.games import GameResultsNotFoundError
from app.models.enums import PlacementPhase
from app.models.game import Game
from app.models.game_player import GamePlayer
from app.models.placement import Placement
from app.repositories import games as game_repository
from app.services.game_statistics import GameStatistics, compute_statistics
from app.services.results import BoardPlacement, GameResults, PlayerRanking, compute_results


@dataclass(frozen=True)
class PlayerBoard:
    player: GamePlayer
    tiers: tuple[tuple[uuid.UUID, ...], ...]
    unplaced_tile_ids: tuple[uuid.UUID, ...]


@dataclass(frozen=True)
class ClosedGameResults:
    game: Game
    closed_at: datetime
    include_absent_votes: bool
    results: GameResults
    statistics: GameStatistics
    boards: tuple[PlayerBoard, ...]


class GameResultsService:
    def __init__(self, session: Session) -> None:
        self._session = session

    def results(self, public_token: str, include_absent_votes: bool) -> ClosedGameResults:
        game: Game | None = game_repository.get_closed_game_by_token(self._session, public_token)
        if game is None or game.closed_at is None:
            raise GameResultsNotFoundError
        tier_indexes: dict[uuid.UUID, int] = {
            tier.id: index for index, tier in enumerate(game.snapshot.tiers)
        }
        tile_ids: list[uuid.UUID] = [tile.id for tile in game.snapshot.tiles]
        round_starts: dict[uuid.UUID, datetime] = round_starts_of(game)
        placements_per_player: dict[uuid.UUID, list[Placement]] = {}
        for placement in game.placements:
            if placement.player_id is not None:
                placements_per_player.setdefault(placement.player_id, []).append(placement)

        rankings: list[PlayerRanking] = []
        boards: list[PlayerBoard] = []
        for player in game.players:
            ranking: PlayerRanking = _ranking_of(
                placements_per_player.get(player.id, []), tier_indexes, round_starts
            )
            rankings.append(ranking)
            boards.append(_board_of(player, ranking, len(tier_indexes), tile_ids))
        results: GameResults = compute_results(
            len(tier_indexes), tile_ids, rankings, include_absent_votes
        )
        statistics: GameStatistics = compute_statistics(
            len(tier_indexes), tile_ids, rankings, include_absent_votes, results
        )
        return ClosedGameResults(
            game=game,
            closed_at=game.closed_at,
            include_absent_votes=include_absent_votes,
            results=results,
            statistics=statistics,
            boards=tuple(boards),
        )


def round_starts_of(game: Game) -> dict[uuid.UUID, datetime]:
    return {
        game_round.snapshot_tile_id: game_round.started_at
        for game_round in game.rounds
        if game_round.started_at is not None
    }


def decision_seconds(round_start: datetime, dropped_at: datetime) -> float:
    waited: timedelta = dropped_at - round_start
    return max(0.0, waited.total_seconds())


def _ranking_of(
    placements: list[Placement],
    tier_indexes: dict[uuid.UUID, int],
    round_starts: dict[uuid.UUID, datetime],
) -> PlayerRanking:
    final_placements: dict[uuid.UUID, BoardPlacement] = {}
    round_placements: dict[uuid.UUID, BoardPlacement] = {}
    absent_tile_ids: set[uuid.UUID] = set()
    seconds_per_tile: dict[uuid.UUID, float] = {}
    move_counts: dict[uuid.UUID, int] = {}
    for placement in placements:
        tile_id: uuid.UUID = placement.snapshot_tile_id
        if placement.snapshot_tier_id is None or placement.position is None:
            if placement.phase == PlacementPhase.ROUND:
                absent_tile_ids.add(tile_id)
            continue
        board_placement: BoardPlacement = BoardPlacement(
            tier_index=tier_indexes[placement.snapshot_tier_id], position=placement.position
        )
        if placement.phase == PlacementPhase.FINAL:
            final_placements[tile_id] = board_placement
            continue
        round_placements[tile_id] = board_placement
        if placement.round_move_count is not None:
            move_counts[tile_id] = placement.round_move_count
        round_start: datetime | None = round_starts.get(tile_id)
        if round_start is not None:
            seconds_per_tile[tile_id] = decision_seconds(round_start, placement.created_at)
    return PlayerRanking(
        final_placements=final_placements,
        absent_tile_ids=frozenset(absent_tile_ids),
        round_placements=round_placements,
        decision_seconds=seconds_per_tile,
        move_counts=move_counts,
    )


def _board_of(
    player: GamePlayer, ranking: PlayerRanking, tier_count: int, tile_ids: list[uuid.UUID]
) -> PlayerBoard:
    tiers: list[list[uuid.UUID]] = [[] for _ in range(tier_count)]
    ordered: list[tuple[uuid.UUID, BoardPlacement]] = sorted(
        ranking.final_placements.items(), key=lambda entry: entry[1].position
    )
    for tile_id, final_placement in ordered:
        tiers[final_placement.tier_index].append(tile_id)
    unplaced: tuple[uuid.UUID, ...] = tuple(
        tile_id for tile_id in tile_ids if tile_id not in ranking.final_placements
    )
    return PlayerBoard(
        player=player, tiers=tuple(tuple(tier) for tier in tiers), unplaced_tile_ids=unplaced
    )
