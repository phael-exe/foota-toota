import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { esquecerPainelDeConversas } from "@/lib/painel-de-conversas";
import { comConta, renderizar } from "@/test/futebol";
import { server } from "@/test/server";
import { TelaPerguntar } from "./perguntar";

const CHAT = "http://localhost:3000/api/chat";

function sse(...eventos: object[]) {
  const corpo = eventos.map((e) => `data: ${JSON.stringify(e)}\n\n`).join("");
  return new HttpResponse(`: ping\n\n${corpo}`, {
    headers: { "Content-Type": "text/event-stream" },
  });
}

function respondeComFerramenta(pedidos: unknown[]) {
  server.use(
    http.post(CHAT, async ({ request }) => {
      const corpo = (await request.json()) as { threadId: string; runId: string };
      pedidos.push(corpo);
      const ids = { threadId: corpo.threadId, runId: corpo.runId };
      return sse(
        { type: "RUN_STARTED", ...ids },
        { type: "TOOL_CALL_START", toolCallId: "t1", toolCallName: "classificacao" },
        { type: "TOOL_CALL_ARGS", toolCallId: "t1", delta: "{}" },
        { type: "TOOL_CALL_END", toolCallId: "t1" },
        { type: "TOOL_CALL_RESULT", messageId: "r1", toolCallId: "t1", content: "concluída" },
        { type: "TEXT_MESSAGE_START", messageId: "m1", role: "assistant" },
        { type: "TEXT_MESSAGE_CONTENT", messageId: "m1", delta: "O **Arsenal** lidera" },
        { type: "TEXT_MESSAGE_CONTENT", messageId: "m1", delta: " com 29 pontos." },
        { type: "TEXT_MESSAGE_END", messageId: "m1" },
        { type: "RUN_FINISHED", ...ids },
      );
    }),
  );
}

beforeEach(() => {
  sessionStorage.clear();
  esquecerPainelDeConversas();
});

it("pede o login ao visitante, com a volta para esta página", async () => {
  comConta();
  renderizar(<TelaPerguntar />);
  expect(await screen.findByRole("link", { name: "Entrar com Google" })).toHaveAttribute(
    "href",
    "/api/auth/login?voltar=/perguntar",
  );
  expect(screen.queryByLabelText("Sua pergunta")).not.toBeInTheDocument();
});

it("avisa quem está logado mas ainda não foi liberado, sem o campo", async () => {
  comConta(null);
  renderizar(<TelaPerguntar />);
  expect(await screen.findByText(/ainda não foi liberado/)).toBeInTheDocument();
  expect(screen.queryByLabelText("Sua pergunta")).not.toBeInTheDocument();
});

it("pergunta, mostra a consulta e a resposta em markdown", async () => {
  comConta(null, { chatLiberado: true });
  const pedidos: unknown[] = [];
  respondeComFerramenta(pedidos);
  renderizar(<TelaPerguntar pergunta="Quem lidera a Premier League?" />);

  const campo = await screen.findByLabelText("Sua pergunta");
  expect(campo).toHaveValue("Quem lidera a Premier League?");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));

  expect(await screen.findByText("Consultando a classificação")).toBeInTheDocument();
  const negrito = await screen.findByText("Arsenal");
  expect(negrito.tagName).toBe("STRONG");
  expect(negrito.parentElement).toHaveTextContent("O Arsenal lidera com 29 pontos.");
  expect(pedidos).toHaveLength(1);
  const mensagens = (pedidos[0] as { messages: { role: string; content: unknown }[] }).messages;
  expect(mensagens.at(-1)).toMatchObject({ role: "user" });
});

it("uma sugestão vira a primeira pergunta", async () => {
  comConta(null, { chatLiberado: true });
  const pedidos: unknown[] = [];
  respondeComFerramenta(pedidos);
  renderizar(<TelaPerguntar />);
  await userEvent.click(await screen.findByText("Quem está na zona de rebaixamento?"));
  expect(await screen.findByText(/com 29 pontos/)).toBeInTheDocument();
  expect(JSON.stringify(pedidos[0])).toContain("Quem está na zona de rebaixamento?");
});

