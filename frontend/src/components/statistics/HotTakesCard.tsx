import { Trans, type UseTranslationResponse, useTranslation } from 'react-i18next';

import type { components } from '../../api/schema';
import type { GameTier } from '../../api/rooms';
import { TierBadge } from '../gameBoardParts';
import {
  StatisticsCard,
  type StatisticsData,
  StatisticsItem,
  StatisticsNote,
} from './statisticsParts';

type HotTake = components['schemas']['HotTakeResponse'];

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
          {hotTakes.map((hotTake: HotTake) => {
            const mine: GameTier | undefined = data.tierById.get(hotTake.player_tier_id);
            const others: GameTier | undefined = data.tierById.get(hotTake.others_tier_id);
            if (mine === undefined || others === undefined) return null;
            return (
              <li key={hotTake.player_id} className="flex flex-wrap items-center gap-x-2 gap-y-1">
                <span className="font-semibold">{data.playerNameById.get(hotTake.player_id)}</span>
                <StatisticsItem itemId={hotTake.item_id} data={data} />
                <span>
                  <Trans
                    i18nKey="results.stats.hotTakes.line"
                    values={{ mine: mine.name, others: others.name }}
                    components={{
                      mine: <TierBadge tier={mine} />,
                      others: <TierBadge tier={others} />,
                    }}
                  />
                </span>
              </li>
            );
          })}
        </ul>
      )}
    </StatisticsCard>
  );
}
