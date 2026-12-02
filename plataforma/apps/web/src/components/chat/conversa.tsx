"use client";

import {
  AuiIf,
  ComposerPrimitive,
  ErrorPrimitive,
  MessagePrimitive,
  type ToolCallMessagePartProps,
  ThreadPrimitive,
  useAui,
  useAuiState,
} from "@assistant-ui/react";
import { listConversationsQueryKey } from "@soccer-hub/api-client";
import {
  Alert,
  ChatComposer,
  ChatMessage,
  IconButton,
  cn,
  StatusChip,
  Tag,
  ToolActivity,
  VideoCard,
} from "@soccer-hub/design-system";
import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { lerVideo } from "@/lib/video";
import { rotuloDaFerramenta } from "./ferramentas";
import { TextoEmMarkdown } from "./markdown";

export const TAMANHO_MAXIMO = 2000;
export const TITULO_DO_CHAT = "Pergunte sobre ligas, jogos, times e predições";
export const SUBTITULO_DO_CHAT =
  "As respostas usam os dados da plataforma e dizem de quando eles são.";

/**
 * Quando uma resposta termina, a API já gravou a troca (ADR 0015): a lista de conversas se recarrega
 * e a conversa nova (ou a que ganhou mensagens) aparece nela.
 */
function useAtualizarAListaAoTerminar() {
  const queryClient = useQueryClient();
  const rodando = useAuiState((s) => s.thread.isRunning);
  const estavaRodando = useRef(rodando);
  useEffect(() => {
    if (estavaRodando.current && !rodando) {
      queryClient.invalidateQueries({ queryKey: listConversationsQueryKey() });
    }
    estavaRodando.current = rodando;
  }, [rodando, queryClient]);
}

/**
 * A conversa, sem moldura: vazia, a saudação, o campo e as sugestões ficam no meio da área; com
 * mensagens, elas ocupam a área (rolando) e o campo fica preso embaixo. O campo é o mesmo elemento
 * nos dois estados, para a primeira pergunta não tirar o foco dele. Fica dentro do
 * `ChatRuntimeProvider`.
 */
export function Conversa({ sugestoes, pergunta }: { sugestoes: string[]; pergunta?: string }) {
  useAtualizarAListaAoTerminar();
  const vazia = useAuiState((s) => s.thread.messages.length === 0);
  return (
    <ThreadPrimitive.Root
      className={cn(
        // A altura é a da tela menos o casco (aviso dos dados, margens e rodapé) e, quando ela
        // aparece, a faixa de notícias (h-10).
        "flex h-[calc(100dvh-calc(var(--spacing)*82))] min-h-96 min-w-0 flex-col gap-5",
        "com-faixa:h-[calc(100dvh-calc(var(--spacing)*92))]",
        "lg:h-[calc(100dvh-calc(var(--spacing)*38))] lg:com-faixa:h-[calc(100dvh-calc(var(--spacing)*48))]",
        vazia && "justify-center",
      )}
    >
      <Saudacao vazia={vazia} />
      <ThreadPrimitive.Viewport
        className={cn("min-h-0 flex-col overflow-y-auto", vazia ? "hidden" : "flex flex-1")}
      >
        <div className="mx-auto flex w-full max-w-3xl flex-col gap-7 px-1 py-4">
          <ThreadPrimitive.Messages>{() => <Mensagem />}</ThreadPrimitive.Messages>
        </div>
      </ThreadPrimitive.Viewport>
      <Campo pergunta={pergunta} />
      {vazia ? <Sugestoes sugestoes={sugestoes} /> : null}
    </ThreadPrimitive.Root>
  );
}

/** Vazia, a conversa abre com o título; com mensagens, o título fica só para o leitor de tela. */
function Saudacao({ vazia }: { vazia: boolean }) {
  if (!vazia) return <h1 className="sr-only">{TITULO_DO_CHAT}</h1>;
  return (
    <div className="flex flex-col items-center gap-2 text-center">
      <span className="text-kicker text-accent-ink uppercase">Assistente</span>
      <h1 className="text-title-lg">{TITULO_DO_CHAT}</h1>
      <p className="text-body text-ink-soft">{SUBTITULO_DO_CHAT}</p>
    </div>
  );
}

