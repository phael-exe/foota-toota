import type { ElementType } from "react";
import { cn } from "../lib/cn";
import { LINK } from "../lib/link";
import { FormGuide, type FormResult } from "./FormGuide";
import { PredictionBar } from "./PredictionBar";
import { StatusChip } from "./StatusChip";
import { TeamBadge } from "./TeamBadge";

export type MatchStatus = "scheduled" | "tbc" | "postponed" | "cancelled" | "live" | "finished";

export interface MatchTeam {
  name: string;
  code?: string;
  color?: string;
  form?: readonly FormResult[];
  /** A página do time: o nome vira link. */
  href?: string;
  crest?: string | null;
}

interface MatchCardBase {
  competition?: string;
  round?: string;
  date?: string;
  prediction?: { home: number; draw: number; away: number };
  /** O componente de link (o `Link` do Next, por exemplo); por padrão, `<a>`. */
  linkAs?: ElementType;
  className?: string;
}

/** A partida agendada mostra o horário; não tem placar. */
interface Agendada extends MatchCardBase {
  status?: "scheduled";
  home: MatchTeam;
  away: MatchTeam;
  /** Horário da partida ("16:00"). */
  time?: string;
}

/** A confirmar, adiada ou cancelada: sem horário, que não vai acontecer como estava marcado. */
interface SemHorario extends MatchCardBase {
  status: "tbc" | "postponed" | "cancelled";
  home: MatchTeam;
  away: MatchTeam;
}

/** Ao vivo ou encerrada, o placar é obrigatório: o card não inventa resultado. */
interface ComPlacar extends MatchCardBase {
  status: "live" | "finished";
  home: MatchTeam & { score: number };
  away: MatchTeam & { score: number };
  /** O minuto da partida ao vivo. */
  minute?: number;
}

export type MatchCardProps = Agendada | SemHorario | ComPlacar;

const STATUS: Record<MatchStatus, { text: string; tone: "outline" | "solid" | "neutral" }> = {
  scheduled: { text: "Agendado", tone: "outline" },
  tbc: { text: "A confirmar", tone: "neutral" },
  postponed: { text: "Adiado", tone: "neutral" },
  cancelled: { text: "Cancelado", tone: "neutral" },
  live: { text: "Ao vivo", tone: "solid" },
  finished: { text: "Encerrado", tone: "neutral" },
};

function Lado({
  team,
  right,
  linkAs: Link,
}: {
  team: MatchTeam;
  right?: boolean;
  linkAs: ElementType;
}) {
  return (
    <div className={cn("flex flex-col gap-2", right ? "items-end text-right" : "items-start")}>
      <TeamBadge
        name={team.name}
        code={team.code}
        color={team.color}
        crest={team.crest}
        size={48}
        decorative
      />
      {team.href ? (
        <Link href={team.href} className={cn(LINK, "text-title-sm wrap-anywhere")}>
          {team.name}
        </Link>
      ) : (
        <span className="text-title-sm wrap-anywhere">{team.name}</span>
      )}
      {team.form ? (
        <FormGuide results={team.form} size="sm" label={`Últimos jogos de ${team.name}`} />
      ) : null}
    </div>
  );
}

export function MatchCard(props: MatchCardProps) {
  const { home, away, competition, round, date, prediction, linkAs = "a", className } = props;
  const status = props.status ?? "scheduled";
  const live = status === "live";
  const placar = props.status === "live" || props.status === "finished" ? props : null;
  return (
    <article
      className={cn(
        "flex w-full max-w-110 flex-col gap-6 rounded-2xl border border-line bg-surface p-6",
        className,
      )}
    >
      <header className="flex min-w-0 items-center justify-between gap-2">
        <span className="text-label text-ink-faint uppercase">
          {[competition, round].filter(Boolean).join(" · ")}
        </span>
        <StatusChip tone={STATUS[status].tone} dot={live}>
          {STATUS[status].text}
        </StatusChip>
      </header>
      <div className="grid grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] items-center gap-4">
        <Lado team={home} linkAs={linkAs} />
        <div className="flex flex-col items-center gap-0.5">
          {!placar ? (
            <>
              {"time" in props && props.time ? (
                <span className="text-number">{props.time}</span>
              ) : null}
              {date ? <span className="text-caption text-ink-muted">{date}</span> : null}
            </>
          ) : (
            <>
              <span
                className={cn(
                  "text-score whitespace-nowrap tabular-nums",
                  live && "text-accent-ink",
                )}
              >
                {`${placar.home.score} – ${placar.away.score}`}
              </span>
              {live && placar.minute != null ? (
                <span
                  className="text-caption text-accent-ink"
                  aria-label={`${placar.minute} minutos`}
                >
                  {`${placar.minute}'`}
                </span>
              ) : (
                <span className="text-caption text-ink-muted">{date ?? ""}</span>
              )}
            </>
          )}
        </div>
        <Lado team={away} right linkAs={linkAs} />
      </div>
      {prediction ? (
        <div className="border-t border-line pt-5">
          <PredictionBar
            variant="compact"
            homeLabel={home.name}
            awayLabel={away.name}
            {...prediction}
          />
        </div>
      ) : null}
    </article>
  );
}
