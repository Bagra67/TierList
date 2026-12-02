import { cn } from 'cn';
import { type ReactNode, useId } from 'react';
import { Trans } from 'react-i18next';

import type { GameStatistics, ItemDistribution, PlayerResults } from '../../api/results';
import type { GameTier } from '../../api/rooms';
import { ITEM_CHIP_CLASS } from '../boardStyles';
import { TierBadge } from '../gameBoardParts';
import { GameItemView } from '../GameItemView';
import { ResultItemButton } from '../ResultItemButton';
import type { ItemSelection, ResultItem, ResultItems } from '../resultsViews';
import { panelVariants } from '../ui/panel';

export interface StatisticsData {
  statistics: GameStatistics;
  tiers: GameTier[];
  tierById: ReadonlyMap<string, GameTier>;
  players: PlayerResults[];
  playerNameById: ReadonlyMap<string, string>;
  distribution: ItemDistribution[];
  items: ResultItems;
  selection: ItemSelection;
}

interface StatisticsCardProps {
  title: string;
  hint?: string;
  wide?: boolean;
  children: ReactNode;
}

export function StatisticsCard({ title, hint, wide = false, children }: StatisticsCardProps) {
  const headingId: string = useId();
  return (
    <section
      aria-labelledby={headingId}
      className={cn(panelVariants(), 'gap-3', wide && 'sm:col-span-2')}
    >
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
        <h2 id={headingId} className="text-lg">
          {title}
        </h2>
        {hint !== undefined && <p className="text-xs font-medium text-muted-foreground">{hint}</p>}
      </div>
      {children}
    </section>
  );
}

export function StatisticsNote({ children }: { children: ReactNode }) {
  return <p className="rounded-lg bg-muted px-3 py-2 text-sm text-muted-foreground">{children}</p>;
}

interface StatisticsItemProps {
  itemId: string;
  data: StatisticsData;
}

export function StatisticsItem({ itemId, data }: StatisticsItemProps) {
  const resultItem: ResultItem | undefined = data.items.get(itemId);
  if (resultItem === undefined) return null;
  return (
    <ResultItemButton
      resultItem={resultItem}
      selection={data.selection}
      accessibleNameIsAction
      className={cn(ITEM_CHIP_CLASS, 'hover:border-primary')}
    >
      <GameItemView item={resultItem.item} imageLabel={resultItem.imageLabel} size="small" />
    </ResultItemButton>
  );
}

interface StatisticsRowProps {
  label: string;
  value?: string;
  children: ReactNode;
}

export function StatisticsRow({ label, value, children }: StatisticsRowProps) {
  return (
    <li className="flex items-center justify-between gap-3 border-t pt-3 first:border-t-0 first:pt-0">
      <div className="flex min-w-0 flex-col items-start gap-1">
        <span className="text-xs font-medium text-muted-foreground">{label}</span>
        <span className="font-semibold">{children}</span>
      </div>
      {value !== undefined && (
        <span className="font-heading text-xl font-black whitespace-nowrap tabular-nums font-stretch-115%">
          {value}
        </span>
      )}
    </li>
  );
}

type TierShiftKey =
  | 'results.stats.hotTakes.line'
  | 'results.stats.changes.up'
  | 'results.stats.changes.down'
  | 'results.stats.changes.reordered';

interface TierShiftProps {
  i18nKey: TierShiftKey;
  fromTierId: string;
  toTierId: string;
  data: StatisticsData;
}

export function TierShift({ i18nKey, fromTierId, toTierId, data }: TierShiftProps) {
  const from: GameTier | undefined = data.tierById.get(fromTierId);
  const to: GameTier | undefined = data.tierById.get(toTierId);
  if (from === undefined || to === undefined) return null;
  return (
    <span>
      <Trans
        i18nKey={i18nKey}
        values={{ from: from.name, to: to.name }}
        components={{ from: <TierBadge tier={from} />, to: <TierBadge tier={to} /> }}
      />
    </span>
  );
}
