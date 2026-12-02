import type { GameResults } from '../../api/results';

const S: string = '8e2f3a4b-0000-4000-8000-000000000001';
const A: string = '8e2f3a4b-0000-4000-8000-000000000002';
const PAPRIKA: string = '7c1d2e3f-0000-4000-8000-000000000001';
const CHORIZO: string = '7c1d2e3f-0000-4000-8000-000000000002';
const CURRY: string = '7c1d2e3f-0000-4000-8000-000000000003';
const ALICE: string = '4a0b1c2d-0000-4000-8000-000000000001';
const LOU: string = '4a0b1c2d-0000-4000-8000-000000000002';

export const RESULTS_TOKEN: string = 'k9Xq2LmZ7rT4vB1nW8sY3a';

export const closedGameResults: GameResults = {
  game_id: '3f0a1b2c-0000-4000-8000-000000000001',
  template_name: 'Épices',
  closed_at: '2026-10-17T18:30:00Z',
  include_absent_votes: true,
  tiers: [
    { id: S, name: 'S', color: '#FF7F7F' },
    { id: A, name: 'A', color: '#FFBF7F' },
  ],
  items: [
    { id: PAPRIKA, text: 'Paprika', image_url: null, image_removed: false },
    { id: CHORIZO, text: 'Chorizo', image_url: null, image_removed: false },
    { id: CURRY, text: 'Curry', image_url: null, image_removed: false },
  ],
  median_ranking: [
    { tier_id: S, item_ids: [] },
    { tier_id: A, item_ids: [PAPRIKA, CHORIZO] },
  ],
  unranked_item_ids: [CURRY],
  distribution: [
    {
      item_id: PAPRIKA,
      votes_per_tier: [1, 1],
      absent_count: 0,
      player_indexes_per_tier: [[0], [1]],
      absent_player_indexes: [],
      median_tier_id: A,
    },
    {
      item_id: CHORIZO,
      votes_per_tier: [0, 1],
      absent_count: 1,
      player_indexes_per_tier: [[], [0]],
      absent_player_indexes: [1],
      median_tier_id: A,
    },
    {
      item_id: CURRY,
      votes_per_tier: [0, 0],
      absent_count: 2,
      player_indexes_per_tier: [[], []],
      absent_player_indexes: [0, 1],
      median_tier_id: null,
    },
  ],
  players: [
    {
      id: ALICE,
      display_name: 'Alice',
      tiers: [
        { tier_id: S, item_ids: [PAPRIKA] },
        { tier_id: A, item_ids: [CHORIZO] },
      ],
      unplaced_item_ids: [CURRY],
    },
    {
      id: LOU,
      display_name: 'Lou',
      tiers: [
        { tier_id: S, item_ids: [] },
        { tier_id: A, item_ids: [PAPRIKA] },
      ],
      unplaced_item_ids: [CHORIZO, CURRY],
    },
  ],
  statistics: {
    mean_ranking: [
      { tier_id: S, item_ids: [] },
      { tier_id: A, item_ids: [PAPRIKA, CHORIZO] },
    ],
    mean_unranked_item_ids: [CURRY],
    most_consensual_item_id: PAPRIKA,
    most_divisive_item_id: PAPRIKA,
    mainstream_player_id: null,
    rebel_player_id: null,
    closest_pair: { player_ids: [ALICE, LOU], agreement_percent: 75 },
    most_opposite_pair: null,
    hot_takes: [{ player_id: ALICE, item_id: PAPRIKA, player_tier_id: S, others_tier_id: A }],
    changes_of_mind: [
      { player_id: ALICE, item_id: CHORIZO, round_tier_id: S, final_tier_id: A, kind: 'down' },
    ],
    fastest_player: { player_id: ALICE, median_seconds: 3.5 },
    slowest_player: { player_id: LOU, median_seconds: 8 },
    slowest_item: { item_id: CHORIZO, median_seconds: 12 },
    move_counts_recorded: true,
    most_hesitant_player: { player_id: LOU, move_count: 2 },
    most_hesitated_item: { item_id: PAPRIKA, move_count: 2 },
  },
};

export const closedGameResultsWithoutAbsents: GameResults = {
  ...closedGameResults,
  include_absent_votes: false,
  distribution: closedGameResults.distribution.map((entry) => ({
    ...entry,
    votes_per_tier: entry.item_id === PAPRIKA ? [1, 0] : entry.votes_per_tier,
    absent_count: 0,
    player_indexes_per_tier: null,
    absent_player_indexes: null,
  })),
};
