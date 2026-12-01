import { cn } from "../lib/cn";
import { pct } from "../lib/formato";

export interface PredictionBarProps {
  /** Probabilidades de 0 a 1. As três aparecem sempre, nesta ordem. */
  home: number;
  draw: number;
  away: number;
  homeLabel?: string;
  awayLabel?: string;
  /** bars: as barras grossas do detalhe. compact: a faixa fina do card de partida. */
  variant?: "bars" | "compact";
  /** O título das barras; false tira. */
  title?: string | false;
  className?: string;
}

type Parte = { key: string; label: string; value: number; fill: string };

// Mandante em limão, empate em cinza, visitante no limão escuro: a intensidade desce.
const FILL = {
  home: "bg-accent inset-ring inset-ring-accent-edge",
  draw: "bg-ink-faint",
  away: "bg-accent-700",
};

export function PredictionBar({
  home,
  draw,
  away,
  homeLabel = "Mandante",
  awayLabel = "Visitante",
  variant = "bars",
  title = "Predição do modelo",
  className,
}: PredictionBarProps) {
  const partes: Parte[] = [
    { key: "home", label: homeLabel, value: home, fill: FILL.home },
    { key: "draw", label: "Empate", value: draw, fill: FILL.draw },
    { key: "away", label: awayLabel, value: away, fill: FILL.away },
  ];

  if (variant === "compact") {
    return (
      <div
        role="img"
        aria-label={partes.map((p) => `${p.label} ${pct(p.value)}`).join(", ")}
        className={cn("flex w-full flex-col gap-2.5", className)}
      >
        <div aria-hidden className="flex h-3 gap-0.75">
          {partes.map((p) => (
            <span key={p.key} className={cn("rounded-xs", p.fill)} style={{ flexGrow: p.value }} />
          ))}
        </div>
        <div aria-hidden className="flex flex-wrap justify-between gap-3">
          {partes.map((p) => (
            <span key={p.key} className="flex min-w-0 items-center gap-1.5">
              <span className={cn("size-2.5 flex-none rounded-xs", p.fill)} />
              <span className="text-caption text-ink-muted">{p.label}</span>
              <span className="text-body-sm font-medium text-ink">{pct(p.value)}</span>
            </span>
          ))}
        </div>
      </div>
    );
  }

  return (
    <figure className={cn("flex w-full flex-col gap-6", className)}>
      {title ? (
        <figcaption className="self-start border-b-2 border-accent pr-8 pb-2.5 text-title font-normal tracking-[0.02em]">
          {title}
        </figcaption>
      ) : null}
      <div className="flex flex-col gap-1.5">
        {partes.map((p) => (
          <div key={p.key} className="flex items-center gap-4">
            <span className="w-27.5 flex-none text-body-sm text-ink-soft">{p.label}</span>
            <span className="flex min-h-16 flex-1 items-center gap-4">
              {/* A barra deixa espaço para o valor depois da ponta (18 passos da escala). */}
              <span
                className={cn("block h-16 flex-none", p.fill)}
                style={{ width: `calc((100% - var(--spacing) * 18) * ${p.value})` }}
              />
              <span className="text-title tracking-[-0.01em] whitespace-nowrap">
                {pct(p.value)}
              </span>
            </span>
          </div>
        ))}
      </div>
    </figure>
  );
}
