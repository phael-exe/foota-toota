import type { ExportedMessageRepositoryItem } from "@assistant-ui/react";
import { abrirConversa, conversaDaAba, esquecerConversa, historicoDaAba } from "./historico";

function item(id: string, role: string, partes: unknown[]): ExportedMessageRepositoryItem {
  return { parentId: null, message: { id, role, content: partes } } as never;
}

beforeEach(() => sessionStorage.clear());

it("guarda o texto da conversa (sem as consultas comuns) e o recupera na mesma aba", async () => {
  const primeira = conversaDaAba();
  const historico = historicoDaAba(primeira.mensagens);
  await historico.append(item("u1", "user", [{ type: "text", text: "Quem lidera?" }]));
  await historico.append(item("a1", "assistant", []));
  await historico.update!(
    item("a1", "assistant", [
      { type: "tool-call", toolName: "classificacao", result: "concluída" },
      { type: "text", text: "O Arsenal." },
    ]),
  );

  const depois = conversaDaAba();
  expect(depois.threadId).toBe(primeira.threadId);
  expect(depois.mensagens).toEqual([
    { id: "u1", role: "user", texto: "Quem lidera?" },
    { id: "a1", role: "assistant", texto: "O Arsenal." },
  ]);
  const repo = await historicoDaAba(depois.mensagens).load();
  expect(repo.messages.map((m) => m.message.id)).toEqual(["u1", "a1"]);
});

it("a conversa esquecida volta vazia, com outro id", () => {
  const antiga = conversaDaAba();
  esquecerConversa();
  const nova = conversaDaAba();
  expect(nova.threadId).not.toBe(antiga.threadId);
  expect(nova.mensagens).toEqual([]);
});

const VIDEO = { video_id: "dQw4w9WgXcQ", titulo: "Flamengo: notícias de hoje", canal: "Canal" };
const CONSULTA_DE_VIDEO = {
  type: "tool-call",
  toolCallId: "t1",
  toolName: "buscar_video",
  args: {},
  result: { video: VIDEO },
};

it("guarda o vídeo da resposta e o devolve como a consulta já terminada", async () => {
  const historico = historicoDaAba(conversaDaAba().mensagens);
  await historico.append(item("u1", "user", [{ type: "text", text: "Me mostra um vídeo" }]));
  await historico.update!(
    item("a1", "assistant", [CONSULTA_DE_VIDEO, { type: "text", text: "Achei este vídeo." }]),
  );

  const guardadas = conversaDaAba().mensagens;
  expect(guardadas[1]).toEqual({
    id: "a1",
    role: "assistant",
    texto: "Achei este vídeo.",
    video: { videoId: "dQw4w9WgXcQ", titulo: VIDEO.titulo, canal: VIDEO.canal },
  });

  const repo = await historicoDaAba(guardadas).load();
  expect(repo.messages[1]?.message.content).toEqual([
    {
      type: "tool-call",
      toolCallId: "video-a1",
      toolName: "buscar_video",
      args: {},
      // A biblioteca acrescenta o texto dos argumentos ao carregar.
      argsText: "{}",
      result: { video: VIDEO },
    },
    { type: "text", text: "Achei este vídeo." },
  ]);
});

it("a resposta só com o vídeo (sem texto) também é guardada", async () => {
  const historico = historicoDaAba(conversaDaAba().mensagens);
  await historico.append(item("u1", "user", [{ type: "text", text: "Um vídeo" }]));
  await historico.update!(item("a1", "assistant", [CONSULTA_DE_VIDEO]));

  const repo = await historicoDaAba(conversaDaAba().mensagens).load();
  expect(repo.messages[1]?.message.content).toHaveLength(1);
});

it("não guarda a busca de vídeo que terminou sem vídeo, nem a de um id adulterado", async () => {
  const historico = historicoDaAba(conversaDaAba().mensagens);
  await historico.update!(
    item("a1", "assistant", [
      { ...CONSULTA_DE_VIDEO, result: "concluída" },
      { type: "text", text: "Não achei." },
    ]),
  );
  await historico.update!(
    item("a2", "assistant", [
      { ...CONSULTA_DE_VIDEO, result: { video: { ...VIDEO, video_id: '"><script>x' } } },
      { type: "text", text: "Adulterado." },
    ]),
  );

  const guardadas = conversaDaAba().mensagens;
  expect(guardadas).toEqual([
    { id: "a1", role: "assistant", texto: "Não achei." },
    { id: "a2", role: "assistant", texto: "Adulterado." },
  ]);
});

