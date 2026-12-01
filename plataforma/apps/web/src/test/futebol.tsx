import type {
  Classificacao,
  DetalhePartida,
  DetalheTime,
  Liga,
  Partida,
  TimeResumo,
  VersaoDados,
} from "@soccer-hub/api-client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import type { ReactElement } from "react";
import { server } from "./server";

export const API = "http://localhost/api/futebol";

export const ARSENAL: TimeResumo = {
  id: "arsenal",
  nome: "Arsenal FC",
  nome_curto: "Arsenal",
  sigla: "ARS",
  escudo_url: null,
};

export const LEEDS: TimeResumo = {
  id: "leeds-united",
  nome: "Leeds United FC",
  nome_curto: "Leeds United",
  sigla: "LEE",
  escudo_url: null,
};

export const VERSAO: VersaoDados = {
  versao: "20261019T123136Z",
  exportada_em: "2026-10-19T12:31:36Z",
  commit: "0de9b8a",
  amostra: true,
  agora: "2026-10-19T12:31:36Z",
};

export const EPL: Liga = {
  id: "epl",
  nome: "Premier League",
  pais: "Inglaterra",
  temporada_atual: { ano: 2026, rotulo: "2026/27" },
  // Em ordem crescente, como a API devolve.
  temporadas: [
    { ano: 2025, rotulo: "2025/26" },
    { ano: 2026, rotulo: "2026/27" },
  ],
  zonas: [{ nome: "Champions League", de: 1, ate: 4, tipo: "continental" }],
  cobertura: {
    classificacao_oficial: true,
    estatisticas: true,
    odds: true,
    gols: true,
    escalacao: false,
    clima: true,
    fatores: true,
    predicoes: true,
  },
};

export const PARTIDA: Partida = {
  id: "epl/2026-10-04/arsenal-x-leeds-united",
  liga_id: "epl",
  temporada: 2026,
  rodada: 7,
  inicio: "2026-10-04T14:00:00Z",
  status: "encerrada",
  mandante: ARSENAL,
  visitante: LEEDS,
  placar: { mandante: 2, visitante: 1 },
  intervalo: { mandante: 1, visitante: 0 },
  publico: null,
  predicao: null,
};

export const DETALHE: DetalhePartida = {
  partida: PARTIDA,
  estadio: "Emirates Stadium",
  estatisticas: null,
  mercado: null,
  gols: [
    {
      minuto: 12,
      acrescimo: null,
      lado: "mandante",
      autor: "Saka",
      assistencia: null,
      tipo: "normal",
    },
    {
      minuto: 58,
      acrescimo: null,
      lado: "visitante",
      autor: "Piroe",
      assistencia: null,
      tipo: "normal",
    },
    {
      minuto: 81,
      acrescimo: null,
      lado: "mandante",
      autor: "Havertz",
      assistencia: null,
      tipo: "penalti",
    },
  ],
  escalacao: null,
  clima: null,
  fatores: [],
  forma_mandante: [],
  forma_visitante: [],
  confronto: { a: ARSENAL, b: LEEDS, vitorias_a: 0, empates: 0, vitorias_b: 0, partidas: [] },
};

export const CLASSIFICACAO: Classificacao = {
  liga_id: "epl",
  temporada: { ano: 2026, rotulo: "2026/27" },
  oficial: true,
  linhas: [ARSENAL, LEEDS].map((time, i) => ({
    posicao: i + 1,
    time,
    jogos: 7,
    vitorias: 5 - i * 3,
    empates: 1,
    derrotas: 1 + i * 3,
    gols_pro: 14 - i * 6,
    gols_contra: 5 + i * 4,
    saldo: 9 - i * 10,
    pontos: 16 - i * 9,
    forma: ["V", "V", "E", "D", "V"],
    zona: i === 0 ? EPL.zonas[0]! : null,
  })),
};

export const TIME: DetalheTime = {
  time: { ...ARSENAL, liga_id: "epl", pais: "Inglaterra" },
  temporada: { ano: 2026, rotulo: "2026/27" },
  posicao: 1,
  forma: [],
  proximas: [],
  em_casa: { jogos: 4, vitorias: 3, empates: 1, derrotas: 0, gols_pro: 9, gols_contra: 2 },
  fora: { jogos: 3, vitorias: 2, empates: 0, derrotas: 1, gols_pro: 5, gols_contra: 3 },
};

/** Responde 404 como a API: o corpo traz só o `detail`. */
export function naoEncontrado(rota: string, detail: string) {
  return http.get(rota, () => HttpResponse.json({ detail }, { status: 404 }));
}

export function respostas(rotas: Record<string, unknown>) {
  server.use(
    ...Object.entries(rotas).map(([rota, corpo]) =>
      http.get(rota, () => HttpResponse.json(corpo as object)),
    ),
  );
}

/** Sem novas tentativas: a falha aparece na hora, e o teste não espera o backoff. */
export function renderizar(tela: ReactElement) {
  const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={cliente}>{tela}</QueryClientProvider>);
}

const PESSOA = {
  id: "0199a1b2-0000-7000-8000-000000000001",
  email: "torcedor@example.com",
  name: "Torcedor",
  picture_url: null,
  chat_liberado: false,
};

/** O /me: visitante (401), logado sem time ou logado com o time dado; e se o chat está liberado. */
export function comConta(time?: TimeResumo | null, { chatLiberado = false } = {}) {
  server.use(
    // Quem tem o chat vê a lista de conversas: sem handler, o MSW recusaria o pedido.
    http.get("http://localhost/api/conversas", () => HttpResponse.json([])),
    http.get("http://localhost/api/auth/me", () =>
      time === undefined
        ? HttpResponse.json({ detail: "Não autenticado" }, { status: 401 })
        : HttpResponse.json({ ...PESSOA, time_do_coracao: time, chat_liberado: chatLiberado }),
    ),
  );
}