it("o erro do run aparece na conversa como aviso", async () => {
  comConta(null, { chatLiberado: true });
  server.use(
    http.post(CHAT, async ({ request }) => {
      const corpo = (await request.json()) as { threadId: string; runId: string };
      return sse(
        { type: "RUN_STARTED", threadId: corpo.threadId, runId: corpo.runId },
        { type: "RUN_ERROR", message: "A resposta passou do tempo.", code: "tempo_esgotado" },
      );
    }),
  );
  renderizar(<TelaPerguntar pergunta="oi" />);
  await userEvent.click(await screen.findByRole("button", { name: "Enviar" }));
  const aviso = await screen.findByRole("alert");
  expect(within(aviso).getByText(/passou do tempo/)).toBeInTheDocument();
});

it("o 403 do chat relê a conta e troca a conversa pelo aviso", async () => {
  comConta(null, { chatLiberado: true });
  server.use(
    http.post(CHAT, () => {
      comConta(null, { chatLiberado: false });
      return HttpResponse.json({ error: "chat_nao_liberado" }, { status: 403 });
    }),
  );
  renderizar(<TelaPerguntar pergunta="oi" />);
  await userEvent.click(await screen.findByRole("button", { name: "Enviar" }));
  expect(await screen.findByText(/ainda não foi liberado/)).toBeInTheDocument();
});

it("a tabela larga rola dentro da resposta, e o link abre em outra aba", async () => {
  comConta(null, { chatLiberado: true });
  const texto =
    "| Data | Jogo | Placar |\n| --- | --- | --- |\n| 18/10 | Bahia x Flamengo | 0 x 3 |\n\n" +
    "Veja [a notícia](https://ge.globo.com/noticia).";
  server.use(
    http.post(CHAT, async ({ request }) => {
      const corpo = (await request.json()) as { threadId: string; runId: string };
      const ids = { threadId: corpo.threadId, runId: corpo.runId };
      return sse(
        { type: "RUN_STARTED", ...ids },
        { type: "TEXT_MESSAGE_START", messageId: "m1", role: "assistant" },
        { type: "TEXT_MESSAGE_CONTENT", messageId: "m1", delta: texto },
        { type: "TEXT_MESSAGE_END", messageId: "m1" },
        { type: "RUN_FINISHED", ...ids },
      );
    }),
  );
  renderizar(<TelaPerguntar pergunta="Últimos jogos?" />);
  await userEvent.click(await screen.findByRole("button", { name: "Enviar" }));

  const tabela = await screen.findByRole("table");
  expect(tabela.parentElement).toHaveClass("overflow-x-auto");
  const link = screen.getByRole("link", { name: "a notícia" });
  expect(link).toHaveAttribute("target", "_blank");
  expect(link).toHaveAttribute("rel", "noopener noreferrer");
});

const VIDEO = { video_id: "dQw4w9WgXcQ", titulo: "Flamengo: notícias de hoje", canal: "Canal" };

function respondeComVideo(resultado: string) {
  server.use(
    http.post(CHAT, async ({ request }) => {
      const corpo = (await request.json()) as { threadId: string; runId: string };
      const ids = { threadId: corpo.threadId, runId: corpo.runId };
      return sse(
        { type: "RUN_STARTED", ...ids },
        { type: "TOOL_CALL_START", toolCallId: "t1", toolCallName: "buscar_video" },
        { type: "TOOL_CALL_ARGS", toolCallId: "t1", delta: "{}" },
        { type: "TOOL_CALL_END", toolCallId: "t1" },
        { type: "TOOL_CALL_RESULT", messageId: "r1", toolCallId: "t1", content: resultado },
        { type: "TEXT_MESSAGE_START", messageId: "m1", role: "assistant" },
        { type: "TEXT_MESSAGE_CONTENT", messageId: "m1", delta: "Achei este vídeo." },
        { type: "TEXT_MESSAGE_END", messageId: "m1" },
        { type: "RUN_FINISHED", ...ids },
      );
    }),
  );
}