it("um vídeo adulterado no sessionStorage não volta para a conversa", async () => {
  const adulterado = {
    id: "a1",
    role: "assistant" as const,
    texto: "Achei.",
    video: { videoId: '"><img src=x onerror=alert(1)>', titulo: "T", canal: "C" },
  };
  const repo = await historicoDaAba([adulterado]).load();
  expect(repo.messages[0]?.message.content).toEqual([{ type: "text", text: "Achei." }]);
});

it("a pergunta do usuário nunca leva vídeo, mesmo que a parte venha na mensagem", async () => {
  const historico = historicoDaAba(conversaDaAba().mensagens);
  await historico.append(item("u1", "user", [CONSULTA_DE_VIDEO, { type: "text", text: "Oi" }]));
  expect(conversaDaAba().mensagens).toEqual([{ id: "u1", role: "user", texto: "Oi" }]);
});

const DO_SERVIDOR = {
  thread_id: "7b0f6c1e-3a52-4d0b-9c1e-2f4a6b8d9e01",
  titulo: "Me mostra um vídeo",
  atualizada_em: "2026-11-17T17:32:00Z",
  mensagens: [
    { id: "u1", role: "user" as const, texto: "Me mostra um vídeo" },
    {
      id: "a1",
      role: "assistant" as const,
      texto: "Achei este vídeo.",
      video: { video_id: "dQw4w9WgXcQ", titulo: "Flamengo: notícias de hoje", canal: "Canal" },
    },
  ],
};

it("abrir uma conversa do servidor a põe na aba, com o vídeo, para as próximas perguntas", async () => {
  conversaDaAba();
  abrirConversa(DO_SERVIDOR);

  const aberta = conversaDaAba();
  expect(aberta.threadId).toBe(DO_SERVIDOR.thread_id);
  expect(aberta.mensagens).toEqual([
    { id: "u1", role: "user", texto: "Me mostra um vídeo" },
    {
      id: "a1",
      role: "assistant",
      texto: "Achei este vídeo.",
      video: { videoId: "dQw4w9WgXcQ", titulo: "Flamengo: notícias de hoje", canal: "Canal" },
    },
  ]);
  const repo = await historicoDaAba(aberta.mensagens).load();
  expect(repo.messages.map((m) => m.message.id)).toEqual(["u1", "a1"]);
});

it("abrir uma conversa descarta o vídeo de id adulterado", () => {
  abrirConversa({
    ...DO_SERVIDOR,
    mensagens: [
      {
        id: "a1",
        role: "assistant",
        texto: "Adulterado.",
        video: { video_id: '"><script>x', titulo: "T", canal: "C" },
      },
    ],
  });
  expect(conversaDaAba().mensagens).toEqual([
    { id: "a1", role: "assistant", texto: "Adulterado." },
  ]);
});

it("abrir uma conversa troca a que estava na aba", () => {
  const antes = conversaDaAba();
  abrirConversa(DO_SERVIDOR);
  expect(conversaDaAba().threadId).not.toBe(antes.threadId);
});

it("a conversa aberta volta para quem abriu mesmo se a aba não conseguir guardá-la", () => {
  const anterior = conversaDaAba();
  const setItem = vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
    throw new DOMException("cheio", "QuotaExceededError");
  });
  try {
    const aberta = abrirConversa(DO_SERVIDOR);
    expect(aberta.threadId).toBe(DO_SERVIDOR.thread_id);
    expect(aberta.mensagens.map((m) => m.id)).toEqual(["u1", "a1"]);
  } finally {
    setItem.mockRestore();
  }
  // A aba ficou com a conversa anterior: é por isso que a tela usa a devolvida.
  expect(conversaDaAba().threadId).toBe(anterior.threadId);
});

it("o histórico de uma conversa não grava na conversa que ficou na aba", async () => {
  const naAba = conversaDaAba();
  const historico = historicoDaAba([], "outra-conversa");
  await historico.append(item("u9", "user", [{ type: "text", text: "Pergunta nova" }]));
  expect(conversaDaAba()).toEqual(naAba);
});
