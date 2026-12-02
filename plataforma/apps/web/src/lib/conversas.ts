import {
  deleteAllConversationsMutation,
  deleteConversationMutation,
  getConversationOptions,
  listConversationsOptions,
  listConversationsQueryKey,
  type ResumoDaConversa,
} from "@soccer-hub/api-client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { diaCurto, diaIso, hora, somarDias } from "./datas";

/** As conversas guardadas da conta (ADR 0015), na ordem em que a API manda. */
export function useConversas() {
  return useQuery(listConversationsOptions());
}

/** Abrir, apagar uma e apagar todas; apagar recarrega a lista. */
export function useGerenciarConversas() {
  const queryClient = useQueryClient();
  const recarregar = () => queryClient.invalidateQueries({ queryKey: listConversationsQueryKey() });
  const apagarUma = useMutation({ ...deleteConversationMutation(), onSuccess: recarregar });
  const apagarTudo = useMutation({ ...deleteAllConversationsMutation(), onSuccess: recarregar });
  return {
    // Sempre da API: a conversa pode ter ganhado mensagens desde a última vez que foi aberta.
    abrir: (threadId: string) =>
      queryClient.fetchQuery({
        ...getConversationOptions({ path: { thread_id: threadId } }),
        staleTime: 0,
      }),
    apagar: (threadId: string) => apagarUma.mutateAsync({ path: { thread_id: threadId } }),
    apagarTodas: () => apagarTudo.mutateAsync({}),
  };
}

/** A linha de baixo da conversa na lista: "hoje, 14:32 · 6 mensagens", "12/11 · 2 mensagens". */
export function legenda(c: ResumoDaConversa): string {
  const hoje = diaIso(new Date().toISOString());
  const dia = diaIso(c.atualizada_em);
  const quando =
    dia === hoje
      ? `hoje, ${hora(c.atualizada_em)}`
      : dia === somarDias(hoje, -1)
        ? `ontem, ${hora(c.atualizada_em)}`
        : diaCurto(c.atualizada_em);
  return `${quando} · ${c.mensagens} ${c.mensagens === 1 ? "mensagem" : "mensagens"}`;
}
