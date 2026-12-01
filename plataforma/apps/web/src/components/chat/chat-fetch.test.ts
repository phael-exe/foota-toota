import { criarChatFetch, MENSAGENS } from "./chat-fetch";

function comResposta(status: number, corpo: unknown = {}) {
  const aoPerderAcesso = vi.fn();
  const chatFetch = criarChatFetch({
    fetchImpl: async () => Response.json(corpo, { status }),
    aoPerderAcesso,
  });
  return { chamar: () => chatFetch("/api/chat", {}), aoPerderAcesso };
}

it("devolve a resposta quando dá certo", async () => {
  const { chamar } = comResposta(200);
  expect((await chamar()).status).toBe(200);
});

it.each([
  [401, {}, MENSAGENS.sessao, true],
  [403, { error: "chat_nao_liberado" }, MENSAGENS.naoLiberado, true],
  [400, { error: "pergunta_longa" }, MENSAGENS.longa, false],
  [429, { error: "cota_do_dia" }, MENSAGENS.cota, false],
  [503, { error: "chat_indisponivel" }, MENSAGENS.foraDoAr, false],
  [400, { error: "entrada_invalida" }, MENSAGENS.foraDoAr, false],
])("o status %i vira uma frase", async (status, corpo, frase, relerConta) => {
  const { chamar, aoPerderAcesso } = comResposta(status, corpo);
  await expect(chamar()).rejects.toThrow(frase);
  expect(aoPerderAcesso).toHaveBeenCalledTimes(relerConta ? 1 : 0);
});

it("a rede caída vira frase, e o cancelamento passa intacto", async () => {
  const semRede = criarChatFetch({
    fetchImpl: async () => {
      throw new TypeError("fetch failed");
    },
    aoPerderAcesso: () => {},
  });
  await expect(semRede("/api/chat", {})).rejects.toThrow(MENSAGENS.rede);

  const cancelado = new DOMException("parou", "AbortError");
  const parado = criarChatFetch({
    fetchImpl: async () => {
      throw cancelado;
    },
    aoPerderAcesso: () => {},
  });
  await expect(parado("/api/chat", {})).rejects.toBe(cancelado);
});
