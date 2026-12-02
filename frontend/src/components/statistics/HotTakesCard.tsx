import { type UseTranslationResponse, useTranslation } from 'react-i18next';

import type { HotTake } from '../../api/results';
import {
  StatisticsCard,
  type StatisticsData,
  StatisticsItem,
  StatisticsNote,
  TierShift,
} from './statisticsParts';

export function HotTakesCard({ data }: { data: StatisticsData }) {
  const { t }: UseTranslationResponse<'translation', undefined> = useTranslation();
  if (data.statistics.closest_pair === null) return null;
  const hotTakes: HotTake[] = data.statistics.hot_takes;
  return (
    <StatisticsCard title={t('results.stats.hotTakes.title')}>
      {hotTakes.length === 0 ? (
        <StatisticsNote>{t('results.stats.hotTakes.none')}</StatisticsNote>
      ) : (
        <ul className="flex flex-col gap-2">
          {hotTakes.map((hotTake: HotTake) => (
            <li key={hotTake.player_id} className="flex flex-wrap items-center gap-x-2 gap-y-1">
              <span className="font-semibold">{data.playerNameById.get(hotTake.player_id)}</span>
              <StatisticsItem itemId={hotTake.item_id} data={data} />
              <TierShift
                i18nKey="results.stats.hotTakes.line"
                fromTierId={hotTake.player_tier_id}
                toTierId={hotTake.others_tier_id}
                data={data}
              />
            </li>
          ))}
        </ul>
      )}
    </StatisticsCard>
  );
}
