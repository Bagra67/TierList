import uuid
from datetime import datetime

from pydantic import BaseModel

from app.models.enums import ChangeOfMindKind
from app.schemas.rooms import CurrentItemResponse, GameTierResponse


class TierItemsResponse(BaseModel):
    """The items of a tier, in order."""

    tier_id: uuid.UUID
    item_ids: list[uuid.UUID]


class ItemDistributionResponse(BaseModel):
    """Overall view of an item: how many players put it in each tier, and how many were absent."""

    item_id: uuid.UUID
    votes_per_tier: list[int]
    absent_count: int
    player_indexes_per_tier: list[list[int]] | None
    absent_player_indexes: list[int] | None
    median_tier_id: uuid.UUID | None


class PlayerResultsResponse(BaseModel):
    """The final ranking of a player."""

    id: uuid.UUID
    display_name: str
    tiers: list[TierItemsResponse]
    unplaced_item_ids: list[uuid.UUID]


class PlayerPairResponse(BaseModel):
    """Two players and how close their rankings are, from 0 (opposite) to 100 (identical)."""

    player_ids: list[uuid.UUID]
    agreement_percent: int


class HotTakeResponse(BaseModel):
    """The item a player ranked furthest from the other players, with both tiers."""

    player_id: uuid.UUID
    item_id: uuid.UUID
    player_tier_id: uuid.UUID
    others_tier_id: uuid.UUID


class ChangeOfMindResponse(BaseModel):
    """An item a player moved in the final touches: up, down, or reordered in the same tier."""

    player_id: uuid.UUID
    item_id: uuid.UUID
    round_tier_id: uuid.UUID
    final_tier_id: uuid.UUID
    kind: ChangeOfMindKind


class PlayerDurationResponse(BaseModel):
    """A player and the median time they took to drop the item of a round, in seconds."""

    player_id: uuid.UUID
    median_seconds: float


class ItemDurationResponse(BaseModel):
    """An item and the median time the players took to drop it in its round, in seconds."""

    item_id: uuid.UUID
    median_seconds: float


class PlayerMoveCountResponse(BaseModel):
    """A player and how many times they moved the item of a round again before it ended."""

    player_id: uuid.UUID
    move_count: int


class ItemMoveCountResponse(BaseModel):
    """An item and how many times the players moved it again during its round."""

    item_id: uuid.UUID
    move_count: int


class GameStatisticsResponse(BaseModel):
    """Statistics of a closed game. A statistic that cannot be computed (too few players or
    votes, no recorded data) is null."""

    mean_ranking: list[TierItemsResponse]
    mean_unranked_item_ids: list[uuid.UUID]
    most_consensual_item_id: uuid.UUID | None
    most_divisive_item_id: uuid.UUID | None
    mainstream_player_id: uuid.UUID | None
    rebel_player_id: uuid.UUID | None
    closest_pair: PlayerPairResponse | None
    most_opposite_pair: PlayerPairResponse | None
    hot_takes: list[HotTakeResponse]
    changes_of_mind: list[ChangeOfMindResponse]
    fastest_player: PlayerDurationResponse | None
    slowest_player: PlayerDurationResponse | None
    slowest_item: ItemDurationResponse | None
    move_counts_recorded: bool
    most_hesitant_player: PlayerMoveCountResponse | None
    most_hesitated_item: ItemMoveCountResponse | None


class GameResultsResponse(BaseModel):
    """Results of a closed game (US-5.2), read through its link (US-5.3)."""

    game_id: uuid.UUID
    template_name: str
    closed_at: datetime
    include_absent_votes: bool
    tiers: list[GameTierResponse]
    items: list[CurrentItemResponse]
    median_ranking: list[TierItemsResponse]
    unranked_item_ids: list[uuid.UUID]
    distribution: list[ItemDistributionResponse]
    players: list[PlayerResultsResponse]
    statistics: GameStatisticsResponse
