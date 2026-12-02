import { type UseTranslationResponse, useTranslation } from 'react-i18next';

import type { ItemDistribution } from '../../api/results';
import type { GameTier } from '../../api/rooms';
import {
  StatisticsCard,
  type StatisticsData,
  StatisticsItem,
  StatisticsNote,
} from './statisticsParts';

export function SpreadCard({ data }: { data: StatisticsData }) {
  const { t }: UseTranslationResponse<'translation', undefined> = useTranslation();
  const consensual: string | null = data.statistics.most_consensual_item_id;
  const divisive: string | null = data.statistics.most_divisive_item_id;
  return (
    <StatisticsCard title={t('results.stats.spread.title')} wide>
      {consensual === null || divisive === null ? (
        <StatisticsNote>{t('results.stats.spread.needsVotes')}</StatisticsNote>
      ) : (
        <div className="grid gap-5 sm:grid-cols-2">
          <SpreadHalf
            title={t('results.stats.spread.consensual')}
            itemId={consensual}
            data={data}
          />
          <SpreadHalf title={t('results.stats.spread.divisive')} itemId={divisive} data={data} />
        </div>
      )}
    </StatisticsCard>
  );
}

interface SpreadHalfProps {
  title: string;
  itemId: string;
  data: StatisticsData;
}

function SpreadHalf({ title, itemId, data }: SpreadHalfProps) {
  const { t }: UseTranslationResponse<'translation', undefined> = useTranslation();
  const votes: number[] =
    data.distribution.find((entry: ItemDistribution) => entry.item_id === itemId)?.votes_per_tier ??
    [];
  const highest: number = Math.max(1, ...votes);
  const described: string[] = data.tiers.flatMap((tier: GameTier, index: number) => {
    const count: number = votes[index] ?? 0;
    return count === 0 ? [] : [t('results.stats.spread.tierVotes', { count, tier: tier.name })];
  });
  return (
    <div className="flex flex-col gap-2">
      <h3>{title}</h3>
      <div>
        <StatisticsItem itemId={itemId} data={data} />
      </div>
      <div
        aria-hidden="true"
        className="mt-5 grid h-14 items-end gap-1"
        style={{ gridTemplateColumns: `repeat(${data.tiers.length}, minmax(0, 1fr))` }}
      >
        {data.tiers.map((tier: GameTier, index: number) => {
          const count: number = votes[index] ?? 0;
          return (
            <div
              key={tier.id}
              className="relative min-h-1 rounded-t-sm bg-muted"
              style={{
                height: `${(count / highest) * 100}%`,
                backgroundColor: count > 0 ? tier.color : undefined,
              }}
            >
              {count > 0 && (
                <span className="absolute inset-x-0 bottom-full text-center text-xs font-semibold tabular-nums">
                  {count}
                </span>
              )}
            </div>
          );
        })}
      </div>
      <div
        aria-hidden="true"
        className="grid gap-1 text-center font-heading text-xs font-black text-muted-foreground"
        style={{ gridTemplateColumns: `repeat(${data.tiers.length}, minmax(0, 1fr))` }}
      >
        {data.tiers.map((tier: GameTier) => (
          <span key={tier.id} className="truncate">
            {tier.name}
          </span>
        ))}
      </div>
      <p className="sr-only">{t('results.stats.spread.votes', { parts: described })}</p>
    </div>
  );
}
