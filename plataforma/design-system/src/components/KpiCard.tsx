import { cn } from "../lib/cn";
import { IconTile } from "./IconTile";
import type { IconName } from "./icons";

export interface KpiCardProps {
  label: string;
  value: string;
  sub?: string;
  icon?: IconName;
  className?: string;
}

/** O KPI do painel: rótulo, selo no canto, o número e a sublinha. */
export function KpiCard({ label, value, sub, icon, className }: KpiCardProps) {
  return (
    <article
      className={cn(
        "flex min-w-37.5 flex-1 flex-col gap-2 rounded-lg border border-line bg-surface p-5",
        className,
      )}
    >
      <div className="mb-2 flex min-w-0 items-start justify-between gap-2">
        <span className="text-body-sm text-ink-muted">{label}</span>
        {icon ? <IconTile icon={icon} size="sm" /> : null}
      </div>
      <span className="text-number">{value}</span>
      {sub ? <span className="text-caption text-ink-muted">{sub}</span> : null}
    </article>
  );
}
