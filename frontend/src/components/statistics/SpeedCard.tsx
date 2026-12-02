import { type UseTranslationResponse, useTranslation } from 'react-i18next';

import {
  StatisticsCard,
  type StatisticsData,
  StatisticsItem,
  StatisticsRow,
} from './statisticsParts';

export function SpeedCard({ data }: { data: StatisticsData }) {
  const { t }: UseTranslationResponse<'translation', undefined> = useTranslation();
  const { fastest_player, slowest_player, slowest_item } = data.statistics;
  if (fastest_player === null && slowest_item === null) return null;

  function seconds(value: number): string {
    return t('results.stats.speed.seconds', { seconds: value });
  }

  return (
    <StatisticsCard title={t('results.stats.speed.title')} hint={t('results.stats.speed.hint')}>
      <ul className="flex flex-col gap-3">
        {fastest_player !== null && (
          <StatisticsRow
            label={t('results.stats.speed.fastest')}
            value={seconds(fastest_player.median_seconds)}
          >
            {data.playerNameById.get(fastest_player.player_id)}
          </StatisticsRow>
        )}
        {slowest_player !== null && (
          <StatisticsRow
            label={t('results.stats.speed.slowest')}
            value={seconds(slowest_player.median_seconds)}
          >
            {data.playerNameById.get(slowest_player.player_id)}
          </StatisticsRow>
        )}
        {slowest_item !== null && (
          <StatisticsRow
            label={t('results.stats.speed.slowestItem')}
            value={seconds(slowest_item.median_seconds)}
          >
            <StatisticsItem itemId={slowest_item.item_id} data={data} />
          </StatisticsRow>
        )}
      </ul>
    </StatisticsCard>
  );
}
