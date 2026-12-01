import { cn } from "../lib/cn";

export interface TimelineGoal {
  minute: number;
  side: "home" | "away";
  player?: string;
}

export interface GoalTimelineProps {
  goals: readonly TimelineGoal[];
  homeLabel?: string;
  awayLabel?: string;
  /** Os minutos do jogo; o acréscimo vai para a ponta. */
  duration?: number;
  title?: string;
  className?: string;
}

const MARCAS = [0, 15, 30, 45, 60, 75, 90];

/** A partida em duas trilhas, uma por time: o gol é o bloco limão com o minuto. */
export function GoalTimeline({
  goals,
  homeLabel = "MAN",
  awayLabel = "VIS",
  duration = 90,
  title = "Gols da partida",
  className,
}: GoalTimelineProps) {
  const x = (minuto: number) => `${(Math.min(minuto, duration) / duration) * 100}%`;
  const trilha = (lado: "home" | "away", rotulo: string) => (
    <div className="grid grid-cols-[calc(var(--spacing)*13)_minmax(0,1fr)] items-center gap-3">
      <span className="text-label text-ink-faint uppercase">{rotulo}</span>
      <div className="relative h-19 rounded-lg bg-surface-2">
        <div className="absolute inset-y-0 right-4.5 left-4.5">
          <span
            aria-hidden
            className="absolute top-2.5 bottom-2.5 w-0 border-l border-dashed border-line-strong"
            style={{ left: x(45) }}
          />
          {goals
            .filter((g) => g.side === lado)
            .map((g, i) => (
              <span
                key={i}
                className="absolute top-2 flex -translate-x-1/2 flex-col items-center gap-1"
                style={{ left: x(g.minute) }}
              >
                <span className="rounded-sm bg-accent px-3 py-1.5 text-button font-bold text-on-accent inset-ring inset-ring-accent-edge">
                  {`${g.minute}'`}
                </span>
                {g.player ? (
                  <span className="text-caption whitespace-nowrap text-ink-soft">{g.player}</span>
                ) : null}
              </span>
            ))}
        </div>
      </div>
    </div>
  );
  return (
    <figure
      role="img"
      aria-label={`${title}: ${goals.map((g) => `${g.minute}' ${g.player ?? g.side}`).join(", ")}`}
      className={cn("flex w-full flex-col gap-2.5", className)}
    >
      <div
        aria-hidden
        className="grid grid-cols-[calc(var(--spacing)*13)_minmax(0,1fr)] items-center gap-3"
      >
        <span />
        <div className="relative mx-4.5 h-4.5">
          {MARCAS.map((m) => (
            <span
              key={m}
              className="absolute -translate-x-1/2 text-caption text-ink-muted"
              style={{ left: x(m) }}
            >
              {`${m}'`}
            </span>
          ))}
        </div>
      </div>
      {trilha("home", homeLabel)}
      {trilha("away", awayLabel)}
    </figure>
  );
}
