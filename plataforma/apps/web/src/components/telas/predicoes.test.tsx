import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { esquecerLigaSalva } from "@/lib/liga-das-predicoes";
import { API, EPL, PARTIDA, renderizar, respostas, VERSAO } from "@/test/futebol";
import { server } from "@/test/server";
import { TelaPredicoes } from "./predicoes";

beforeEach(() => {
  esquecerLigaSalva();
  window.history.replaceState(null, "", "/predicoes");
});

const predicao = {
  probabilidades: { mandante: 0.55, empate: 0.25, visitante: 0.2 },
  modelo: "boosted_tree_epl",
  versao: "3",
  feita_em: "2026-10-19T12:31:36Z",
};
const AGENDADA = { ...PARTIDA, status: "agendada", placar: null, intervalo: null, predicao };

it("lista as predições por liga, com os times e o jogo como links", async () => {
  respostas({
    [`${API}/versao`]: VERSAO,
    [`${API}/ligas`]: [EPL],
    [`${API}/jogos`]: [
      AGENDADA,
      { ...AGENDADA, id: "epl/2026-10-05/sem-x-predicao", predicao: null },
    ],
  });
  renderizar(<TelaPredicoes />);
  const secao = await screen.findByRole("region", { name: "Premier League" });
  expect(within(secao).getByRole("link", { name: /Arsenal/ })).toHaveAttribute(
    "href",
    "/times/arsenal",
  );
  expect(within(secao).getByRole("link", { name: /Leeds United/ })).toHaveAttribute(
    "href",
    "/times/leeds-united",
  );
  const jogos = within(secao).getAllByRole("link", { name: "Ver partida" });
  expect(jogos).toHaveLength(1);
  expect(jogos[0]).toHaveAttribute("href", `/jogos/${PARTIDA.id}`);
  expect(screen.getByRole("note")).toHaveTextContent(/Do modelo do time de dados/);
  expect(screen.queryByText(/[Ss]imulad/)).not.toBeInTheDocument();
});

it("avisa quando não há jogo com predição", async () => {
  respostas({ [`${API}/versao`]: VERSAO, [`${API}/ligas`]: [EPL], [`${API}/jogos`]: [] });
  renderizar(<TelaPredicoes />);
  expect(await screen.findByText("Nenhum jogo agendado com predição.")).toBeInTheDocument();
});

const BRASILEIRAO = { ...EPL, id: "brasileirao", nome: "Brasileirão" };
const JOGO_DO_BRASIL = {
  ...AGENDADA,
  id: "brasileirao/2026-10-05/flamengo-x-palmeiras",
  liga_id: "brasileirao",
};

/** A API com duas ligas, que responde ao filtro `liga` como a de verdade; guarda o que foi pedido. */
function comDuasLigas() {
  const pedidos: string[] = [];
  respostas({ [`${API}/versao`]: VERSAO, [`${API}/ligas`]: [EPL, BRASILEIRAO] });
  server.use(
    http.get(`${API}/jogos`, ({ request }) => {
      const liga = new URL(request.url).searchParams.get("liga");
      pedidos.push(liga ?? "");
      return HttpResponse.json(
        [AGENDADA, JOGO_DO_BRASIL].filter((p) => !liga || p.liga_id === liga),
      );
    }),
  );
  return pedidos;
}

it("o seletor filtra por liga, pede só ela à API e põe a escolha no endereço", async () => {
  const pedidos = comDuasLigas();
  renderizar(<TelaPredicoes />);
  expect(await screen.findByRole("region", { name: "Premier League" })).toBeInTheDocument();
  expect(screen.getByRole("region", { name: "Brasileirão" })).toBeInTheDocument();

  await userEvent.selectOptions(screen.getByRole("combobox", { name: "Liga" }), "Brasileirão");
  expect(await screen.findByRole("region", { name: "Brasileirão" })).toBeInTheDocument();
  expect(screen.queryByRole("region", { name: "Premier League" })).not.toBeInTheDocument();
  expect(pedidos.at(-1)).toBe("brasileirao");
  expect(window.location.search).toBe("?liga=brasileirao");

  await userEvent.selectOptions(screen.getByRole("combobox", { name: "Liga" }), "Todas as ligas");
  expect(await screen.findByRole("region", { name: "Premier League" })).toBeInTheDocument();
  expect(screen.getByRole("region", { name: "Brasileirão" })).toBeInTheDocument();
  expect(window.location.search).toBe("");
});

