import { screen } from "@testing-library/react";
import { API, EPL, PARTIDA, renderizar, respostas, VERSAO } from "@/test/futebol";
import { TelaPartidas } from "./partidas";

const CHAMPIONSHIP = { ...EPL, id: "championship", nome: "Championship" };

it("mostra as ligas do dia na ordem das ligas, não na do primeiro jogo", async () => {
  // A Championship joga mais cedo, mas vem depois da Premier League na lista de ligas.
  const cedo = {
    ...PARTIDA,
    id: "championship/2026-10-04/a-x-b",
    liga_id: "championship",
    inicio: "2026-10-04T11:30:00Z",
  };
  respostas({
    [`${API}/versao`]: VERSAO,
    [`${API}/ligas`]: [EPL, CHAMPIONSHIP],
    [`${API}/cartoes`]: [
      { partida: cedo, forma_mandante: [], forma_visitante: [] },
      { partida: PARTIDA, forma_mandante: [], forma_visitante: [] },
    ],
  });
  renderizar(<TelaPartidas dia="2026-10-04" />);
  await screen.findByRole("heading", { name: "Championship" });
  const titulos = screen
    .getAllByRole("heading", { level: 2 })
    .map((h) => h.textContent)
    .filter((t) => t === "Premier League" || t === "Championship");
  expect(titulos).toEqual(["Premier League", "Championship"]);
});
