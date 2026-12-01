import { cn } from "../lib/cn";
import { IconTile } from "./IconTile";
import type { IconName } from "./icons";

export interface MiniStatProps {
  value: string;
  label: string;
  icon?: IconName;
  className?: string;
}

/** A estatística curta do detalhe: selo, o número e o rótulo. */
export function MiniStat({ value, label, icon = "home", className }: MiniStatProps) {
  return (
    <div
      className={cn(
        "flex min-w-50 flex-1 items-center gap-4 rounded-lg border border-line bg-surface px-5 py-4",
        className,
      )}
    >
      <IconTile icon={icon} size="md" />
      <span className="flex flex-col">
        <span className="text-title-lg">{value}</span>
        <span className="text-caption text-ink-muted">{label}</span>
      </span>
    </div>
  );
}
