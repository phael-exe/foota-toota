"use client";

/**
 * O único ponto do web que conhece o AG-UI (ADR 0011): o stream do chat fica fora do cliente gerado.
 * Trocar o adaptador ou a biblioteca de chat mexe só neste arquivo.
 */
import { HttpAgent } from "@ag-ui/client";
import { AssistantRuntimeProvider } from "@assistant-ui/react";
import { useAgUiRuntime } from "@assistant-ui/react-ag-ui";
import { getMeQueryKey } from "@soccer-hub/api-client";
import { useQueryClient } from "@tanstack/react-query";
import { type ReactNode, useMemo, useState } from "react";
import { criarChatFetch } from "./chat-fetch";
import { type Conversa, conversaDaAba, historicoDaAba } from "./historico";

/** `conversa` é a que a tela abriu; sem ela, vale a da aba. */
export function ChatRuntimeProvider({
  children,
  conversa: aberta,
}: {
  children: ReactNode;
  conversa?: Conversa;
}) {
  const queryClient = useQueryClient();
  // Lida uma vez, na montagem: a conversa nova remonta o provedor (a `key` de quem o usa).
  const [conversa] = useState(() => aberta ?? conversaDaAba());
  const agent = useMemo(
    () =>
      new HttpAgent({
        // Absoluta: o mesmo endereço no navegador, e o fetch do Node (nos testes) exige origem.
        url: new URL("/api/chat", window.location.href).toString(),
        threadId: conversa.threadId,
        fetch: criarChatFetch({
          aoPerderAcesso: () => queryClient.invalidateQueries({ queryKey: getMeQueryKey() }),
        }),
      }),
    [conversa.threadId, queryClient],
  );
  const history = useMemo(
    () => historicoDaAba(conversa.mensagens, conversa.threadId),
    [conversa.mensagens, conversa.threadId],
  );
  const runtime = useAgUiRuntime({ agent, adapters: { history } });
  return <AssistantRuntimeProvider runtime={runtime}>{children}</AssistantRuntimeProvider>;
}
