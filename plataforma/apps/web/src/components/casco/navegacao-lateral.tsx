"use client";

import { getMeQueryKey, logoutMutation } from "@soccer-hub/api-client";
import { Button, IconButton, Sidebar } from "@soccer-hub/design-system";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { LOGIN_URL, useConta } from "@/lib/meu-time";
import { ativo, GRUPOS, MEU_TIME } from "./itens";

/** `recolhida`: só os ícones, e o entrar vira um botão de ícone que cabe na largura estreita. */
export function NavegacaoLateral({ recolhida = false }: { recolhida?: boolean }) {
  const caminho = usePathname();
  const queryClient = useQueryClient();
  const { carregando, usuario: conta, meuTime } = useConta();
  const logout = useMutation({
    ...logoutMutation(),
    onSettled: () => queryClient.invalidateQueries({ queryKey: getMeQueryKey() }),
  });

  const usuario = conta
    ? {
        name: conta.name,
        role: meuTime ? `Torce para o ${meuTime.nome_curto}` : "Conta Google",
        src: conta.picture_url,
        team: meuTime
          ? {
              name: meuTime.nome_curto,
              code: meuTime.sigla ?? undefined,
              crest: meuTime.escudo_url,
            }
          : undefined,
        action: (
          <IconButton
            icon="logout"
            label="Sair"
            onClick={() => logout.mutate({})}
            disabled={logout.isPending}
          />
        ),
      }
    : {
        name: "Visitante",
        role: "Sem conta",
        action: carregando ? null : recolhida ? (
          <IconButton href={LOGIN_URL} icon="user" label="Entrar com Google" variant="solid" />
        ) : (
          <Button href={LOGIN_URL} size="sm" aria-label="Entrar com Google">
            Entrar
          </Button>
        ),
      };

  // "Meu time" só existe para quem tem conta: entra logo depois da Início.
  const grupos = conta ? [{ items: [...GRUPOS[0]!.items, MEU_TIME] }, ...GRUPOS.slice(1)] : GRUPOS;

  return (
    <Sidebar
      linkAs={Link}
      collapsed={recolhida}
      className="min-h-0 flex-1 border-r-0 bg-transparent px-0 pt-0"
      groups={grupos.map((grupo) => ({
        ...grupo,
        items: grupo.items.map((item) => ({ ...item, active: ativo(item.href, caminho) })),
      }))}
      user={usuario}
    />
  );
}