it("o vídeo da resposta vira o cartão na conversa, e só toca depois do toque", async () => {
  comConta(null, { chatLiberado: true });
  respondeComVideo(JSON.stringify({ video: VIDEO }));
  const { container } = renderizar(<TelaPerguntar pergunta="Me mostra notícias do Flamengo" />);

  await userEvent.click(await screen.findByRole("button", { name: "Enviar" }));

  const tocar = await screen.findByRole("button", { name: `Tocar: ${VIDEO.titulo}` });
  expect(screen.getByText("Achei este vídeo.")).toBeInTheDocument();
  expect(container.querySelector("iframe")).toBeNull();

  await userEvent.click(tocar);
  expect(container.querySelector("iframe")).toHaveAttribute(
    "src",
    "https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ?autoplay=1&rel=0",
  );
});

it("sem vídeo no resultado, a busca aparece como uma consulta comum", async () => {
  comConta(null, { chatLiberado: true });
  respondeComVideo("concluída");
  const { container } = renderizar(<TelaPerguntar pergunta="Me mostra notícias do Flamengo" />);

  await userEvent.click(await screen.findByRole("button", { name: "Enviar" }));

  expect(await screen.findByText("Buscando o vídeo")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /^Tocar:/ })).not.toBeInTheDocument();
  expect(container.querySelector("iframe")).toBeNull();
});

it("um id de vídeo adulterado não vira cartão nem iframe", async () => {
  comConta(null, { chatLiberado: true });
  respondeComVideo(JSON.stringify({ video: { ...VIDEO, video_id: '"><script>x' } }));
  const { container } = renderizar(<TelaPerguntar pergunta="Me mostra notícias do Flamengo" />);

  await userEvent.click(await screen.findByRole("button", { name: "Enviar" }));

  expect(await screen.findByText("Achei este vídeo.")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: /^Tocar:/ })).not.toBeInTheDocument();
  expect(container.querySelector("iframe, script")).toBeNull();
});

it("o vídeo continua na conversa quando a pessoa sai do chat e volta", async () => {
  comConta(null, { chatLiberado: true });
  respondeComVideo(JSON.stringify({ video: VIDEO }));
  const primeira = renderizar(<TelaPerguntar pergunta="Me mostra notícias do Flamengo" />);
  await userEvent.click(await screen.findByRole("button", { name: "Enviar" }));
  await screen.findByRole("button", { name: `Tocar: ${VIDEO.titulo}` });
  expect(screen.getByText("Achei este vídeo.")).toBeInTheDocument();

  // Outra página (a tela do chat desmonta) e a volta ao chat, na mesma aba.
  primeira.unmount();
  const volta = renderizar(<TelaPerguntar />);

  expect(await screen.findByRole("button", { name: `Tocar: ${VIDEO.titulo}` })).toBeVisible();
  expect(screen.getByText("Achei este vídeo.")).toBeInTheDocument();
  expect(volta.container.querySelector("iframe")).toBeNull();
});

// --- as conversas antigas (ADR 0015) ----------------------------------------------------------

const LISTA = "http://localhost/api/conversas";
const THREAD_A = "7b0f6c1e-3a52-4d0b-9c1e-2f4a6b8d9e01";
const THREAD_B = "0c9d8e7f-1a2b-4c3d-8e4f-5a6b7c8d9e02";

function resumo(thread_id: string, titulo: string, mensagens = 2) {
  return { thread_id, titulo, atualizada_em: new Date().toISOString(), mensagens };
}

function comConversas(...conversas: ReturnType<typeof resumo>[]) {
  server.use(http.get(LISTA, () => HttpResponse.json(conversas)));
}

function conversaDoServidor(thread_id: string, titulo: string, resposta: string, extra = {}) {
  return {
    thread_id,
    titulo,
    atualizada_em: new Date().toISOString(),
    mensagens: [
      { id: `u-${thread_id}`, role: "user", texto: titulo },
      { id: `a-${thread_id}`, role: "assistant", texto: resposta, ...extra },
    ],
  };
}

