import type {
  ExportedMessageRepositoryItem,
  ThreadHistoryAdapter,
  ThreadMessageLike,
} from "@assistant-ui/react";
import { ExportedMessageRepository } from "@assistant-ui/react";
import type { DetalheDaConversa } from "@soccer-hub/api-client";
import { lerVideo, type VideoDoChat } from "@/lib/video";

// A conversa vive na aba (ADR 0011): sobrevive a trocar de página e a recarregar, some ao fechar.
const CHAVE = "soccer-hub:chat";
// A ferramenta cujo resultado o cartão de vídeo mostra (ADR 0014).
const FERRAMENTA_DE_VIDEO = "buscar_video";

type Guardada = {
  id: string;
  role: "user" | "assistant";
  texto: string;
  // O vídeo da resposta: sem ele, o cartão sumiria ao trocar de página e voltar ao chat.
  video?: VideoDoChat;
};
export type Conversa = { threadId: string; mensagens: Guardada[] };

function ler(): Conversa | null {
  try {
    const bruto = sessionStorage.getItem(CHAVE);
    const conversa = bruto ? (JSON.parse(bruto) as Conversa) : null;
    return conversa && Array.isArray(conversa.mensagens) ? conversa : null;
  } catch {
    return null;
  }
}

function gravar(conversa: Conversa) {
  try {
    sessionStorage.setItem(CHAVE, JSON.stringify(conversa));
  } catch {
    // Sem o armazenamento (aba privada, cota cheia), a conversa só não sobrevive à página.
  }
}

/** A conversa da aba, ou uma nova. */
export function conversaDaAba(): Conversa {
  const conversa = ler() ?? { threadId: crypto.randomUUID(), mensagens: [] };
  gravar(conversa);
  return conversa;
}

/**
 * Faz da conversa guardada no servidor (ADR 0015) a conversa da aba: o `threadId` dela volta a ser o
 * da aba, e as próximas perguntas entram nela. O vídeo passa pela mesma validação do que vem da rede.
 */
export function abrirConversa(detalhe: DetalheDaConversa): Conversa {
  const mensagens: Guardada[] = detalhe.mensagens.map((m) => {
    const video = m.video ? lerVideo({ video: m.video }) : null;
    return { id: m.id, role: m.role, texto: m.texto, ...(video ? { video } : {}) };
  });
  const conversa = { threadId: detalhe.thread_id, mensagens };
  gravar(conversa);
  // Quem abriu usa a conversa devolvida, e não o que ficou na aba: gravar pode falhar (cota cheia).
  return conversa;
}

export function esquecerConversa() {
  try {
    sessionStorage.removeItem(CHAVE);
  } catch {
    // Nada a apagar.
  }
}

function texto(item: ExportedMessageRepositoryItem): string {
  return item.message.content
    .map((parte) => (parte.type === "text" ? parte.text : ""))
    .join("")
    .trim();
}

/** O vídeo que a resposta trouxe, se a busca de vídeo terminou com um de verdade. */
function videoDe(item: ExportedMessageRepositoryItem): VideoDoChat | undefined {
  for (const parte of item.message.content) {
    if (parte.type === "tool-call" && parte.toolName === FERRAMENTA_DE_VIDEO) {
      const video = lerVideo(parte.result);
      if (video) return video;
    }
  }
  return undefined;
}

function guardar(item: ExportedMessageRepositoryItem, threadId?: string) {
  const { role, id } = item.message;
  const conteudo = texto(item);
  const video = role === "assistant" ? videoDe(item) : undefined;
  // O texto e o vídeo: as outras consultas do assistente e os erros não voltam na próxima
  // pergunta (o agente recebe só o texto).
  if ((role !== "user" && role !== "assistant") || (!conteudo && !video)) return;
  const conversa = ler();
  // Na aba ficou outra conversa (a gravação da que foi aberta falhou): não mistura as duas.
  if (!conversa || (threadId && conversa.threadId !== threadId)) return;
  const outras = conversa.mensagens.filter((m) => m.id !== id);
  const guardada: Guardada = { id, role, texto: conteudo, ...(video ? { video } : {}) };
  gravar({ ...conversa, mensagens: [...outras, guardada] });
}

/** A mensagem guardada como o assistant-ui a espera: o vídeo volta como a consulta já terminada. */
function mensagemGuardada(m: Guardada): ThreadMessageLike {
  // O que está no sessionStorage passa pela mesma validação do que vem da rede.
  const video = m.video
    ? lerVideo({
        video: { video_id: m.video.videoId, titulo: m.video.titulo, canal: m.video.canal },
      })
    : null;
  const partes: Exclude<ThreadMessageLike["content"], string>[number][] = [];
  if (video) {
    partes.push({
      type: "tool-call",
      toolCallId: `video-${m.id}`,
      toolName: FERRAMENTA_DE_VIDEO,
      args: {},
      result: { video: { video_id: video.videoId, titulo: video.titulo, canal: video.canal } },
    });
  }
  if (m.texto) partes.push({ type: "text", text: m.texto });
  return { id: m.id, role: m.role, content: partes };
}

/** O histórico do assistant-ui guardado no sessionStorage: o texto de cada mensagem e o vídeo. */
export function historicoDaAba(mensagens: Guardada[], threadId?: string): ThreadHistoryAdapter {
  return {
    async load() {
      return ExportedMessageRepository.fromArray(mensagens.map(mensagemGuardada));
    },
    async append(item) {
      guardar(item, threadId);
    },
    async update(item) {
      guardar(item, threadId);
    },
  };
}
