import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { ARSENAL, comConta, renderizar } from "@/test/futebol";
import { server } from "@/test/server";
import { BotaoMeuTime } from "./botao-meu-time";

const ROTA = "http://localhost/api/conta/time-do-coracao";

it("o visitante é levado ao login", async () => {
  comConta();
  renderizar(<BotaoMeuTime time={ARSENAL} />);
  expect(await screen.findByRole("link", { name: "Entre para escolher seu time" })).toHaveAttribute(
    "href",
    "/api/auth/login",
  );
});

it("quem está logado escolhe o time, e o botão passa a dizer que é o seu", async () => {
  let escolhido: unknown = null;
  comConta(null);
  server.use(
    http.put(ROTA, async ({ request }) => {
      escolhido = await request.json();
      comConta(ARSENAL);
      return HttpResponse.json(ARSENAL);
    }),
  );
  renderizar(<BotaoMeuTime time={ARSENAL} />);
  await userEvent.click(await screen.findByRole("button", { name: "Definir como meu time" }));
  expect(await screen.findByText("Seu time")).toBeInTheDocument();
  expect(escolhido).toEqual({ time_id: "arsenal" });
});

it("deixar de ser o time apaga a escolha", async () => {
  let apagou = false;
  comConta(ARSENAL);
  server.use(
    http.delete(ROTA, () => {
      apagou = true;
      comConta(null);
      return new HttpResponse(null, { status: 204 });
    }),
  );
  renderizar(<BotaoMeuTime time={ARSENAL} />);
  await userEvent.click(await screen.findByRole("button", { name: "Deixar de ser meu time" }));
  expect(await screen.findByRole("button", { name: "Definir como meu time" })).toBeInTheDocument();
  expect(apagou).toBe(true);
});
