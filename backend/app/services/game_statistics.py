import math
import statistics
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction

from app.models.enums import ChangeOfMindKind
from app.services.results import BoardPlacement, GameResults, PlayerRanking, fine_scores_of

PLAYERS_FOR_AGREEMENT_EXTREMES: int = 3
PLAYERS_FOR_DECISION_TIMES: int = 2
VOTES_FOR_SPREAD: int = 2


@dataclass(frozen=True)
class PlayerPair:
    first_player_index: int
    second_player_index: int
    agreement_percent: int


@dataclass(frozen=True)
class HotTake:
    player_index: int
    tile_id: uuid.UUID
    player_tier_index: int
    others_tier_index: int


@dataclass(frozen=True)
class ChangeOfMind:
    player_index: int
    tile_id: uuid.UUID
    round_tier_index: int
    final_tier_index: int
    kind: ChangeOfMindKind


@dataclass(frozen=True)
class PlayerDuration:
    player_index: int
    median_seconds: float


@dataclass(frozen=True)
class ItemDuration:
    tile_id: uuid.UUID
    median_seconds: float


@dataclass(frozen=True)
class PlayerMoveCount:
    player_index: int
    move_count: int


@dataclass(frozen=True)
class ItemMoveCount:
    tile_id: uuid.UUID
    move_count: int


@dataclass(frozen=True)
class GameStatistics:
    mean_ranking: tuple[tuple[uuid.UUID, ...], ...]
    mean_unranked_tile_ids: tuple[uuid.UUID, ...]
    most_consensual_tile_id: uuid.UUID | None
    most_divisive_tile_id: uuid.UUID | None
    mainstream_player_index: int | None
    rebel_player_index: int | None
    closest_pair: PlayerPair | None
    most_opposite_pair: PlayerPair | None
    hot_takes: tuple[HotTake, ...]
    changes_of_mind: tuple[ChangeOfMind, ...]
    fastest_player: PlayerDuration | None
    slowest_player: PlayerDuration | None
    slowest_item: ItemDuration | None
    move_counts_recorded: bool
    most_hesitant_player: PlayerMoveCount | None
    most_hesitated_item: ItemMoveCount | None


def compute_statistics(
    tier_count: int,
    tile_ids: Sequence[uuid.UUID],
    players: Sequence[PlayerRanking],
    include_absent_votes: bool,
    results: GameResults,
) -> GameStatistics:
    counted: list[dict[uuid.UUID, Fraction]] = [
        counted_scores(player, include_absent_votes) for player in players
    ]
    means: dict[uuid.UUID, Fraction] = {
        tile_id: item.mean_score
        for tile_id, item in results.items.items()
        if item.mean_score is not None
    }
    mean_ranking, mean_unranked = mean_ranking_of(tier_count, tile_ids, results)
    most_consensual, most_divisive = spread_extremes(tile_ids, counted)
    mainstream, rebel = deviation_extremes(counted, means)
    closest, most_opposite = agreement_extremes(tier_count, counted)
    fastest, slowest = decision_time_extremes(players)
    move_counts_recorded: bool = any(player.move_counts for player in players)
    return GameStatistics(
        mean_ranking=mean_ranking,
        mean_unranked_tile_ids=mean_unranked,
        most_consensual_tile_id=most_consensual,
        most_divisive_tile_id=most_divisive,
        mainstream_player_index=mainstream,
        rebel_player_index=rebel,
        closest_pair=closest,
        most_opposite_pair=most_opposite,
        hot_takes=hot_takes_of(tile_ids, counted),
        changes_of_mind=changes_of_mind_of(tile_ids, players),
        fastest_player=fastest,
        slowest_player=slowest,
        slowest_item=slowest_item_of(tile_ids, players),
        move_counts_recorded=move_counts_recorded,
        most_hesitant_player=most_hesitant_player_of(players),
        most_hesitated_item=most_hesitated_item_of(tile_ids, players),
    )


def counted_scores(player: PlayerRanking, include_absent_votes: bool) -> dict[uuid.UUID, Fraction]:
    scores: dict[uuid.UUID, Fraction] = fine_scores_of(player)
    if include_absent_votes:
        return scores
    return {
        tile_id: score for tile_id, score in scores.items() if tile_id not in player.absent_tile_ids
    }


def mean_ranking_of(
    tier_count: int, tile_ids: Sequence[uuid.UUID], results: GameResults
) -> tuple[tuple[tuple[uuid.UUID, ...], ...], tuple[uuid.UUID, ...]]:
    sort_keys: list[tuple[Fraction, Fraction, int, uuid.UUID]] = []
    unranked: list[uuid.UUID] = []
    for template_order, tile_id in enumerate(tile_ids):
        mean: Fraction | None = results.items[tile_id].mean_score
        median: Fraction | None = results.items[tile_id].median_score
        if mean is None or median is None:
            unranked.append(tile_id)
            continue
        sort_keys.append((mean, median, template_order, tile_id))
    sort_keys.sort()
    tiers: list[list[uuid.UUID]] = [[] for _ in range(tier_count)]
    for mean, _median, _template_order, tile_id in sort_keys:
        tiers[math.floor(mean)].append(tile_id)
    return tuple(tuple(tier) for tier in tiers), tuple(unranked)


