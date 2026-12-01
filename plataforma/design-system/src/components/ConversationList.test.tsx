import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ConversationList } from "./ConversationList";

const ITENS = [
  { id: "c1", title: "Quem lidera o Brasileirão?", subtitle: "hoje, 14:32 · 6 mensagens" },
  { id: "c2", title: "Como o Flamengo foi?", subtitle: "ontem, 20:10 · 2 mensagens" },
];

function lista(props: Partial<Parameters<typeof ConversationList>[0]> = {}) {
  const aoAbrir = vi.fn();
  const aoApagar = vi.fn();
  const aoApagarTodas = vi.fn();
  render(
    <ConversationList
      items={ITENS}
      onSelect={aoAbrir}
      onDelete={aoApagar}
      onDeleteAll={aoApagarTodas}
      {...props}
    />,
  );
  return { aoAbrir, aoApagar, aoApagarTodas };
}

it("mostra o título e a data de cada conversa, numa navegação com nome", () => {
  lista();
  const nav = screen.getByRole("navigation", { name: "Conversas" });
  expect(within(nav).getByText("Quem lidera o Brasileirão?")).toBeInTheDocument();
  expect(within(nav).getByText("hoje, 14:32 · 6 mensagens")).toBeInTheDocument();
  expect(within(nav).getAllByRole("listitem")).toHaveLength(2);
});

it("a conversa aberta fica em oliva, com o fio limão, e diz ao leitor de tela", () => {
  lista({ activeId: "c2" });
  const aberta = screen.getByRole("button", { name: /^Como o Flamengo foi\?/ });
  expect(aberta).toHaveAttribute("aria-current", "true");
  expect(aberta.closest("li")).toHaveClass("bg-accent-wash");
  expect(screen.getByText("Como o Flamengo foi?")).toHaveClass("text-accent-ink");
  const outra = screen.getByRole("button", { name: /^Quem lidera/ });
  expect(outra).not.toHaveAttribute("aria-current");
  expect(outra.closest("li")).not.toHaveClass("bg-accent-wash");
});

it("clicar na conversa a abre", async () => {
  const { aoAbrir } = lista();
  await userEvent.click(screen.getByRole("button", { name: /^Quem lidera/ }));
  expect(aoAbrir).toHaveBeenCalledExactlyOnceWith("c1");
});

it("o botão de apagar tem o nome da conversa e apaga só ela", async () => {
  const { aoApagar, aoAbrir } = lista();
  await userEvent.click(
    screen.getByRole("button", { name: "Apagar a conversa: Como o Flamengo foi?" }),
  );
  expect(aoApagar).toHaveBeenCalledExactlyOnceWith("c2");
  expect(aoAbrir).not.toHaveBeenCalled();
});

it("sem conversas, mostra o aviso e nenhum apagar", () => {
  lista({ items: [] });
  expect(screen.getByText("Nenhuma conversa ainda.")).toBeInTheDocument();
  expect(screen.queryByRole("list")).not.toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Apagar todas" })).not.toBeInTheDocument();
});

it("apagar todas pede a confirmação antes e pode ser cancelado", async () => {
  const { aoApagarTodas } = lista();
  await userEvent.click(screen.getByRole("button", { name: "Apagar todas" }));
  // Só abre a confirmação: nada foi apagado ainda.
  expect(aoApagarTodas).not.toHaveBeenCalled();
  const confirmacao = screen.getByRole("group", { name: "Confirmar" });
  expect(within(confirmacao).getByText(/não tem volta/)).toBeInTheDocument();

  await userEvent.click(within(confirmacao).getByRole("button", { name: "Cancelar" }));
  expect(aoApagarTodas).not.toHaveBeenCalled();
  expect(screen.queryByRole("group", { name: "Confirmar" })).not.toBeInTheDocument();

  await userEvent.click(screen.getByRole("button", { name: "Apagar todas" }));
  await userEvent.click(
    within(screen.getByRole("group", { name: "Confirmar" })).getByRole("button", {
      name: "Apagar todas",
    }),
  );
  expect(aoApagarTodas).toHaveBeenCalledOnce();
});

it("sem onDeleteAll, o apagar todas não existe", () => {
  lista({ onDeleteAll: undefined });
  expect(screen.queryByRole("button", { name: "Apagar todas" })).not.toBeInTheDocument();
});

it("título e data entram como texto, nunca como HTML", () => {
  const { container } = render(
    <ConversationList
      items={[{ id: "x", title: "<b>negrito</b>", subtitle: "<i>data</i>" }]}
      onSelect={() => {}}
      onDelete={() => {}}
    />,
  );
  expect(screen.getByText("<b>negrito</b>")).toBeInTheDocument();
  expect(container.querySelector("b, i")).toBeNull();
});

it("a confirmação aberta não volta aberta depois que a lista esvazia e enche de novo", async () => {
  const props = { onSelect: vi.fn(), onDelete: vi.fn(), onDeleteAll: vi.fn() };
  const { rerender } = render(<ConversationList items={ITENS} {...props} />);
  await userEvent.click(screen.getByRole("button", { name: "Apagar todas" }));
  expect(screen.getByRole("group", { name: "Confirmar" })).toBeInTheDocument();

  // Apagadas uma a uma, com a confirmação ainda aberta.
  rerender(<ConversationList items={[]} {...props} />);
  rerender(<ConversationList items={ITENS.slice(0, 1)} {...props} />);
  expect(screen.queryByRole("group", { name: "Confirmar" })).not.toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Apagar todas" })).toBeInTheDocument();
});
