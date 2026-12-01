import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { ARSENAL, comConta } from "@/test/futebol";
import { server } from "@/test/server";
import { NavegacaoLateral } from "./navegacao-lateral";

const ME = "http://localhost/api/auth/me";

vi.mock("next/navigation", () => ({ usePathname: () => "/ligas/epl" }));

function renderizar() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <NavegacaoLateral />
    </QueryClientProvider>,
  );
}

it("marca a seção da página atual", async () => {
  server.use(http.get(ME, () => HttpResponse.json({ detail: "Não autenticado" }, { status: 401 })));
  renderizar();
  expect(await screen.findByRole("link", { name: "Ligas" })).toHaveAttribute(
    "aria-current",
    "page",
  );
  expect(screen.getByRole("link", { name: "Início" })).not.toHaveAttribute("aria-current");
});

it("mostra o botão de entrar para quem não está logado", async () => {
  server.use(http.get(ME, () => HttpResponse.json({ detail: "Não autenticado" }, { status: 401 })));
  renderizar();
  const link = await screen.findByRole("link", { name: "Entrar com Google" });
  expect(link).toHaveAttribute("href", "/api/auth/login");
});

it("mostra o nome de quem está logado e sai", async () => {
  let logado = true;
  server.use(
    http.get(ME, () =>
      logado
        ? HttpResponse.json({
            id: "0199a1b2-0000-7000-8000-000000000001",
            email: "torcedor@example.com",
            name: "Torcedor",
            picture_url: null,
          })
        : HttpResponse.json({ detail: "Não autenticado" }, { status: 401 }),
    ),
    http.post("http://localhost/api/auth/logout", () => {
      logado = false;
      return new HttpResponse(null, { status: 204 });
    }),
  );
  renderizar();
  expect(await screen.findByText("Torcedor")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Sair" }));
  expect(await screen.findByRole("link", { name: "Entrar com Google" })).toBeInTheDocument();
});

it("com time do coração, mostra o selo ao lado do nome e o item Meu time", async () => {
  comConta(ARSENAL);
  renderizar();
  expect(await screen.findByText("Torce para o Arsenal")).toBeInTheDocument();
  expect(screen.getByRole("img", { name: "Arsenal" })).toHaveTextContent("ARS");
  expect(screen.getByRole("link", { name: "Meu time" })).toHaveAttribute("href", "/meu-time");
});

it("o visitante não vê o item Meu time", async () => {
  comConta();
  renderizar();
  await screen.findByRole("link", { name: "Entrar com Google" });
  expect(screen.queryByRole("link", { name: "Meu time" })).not.toBeInTheDocument();
});