def spread_extremes(
    tile_ids: Sequence[uuid.UUID], counted: Sequence[Mapping[uuid.UUID, Fraction]]
) -> tuple[uuid.UUID | None, uuid.UUID | None]:
    most_consensual: tuple[Fraction, uuid.UUID] | None = None
    most_divisive: tuple[Fraction, uuid.UUID] | None = None
    for tile_id in tile_ids:
        scores: list[Fraction] = [
            player_scores[tile_id] for player_scores in counted if tile_id in player_scores
        ]
        if len(scores) < VOTES_FOR_SPREAD:
            continue
        variance: Fraction = _variance(scores)
        if most_consensual is None or variance < most_consensual[0]:
            most_consensual = (variance, tile_id)
        if most_divisive is None or variance > most_divisive[0]:
            most_divisive = (variance, tile_id)
    return (
        most_consensual[1] if most_consensual else None,
        most_divisive[1] if most_divisive else None,
    )


def deviation_extremes(
    counted: Sequence[Mapping[uuid.UUID, Fraction]], means: Mapping[uuid.UUID, Fraction]
) -> tuple[int | None, int | None]:
    deviations: list[tuple[Fraction, int]] = []
    for player_index, scores in enumerate(counted):
        if not scores:
            continue
        gaps: list[Fraction] = [abs(score - means[tile_id]) for tile_id, score in scores.items()]
        deviations.append((_mean(gaps), player_index))
    if len(deviations) < PLAYERS_FOR_AGREEMENT_EXTREMES:
        return None, None
    mainstream: tuple[Fraction, int] = min(deviations, key=lambda deviation: deviation[0])
    rebel: tuple[Fraction, int] = max(deviations, key=lambda deviation: deviation[0])
    return mainstream[1], rebel[1]


def agreement_extremes(
    tier_count: int, counted: Sequence[Mapping[uuid.UUID, Fraction]]
) -> tuple[PlayerPair | None, PlayerPair | None]:
    active: list[int] = [index for index, scores in enumerate(counted) if scores]
    pairs: list[PlayerPair] = []
    for position, first in enumerate(active):
        for second in active[position + 1 :]:
            common: set[uuid.UUID] = set(counted[first]) & set(counted[second])
            if not common:
                continue
            gap: Fraction = _mean(
                [abs(counted[first][tile_id] - counted[second][tile_id]) for tile_id in common]
            )
            agreement: Fraction = max(Fraction(0), 1 - gap / tier_count)
            pairs.append(PlayerPair(first, second, _percent(agreement)))
    if not pairs:
        return None, None
    closest: PlayerPair = max(pairs, key=lambda pair: pair.agreement_percent)
    if len(active) < PLAYERS_FOR_AGREEMENT_EXTREMES:
        return closest, None
    most_opposite: PlayerPair = min(pairs, key=lambda pair: pair.agreement_percent)
    return closest, most_opposite


def hot_takes_of(
    tile_ids: Sequence[uuid.UUID], counted: Sequence[Mapping[uuid.UUID, Fraction]]
) -> tuple[HotTake, ...]:
    hot_takes: list[HotTake] = []
    for player_index, scores in enumerate(counted):
        furthest: tuple[Fraction, uuid.UUID, Fraction] | None = None
        for tile_id in tile_ids:
            if tile_id not in scores:
                continue
            others: list[Fraction] = [
                other[tile_id]
                for other_index, other in enumerate(counted)
                if other_index != player_index and tile_id in other
            ]
            if not others:
                continue
            others_mean: Fraction = _mean(others)
            gap: Fraction = abs(scores[tile_id] - others_mean)
            if furthest is None or gap > furthest[0]:
                furthest = (gap, tile_id, others_mean)
        if furthest is None:
            continue
        _gap, tile_id, others_mean = furthest
        player_tier: int = math.floor(scores[tile_id])
        others_tier: int = math.floor(others_mean)
        if player_tier != others_tier:
            hot_takes.append(HotTake(player_index, tile_id, player_tier, others_tier))
    return tuple(hot_takes)


