import { render, screen } from "@testing-library/react";
import { Alert } from "./Alert";
import { Notice } from "./Notice";
import { StatusChip } from "./StatusChip";

it("o aviso de erro é anunciado e traz o que falhou e o que fazer", () => {
  render(
    <Alert title="Não deu para carregar as partidas" action={<button>Tentar de novo</button>}>
      A API não respondeu.
    </Alert>,
  );
  const alert = screen.getByRole("alert");
  expect(alert).toHaveTextContent("Não deu para carregar as partidas");
  expect(alert).toHaveTextContent("A API não respondeu.");
  expect(alert).toHaveClass("bg-danger-wash");
  expect(screen.getByRole("button", { name: "Tentar de novo" })).toBeInTheDocument();
});

it("a nota de regra é oliva, não vermelha", () => {
  render(<Notice title="Só antes do apito">A predição usa dados anteriores.</Notice>);
  const note = screen.getByRole("note");
  expect(note).toHaveTextContent("Só antes do apito: A predição usa dados anteriores.");
  expect(note).toHaveClass("bg-accent-wash");
  expect(note).not.toHaveClass("bg-danger-wash");
});

it("o chip de erro usa o vermelho e o ponto ao vivo fica fora do leitor de tela", () => {
  const { container } = render(
    <>
      <StatusChip tone="danger">Falhou</StatusChip>
      <StatusChip tone="solid" dot>
        Ao vivo
      </StatusChip>
    </>,
  );
  expect(screen.getByText("Falhou")).toHaveClass("text-danger-ink");
  expect(screen.getByText("Ao vivo").querySelector("[aria-hidden]")).not.toBeNull();
  expect(container).not.toHaveTextContent("•");
});
