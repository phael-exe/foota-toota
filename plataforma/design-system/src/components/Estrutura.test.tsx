import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { AnchorHTMLAttributes } from "react";
import { DataTable } from "./DataTable";
import { IconButton } from "./IconButton";
import { InfoList } from "./InfoList";
import { PageHeader } from "./PageHeader";
import { Select } from "./Select";
import { Sidebar } from "./Sidebar";
import { Tag } from "./Tag";

const GRUPOS = [
  { items: [{ label: "Início", href: "/", icon: "grid" as const }] },
  {
    label: "Futebol",
    items: [
      { label: "Ligas", href: "/ligas", icon: "table" as const, active: true },
      { label: "Times", href: "/times", badge: 2 },
    ],
  },
];

it("a navegação marca a página atual e usa o link que a tela mandar", () => {
  function Link(props: AnchorHTMLAttributes<HTMLAnchorElement>) {
    return <a data-link="next" {...props} />;
  }
  render(<Sidebar groups={GRUPOS} linkAs={Link} user={{ name: "Visitante", role: "Entrar" }} />);
  const nav = screen.getByRole("navigation", { name: "Navegação principal" });
  const ligas = within(nav).getByRole("link", { name: "Ligas" });
  expect(ligas).toHaveAttribute("aria-current", "page");
  expect(ligas).toHaveAttribute("data-link", "next");
  expect(within(nav).getByRole("link", { name: "Início" })).not.toHaveAttribute("aria-current");
  expect(within(nav).getByRole("link", { name: /^Times/ })).toHaveAttribute("href", "/times");
  expect(nav).toHaveTextContent("Visitante");
});

it("a navegação recolhida mostra só os ícones, com o nome para o leitor e para a dica", () => {
  render(<Sidebar groups={GRUPOS} collapsed user={{ name: "Visitante", role: "Sem conta" }} />);
  const nav = screen.getByRole("navigation", { name: "Navegação principal" });
  const ligas = within(nav).getByRole("link", { name: "Ligas" });
  expect(ligas).toHaveAttribute("title", "Ligas");
  expect(within(ligas).getByText("Ligas")).toHaveClass("sr-only");
  expect(within(nav).queryByText("Futebol")).not.toBeInTheDocument();
  expect(within(nav).queryByText("2")).not.toBeInTheDocument();
});

it("o topo da página mostra a trilha, o título e as ações", () => {
  render(
    <PageHeader
      breadcrumb={["Premier League", "Rodada 3"]}
      date="Sáb, 06/09/2026"
      title="Arsenal 2 – 1 Chelsea"
      subtitle="Rodada 3"
      actions={<button>Perguntar</button>}
    />,
  );
  expect(screen.getByRole("navigation", { name: "Trilha" })).toHaveTextContent(
    "Premier League/Rodada 3",
  );
  expect(screen.getByRole("heading", { level: 1, name: "Arsenal 2 – 1 Chelsea" })).toBeVisible();
  expect(screen.getByRole("button", { name: "Perguntar" })).toBeInTheDocument();
});

it("o botão de ícone tem nome", () => {
  render(<IconButton icon="logout" label="Sair" />);
  expect(screen.getByRole("button", { name: "Sair" })).toHaveAttribute("type", "button");
});

it("a lista de informação reparte os itens em colunas", () => {
  render(
    <InfoList
      title="Sobre a partida"
      columns={2}
      items={[
        { label: "Estádio", value: "Emirates Stadium" },
        { label: "Rodada", value: "8" },
      ]}
    />,
  );
  const lista = screen.getByRole("heading", { name: "Sobre a partida" }).nextElementSibling;
  expect(lista).toHaveStyle({ gridTemplateColumns: "repeat(2, minmax(0, 1fr))" });
  expect(screen.getByText("Estádio").tagName).toBe("DT");
});

it("a tabela tem nome e destaca a linha pedida", () => {
  render(
    <DataTable
      caption="Ligas"
      columns={[
        { key: "liga", label: "Liga" },
        { key: "jogos", label: "Jogos", align: "right" },
      ]}
      rows={[
        { liga: "Brasileirão", jogos: 380, _highlight: true },
        { liga: "La Liga", jogos: 380 },
      ]}
    />,
  );
  expect(screen.getByRole("region", { name: "Ligas" })).toHaveAttribute("tabindex", "0");
  const [, primeira, segunda] = screen.getAllByRole("row");
  expect(primeira).toHaveClass("[&>td]:bg-accent-wash");
  expect(segunda).not.toHaveClass("[&>td]:bg-accent-wash");
  expect(screen.getByRole("columnheader", { name: "Jogos" })).toHaveClass("text-right");
});

it("a tag de destaque usa o limão", () => {
  render(<Tag tone="accent">Clássico</Tag>);
  expect(screen.getByText("Clássico")).toHaveClass("text-accent-ink");
});

it("o botão de ícone com endereço é um link, com o mesmo nome acessível", () => {
  render(<IconButton icon="user" label="Entrar com Google" href="/api/auth/login" />);
  const link = screen.getByRole("link", { name: "Entrar com Google" });
  expect(link).toHaveAttribute("href", "/api/auth/login");
  expect(link).toHaveAttribute("title", "Entrar com Google");
});

it("o rodapé da navegação mostra o time do coração ao lado do nome", () => {
  render(
    <Sidebar
      groups={GRUPOS}
      user={{ name: "Torcedor", team: { name: "Flamengo", code: "FLA" } }}
    />,
  );
  expect(screen.getByRole("img", { name: "Flamengo" })).toHaveTextContent("FLA");
});

it("o seletor é o select nativo, com nome e as opções", async () => {
  const mudou = vi.fn();
  render(
    <Select
      label="Temporada"
      value="2026"
      onChange={(e) => mudou(e.target.value)}
      options={[
        { value: "2026", label: "2026/27" },
        { value: "2025", label: "2025/26" },
      ]}
    />,
  );
  const seletor = screen.getByRole("combobox", { name: "Temporada" });
  expect(seletor).toHaveValue("2026");
  await userEvent.selectOptions(seletor, "2025");
  expect(mudou).toHaveBeenCalledWith("2025");
});
