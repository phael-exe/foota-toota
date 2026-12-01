import type { ElementType } from "react";
import { cn } from "../lib/cn";
import { LINK } from "../lib/link";
import { StatBand } from "./StatBand";

export interface HeadToHeadGame {
  date: string;
  score: string;
  competition?: string;
  /** A página do jogo: o placar vira link. */
  href?: string;
}

export interface HeadToHeadProps {
  homeWins: number;
  draws: number;
  awayWins: number;
  homeLabel?: string;
  awayLabel?: string;
  /** Os últimos jogos, do mais recente ao mais antigo. */
  last?: readonly HeadToHeadGame[];
  /** O componente de link (o `Link` do Next, por exemplo); por padrão, `<a>`. */
  linkAs?: ElementType;
  className?: string;
}

/** O confronto direto: a faixa com as vitórias de cada lado e os últimos jogos. */
export function HeadToHead({
  homeWins,
  draws,
  awayWins,
  homeLabel = "mandante",
  awayLabel = "visitante",
  last = [],
  linkAs: Link = "a",
  className,
}: HeadToHeadProps) {
  return (
    <section className={cn("flex flex-col gap-5", className)}>
      <StatBand
        items={[
          { value: homeWins, title: `Vitórias ${homeLabel}` },
          { value: draws, title: "Empates", tone: "ink" },
          { value: awayWins, title: `Vitórias ${awayLabel}` },
        ]}
      />
      {last.length ? (
        <ol className="flex flex-col border-t border-line">
          {last.map((jogo, i) => (
            <li key={i} className="flex items-center gap-8 border-b border-line py-4">
              <span className="w-21 text-caption text-ink-faint">{jogo.date}</span>
              {jogo.href ? (
                <Link href={jogo.href} className={cn(LINK, "flex-1 text-body-lg")}>
                  {jogo.score}
                </Link>
              ) : (
                <span className="flex-1 text-body-lg">{jogo.score}</span>
              )}
              {jogo.competition ? (
                <span className="text-caption text-ink-muted">{jogo.competition}</span>
              ) : null}
            </li>
          ))}
        </ol>
      ) : null}
    </section>
  );
}
