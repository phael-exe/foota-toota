import { cn } from "../lib/cn";

export interface Factor {
  label: string;
  home: number;
  away: number;
  homeText?: string;
  awayText?: string;
  /** Gols sofridos: o menor é o melhor. */
  lowerIsBetter?: boolean;
}

export interface FactorListProps {
  factors: readonly Factor[];
  homeLabel?: string;
  awayLabel?: string;
  title?: string;
  className?: string;
}

const FILL = { melhor: "bg-accent inset-ring inset-ring-accent-edge", outro: "bg-ink-faint" };

/** "Por que o modelo acha isso": cada atributo, mandante à esquerda e visitante à direita. */
export function FactorList({
  factors,
  homeLabel = "Mandante",
  awayLabel = "Visitante",
  title = "Por que o modelo acha isso",
  className,
}: FactorListProps) {
  return (
    <section className={cn("flex flex-col gap-2.5", className)}>
      <header className="flex min-w-0 items-center justify-between gap-2">
        <span className="text-label text-ink-faint uppercase">{homeLabel}</span>
        <span className="text-body-sm text-ink-soft">{title}</span>
        <span className="text-label text-ink-faint uppercase">{awayLabel}</span>
      </header>
      <ul className="flex flex-col border-t border-line">
        {factors.map((f, i) => {
          const total = Math.abs(f.home) + Math.abs(f.away) || 1;
          const casaMelhor = f.lowerIsBetter ? f.home < f.away : f.home > f.away;
          const foraMelhor = f.lowerIsBetter ? f.away < f.home : f.away > f.home;
          return (
            <li key={i} className="flex flex-col gap-2.5 border-b border-line py-3.5">
              <div className="flex min-w-0 items-center justify-between gap-2">
                <span className={cn("text-title-sm tabular-nums", casaMelhor && "text-accent-ink")}>
                  {f.homeText ?? f.home}
                </span>
                <span className="text-center text-body-sm text-ink-muted">{f.label}</span>
                <span className={cn("text-title-sm tabular-nums", foraMelhor && "text-accent-ink")}>
                  {f.awayText ?? f.away}
                </span>
              </div>
              <div aria-hidden className="grid h-1.5 grid-cols-2 gap-1">
                <span className="flex justify-end">
                  <span
                    className={cn("block h-full rounded-xs", casaMelhor ? FILL.melhor : FILL.outro)}
                    style={{ width: `${(Math.abs(f.home) / total) * 100}%` }}
                  />
                </span>
                <span className="flex">
                  <span
                    className={cn("block h-full rounded-xs", foraMelhor ? FILL.melhor : FILL.outro)}
                    style={{ width: `${(Math.abs(f.away) / total) * 100}%` }}
                  />
                </span>
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
