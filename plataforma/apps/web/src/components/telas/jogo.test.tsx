import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import {
  API,
  CLASSIFICACAO,
  DETALHE,
  EPL,
  naoEncontrado,
  PARTIDA,
  renderizar,
  respostas,
} from "@/test/futebol";
import { server } from "@/test/server";
import { TelaJogo } from "./jogo";

const JOGO = `${API}/jogos/epl/2026-10-04/arsenal-x-leeds-united`;

function abrir() {
  renderizar(<TelaJogo ligaId="epl" dia="2026-10-04" confronto="arsenal-x-leeds-united" />);
}

beforeEach(() => {
  respostas({ [`${API}/ligas/epl`]: EPL, [`${API}/ligas/epl/classificacao`]: CLASSIFICACAO });
});

it("mostra o placar, os gols e o título da aba", async () => {
  respostas({ [JOGO]: DETALHE });
  abrir();
  expect(
    await screen.findByRole("heading", { level: 1, name: "Arsenal 2 – 1 Leeds United" }),
  ).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Gols" })).toBeInTheDocument();
  expect(document.title).toBe("Arsenal 2 – 1 Leeds United · Smart Soccer Hub");
});

it("só mostra os blocos que têm dado", async () => {
  respostas({ [JOGO]: { ...DETALHE, gols: [] } });
  abrir();
  await screen.findByRole("heading", { level: 1 });
  for (const bloco of [
    "Gols",
    "Predição",
    "Estatísticas do jogo",
    "Escalação",
    "Clima na hora do jogo",
  ])
    expect(screen.queryByRole("heading", { name: bloco })).not.toBeInTheDocument();
});

it("mostra a predição com o modelo, a versão e quando foi feita", async () => {
  const predicao = {
    id: null,
    probabilidades: { mandante: 0.55, empate: 0.25, visitante: 0.2 },
    modelo: "boosted_tree_epl",
    versao: "3",
    feita_em: "2026-10-03T12:00:00Z",
  };
  respostas({ [JOGO]: { ...DETALHE, partida: { ...PARTIDA, predicao } } });
  abrir();
  expect(await screen.findByRole("heading", { name: "Predição" })).toBeInTheDocument();
  expect(screen.getByText(/Modelo boosted_tree_epl, versão 3, feita em/)).toBeInTheDocument();
  expect(screen.queryByText(/[Ss]imulad/)).not.toBeInTheDocument();
  expect(screen.queryByText(/ID da predição/)).not.toBeInTheDocument();
});

it("mostra o id da predição e o copia, para achar a chamada no log do GCP", async () => {
  const writeText = vi.fn().mockResolvedValue(undefined);
  Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
  const id = "40b45c47-5033-44e1-8c83-5f7a688ef4ad";
  const predicao = {
    id,
    probabilidades: { mandante: 0.55, empate: 0.25, visitante: 0.2 },
    modelo: "boosted_tree_epl",
    versao: "3",
    feita_em: "2026-10-03T12:00:00Z",
  };
  respostas({ [JOGO]: { ...DETALHE, partida: { ...PARTIDA, predicao } } });
  abrir();
  expect(await screen.findByText(id)).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Copiar" }));
  expect(writeText).toHaveBeenCalledWith(id);
  expect(await screen.findByRole("button", { name: "Copiado" })).toBeInTheDocument();
});

it("sem permissão para copiar, pede para selecionar o id", async () => {
  const writeText = vi.fn().mockRejectedValue(new Error("NotAllowedError"));
  Object.defineProperty(navigator, "clipboard", { value: { writeText }, configurable: true });
  const predicao = {
    id: "40b45c47-5033-44e1-8c83-5f7a688ef4ad",
    probabilidades: { mandante: 0.55, empate: 0.25, visitante: 0.2 },
    modelo: "boosted_tree_epl",
    versao: "3",
    feita_em: "2026-10-03T12:00:00Z",
  };
  respostas({ [JOGO]: { ...DETALHE, partida: { ...PARTIDA, predicao } } });
  abrir();
  await userEvent.click(await screen.findByRole("button", { name: "Copiar" }));
  expect(await screen.findByRole("button", { name: "Selecione e copie" })).toBeInTheDocument();
});

it("diz que o jogo não existe quando a API responde 404", async () => {
  server.use(naoEncontrado(JOGO, "jogo não encontrado"));
  abrir();
  expect(await screen.findByText(/Não encontramos o jogo/)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Voltar ao início" })).toHaveAttribute("href", "/");
  expect(screen.queryByText(/A API não respondeu/)).not.toBeInTheDocument();
});

it("avisa da falha da API e tenta de novo", async () => {
  let falhar = true;
  server.use(
    http.get(JOGO, () =>
      falhar ? HttpResponse.json({ detail: "erro" }, { status: 500 }) : HttpResponse.json(DETALHE),
    ),
  );
  abrir();
  expect(await screen.findByText("Não deu para carregar o jogo")).toBeInTheDocument();
  falhar = false;
  await userEvent.click(screen.getByRole("button", { name: "Tentar de novo" }));
  expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent("Arsenal");
});

it("avisa da falha quando a API está fora do ar", async () => {
  server.use(http.get(JOGO, () => HttpResponse.error()));
  abrir();
  expect(await screen.findByText("Não deu para carregar o jogo")).toBeInTheDocument();
});

it("mostra o jogo ao vivo com o placar parcial", async () => {
  respostas({
    [JOGO]: {
      ...DETALHE,
      partida: { ...PARTIDA, status: "ao_vivo", placar: { mandante: 1, visitante: 0 } },
    },
  });
  abrir();
  expect(
    await screen.findByRole("heading", { level: 1, name: "Arsenal 1 – 0 Leeds United" }),
  ).toBeInTheDocument();
  expect(screen.getByText("Ao vivo")).toBeInTheDocument();
});
