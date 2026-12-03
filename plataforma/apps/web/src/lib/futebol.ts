import type {
  CartaoPartida,
  LinhaClassificacao,
  Partida,
  TimeResumo,
} from "@soccer-hub/api-client";
import type {
  FormResult,
  MatchCardProps,
  MatchTeam,
  StandingsRow,
} from "@soccer-hub/design-system";
import Link from "next/link";
import { dia, hora } from "./datas";

// Os endereços das páginas. O id da partida já é "liga/dia/confronto", o caminho de /jogos/.
export function hrefPartida(id: string): string {
  return `/jogos/${id}`;
}

export function hrefTime(id: string): string {
  return `/times/${id}`;
}

/** A página da liga; sem aba, a classificação. */
export function hrefLiga(id: string, aba?: string): string {
  return aba ? `/ligas/${id}?aba=${aba}` : `/ligas/${id}`;
}

function timeDoCard(time: TimeResumo, forma?: readonly FormResult[]): MatchTeam {
  return {
    name: time.nome_curto,
    code: time.sigla ?? undefined,
    form: forma?.length ? forma : undefined,
    href: hrefTime(time.id),
    crest: time.escudo_url,
  };
}

// O status da partida sem horário no card; a encerrada sem placar fica "a confirmar".
const SEM_HORARIO = {
  a_confirmar: "tbc",
  adiada: "postponed",
  cancelada: "cancelled",
  encerrada: "tbc",
} as const;

const ROTULO_DO_STATUS: Record<Partida["status"], string> = {
  agendada: "Agendado",
  a_confirmar: "A confirmar",
  ao_vivo: "Ao vivo",
  encerrada: "Encerrado",
  adiada: "Adiado",
  cancelada: "Cancelado",
};

/** As props do MatchCard para a partida; com o cartão, a forma recente dos dois times. */
export function cardDaPartida(
  p: Partida,
  competicao: string,
  cartao?: CartaoPartida,
): MatchCardProps {
  const comum = {
    linkAs: Link,
    competition: competicao,
    round: p.rodada != null ? `Rodada ${p.rodada}` : undefined,
    prediction: p.predicao
      ? {
          home: p.predicao.probabilidades.mandante,
          draw: p.predicao.probabilidades.empate,
          away: p.predicao.probabilidades.visitante,
        }
      : undefined,
  };
  const home = timeDoCard(p.mandante, cartao?.forma_mandante);
  const away = timeDoCard(p.visitante, cartao?.forma_visitante);
  if (p.status === "encerrada" && p.placar) {
    return {
      ...comum,
      status: "finished",
      date: dia(p.inicio),
      home: { ...home, score: p.placar.mandante },
      away: { ...away, score: p.placar.visitante },
    };
  }
  // O ao vivo mostra o placar parcial; sem ele (o arquivo ao vivo ainda sem gols), o horário.
  if (p.status === "ao_vivo" && p.placar) {
    return {
      ...comum,
      status: "live",
      date: dia(p.inicio),
      home: { ...home, score: p.placar.mandante },
      away: { ...away, score: p.placar.visitante },
    };
  }
  if (p.status === "agendada" || p.status === "ao_vivo") {
    return { ...comum, status: "scheduled", date: dia(p.inicio), time: hora(p.inicio), home, away };
  }
  return { ...comum, status: SEM_HORARIO[p.status], date: dia(p.inicio), home, away };
}

/** "Arsenal 2 – 1 Leeds United", ou "Arsenal x Leeds United" antes do jogo. */
export function confronto(p: Partida): string {
  const meio = p.placar ? ` ${p.placar.mandante} – ${p.placar.visitante} ` : " x ";
  return `${p.mandante.nome_curto}${meio}${p.visitante.nome_curto}`;
}

/** O número com vírgula: decimal(1.25) é "1,3". */
export function decimal(n: number, casas = 1): string {
  return n.toFixed(casas).replace(".", ",");
}

/** As partes que existem, separadas por " · ". */
export function emLinha(...partes: (string | null | undefined | false)[]): string {
  return partes.filter(Boolean).join(" · ");
}

/** A linha da classificação na StandingsTable; o time do coração vem em destaque. */
export function linhaDaTabela(l: LinhaClassificacao, destaque?: string): StandingsRow {
  return {
    pos: l.posicao,
    team: l.time.nome_curto,
    code: l.time.sigla ?? undefined,
    played: l.jogos,
    won: l.vitorias,
    drawn: l.empates,
    lost: l.derrotas,
    goalDiff: l.saldo,
    points: l.pontos,
    form: l.forma,
    zone: l.zona?.tipo === "continental",
    highlight: l.time.id === destaque,
    href: hrefTime(l.time.id),
    crest: l.time.escudo_url,
  };
}

/** "Encerrado", "Agendado"...: o status da partida em português. */
export function rotuloStatus(p: Partida): string {
  return ROTULO_DO_STATUS[p.status];
}
