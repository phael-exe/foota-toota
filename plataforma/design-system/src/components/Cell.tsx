import { cn } from "../lib/cn";
import { Avatar } from "./Avatar";

export interface CellProps {
  title: string;
  sub?: string;
  /** O avatar de iniciais à esquerda. */
  avatar?: boolean;
  className?: string;
}

/** A célula de duas linhas da tabela: título e sublinha. */
export function Cell({ title, sub, avatar, className }: CellProps) {
  return (
    <span className={cn("flex min-w-0 items-center gap-2.5", className)}>
      {avatar ? <Avatar name={title} size={30} decorative /> : null}
      <span className="flex flex-col gap-px">
        <span className="text-body-sm font-medium text-ink">{title}</span>
        {sub ? <span className="text-caption text-ink-muted">{sub}</span> : null}
      </span>
    </span>
  );
}
