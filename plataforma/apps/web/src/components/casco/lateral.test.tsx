import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { server } from "@/test/server";
import { Lateral } from "./lateral";

vi.mock("next/navigation", () => ({ usePathname: () => "/predicoes" }));
// O import estático da imagem é um objeto no Next e uma URL no Vitest: aqui basta o texto alternativo.
vi.mock("next/image", () => ({
  default: ({ alt }: { alt: string }) => <span role="img" aria-label={alt} />,
}));

beforeEach(() => {
  window.localStorage.clear();
  server.use(
    http.get("http://localhost/api/auth/me", () =>
      HttpResponse.json({ detail: "Não autenticado" }, { status: 401 }),
    ),
  );
});

function abrir() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <Lateral />
    </QueryClientProvider>,
  );
  return screen.getByRole("navigation", { name: "Navegação principal" });
}

it("tem o item Predições, marcado na página de predições", () => {
  const nav = abrir();
  expect(within(nav).getByRole("link", { name: "Predições" })).toHaveAttribute(
    "aria-current",
    "page",
  );
});

it("recolhe e expande, e lembra a escolha", async () => {
  const nav = abrir();
  await userEvent.click(screen.getByRole("button", { name: "Recolher o menu" }));
  expect(within(nav).getByText("Ligas")).toHaveClass("sr-only");
  expect(window.localStorage.getItem("ssh:lateral-recolhida")).toBe("1");
  // Recolhida, o entrar vira um botão de ícone, com o mesmo nome.
  expect(await screen.findByRole("link", { name: "Entrar com Google" })).toHaveAttribute(
    "href",
    "/api/auth/login",
  );

  const expandir = screen.getByRole("button", { name: "Expandir o menu" });
  expect(expandir).toHaveAttribute("aria-expanded", "false");
  await userEvent.click(expandir);
  expect(within(nav).getByText("Ligas")).not.toHaveClass("sr-only");
  expect(window.localStorage.getItem("ssh:lateral-recolhida")).toBe("0");
});

it("abre recolhida quando a escolha guardada é essa", () => {
  window.localStorage.setItem("ssh:lateral-recolhida", "1");
  abrir();
  expect(screen.getByRole("button", { name: "Expandir o menu" })).toBeInTheDocument();
});
