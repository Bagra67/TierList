import { type UseTranslationResponse, useTranslation } from 'react-i18next';

import { ResultsTierList } from '../ResultsTierList';
import { StatisticsCard, type StatisticsData } from './statisticsParts';

export function MeanRankingCard({ data }: { data: StatisticsData }) {
  const { t }: UseTranslationResponse<'translation', undefined> = useTranslation();
  return (
    <StatisticsCard title={t('results.stats.meanRanking.title')} wide>
      <ResultsTierList
        tiers={data.tiers}
        rows={data.statistics.mean_ranking}
        items={data.items}
        extraRow={{
          label: t('results.median.unranked'),
          itemIds: data.statistics.mean_unranked_item_ids,
        }}
        selection={data.selection}
      />
    </StatisticsCard>
  );
}
