import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import {
  API,
  ARSENAL,
  CLASSIFICACAO,
  comConta,
  EPL,
  LEEDS,
  renderizar,
  respostas,
  TIME,
} from "@/test/futebol";
import { server } from "@/test/server";
import { TelaMeuTime } from "./meu-time";

const TIMES_DA_EPL = [
  { ...LEEDS, liga_id: "epl", pais: "Inglaterra" },
  { ...ARSENAL, liga_id: "epl", pais: "Inglaterra" },
];

it("o visitante é convidado a entrar", async () => {
  comConta();
  renderizar(<TelaMeuTime />);
  expect(await screen.findByText(/Entre para escolher seu time/)).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Entrar com Google" })).toHaveAttribute(
    "href",
    "/api/auth/login",
  );
});

it("sem time, escolhe a liga e o time nos seletores", async () => {
  let escolhido: unknown = null;
  comConta(null);
  respostas({ [`${API}/ligas`]: [EPL], [`${API}/ligas/epl/times`]: TIMES_DA_EPL });
  server.use(
    http.put("http://localhost/api/conta/time-do-coracao", async ({ request }) => {
      escolhido = await request.json();
      return HttpResponse.json(LEEDS);
    }),
  );
  renderizar(<TelaMeuTime />);
  const time = await screen.findByRole("combobox", { name: "Time" });
  // Em ordem alfabética: o Arsenal vem primeiro.
  expect(await within(time).findAllByRole("option")).toHaveLength(2);
  expect(time).toHaveValue("arsenal");
  await userEvent.selectOptions(time, "leeds-united");
  await userEvent.click(screen.getByRole("button", { name: "Escolher" }));
  expect(escolhido).toEqual({ time_id: "leeds-united" });
});

it("com time, mostra o painel com a linha dele em destaque na tabela", async () => {
  comConta(ARSENAL);
  respostas({
    [`${API}/times/arsenal`]: TIME,
    [`${API}/ligas/epl/classificacao`]: CLASSIFICACAO,
    [`${API}/times/arsenal/noticias`]: [],
  });
  renderizar(<TelaMeuTime />);
  expect(await screen.findByRole("heading", { level: 1, name: "Arsenal" })).toBeInTheDocument();
  const tabela = await screen.findByRole("table");
  const linhaDoArsenal = within(tabela)
    .getByRole("link", { name: /Arsenal/ })
    .closest("tr");
  expect(linhaDoArsenal?.className).toMatch(/accent/);
  expect(screen.getByRole("button", { name: "Trocar time" })).toBeInTheDocument();
});
