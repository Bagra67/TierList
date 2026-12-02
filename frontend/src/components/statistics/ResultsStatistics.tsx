import type { GameResults, PlayerResults } from '../../api/results';
import type { GameTier } from '../../api/rooms';
import type { ItemSelection, ResultItems } from '../resultsViews';
import { AgreementCard } from './AgreementCard';
import { ChangesOfMindCard } from './ChangesOfMindCard';
import { HesitationCard } from './HesitationCard';
import { HotTakesCard } from './HotTakesCard';
import { MeanRankingCard } from './MeanRankingCard';
import { SpeedCard } from './SpeedCard';
import { SpreadCard } from './SpreadCard';
import type { StatisticsData } from './statisticsParts';

interface ResultsStatisticsProps {
  results: GameResults;
  items: ResultItems;
  selection: ItemSelection;
}

export function ResultsStatistics({ results, items, selection }: ResultsStatisticsProps) {
  const data: StatisticsData = {
    statistics: results.statistics,
    tiers: results.tiers,
    tierById: new Map(results.tiers.map((tier: GameTier) => [tier.id, tier])),
    players: results.players,
    playerNameById: new Map(
      results.players.map((player: PlayerResults) => [player.id, player.display_name]),
    ),
    distribution: results.distribution,
    items,
    selection,
  };
  return (
    <div className="grid items-start gap-4 sm:grid-cols-2">
      <MeanRankingCard data={data} />
      <SpreadCard data={data} />
      <AgreementCard data={data} />
      <HotTakesCard data={data} />
      <SpeedCard data={data} />
      <HesitationCard data={data} />
      <ChangesOfMindCard data={data} />
    </div>
  );
}