it("a lista mostra as conversas da conta ao lado do chat", async () => {
  comConta(null, { chatLiberado: true });
  comConversas(resumo(THREAD_A, "Quem lidera o Brasileirão?", 6), resumo(THREAD_B, "Meu time", 2));
  renderizar(<TelaPerguntar />);

  const nav = await screen.findByRole("navigation", { name: "Conversas" });
  expect(within(nav).getByText("Quem lidera o Brasileirão?")).toBeInTheDocument();
  expect(within(nav).getByText(/6 mensagens/)).toBeInTheDocument();
  expect(within(nav).getByText("Meu time")).toBeInTheDocument();
  // O chat continua ali, com o campo e a nova conversa.
  expect(screen.getByLabelText("Sua pergunta")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Nova conversa" })).toBeInTheDocument();
});

it("sem conversas, a lista avisa", async () => {
  comConta(null, { chatLiberado: true });
  renderizar(<TelaPerguntar />);
  expect(await screen.findByText("Nenhuma conversa ainda.")).toBeInTheDocument();
});

it("quem não tem o chat liberado não vê a lista de conversas", async () => {
  comConta(null, { chatLiberado: false });
  renderizar(<TelaPerguntar />);
  expect(await screen.findByText(/ainda não foi liberado/)).toBeInTheDocument();
  expect(screen.queryByRole("navigation", { name: "Conversas" })).not.toBeInTheDocument();
});

it("abrir uma conversa antiga mostra as mensagens e o vídeo, e a pergunta seguinte entra nela", async () => {
  comConta(null, { chatLiberado: true });
  comConversas(resumo(THREAD_A, "Me mostra um vídeo"));
  server.use(
    http.get(`${LISTA}/${THREAD_A}`, () =>
      HttpResponse.json(
        conversaDoServidor(THREAD_A, "Me mostra um vídeo", "Achei este vídeo.", { video: VIDEO }),
      ),
    ),
  );
  const pedidos: { threadId: string; messages: { role: string; content: string }[] }[] = [];
  server.use(
    http.post(CHAT, async ({ request }) => {
      const corpo = (await request.json()) as (typeof pedidos)[number] & { runId: string };
      pedidos.push(corpo);
      const ids = { threadId: corpo.threadId, runId: corpo.runId };
      return sse(
        { type: "RUN_STARTED", ...ids },
        { type: "TEXT_MESSAGE_START", messageId: "m9", role: "assistant" },
        { type: "TEXT_MESSAGE_CONTENT", messageId: "m9", delta: "De nada." },
        { type: "TEXT_MESSAGE_END", messageId: "m9" },
        { type: "RUN_FINISHED", ...ids },
      );
    }),
  );
  renderizar(<TelaPerguntar />);

  await userEvent.click(await screen.findByRole("button", { name: /^Me mostra um vídeo/ }));

  expect(await screen.findByText("Achei este vídeo.")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: `Tocar: ${VIDEO.titulo}` })).toBeInTheDocument();
  expect(sessionStorage.getItem("soccer-hub:chat")).toContain(THREAD_A);

  // Continua de onde parou: a pergunta vai com o `threadId` da conversa aberta e o histórico dela.
  await userEvent.type(screen.getByLabelText("Sua pergunta"), "Obrigado");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));
  expect(await screen.findByText("De nada.")).toBeInTheDocument();
  expect(pedidos[0]?.threadId).toBe(THREAD_A);
  // A API só usa o texto de quem perguntou e do assistente (descarta a mensagem da ferramenta).
  const texto = pedidos[0]?.messages.filter((m) => m.role === "user" || m.role === "assistant");
  expect(texto?.map((m) => m.content)).toEqual([
    "Me mostra um vídeo",
    "Achei este vídeo.",
    "Obrigado",
  ]);
});

it("abrir outra conversa troca a que estava na tela", async () => {
  comConta(null, { chatLiberado: true });
  comConversas(resumo(THREAD_A, "Primeira"), resumo(THREAD_B, "Segunda"));
  server.use(
    http.get(`${LISTA}/${THREAD_A}`, () =>
      HttpResponse.json(conversaDoServidor(THREAD_A, "Primeira", "Resposta da primeira.")),
    ),
    http.get(`${LISTA}/${THREAD_B}`, () =>
      HttpResponse.json(conversaDoServidor(THREAD_B, "Segunda", "Resposta da segunda.")),
    ),
  );
  renderizar(<TelaPerguntar />);

  await userEvent.click(await screen.findByRole("button", { name: /^Primeira/ }));
  expect(await screen.findByText("Resposta da primeira.")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: /^Segunda/ }));
  expect(await screen.findByText("Resposta da segunda.")).toBeInTheDocument();
  expect(screen.queryByText("Resposta da primeira.")).not.toBeInTheDocument();
  // A conversa aberta fica marcada na lista.
  expect(screen.getByRole("button", { name: /^Segunda/ })).toHaveAttribute("aria-current", "true");
});

