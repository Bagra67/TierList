import uuid
from collections.abc import Mapping, Sequence

from app.models.enums import ChangeOfMindKind
from app.services.game_statistics import (
    ChangeOfMind,
    GameStatistics,
    HotTake,
    ItemDuration,
    ItemMoveCount,
    PlayerDuration,
    PlayerMoveCount,
    PlayerPair,
    compute_statistics,
)
from app.services.results import BoardPlacement, GameResults, PlayerRanking, compute_results

S: int = 0
A: int = 1
B: int = 2
C: int = 3
TIER_COUNT: int = 4

PAPRIKA: uuid.UUID = uuid.uuid4()
CUMIN: uuid.UUID = uuid.uuid4()
SAFRAN: uuid.UUID = uuid.uuid4()
VANILLE: uuid.UUID = uuid.uuid4()
TILES: list[uuid.UUID] = [PAPRIKA, CUMIN, SAFRAN, VANILLE]


def board(tiers: Mapping[int, Sequence[uuid.UUID]]) -> dict[uuid.UUID, BoardPlacement]:
    placements: dict[uuid.UUID, BoardPlacement] = {}
    for tier_index, tile_ids in tiers.items():
        for position, tile_id in enumerate(tile_ids):
            placements[tile_id] = BoardPlacement(tier_index=tier_index, position=position)
    return placements


def player(
    final: Mapping[int, Sequence[uuid.UUID]],
    round_board: Mapping[int, Sequence[uuid.UUID]] | None = None,
    absent: frozenset[uuid.UUID] = frozenset(),
    decision_seconds: Mapping[uuid.UUID, float] | None = None,
    move_counts: Mapping[uuid.UUID, int] | None = None,
) -> PlayerRanking:
    return PlayerRanking(
        final_placements=board(final),
        absent_tile_ids=absent,
        round_placements=board(round_board if round_board is not None else final),
        decision_seconds=decision_seconds or {},
        move_counts=move_counts or {},
    )


def statistics_of(
    players: Sequence[PlayerRanking], include_absent_votes: bool = True
) -> GameStatistics:
    results: GameResults = compute_results(TIER_COUNT, TILES, players, include_absent_votes)
    return compute_statistics(TIER_COUNT, TILES, players, include_absent_votes, results)


def test_the_mean_ranking_sorts_items_by_mean_score_into_the_tier_of_that_mean():
    statistics: GameStatistics = statistics_of(
        [
            player({S: [PAPRIKA], A: [CUMIN], C: [SAFRAN, VANILLE]}),
            player({S: [CUMIN, PAPRIKA], B: [SAFRAN], C: [VANILLE]}),
        ]
    )

    assert statistics.mean_ranking == ((PAPRIKA, CUMIN), (), (SAFRAN,), (VANILLE,))
    assert statistics.mean_unranked_tile_ids == ()


def test_an_item_nobody_counted_is_unranked_in_the_mean_ranking():
    statistics: GameStatistics = statistics_of(
        [player({S: [PAPRIKA, CUMIN, SAFRAN]})], include_absent_votes=True
    )

    assert statistics.mean_unranked_tile_ids == (VANILLE,)


def test_without_absent_votes_a_caught_up_item_leaves_the_mean_ranking():
    caught_up: PlayerRanking = player(
        {S: [PAPRIKA], A: [CUMIN, SAFRAN, VANILLE]}, absent=frozenset({PAPRIKA})
    )

    assert statistics_of([caught_up], include_absent_votes=True).mean_unranked_tile_ids == ()
    assert statistics_of([caught_up], include_absent_votes=False).mean_unranked_tile_ids == (
        PAPRIKA,
    )


def test_the_most_consensual_and_most_divisive_items_come_from_the_spread_of_the_scores():
    statistics: GameStatistics = statistics_of(
        [
            player({S: [PAPRIKA], A: [CUMIN], B: [SAFRAN], C: [VANILLE]}),
            player({S: [PAPRIKA], A: [SAFRAN], B: [VANILLE], C: [CUMIN]}),
        ]
    )

    assert statistics.most_consensual_tile_id == PAPRIKA
    assert statistics.most_divisive_tile_id == CUMIN


