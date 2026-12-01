import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ChatComposer } from "./ChatComposer";
import { ChatMessage } from "./ChatMessage";
import { ToolActivity } from "./ToolActivity";
import { VideoCard } from "./VideoCard";

it("a pergunta fica à direita na bolha e a resposta solta, sem bolha nem selo", () => {
  const { container } = render(
    <>
      <ChatMessage role="user">Quem lidera?</ChatMessage>
      <ChatMessage role="assistant">
        <p>O Arsenal.</p>
      </ChatMessage>
    </>,
  );
  expect(screen.getByText("Quem lidera?")).toHaveClass("bg-surface-raised");
  expect(screen.getByText("Quem lidera?").parentElement).toHaveClass("justify-end");
  expect(screen.getByText("O Arsenal.").parentElement).toHaveClass("text-ink-soft");
  expect(screen.getByText("O Arsenal.").parentElement).not.toHaveClass("bg-surface-raised");
  expect(container.querySelectorAll(".bg-accent-wash")).toHaveLength(0);
});

it("a consulta em andamento pulsa; a que terminou tem o check; a que falhou é vermelha", () => {
  render(
    <>
      <ToolActivity label="Consultando a classificação" />
      <ToolActivity label="Buscando o time" status="done" />
      <ToolActivity label="Lendo os jogos" status="failed" />
    </>,
  );
  expect(
    screen.getByText("Consultando a classificação").querySelector(".animate-pulse"),
  ).not.toBeNull();
  expect(screen.getByText("Buscando o time")).toHaveClass("text-ink-muted");
  expect(screen.getByText("Buscando o time").querySelector(".animate-pulse")).toBeNull();
  expect(screen.getByText("Lendo os jogos")).toHaveClass("text-danger-ink");
});

it("a moldura do campo envolve o textarea e o botão", () => {
  render(
    <ChatComposer>
      <textarea aria-label="Sua pergunta" />
      <button>Enviar</button>
    </ChatComposer>,
  );
  expect(screen.getByLabelText("Sua pergunta").parentElement).toHaveClass("bg-surface-raised");
});

const VIDEO = { videoId: "dQw4w9WgXcQ", titulo: "Flamengo: notícias de hoje", canal: "Canal" };

it("o vídeo começa na miniatura e só carrega o player quando a pessoa toca", async () => {
  const { container } = render(<VideoCard {...VIDEO} />);

  // Antes do toque: nenhum iframe, nenhuma conversa com o player do YouTube.
  expect(container.querySelector("iframe")).toBeNull();
  const miniatura = container.querySelector("img");
  expect(miniatura).toHaveAttribute("src", "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg");
  expect(miniatura).toHaveAttribute("referrerpolicy", "no-referrer");
  expect(screen.getByText("Flamengo: notícias de hoje")).toBeInTheDocument();
  expect(screen.getByText("Canal")).toBeInTheDocument();

  await userEvent.click(screen.getByRole("button", { name: "Tocar: Flamengo: notícias de hoje" }));

  const player = container.querySelector("iframe");
  expect(player).toHaveAttribute(
    "src",
    "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?autoplay=1&rel=0",
  );
  expect(player).toHaveAttribute("title", "Flamengo: notícias de hoje");
  expect(player).toHaveAttribute("referrerpolicy", "strict-origin-when-cross-origin");
  expect(container.querySelector("img")).toBeNull();
});

it("o vídeo tem o link para abrir no YouTube em outra aba", () => {
  render(<VideoCard {...VIDEO} />);
  const link = screen.getByRole("link", { name: "Abrir no YouTube" });
  expect(link).toHaveAttribute("href", "https://www.youtube.com/watch?v=dQw4w9WgXcQ");
  expect(link).toHaveAttribute("target", "_blank");
  expect(link).toHaveAttribute("rel", "noopener noreferrer");
});

it.each(["curto", "dQw4w9WgXcQ0", 'dQw4w9WgXc"', "<script>aa", "../../etc/p", ""])(
  "o id fora do padrão (%s) não vira miniatura, iframe nem link",
  (videoId) => {
    const { container } = render(<VideoCard {...VIDEO} videoId={videoId} />);
    expect(container).toBeEmptyDOMElement();
  },
);

it("título e canal entram como texto, nunca como HTML", () => {
  const { container } = render(
    <VideoCard {...VIDEO} titulo={'<img src=x onerror="alert(1)">'} canal="<b>Canal</b>" />,
  );
  expect(screen.getByText('<img src=x onerror="alert(1)">')).toBeInTheDocument();
  expect(screen.getByText("<b>Canal</b>")).toBeInTheDocument();
  expect(container.querySelector("b")).toBeNull();
});
