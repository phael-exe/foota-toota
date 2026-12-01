import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ARSENAL, comConta } from "@/test/futebol";
import { CabecalhoDoCelular } from "./cabecalho-do-celular";

vi.mock("next/navigation", () => ({ usePathname: () => "/" }));
vi.mock("next/image", () => ({
  default: ({ alt }: { alt: string }) => <span role="img" aria-label={alt} />,
}));

function abrir() {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <CabecalhoDoCelular />
    </QueryClientProvider>,
  );
}

it("o visitante abre a conta e encontra o entrar", async () => {
  comConta();
  abrir();
  const conta = screen.getByRole("button", { name: "Conta" });
  expect(conta).toHaveAttribute("aria-expanded", "false");
  await userEvent.click(conta);
  expect(conta).toHaveAttribute("aria-expanded", "true");
  expect(await screen.findByRole("link", { name: "Entrar com Google" })).toHaveAttribute(
    "href",
    "/api/auth/login",
  );
});

it("quem tem time vê o time, o atalho para ele e o sair; Esc fecha", async () => {
  comConta(ARSENAL);
  abrir();
  const conta = await screen.findByRole("button", { name: "Conta de Torcedor" });
  await userEvent.click(conta);
  expect(screen.getByText("Torce para o Arsenal")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Meu time" })).toHaveAttribute("href", "/meu-time");
  expect(screen.getByRole("button", { name: "Sair" })).toBeInTheDocument();
  await userEvent.keyboard("{Escape}");
  expect(screen.queryByRole("link", { name: "Meu time" })).not.toBeInTheDocument();
});
