import { screen } from "@testing-library/react";
import {
  API,
  CLASSIFICACAO,
  EPL,
  naoEncontrado,
  renderizar,
  respostas,
  TIME,
} from "@/test/futebol";
import { server } from "@/test/server";
import { TelaTime } from "./time";

it("mostra o time, o desempenho e o nome na aba", async () => {
  respostas({
    [`${API}/times/arsenal`]: TIME,
    [`${API}/ligas/epl`]: EPL,
    [`${API}/ligas/epl/classificacao`]: CLASSIFICACAO,
    [`${API}/noticias`]: [],
  });
  renderizar(<TelaTime timeId="arsenal" />);
  expect(await screen.findByRole("heading", { level: 1, name: "Arsenal" })).toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "Em casa e fora, 2026/27" })).toBeInTheDocument();
  expect(document.title).toBe("Arsenal · Smart Soccer Hub");
});

it("diz que o time não existe quando a API responde 404", async () => {
  server.use(naoEncontrado(`${API}/times/ninguem`, "time não encontrado"));
  respostas({ [`${API}/noticias`]: [] });
  renderizar(<TelaTime timeId="ninguem" />);
  expect(await screen.findByText(/Não encontramos o time/)).toBeInTheDocument();
});
