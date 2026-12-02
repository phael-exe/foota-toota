import { useSyncExternalStore } from "react";

// A última liga escolhida na página de predições, guardada no navegador para a próxima visita.
// "" é "todas as ligas", e também fica guardada. Sem acesso ao armazenamento (aba anônima, por
// exemplo), vale só até recarregar.
const CHAVE = "ssh:liga-das-predicoes";
let naMemoria: string | undefined;
const avisos = new Set<() => void>();

function ler(): string | undefined {
  try {
    return window.localStorage.getItem(CHAVE) ?? undefined;
  } catch {
    return naMemoria;
  }
}

function gravar(ligaId: string | undefined) {
  naMemoria = ligaId;
  try {
    if (ligaId === undefined) window.localStorage.removeItem(CHAVE);
    else window.localStorage.setItem(CHAVE, ligaId);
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

/** A liga guardada (`undefined` sem escolha) e a função que guarda outra. */
export function useLigaSalva(): [string | undefined, (ligaId: string) => void] {
  // No servidor não há escolha: a página chega com todas as ligas.
  const salva = useSyncExternalStore(assinar, ler, () => undefined);
  return [salva, gravar];
}

/** Apaga a liga guardada. */
export function esquecerLigaSalva() {
  gravar(undefined);
}