it("avisa quando a conversa não abre e deixa a que estava na tela", async () => {
  comConta(null, { chatLiberado: true });
  comConversas(resumo(THREAD_A, "Primeira"));
  server.use(
    http.get(`${LISTA}/${THREAD_A}`, () => HttpResponse.json({ detail: "x" }, { status: 500 })),
  );
  renderizar(<TelaPerguntar pergunta="oi" />);

  await userEvent.click(await screen.findByRole("button", { name: /^Primeira/ }));

  expect(await screen.findByText("Não deu para concluir")).toBeInTheDocument();
  expect(screen.getByLabelText("Sua pergunta")).toHaveValue("oi");
});

it("apagar uma conversa a tira da lista", async () => {
  comConta(null, { chatLiberado: true });
  let conversas = [resumo(THREAD_A, "Primeira"), resumo(THREAD_B, "Segunda")];
  server.use(
    http.get(LISTA, () => HttpResponse.json(conversas)),
    http.delete(`${LISTA}/${THREAD_A}`, () => {
      conversas = conversas.filter((c) => c.thread_id !== THREAD_A);
      return new HttpResponse(null, { status: 204 });
    }),
  );
  renderizar(<TelaPerguntar />);

  await userEvent.click(await screen.findByRole("button", { name: "Apagar a conversa: Primeira" }));

  await waitFor(() => expect(screen.queryByText("Primeira")).not.toBeInTheDocument());
  expect(screen.getByText("Segunda")).toBeInTheDocument();
});

it("apagar a conversa que está aberta recomeça uma conversa nova", async () => {
  comConta(null, { chatLiberado: true });
  let conversas = [resumo(THREAD_A, "Primeira")];
  server.use(
    http.get(LISTA, () => HttpResponse.json(conversas)),
    http.get(`${LISTA}/${THREAD_A}`, () =>
      HttpResponse.json(conversaDoServidor(THREAD_A, "Primeira", "Resposta da primeira.")),
    ),
    http.delete(`${LISTA}/${THREAD_A}`, () => {
      conversas = [];
      return new HttpResponse(null, { status: 204 });
    }),
  );
  renderizar(<TelaPerguntar />);
  await userEvent.click(await screen.findByRole("button", { name: /^Primeira/ }));
  await screen.findByText("Resposta da primeira.");

  await userEvent.click(screen.getByRole("button", { name: "Apagar a conversa: Primeira" }));

  await waitFor(() => expect(screen.queryByText("Resposta da primeira.")).not.toBeInTheDocument());
  expect(sessionStorage.getItem("soccer-hub:chat")).not.toContain(THREAD_A);
  expect(await screen.findByText("Nenhuma conversa ainda.")).toBeInTheDocument();
});

it("apagar todas pede a confirmação e esvazia a lista", async () => {
  comConta(null, { chatLiberado: true });
  let conversas = [resumo(THREAD_A, "Primeira"), resumo(THREAD_B, "Segunda")];
  const apagadas: string[] = [];
  server.use(
    http.get(LISTA, () => HttpResponse.json(conversas)),
    http.delete(LISTA, () => {
      apagadas.push("todas");
      conversas = [];
      return new HttpResponse(null, { status: 204 });
    }),
  );
  renderizar(<TelaPerguntar />);

  await userEvent.click(await screen.findByRole("button", { name: "Apagar todas" }));
  expect(apagadas).toEqual([]);
  await userEvent.click(
    within(screen.getByRole("group", { name: "Confirmar" })).getByRole("button", {
      name: "Apagar todas",
    }),
  );

  expect(await screen.findByText("Nenhuma conversa ainda.")).toBeInTheDocument();
  expect(apagadas).toEqual(["todas"]);
});