def changes_of_mind_of(
    tile_ids: Sequence[uuid.UUID], players: Sequence[PlayerRanking]
) -> tuple[ChangeOfMind, ...]:
    changes: list[ChangeOfMind] = []
    for player_index, player in enumerate(players):
        reordered: set[uuid.UUID] = _reordered_tile_ids(player)
        for tile_id in tile_ids:
            round_placement: BoardPlacement | None = player.round_placements.get(tile_id)
            final_placement: BoardPlacement | None = player.final_placements.get(tile_id)
            if round_placement is None or final_placement is None:
                continue
            kind: ChangeOfMindKind | None = _change_kind(
                round_placement, final_placement, tile_id in reordered
            )
            if kind is not None:
                changes.append(
                    ChangeOfMind(
                        player_index,
                        tile_id,
                        round_placement.tier_index,
                        final_placement.tier_index,
                        kind,
                    )
                )
    return tuple(changes)


def decision_time_extremes(
    players: Sequence[PlayerRanking],
) -> tuple[PlayerDuration | None, PlayerDuration | None]:
    durations: list[PlayerDuration] = [
        PlayerDuration(index, statistics.median(player.decision_seconds.values()))
        for index, player in enumerate(players)
        if player.decision_seconds
    ]
    if len(durations) < PLAYERS_FOR_DECISION_TIMES:
        return None, None
    fastest: PlayerDuration = min(durations, key=lambda duration: duration.median_seconds)
    slowest: PlayerDuration = max(durations, key=lambda duration: duration.median_seconds)
    return fastest, slowest


def slowest_item_of(
    tile_ids: Sequence[uuid.UUID], players: Sequence[PlayerRanking]
) -> ItemDuration | None:
    slowest: ItemDuration | None = None
    for tile_id in tile_ids:
        seconds: list[float] = [
            player.decision_seconds[tile_id]
            for player in players
            if tile_id in player.decision_seconds
        ]
        if not seconds:
            continue
        median: float = statistics.median(seconds)
        if slowest is None or median > slowest.median_seconds:
            slowest = ItemDuration(tile_id, median)
    return slowest


def most_hesitant_player_of(players: Sequence[PlayerRanking]) -> PlayerMoveCount | None:
    most_hesitant: PlayerMoveCount | None = None
    for index, player in enumerate(players):
        total: int = sum(player.move_counts.values())
        if total > 0 and (most_hesitant is None or total > most_hesitant.move_count):
            most_hesitant = PlayerMoveCount(index, total)
    return most_hesitant


def most_hesitated_item_of(
    tile_ids: Sequence[uuid.UUID], players: Sequence[PlayerRanking]
) -> ItemMoveCount | None:
    most_hesitated: ItemMoveCount | None = None
    for tile_id in tile_ids:
        total: int = sum(player.move_counts.get(tile_id, 0) for player in players)
        if total > 0 and (most_hesitated is None or total > most_hesitated.move_count):
            most_hesitated = ItemMoveCount(tile_id, total)
    return most_hesitated


def _change_kind(
    round_placement: BoardPlacement, final_placement: BoardPlacement, reordered: bool
) -> ChangeOfMindKind | None:
    if final_placement.tier_index < round_placement.tier_index:
        return ChangeOfMindKind.UP
    if final_placement.tier_index > round_placement.tier_index:
        return ChangeOfMindKind.DOWN
    return ChangeOfMindKind.REORDERED if reordered else None


def _reordered_tile_ids(player: PlayerRanking) -> set[uuid.UUID]:
    stayed_per_tier: dict[int, list[uuid.UUID]] = {}
    for tile_id, round_placement in player.round_placements.items():
        final_placement: BoardPlacement | None = player.final_placements.get(tile_id)
        if final_placement is not None and final_placement.tier_index == round_placement.tier_index:
            stayed_per_tier.setdefault(round_placement.tier_index, []).append(tile_id)
    reordered: set[uuid.UUID] = set()
    for stayed in stayed_per_tier.values():
        round_order: list[uuid.UUID] = _ordered(player.round_placements, stayed)
        final_ranks: dict[uuid.UUID, int] = {
            tile_id: rank for rank, tile_id in enumerate(_ordered(player.final_placements, stayed))
        }
        reordered.update(
            tile_id for rank, tile_id in enumerate(round_order) if final_ranks[tile_id] != rank
        )
    return reordered


def _ordered(
    placements: Mapping[uuid.UUID, BoardPlacement], tile_ids: Sequence[uuid.UUID]
) -> list[uuid.UUID]:
    return sorted(tile_ids, key=lambda tile_id: placements[tile_id].position)


def _mean(values: Sequence[Fraction]) -> Fraction:
    return sum(values, Fraction(0)) / len(values)


def _variance(values: Sequence[Fraction]) -> Fraction:
    mean: Fraction = _mean(values)
    return _mean([(value - mean) ** 2 for value in values])


def _percent(ratio: Fraction) -> int:
    return math.floor(ratio * 100 + Fraction(1, 2))