def test_consensus_and_division_need_two_votes_on_an_item():
    statistics: GameStatistics = statistics_of([player({S: [PAPRIKA, CUMIN, SAFRAN, VANILLE]})])

    assert statistics.most_consensual_tile_id is None
    assert statistics.most_divisive_tile_id is None


def test_the_template_order_breaks_a_tie_on_the_spread():
    same: dict[int, list[uuid.UUID]] = {S: [PAPRIKA], A: [CUMIN], B: [SAFRAN], C: [VANILLE]}

    statistics: GameStatistics = statistics_of([player(same), player(same)])

    assert statistics.most_consensual_tile_id == PAPRIKA
    assert statistics.most_divisive_tile_id == PAPRIKA


def test_the_mainstream_and_the_rebel_are_the_closest_and_furthest_from_the_mean():
    statistics: GameStatistics = statistics_of(
        [
            player({S: [PAPRIKA], A: [CUMIN], B: [SAFRAN], C: [VANILLE]}),
            player({S: [PAPRIKA], A: [SAFRAN], B: [CUMIN], C: [VANILLE]}),
            player({S: [VANILLE], A: [SAFRAN], B: [CUMIN], C: [PAPRIKA]}),
        ]
    )

    assert statistics.mainstream_player_index == 1
    assert statistics.rebel_player_index == 2


def test_two_players_get_their_agreement_but_no_mainstream_rebel_or_opposite_pair():
    statistics: GameStatistics = statistics_of(
        [
            player({S: [PAPRIKA], A: [CUMIN], B: [SAFRAN], C: [VANILLE]}),
            player({S: [PAPRIKA], A: [CUMIN], B: [SAFRAN], C: [VANILLE]}),
        ]
    )

    assert statistics.closest_pair == PlayerPair(0, 1, 100)
    assert statistics.most_opposite_pair is None
    assert statistics.mainstream_player_index is None
    assert statistics.rebel_player_index is None


def test_the_closest_and_most_opposite_pairs_rank_the_agreement_of_every_pair():
    straight: dict[int, list[uuid.UUID]] = {S: [PAPRIKA], A: [CUMIN], B: [SAFRAN], C: [VANILLE]}
    reversed_board: dict[int, list[uuid.UUID]] = {
        S: [VANILLE],
        A: [SAFRAN],
        B: [CUMIN],
        C: [PAPRIKA],
    }

    statistics: GameStatistics = statistics_of(
        [player(straight), player(straight), player(reversed_board)]
    )

    assert statistics.closest_pair == PlayerPair(0, 1, 100)
    assert statistics.most_opposite_pair == PlayerPair(0, 2, 50)


def test_a_single_player_has_no_agreement():
    statistics: GameStatistics = statistics_of([player({S: [PAPRIKA, CUMIN, SAFRAN, VANILLE]})])

    assert statistics.closest_pair is None
    assert statistics.most_opposite_pair is None


def test_a_hot_take_is_the_item_furthest_from_the_other_players_when_its_tier_differs():
    statistics: GameStatistics = statistics_of(
        [
            player({S: [PAPRIKA], A: [CUMIN], B: [SAFRAN], C: [VANILLE]}),
            player({S: [PAPRIKA], A: [CUMIN], B: [SAFRAN], C: [VANILLE]}),
            player({S: [VANILLE], A: [CUMIN], B: [SAFRAN], C: [PAPRIKA]}),
        ]
    )

    assert HotTake(2, PAPRIKA, C, S) in statistics.hot_takes
    assert HotTake(0, PAPRIKA, S, B) in statistics.hot_takes


def test_no_hot_take_when_a_player_stays_in_the_tier_of_the_others():
    same: dict[int, list[uuid.UUID]] = {S: [PAPRIKA], A: [CUMIN], B: [SAFRAN], C: [VANILLE]}

    assert statistics_of([player(same), player(same)]).hot_takes == ()


def test_moving_an_item_to_another_tier_is_a_change_up_or_down():
    statistics: GameStatistics = statistics_of(
        [
            player(
                final={S: [SAFRAN], B: [PAPRIKA], C: [CUMIN, VANILLE]},
                round_board={S: [PAPRIKA], B: [SAFRAN], C: [CUMIN, VANILLE]},
            )
        ]
    )

    assert statistics.changes_of_mind == (
        ChangeOfMind(0, PAPRIKA, S, B, ChangeOfMindKind.DOWN),
        ChangeOfMind(0, SAFRAN, B, S, ChangeOfMindKind.UP),
    )


