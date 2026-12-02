import { Trans, type UseTranslationResponse, useTranslation } from 'react-i18next';

import type { ChangeOfMind, PlayerResults } from '../../api/results';
import type { GameTier } from '../../api/rooms';
import { TierBadge } from '../gameBoardParts';
import {
  StatisticsCard,
  type StatisticsData,
  StatisticsItem,
  StatisticsNote,
} from './statisticsParts';

const CHANGE_KEYS = {
  up: 'results.stats.changes.up',
  down: 'results.stats.changes.down',
  reordered: 'results.stats.changes.reordered',
} as const satisfies Record<ChangeOfMind['kind'], string>;

export function ChangesOfMindCard({ data }: { data: StatisticsData }) {
  const { t }: UseTranslationResponse<'translation', undefined> = useTranslation();
  const changes: ChangeOfMind[] = data.statistics.changes_of_mind;
  return (
    <StatisticsCard
      title={t('results.stats.changes.title')}
      hint={t('results.stats.changes.hint')}
      wide
    >
      {changes.length === 0 ? (
        <StatisticsNote>{t('results.stats.changes.none')}</StatisticsNote>
      ) : (
        <div className="divide-y">
          {data.players.map((player: PlayerResults) => {
            const own: ChangeOfMind[] = changes.filter(
              (change: ChangeOfMind) => change.player_id === player.id,
            );
            return (
              <details key={player.id} open={own.length > 0} className="py-2">
                <summary className="flex cursor-pointer list-none justify-between gap-3 rounded-md font-semibold outline-none focus-visible:ring-3 focus-visible:ring-ring">
                  <span>{player.display_name}</span>
                  <span className="font-medium text-muted-foreground tabular-nums">
                    {t('results.stats.changes.count', { count: own.length })}
                  </span>
                </summary>
                {own.length > 0 && (
                  <ul className="mt-2 flex flex-col gap-2">
                    {own.map((change: ChangeOfMind) => (
                      <ChangeLine key={change.item_id} change={change} data={data} />
                    ))}
                  </ul>
                )}
              </details>
            );
          })}
        </div>
      )}
    </StatisticsCard>
  );
}

function ChangeLine({ change, data }: { change: ChangeOfMind; data: StatisticsData }) {
  const from: GameTier | undefined = data.tierById.get(change.round_tier_id);
  const to: GameTier | undefined = data.tierById.get(change.final_tier_id);
  if (from === undefined || to === undefined) return null;
  return (
    <li className="flex flex-wrap items-center gap-x-2 gap-y-1">
      <StatisticsItem itemId={change.item_id} data={data} />
      <span>
        <Trans
          i18nKey={CHANGE_KEYS[change.kind]}
          values={{ from: from.name, to: to.name }}
          components={{ from: <TierBadge tier={from} />, to: <TierBadge tier={to} /> }}
        />
      </span>
    </li>
  );
}
