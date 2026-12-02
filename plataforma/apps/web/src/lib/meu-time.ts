import {
  clearFavoriteTeamMutation,
  getMeOptions,
  getMeQueryKey,
  setFavoriteTeamMutation,
} from "@soccer-hub/api-client";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

/** O login é da API (ADR 0004): o navegador vai até ela, e ela devolve para o site. */
export const LOGIN_URL = "/api/auth/login";

/** Quem está logado e o time do coração. Visitante (o /me responde 401) é `usuario: null`. */
export function useConta() {
  // Sem novas tentativas: o 401 do visitante é a resposta, não uma falha.
  const me = useQuery({ ...getMeOptions(), retry: false });
  const usuario = me.data && !me.isError ? me.data : null;
  return {
    carregando: me.isPending,
    usuario,
    meuTime: usuario?.time_do_coracao ?? null,
  };
}

/** Escolher ou tirar o time do coração; depois, o /me se recarrega com o time novo. */
export function useEscolherTime() {
  const queryClient = useQueryClient();
  const recarregar = () => queryClient.invalidateQueries({ queryKey: getMeQueryKey() });
  const escolha = useMutation({ ...setFavoriteTeamMutation(), onSuccess: recarregar });
  const limpeza = useMutation({ ...clearFavoriteTeamMutation(), onSuccess: recarregar });
  return {
    escolher: (timeId: string) => escolha.mutateAsync({ body: { time_id: timeId } }),
    limpar: () => limpeza.mutate({}),
    salvando: escolha.isPending || limpeza.isPending,
    falhou: escolha.isError || limpeza.isError,
  };
}
