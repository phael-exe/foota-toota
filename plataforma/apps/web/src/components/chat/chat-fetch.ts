// O texto do Error lançado aqui é o que aparece na conversa: cada recusa da API vira uma frase.
export const MENSAGENS = {
  rede: "Não consegui falar com o assistente. Confira a conexão e tente de novo.",
  sessao: "Sua sessão terminou. Entre de novo para continuar.",
  naoLiberado: "Seu acesso ao chat ainda não foi liberado.",
  longa: "A pergunta passou de 2.000 caracteres. Resuma e envie de novo.",
  cota: "Você chegou ao limite de perguntas de hoje. Volte amanhã.",
  foraDoAr: "O assistente está fora do ar agora. Tente de novo em instantes.",
} as const;

export type FetchLike = (url: string, init: RequestInit) => Promise<Response>;

function cancelado(erro: unknown): boolean {
  return erro instanceof DOMException && erro.name === "AbortError";
}

/**
 * O fetch do HttpAgent. `aoPerderAcesso` roda no 401 e no 403: a tela relê o /me e troca o chat pelo
 * login ou pelo aviso. O cancelamento (o botão de parar) passa intacto.
 */
export function criarChatFetch({
  fetchImpl = (url, init) => fetch(url, init),
  aoPerderAcesso,
}: {
  fetchImpl?: FetchLike;
  aoPerderAcesso: () => void;
}): FetchLike {
  return async (url, init) => {
    let resposta: Response;
    try {
      resposta = await fetchImpl(url, init);
    } catch (erro) {
      if (cancelado(erro)) throw erro;
      throw new Error(MENSAGENS.rede);
    }
    if (resposta.ok) return resposta;
    const corpo = (await resposta.json().catch(() => null)) as { error?: unknown } | null;
    if (resposta.status === 401 || resposta.status === 403) {
      aoPerderAcesso();
      throw new Error(resposta.status === 401 ? MENSAGENS.sessao : MENSAGENS.naoLiberado);
    }
    if (resposta.status === 400 && corpo?.error === "pergunta_longa") {
      throw new Error(MENSAGENS.longa);
    }
    if (resposta.status === 429) throw new Error(MENSAGENS.cota);
    throw new Error(MENSAGENS.foraDoAr);
  };
}