def test_swapping_two_items_in_a_tier_reorders_both():
    statistics: GameStatistics = statistics_of(
        [player(final={A: [CUMIN, PAPRIKA, SAFRAN]}, round_board={A: [PAPRIKA, CUMIN, SAFRAN]})]
    )

    assert statistics.changes_of_mind == (
        ChangeOfMind(0, PAPRIKA, A, A, ChangeOfMindKind.REORDERED),
        ChangeOfMind(0, CUMIN, A, A, ChangeOfMindKind.REORDERED),
    )


def test_an_item_shifted_only_because_another_left_its_tier_is_not_reordered():
    statistics: GameStatistics = statistics_of(
        [
            player(
                final={S: [PAPRIKA], A: [CUMIN, SAFRAN]},
                round_board={A: [PAPRIKA, CUMIN, SAFRAN]},
            )
        ]
    )

    assert statistics.changes_of_mind == (ChangeOfMind(0, PAPRIKA, A, S, ChangeOfMindKind.UP),)


def test_a_caught_up_item_is_not_a_change_of_mind():
    caught_up: PlayerRanking = PlayerRanking(
        final_placements=board({S: [PAPRIKA, CUMIN]}),
        absent_tile_ids=frozenset({CUMIN}),
        round_placements=board({S: [PAPRIKA]}),
        decision_seconds={},
        move_counts={},
    )

    assert statistics_of([caught_up]).changes_of_mind == ()


def test_the_fastest_and_slowest_players_compare_their_median_decision_time():
    statistics: GameStatistics = statistics_of(
        [
            player({S: TILES}, decision_seconds={PAPRIKA: 2.0, CUMIN: 3.0, SAFRAN: 60.0}),
            player({S: TILES}, decision_seconds={PAPRIKA: 8.0, CUMIN: 9.0, SAFRAN: 10.0}),
        ]
    )

    assert statistics.fastest_player == PlayerDuration(0, 3.0)
    assert statistics.slowest_player == PlayerDuration(1, 9.0)


def test_the_slowest_item_has_the_highest_median_decision_time():
    statistics: GameStatistics = statistics_of(
        [
            player({S: TILES}, decision_seconds={PAPRIKA: 2.0, SAFRAN: 12.0}),
            player({S: TILES}, decision_seconds={PAPRIKA: 4.0, SAFRAN: 20.0}),
        ]
    )

    assert statistics.slowest_item == ItemDuration(SAFRAN, 16.0)


def test_decision_times_need_two_players_with_recorded_times():
    statistics: GameStatistics = statistics_of(
        [player({S: TILES}, decision_seconds={PAPRIKA: 5.0}), player({S: TILES})]
    )

    assert statistics.fastest_player is None
    assert statistics.slowest_player is None
    assert statistics.slowest_item == ItemDuration(PAPRIKA, 5.0)


def test_the_most_hesitant_player_and_item_add_up_the_re_drops():
    statistics: GameStatistics = statistics_of(
        [
            player({S: TILES}, move_counts={PAPRIKA: 1, CUMIN: 0, SAFRAN: 0, VANILLE: 0}),
            player({S: TILES}, move_counts={PAPRIKA: 2, CUMIN: 4, SAFRAN: 0, VANILLE: 0}),
        ]
    )

    assert statistics.move_counts_recorded
    assert statistics.most_hesitant_player == PlayerMoveCount(1, 6)
    assert statistics.most_hesitated_item == ItemMoveCount(CUMIN, 4)


def test_recorded_re_drops_all_at_zero_name_nobody():
    statistics: GameStatistics = statistics_of(
        [player({S: TILES}, move_counts=dict.fromkeys(TILES, 0))]
    )

    assert statistics.move_counts_recorded
    assert statistics.most_hesitant_player is None
    assert statistics.most_hesitated_item is None


def test_a_game_played_before_re_drops_were_recorded_has_no_hesitation_data():
    statistics: GameStatistics = statistics_of([player({S: TILES}), player({S: TILES})])

    assert not statistics.move_counts_recorded
