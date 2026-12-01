import { render, screen } from "@testing-library/react";
import { Avatar } from "./Avatar";
import { TeamBadge } from "./TeamBadge";

it("o avatar mostra as iniciais sem foto e a foto quando há uma", () => {
  const { rerender } = render(<Avatar name="Wagner Vic" />);
  expect(screen.getByRole("img", { name: "Wagner Vic" })).toHaveTextContent("WV");
  rerender(<Avatar name="Wagner Vic" src="https://exemplo.test/foto.png" />);
  const avatar = screen.getByRole("img", { name: "Wagner Vic" });
  expect(avatar.querySelector("img")).toHaveAttribute("src", "https://exemplo.test/foto.png");
});

it("o selo do clube usa a cor do clube e a sigla, com o nome acessível", () => {
  render(<TeamBadge name="Arsenal" code="ARS" color="rgb(239, 1, 7)" />);
  const badge = screen.getByRole("img", { name: "Arsenal" });
  expect(badge).toHaveTextContent("ARS");
  expect(badge).toHaveStyle({ background: "rgb(239, 1, 7)" });
});

it("sem sigla, o selo usa as iniciais; com showName, o nome aparece e o selo sai do leitor de tela", () => {
  const { container } = render(<TeamBadge name="Aston Villa" showName />);
  expect(screen.getByText("Aston Villa")).toBeInTheDocument();
  expect(screen.queryByRole("img")).toBeNull();
  expect(container.querySelector("[aria-hidden]")).toHaveTextContent("AV");
});

it("a sigla fica legível: branca no vermelho, preta no azul claro, no tom do tema sem cor", () => {
  render(
    <>
      <TeamBadge name="Arsenal" code="ARS" color="#c8102e" />
      <TeamBadge name="Manchester City" code="MCI" color="#5b9bd5" />
      <TeamBadge name="Brentford" code="BRE" />
    </>,
  );
  expect(screen.getByRole("img", { name: "Arsenal" })).toHaveClass("text-on-team");
  expect(screen.getByRole("img", { name: "Manchester City" })).toHaveClass("text-on-team-dark");
  expect(screen.getByRole("img", { name: "Brentford" })).toHaveClass("text-ink");
});

it("o avatar decorativo sai do leitor de tela e iniciais vazias caem nas do nome", () => {
  const { container } = render(<Avatar name="Wagner Vic" initials="" decorative />);
  expect(screen.queryByRole("img")).toBeNull();
  expect(container.firstElementChild).toHaveTextContent("WV");
});

it("o escudo genérico também tem o nome do clube", () => {
  render(<TeamBadge name="Chelsea" code="CHE" shape="shield" />);
  expect(screen.getByRole("img", { name: "Chelsea" }).tagName).toBe("svg");
});

it("com escudo, a imagem ocupa o lugar do selo, no mesmo tamanho", () => {
  const crest = "https://crests.football-data.org/57.png";
  const { rerender } = render(<TeamBadge name="Arsenal" code="ARS" crest={crest} size={48} />);
  const escudo = screen.getByRole("img", { name: "Arsenal" });
  expect(escudo).toHaveAttribute("src", crest);
  expect(escudo).toHaveAttribute("width", "48");
  expect(escudo).toHaveAttribute("height", "48");
  expect(screen.queryByText("ARS")).not.toBeInTheDocument();
  // O escudo genérico é mais alto: a caixa acompanha.
  rerender(<TeamBadge name="Arsenal" crest={crest} size={72} shape="shield" decorative />);
  expect(document.querySelector("img")).toHaveAttribute("height", "82");
  expect(document.querySelector("img")).toHaveAttribute("alt", "");
});

it("sem escudo, continua o selo com a sigla", () => {
  render(<TeamBadge name="Celtic" code="CEL" crest={null} />);
  expect(screen.getByRole("img", { name: "Celtic" })).toHaveTextContent("CEL");
});
