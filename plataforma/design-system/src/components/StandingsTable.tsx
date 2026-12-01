import type { ElementType } from "react";
import { cn } from "../lib/cn";
import { LINK } from "../lib/link";
import { FormGuide, type FormResult } from "./FormGuide";
import { MOLDURA, TD, TH } from "./tabela";
import { TeamBadge } from "./TeamBadge";

export interface StandingsRow {
  pos: number;
  team: string;
  code?: string;
  color?: string;
  /** Jogos, vitórias, empates, derrotas, saldo e pontos. */
  played: number;
  won: number;
  drawn: number;
  lost: number;
  goalDiff: number;
  points: number;
  form?: readonly FormResult[];
  /** Zona de classificação: a posição vai no selo oliva. */
  zone?: boolean;
  /** A linha em destaque (o time que a pessoa segue, por exemplo). */
  highlight?: boolean;
  /** A página do time: o nome vira link. */
  href?: string;
  crest?: string | null;
}

export interface StandingsTableProps {
  rows: readonly StandingsRow[];
  /** Nome da tabela para o leitor de tela. */
  caption?: string;
  /** O componente de link (o `Link` do Next, por exemplo); por padrão, `<a>`. */
  linkAs?: ElementType;
  className?: string;
}

const COLUNAS: [string, string?][] = [
  ["J", "Jogos"],
  ["V", "Vitórias"],
  ["E", "Empates"],
  ["D", "Derrotas"],
  ["SG", "Saldo de gols"],
  ["Pts", "Pontos"],
  ["Forma"],
];

export function StandingsTable({
  rows,
  caption = "Classificação",
  linkAs: Link = "a",
  className,
}: StandingsTableProps) {
  return (
    // Rolável no celular: a região recebe foco para rolar pelo teclado.
    <div role="region" aria-label={caption} tabIndex={0} className={cn(MOLDURA, className)}>
      <table className="w-full border-collapse text-ink-soft">
        <caption className="sr-only">{caption}</caption>
        <thead className="text-ink-faint">
          <tr>
            <th scope="col" className={cn(TH, "w-9 text-left")}>
              #
            </th>
            <th scope="col" className={cn(TH, "text-left")}>
              Clube
            </th>
            {COLUNAS.map(([sigla, nome]) => (
              <th key={sigla} scope="col" className={cn(TH, "text-right")}>
                {nome ? (
                  <abbr title={nome} className="no-underline">
                    {sigla}
                  </abbr>
                ) : (
                  sigla
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr
              key={r.pos}
              className={cn("[&:last-child>td]:border-b-0", r.highlight && "[&>td]:bg-accent-wash")}
            >
              <td
                className={cn(
                  TD,
                  "relative",
                  // O fio limão à esquerda da linha em destaque.
                  r.highlight &&
                    "before:absolute before:inset-y-0 before:left-0 before:w-0.75 before:bg-accent",
                )}
              >
                <span
                  className={cn(
                    "inline-grid size-6 place-items-center rounded-xs font-semibold",
                    r.zone && "bg-accent-wash text-accent-ink inset-ring inset-ring-accent-line",
                  )}
                >
                  {r.pos}
                </span>
                {r.zone ? <span className="sr-only"> (zona de classificação)</span> : null}
                {r.highlight ? <span className="sr-only"> (em destaque)</span> : null}
              </td>
              <td className={TD}>
                {r.href ? (
                  <Link href={r.href} className={cn(LINK, "inline-flex")}>
                    <TeamBadge
                      name={r.team}
                      code={r.code}
                      color={r.color}
                      crest={r.crest}
                      size={26}
                      showName
                    />
                  </Link>
                ) : (
                  <TeamBadge
                    name={r.team}
                    code={r.code}
                    color={r.color}
                    crest={r.crest}
                    size={26}
                    showName
                  />
                )}
              </td>
              {[
                r.played,
                r.won,
                r.drawn,
                r.lost,
                r.goalDiff > 0 ? `+${r.goalDiff}` : r.goalDiff,
              ].map((v, k) => (
                <td key={k} className={cn(TD, "text-right tabular-nums")}>
                  {v}
                </td>
              ))}
              <td className={cn(TD, "text-right font-bold text-ink tabular-nums")}>{r.points}</td>
              <td className={cn(TD, "text-right")}>
                {r.form ? (
                  <FormGuide results={r.form} size="sm" label={`Últimos jogos de ${r.team}`} />
                ) : null}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
