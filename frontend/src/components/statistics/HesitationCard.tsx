import { type UseTranslationResponse, useTranslation } from 'react-i18next';

import {
  StatisticsCard,
  type StatisticsData,
  StatisticsItem,
  StatisticsNote,
  StatisticsRow,
} from './statisticsParts';

export function HesitationCard({ data }: { data: StatisticsData }) {
  const { t }: UseTranslationResponse<'translation', undefined> = useTranslation();
  const { move_counts_recorded, most_hesitant_player, most_hesitated_item } = data.statistics;
  if (!move_counts_recorded) return null;
  return (
    <StatisticsCard
      title={t('results.stats.hesitation.title')}
      hint={t('results.stats.hesitation.hint')}
    >
      {most_hesitant_player === null || most_hesitated_item === null ? (
        <StatisticsNote>{t('results.stats.hesitation.none')}</StatisticsNote>
      ) : (
        <ul className="flex flex-col gap-3">
          <StatisticsRow
            label={t('results.stats.hesitation.player')}
            value={t('results.stats.hesitation.moves', {
              count: most_hesitant_player.move_count,
            })}
          >
            {data.playerNameById.get(most_hesitant_player.player_id)}
          </StatisticsRow>
          <StatisticsRow
            label={t('results.stats.hesitation.item')}
            value={t('results.stats.hesitation.moves', { count: most_hesitated_item.move_count })}
          >
            <StatisticsItem itemId={most_hesitated_item.item_id} data={data} />
          </StatisticsRow>
        </ul>
      )}
    </StatisticsCard>
  );
}
