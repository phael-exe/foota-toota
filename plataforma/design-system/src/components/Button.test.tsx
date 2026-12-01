import { render, screen } from "@testing-library/react";
import { Button } from "./Button";

it("é um botão que não envia formulário por padrão", () => {
  render(<Button>Ver partida</Button>);
  expect(screen.getByRole("button", { name: "Ver partida" })).toHaveAttribute("type", "button");
});

it("com href vira link e não leva as props de estilo para o DOM", () => {
  render(
    <Button href="/api/auth/login" variant="secondary" size="sm">
      Entrar com Google
    </Button>,
  );
  const link = screen.getByRole("link", { name: "Entrar com Google" });
  expect(link).toHaveAttribute("href", "/api/auth/login");
  expect(link).not.toHaveAttribute("variant");
  expect(link).not.toHaveAttribute("size");
});

it("o primário é o limão e o pequeno é o retângulo de cantos 8px", () => {
  render(<Button size="sm">Salvar</Button>);
  const button = screen.getByRole("button");
  expect(button).toHaveClass("bg-accent", "text-on-accent", "rounded-sm");
});

it("desabilitado não aceita clique", () => {
  render(<Button disabled>Sair</Button>);
  expect(screen.getByRole("button", { name: "Sair" })).toBeDisabled();
});