it("a liga do endereço já abre filtrada, sem pedir as outras", async () => {
  const pedidos = comDuasLigas();
  renderizar(<TelaPredicoes liga="brasileirao" />);
  expect(await screen.findByRole("region", { name: "Brasileirão" })).toBeInTheDocument();
  expect(screen.queryByRole("region", { name: "Premier League" })).not.toBeInTheDocument();
  expect(screen.getByRole("combobox", { name: "Liga" })).toHaveValue("brasileirao");
  expect(pedidos).toEqual(["brasileirao"]);
});

it("a última liga escolhida abre filtrada na próxima visita, e 'todas' também é lembrada", async () => {
  comDuasLigas();
  const primeira = renderizar(<TelaPredicoes />);
  await userEvent.selectOptions(
    await screen.findByRole("combobox", { name: "Liga" }),
    "Brasileirão",
  );
  primeira.unmount();

  const segunda = renderizar(<TelaPredicoes />);
  expect(await screen.findByRole("region", { name: "Brasileirão" })).toBeInTheDocument();
  expect(screen.queryByRole("region", { name: "Premier League" })).not.toBeInTheDocument();
  await userEvent.selectOptions(screen.getByRole("combobox", { name: "Liga" }), "Todas as ligas");
  segunda.unmount();

  renderizar(<TelaPredicoes />);
  expect(await screen.findByRole("region", { name: "Premier League" })).toBeInTheDocument();
  expect(screen.getByRole("region", { name: "Brasileirão" })).toBeInTheDocument();
});

it("a liga sem modelo fica fora do seletor, e no endereço vale como todas", async () => {
  const pedidos = comDuasLigas();
  const semModelo = {
    ...EPL,
    id: "la_liga",
    nome: "La Liga",
    cobertura: { ...EPL.cobertura, predicoes: false },
  };
  respostas({ [`${API}/ligas`]: [EPL, BRASILEIRAO, semModelo] });
  renderizar(<TelaPredicoes liga="la_liga" />);
  const seletor = await screen.findByRole("combobox", { name: "Liga" });
  expect(within(seletor).queryByRole("option", { name: "La Liga" })).not.toBeInTheDocument();
  expect(within(seletor).getByRole("option", { name: "Brasileirão" })).toBeInTheDocument();
  expect(seletor).toHaveValue("");
  expect(pedidos).toEqual([""]);
});

it("uma liga que a API não conhece vale como todas as ligas", async () => {
  const pedidos = comDuasLigas();
  renderizar(<TelaPredicoes liga="liga-que-nao-existe" />);
  expect(await screen.findByRole("region", { name: "Premier League" })).toBeInTheDocument();
  expect(screen.getByRole("combobox", { name: "Liga" })).toHaveValue("");
  expect(pedidos).toEqual([""]);
});

it("com a lista de ligas fora do ar, a liga guardada não prende a tela no carregando", async () => {
  respostas({ [`${API}/versao`]: VERSAO, [`${API}/jogos`]: [AGENDADA] });
  server.use(http.get(`${API}/ligas`, () => HttpResponse.json({}, { status: 500 })));
  renderizar(<TelaPredicoes liga="brasileirao" />);
  // Sem a lista, a seção fica com o id da liga, e o filtro some.
  expect(await screen.findByRole("region", { name: "epl" })).toBeInTheDocument();
  expect(screen.queryByText(/Carregando as predições/)).not.toBeInTheDocument();
});

it("filtrada numa liga sem jogos com predição, avisa que não há nesta liga", async () => {
  respostas({
    [`${API}/versao`]: VERSAO,
    [`${API}/ligas`]: [EPL, BRASILEIRAO],
    [`${API}/jogos`]: [],
  });
  renderizar(<TelaPredicoes liga="brasileirao" />);
  expect(
    await screen.findByText("Nenhum jogo agendado com predição nesta liga."),
  ).toBeInTheDocument();
});
