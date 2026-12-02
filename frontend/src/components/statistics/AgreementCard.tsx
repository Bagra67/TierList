import { type UseTranslationResponse, useTranslation } from 'react-i18next';

import type { PlayerPair } from '../../api/results';
import {
  StatisticsCard,
  type StatisticsData,
  StatisticsNote,
  StatisticsRow,
} from './statisticsParts';

export function AgreementCard({ data }: { data: StatisticsData }) {
  const { t }: UseTranslationResponse<'translation', undefined> = useTranslation();
  const { closest_pair, most_opposite_pair, mainstream_player_id, rebel_player_id } =
    data.statistics;

  function pairNames(pair: PlayerPair): string {
    return t('results.stats.agreement.pair', {
      first: data.playerNameById.get(pair.player_ids[0]) ?? '',
      second: data.playerNameById.get(pair.player_ids[1]) ?? '',
    });
  }

  function percent(pair: PlayerPair): string {
    return t('results.stats.agreement.percent', { ratio: pair.agreement_percent / 100 });
  }

  if (closest_pair === null) {
    return (
      <StatisticsCard title={t('results.stats.agreement.title')}>
        <StatisticsNote>{t('results.stats.agreement.needsPlayers')}</StatisticsNote>
      </StatisticsCard>
    );
  }
  if (most_opposite_pair === null) {
    return (
      <StatisticsCard title={t('results.stats.agreement.title')}>
        <ul className="flex flex-col gap-3">
          <StatisticsRow label={t('results.stats.agreement.between')} value={percent(closest_pair)}>
            {pairNames(closest_pair)}
          </StatisticsRow>
        </ul>
      </StatisticsCard>
    );
  }
  return (
    <StatisticsCard title={t('results.stats.agreement.title')}>
      <ul className="flex flex-col gap-3">
        {mainstream_player_id !== null && (
          <StatisticsRow label={t('results.stats.agreement.mainstream')}>
            {data.playerNameById.get(mainstream_player_id)}
          </StatisticsRow>
        )}
        {rebel_player_id !== null && (
          <StatisticsRow label={t('results.stats.agreement.rebel')}>
            {data.playerNameById.get(rebel_player_id)}
          </StatisticsRow>
        )}
        <StatisticsRow label={t('results.stats.agreement.closest')} value={percent(closest_pair)}>
          {pairNames(closest_pair)}
        </StatisticsRow>
        <StatisticsRow
          label={t('results.stats.agreement.opposite')}
          value={percent(most_opposite_pair)}
        >
          {pairNames(most_opposite_pair)}
        </StatisticsRow>
      </ul>
    </StatisticsCard>
  );
}
