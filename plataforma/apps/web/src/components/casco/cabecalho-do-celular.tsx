"use client";

import simbolo from "@soccer-hub/design-system/assets/logo/ssh-mark-inverse.svg";
import { getMeQueryKey, logoutMutation } from "@soccer-hub/api-client";
import { Avatar, Button, Icon, TeamBadge } from "@soccer-hub/design-system";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import Image from "next/image";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { LOGIN_URL, useConta } from "@/lib/meu-time";

/** O topo do celular: o símbolo e, no canto, a conta (o time, entrar e sair). */
export function CabecalhoDoCelular() {
  const caminho = usePathname();
  const queryClient = useQueryClient();
  const { carregando, usuario, meuTime } = useConta();
  const logout = useMutation({
    ...logoutMutation(),
    onSettled: () => queryClient.invalidateQueries({ queryKey: getMeQueryKey() }),
  });
  const [aberta, setAberta] = useState(false);
  const painel = useRef<HTMLDivElement>(null);

  // Fecha ao trocar de página, ao apertar Esc e ao tocar fora.
  const [caminhoAberto, setCaminhoAberto] = useState(caminho);
  if (caminhoAberto !== caminho) {
    setCaminhoAberto(caminho);
    setAberta(false);
  }
  useEffect(() => {
    if (!aberta) return;
    const fechar = (e: KeyboardEvent | PointerEvent) => {
      if (
        e instanceof KeyboardEvent
          ? e.key === "Escape"
          : !painel.current?.contains(e.target as Node)
      )
        setAberta(false);
    };
    document.addEventListener("keydown", fechar);
    document.addEventListener("pointerdown", fechar);
    return () => {
      document.removeEventListener("keydown", fechar);
      document.removeEventListener("pointerdown", fechar);
    };
  }, [aberta]);

  return (
    <header className="flex items-center justify-between border-b border-line bg-surface-sunken px-4 py-2.5 lg:hidden">
      <Link href="/">
        <Image src={simbolo} alt="Smart Soccer Hub, ir para o início" className="size-8" priority />
      </Link>
      <div ref={painel} className="relative">
        <button
          type="button"
          aria-expanded={aberta}
          aria-controls="conta-no-celular"
          aria-label={usuario ? `Conta de ${usuario.name}` : "Conta"}
          onClick={() => setAberta((a) => !a)}
          className="flex cursor-pointer items-center gap-2 rounded-pill p-1 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-focus-ring"
        >
          {usuario ? (
            <Avatar name={usuario.name} src={usuario.picture_url} size={32} decorative />
          ) : (
            <span className="grid size-8 place-items-center rounded-pill bg-surface-raised text-ink-muted">
              <Icon name="user" size={18} />
            </span>
          )}
          {meuTime ? (
            <TeamBadge
              name={meuTime.nome_curto}
              code={meuTime.sigla ?? undefined}
              crest={meuTime.escudo_url}
              size={22}
              decorative
            />
          ) : null}
        </button>
        {aberta ? (
          <div
            id="conta-no-celular"
            className="absolute top-full right-0 z-20 mt-2 flex w-64 flex-col gap-3 rounded-lg border border-line bg-surface p-4"
          >
            {usuario ? (
              <>
                <span className="flex flex-col">
                  <span className="text-body-sm font-medium text-ink">{usuario.name}</span>
                  <span className="text-caption text-ink-muted">
                    {meuTime ? `Torce para o ${meuTime.nome_curto}` : "Sem time escolhido"}
                  </span>
                </span>
                <Link
                  href="/meu-time"
                  className="flex items-center gap-2 text-body-sm font-semibold text-accent-ink"
                >
                  <Icon name="heart" size={16} />
                  {meuTime ? "Meu time" : "Escolher meu time"}
                </Link>
                <Button
                  variant="secondary"
                  size="sm"
                  icon="logout"
                  onClick={() => logout.mutate({})}
                  disabled={logout.isPending}
                >
                  Sair
                </Button>
              </>
            ) : carregando ? null : (
              <>
                <span className="text-body-sm text-ink-soft">
                  Entre para escolher o seu time do coração.
                </span>
                <Button href={LOGIN_URL} size="sm">
                  Entrar com Google
                </Button>
              </>
            )}
          </div>
        ) : null}
      </div>
    </header>
  );
}