function Sugestoes({ sugestoes }: { sugestoes: string[] }) {
  return (
    <div className="mx-auto flex w-full max-w-3xl flex-wrap justify-center gap-2">
      {sugestoes.map((s) => (
        <ThreadPrimitive.Suggestion
          key={s}
          prompt={s}
          send
          className="cursor-pointer rounded-pill focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
        >
          <Tag>{s}</Tag>
        </ThreadPrimitive.Suggestion>
      ))}
    </div>
  );
}

function Mensagem() {
  const papel = useAuiState((s) => s.message.role);
  if (papel === "user") {
    return (
      <MessagePrimitive.Root>
        <ChatMessage role="user">
          <MessagePrimitive.Parts />
        </ChatMessage>
      </MessagePrimitive.Root>
    );
  }
  return (
    <MessagePrimitive.Root>
      <ChatMessage role="assistant">
        <MessagePrimitive.Parts
          components={{ Text: TextoEmMarkdown, tools: { Fallback: Ferramenta } }}
        />
        <AuiIf
          condition={(s) => s.message.status?.type === "running" && s.message.content.length === 0}
        >
          <StatusChip tone="outline" dot className="self-start">
            Pensando
          </StatusChip>
        </AuiIf>
        <MessagePrimitive.Error>
          {/* O Alert já é o role="alert": o Root do assistant-ui repetiria o anúncio. */}
          <Alert title="Não deu para responder">
            <ErrorPrimitive.Message />
          </Alert>
        </MessagePrimitive.Error>
      </ChatMessage>
    </MessagePrimitive.Root>
  );
}

function Ferramenta({ toolName, status, result }: ToolCallMessagePartProps) {
  // A exceção é a busca de vídeo (ADR 0014): termina com o vídeo, e ele vira o cartão da conversa.
  const video = toolName === "buscar_video" ? lerVideo(result) : null;
  if (video) {
    return <VideoCard videoId={video.videoId} titulo={video.titulo} canal={video.canal} />;
  }
  // Nas outras, os agentes mandam só "concluída" ou "falhou": o dado consultado fica com eles.
  const estado =
    status.type === "running"
      ? "running"
      : status.type === "incomplete" || result === "falhou"
        ? "failed"
        : "done";
  return (
    <ToolActivity label={rotuloDaFerramenta(toolName)} status={estado} className="self-start" />
  );
}

function Campo({ pergunta }: { pergunta?: string }) {
  const aui = useAui();
  const preenchido = useRef(false);
  useEffect(() => {
    // A pergunta que veio no endereço (de outra tela) entra no campo, sem enviar.
    if (pergunta && !preenchido.current) {
      preenchido.current = true;
      aui.composer().setText(pergunta.slice(0, TAMANHO_MAXIMO));
    }
  }, [aui, pergunta]);
  return (
    <ComposerPrimitive.Root className="mx-auto w-full max-w-3xl">
      <ChatComposer>
        <ComposerPrimitive.Input
          rows={1}
          maxLength={TAMANHO_MAXIMO}
          aria-label="Sua pergunta"
          placeholder="Pergunte sobre ligas, jogos, times e predições…"
        />
        <AuiIf condition={(s) => !s.composer.canCancel}>
          <ComposerPrimitive.Send asChild>
            <IconButton icon="send" label="Enviar" variant="solid" />
          </ComposerPrimitive.Send>
        </AuiIf>
        <AuiIf condition={(s) => s.composer.canCancel}>
          <ComposerPrimitive.Cancel asChild>
            <IconButton icon="close" label="Parar" variant="outline" />
          </ComposerPrimitive.Cancel>
        </AuiIf>
      </ChatComposer>
    </ComposerPrimitive.Root>
  );
}
