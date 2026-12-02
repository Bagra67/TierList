import uuid

from app.api.presenters.items import item_response, tier_response
from app.models.snapshot_tier import SnapshotTier
from app.schemas.results import (
    ChangeOfMindResponse,
    GameResultsResponse,
    GameStatisticsResponse,
    HotTakeResponse,
    ItemDistributionResponse,
    ItemDurationResponse,
    ItemMoveCountResponse,
    PlayerDurationResponse,
    PlayerMoveCountResponse,
    PlayerPairResponse,
    PlayerResultsResponse,
    TierItemsResponse,
)
from app.services.game_results import ClosedGameResults, PlayerBoard
from app.services.game_statistics import (
    GameStatistics,
    ItemDuration,
    ItemMoveCount,
    PlayerDuration,
    PlayerMoveCount,
    PlayerPair,
)
from app.services.image_storage import ImageStorage
from app.services.results import ItemResults


def game_results_response(closed: ClosedGameResults, storage: ImageStorage) -> GameResultsResponse:
    tiers: list[SnapshotTier] = list(closed.game.snapshot.tiers)
    distribution: list[ItemDistributionResponse] = []
    for tile in closed.game.snapshot.tiles:
        item: ItemResults = closed.results.items[tile.id]
        median_tier_id: uuid.UUID | None = (
            tiers[item.median_tier_index].id if item.median_tier_index is not None else None
        )
        distribution.append(
            ItemDistributionResponse(
                item_id=tile.id,
                votes_per_tier=list(item.votes_per_tier),
                absent_count=item.absent_count,
                player_indexes_per_tier=(
                    [list(voters) for voters in item.voters_per_tier]
                    if closed.include_absent_votes
                    else None
                ),
                absent_player_indexes=(
                    list(item.absent_player_indexes) if closed.include_absent_votes else None
                ),
                median_tier_id=median_tier_id,
            )
        )
    return GameResultsResponse(
        game_id=closed.game.id,
        template_name=closed.game.snapshot.name,
        closed_at=closed.closed_at,
        include_absent_votes=closed.include_absent_votes,
        tiers=[tier_response(tier) for tier in tiers],
        items=[item_response(tile, storage) for tile in closed.game.snapshot.tiles],
        median_ranking=_tier_items(tiers, closed.results.median_ranking),
        unranked_item_ids=list(closed.results.unranked_tile_ids),
        distribution=distribution,
        players=[_player_response(tiers, board) for board in closed.boards],
        statistics=_statistics_response(tiers, closed),
    )


def _statistics_response(
    tiers: list[SnapshotTier], closed: ClosedGameResults
) -> GameStatisticsResponse:
    statistics: GameStatistics = closed.statistics
    player_ids: list[uuid.UUID] = [board.player.id for board in closed.boards]
    return GameStatisticsResponse(
        mean_ranking=_tier_items(tiers, statistics.mean_ranking),
        mean_unranked_item_ids=list(statistics.mean_unranked_tile_ids),
        most_consensual_item_id=statistics.most_consensual_tile_id,
        most_divisive_item_id=statistics.most_divisive_tile_id,
        mainstream_player_id=_player_id(player_ids, statistics.mainstream_player_index),
        rebel_player_id=_player_id(player_ids, statistics.rebel_player_index),
        closest_pair=_pair_response(player_ids, statistics.closest_pair),
        most_opposite_pair=_pair_response(player_ids, statistics.most_opposite_pair),
        hot_takes=[
            HotTakeResponse(
                player_id=player_ids[hot_take.player_index],
                item_id=hot_take.tile_id,
                player_tier_id=tiers[hot_take.player_tier_index].id,
                others_tier_id=tiers[hot_take.others_tier_index].id,
            )
            for hot_take in statistics.hot_takes
        ],
        changes_of_mind=[
            ChangeOfMindResponse(
                player_id=player_ids[change.player_index],
                item_id=change.tile_id,
                round_tier_id=tiers[change.round_tier_index].id,
                final_tier_id=tiers[change.final_tier_index].id,
                kind=change.kind,
            )
            for change in statistics.changes_of_mind
        ],
        fastest_player=_player_duration_response(player_ids, statistics.fastest_player),
        slowest_player=_player_duration_response(player_ids, statistics.slowest_player),
        slowest_item=_item_duration_response(statistics.slowest_item),
        move_counts_recorded=statistics.move_counts_recorded,
        most_hesitant_player=_player_move_count_response(
            player_ids, statistics.most_hesitant_player
        ),
        most_hesitated_item=_item_move_count_response(statistics.most_hesitated_item),
    )


def _player_id(player_ids: list[uuid.UUID], index: int | None) -> uuid.UUID | None:
    return player_ids[index] if index is not None else None


def _pair_response(
    player_ids: list[uuid.UUID], pair: PlayerPair | None
) -> PlayerPairResponse | None:
    if pair is None:
        return None
    return PlayerPairResponse(
        player_ids=[player_ids[pair.first_player_index], player_ids[pair.second_player_index]],
        agreement_percent=pair.agreement_percent,
    )


def _player_duration_response(
    player_ids: list[uuid.UUID], duration: PlayerDuration | None
) -> PlayerDurationResponse | None:
    if duration is None:
        return None
    return PlayerDurationResponse(
        player_id=player_ids[duration.player_index], median_seconds=duration.median_seconds
    )


def _item_duration_response(duration: ItemDuration | None) -> ItemDurationResponse | None:
    if duration is None:
        return None
    return ItemDurationResponse(item_id=duration.tile_id, median_seconds=duration.median_seconds)


def _player_move_count_response(
    player_ids: list[uuid.UUID], move_count: PlayerMoveCount | None
) -> PlayerMoveCountResponse | None:
    if move_count is None:
        return None
    return PlayerMoveCountResponse(
        player_id=player_ids[move_count.player_index], move_count=move_count.move_count
    )


def _item_move_count_response(move_count: ItemMoveCount | None) -> ItemMoveCountResponse | None:
    if move_count is None:
        return None
    return ItemMoveCountResponse(item_id=move_count.tile_id, move_count=move_count.move_count)


def _tier_items(
    tiers: list[SnapshotTier], items_per_tier: tuple[tuple[uuid.UUID, ...], ...]
) -> list[TierItemsResponse]:
    return [
        TierItemsResponse(tier_id=tier.id, item_ids=list(item_ids))
        for tier, item_ids in zip(tiers, items_per_tier, strict=True)
    ]


def _player_response(tiers: list[SnapshotTier], board: PlayerBoard) -> PlayerResultsResponse:
    return PlayerResultsResponse(
        id=board.player.id,
        display_name=board.player.display_name,
        tiers=_tier_items(tiers, board.tiers),
        unplaced_item_ids=list(board.unplaced_tile_ids),
    )
