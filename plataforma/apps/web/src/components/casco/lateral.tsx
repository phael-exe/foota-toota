"use client";

import marca from "@soccer-hub/design-system/assets/logo/ssh-wordmark-inverse.svg";
import simbolo from "@soccer-hub/design-system/assets/logo/ssh-mark-inverse.svg";
import { cn, IconButton } from "@soccer-hub/design-system";
import Image from "next/image";
import Link from "next/link";
import { useSyncExternalStore } from "react";
import { NavegacaoLateral } from "./navegacao-lateral";

// A escolha de cada visitante fica no navegador dele. Sem acesso ao armazenamento (aba anônima,
// por exemplo), ela vale só até recarregar.
const CHAVE = "ssh:lateral-recolhida";
let naMemoria = false;
const avisos = new Set<() => void>();

function lerPreferencia(): boolean {
  try {
    return window.localStorage.getItem(CHAVE) === "1";
  } catch {
    return naMemoria;
  }
}

function gravarPreferencia(recolhida: boolean) {
  naMemoria = recolhida;
  try {
    window.localStorage.setItem(CHAVE, recolhida ? "1" : "0");
  } catch {
    // fica só na memória
  }
  avisos.forEach((avisar) => avisar());
}

function assinar(avisar: () => void) {
  avisos.add(avisar);
  window.addEventListener("storage", avisar);
  return () => {
    avisos.delete(avisar);
    window.removeEventListener("storage", avisar);
  };
}

/** A lateral do desktop: expandida, com o logotipo e os nomes; recolhida, só o símbolo e os ícones. */
export function Lateral() {
  // No servidor, e no primeiro desenho do navegador, ela vem expandida: o HTML bate dos dois lados.
  const recolhida = useSyncExternalStore(assinar, lerPreferencia, () => false);

  return (
    <aside
      className={cn(
        "sticky top-0 hidden h-screen flex-none flex-col gap-6 overflow-y-auto border-r border-line bg-surface-sunken py-7 lg:flex",
        recolhida ? "w-20 items-center px-2" : "w-70 px-4",
      )}
    >
      <div className={cn("flex items-center", recolhida ? "flex-col gap-4" : "justify-between")}>
        <Link href="/" className={cn(!recolhida && "ml-2")}>
          <Image
            src={recolhida ? simbolo : marca}
            alt="Smart Soccer Hub, ir para o início"
            className={recolhida ? "size-8" : "h-6.5 w-auto"}
            priority
          />
        </Link>
        <IconButton
          icon="panel"
          label={recolhida ? "Expandir o menu" : "Recolher o menu"}
          aria-expanded={!recolhida}
          onClick={() => gravarPreferencia(!recolhida)}
        />
      </div>
      <NavegacaoLateral recolhida={recolhida} />
    </aside>
  );
}