it("quando a resposta termina, a lista é carregada de novo e a conversa nova aparece", async () => {
  comConta(null, { chatLiberado: true });
  let conversas: ReturnType<typeof resumo>[] = [];
  let chamadas = 0;
  server.use(
    http.get(LISTA, () => {
      chamadas += 1;
      return HttpResponse.json(conversas);
    }),
    http.post(CHAT, async ({ request }) => {
      const corpo = (await request.json()) as { threadId: string; runId: string };
      // A API grava a troca antes do fim do stream: ao terminar, a lista já a tem.
      conversas = [resumo(corpo.threadId, "Quem lidera?")];
      const ids = { threadId: corpo.threadId, runId: corpo.runId };
      return sse(
        { type: "RUN_STARTED", ...ids },
        { type: "TEXT_MESSAGE_START", messageId: "m1", role: "assistant" },
        { type: "TEXT_MESSAGE_CONTENT", messageId: "m1", delta: "O Arsenal." },
        { type: "TEXT_MESSAGE_END", messageId: "m1" },
        { type: "RUN_FINISHED", ...ids },
      );
    }),
  );
  renderizar(<TelaPerguntar pergunta="Quem lidera?" />);
  expect(await screen.findByText("Nenhuma conversa ainda.")).toBeInTheDocument();
  const antes = chamadas;

  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));

  expect(
    await within(screen.getByRole("navigation", { name: "Conversas" })).findByText("Quem lidera?"),
  ).toBeInTheDocument();
  expect(chamadas).toBeGreaterThan(antes);
});

it("o botão recolhe a lateral numa faixa de ícones e a abre de volta, sem refazer o chat", async () => {
  comConta(null, { chatLiberado: true });
  renderizar(<TelaPerguntar pergunta="Quem lidera?" />);
  const botao = await screen.findByRole("button", { name: "Ocultar as conversas" });
  // Sem escolha guardada, a lateral começa aberta (a tela larga).
  expect(botao).toHaveAttribute("aria-expanded", "true");
  expect(await screen.findByRole("navigation", { name: "Conversas" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Nova conversa" })).toBeInTheDocument();
  expect(screen.getByLabelText("Sua pergunta")).toHaveValue("Quem lidera?");

  await userEvent.click(botao);
  const abrir = screen.getByRole("button", { name: "Mostrar as conversas" });
  expect(abrir).toHaveAttribute("aria-expanded", "false");
  expect(screen.queryByRole("navigation", { name: "Conversas" })).not.toBeInTheDocument();
  // A faixa guarda o ícone de nova conversa, e o campo (com o que está escrito) não é refeito.
  expect(screen.getByRole("button", { name: "Nova conversa" })).toBeInTheDocument();
  expect(screen.getByLabelText("Sua pergunta")).toHaveValue("Quem lidera?");

  await userEvent.click(abrir);
  expect(await screen.findByRole("navigation", { name: "Conversas" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Ocultar as conversas" })).toBeInTheDocument();
});

it("na faixa de ícones, o botão de nova conversa recomeça a conversa", async () => {
  comConta(null, { chatLiberado: true });
  respondeComFerramenta([]);
  renderizar(<TelaPerguntar />);
  await userEvent.click(await screen.findByRole("button", { name: "Ocultar as conversas" }));
  await userEvent.type(screen.getByLabelText("Sua pergunta"), "Quem lidera a Premier League?");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));
  expect(await screen.findByText(/com 29 pontos/)).toBeInTheDocument();

  await userEvent.click(screen.getByRole("button", { name: "Nova conversa" }));
  expect(screen.queryByText(/com 29 pontos/)).not.toBeInTheDocument();
  expect(screen.getByLabelText("Sua pergunta")).toHaveValue("");
});

it("a escolha de recolher a lateral fica guardada para a próxima visita", async () => {
  comConta(null, { chatLiberado: true });
  const primeira = renderizar(<TelaPerguntar />);
  await userEvent.click(await screen.findByRole("button", { name: "Ocultar as conversas" }));
  primeira.unmount();

  renderizar(<TelaPerguntar />);
  expect(await screen.findByRole("button", { name: "Mostrar as conversas" })).toHaveAttribute(
    "aria-expanded",
    "false",
  );
});
