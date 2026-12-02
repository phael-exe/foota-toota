import { useSyncExternalStore } from "react";

// Se a lateral das conversas antigas está aberta, na escolha de cada visitante, guardada no
// navegador dele. Sem acesso ao armazenamento (aba anônima, por exemplo), vale só até recarregar.
const CHAVE = "ssh:conversas-abertas";
let naMemoria: boolean | undefined;
const avisos = new Set<() => void>();

function ler(): boolean {
  try {
    const guardada = window.localStorage.getItem(CHAVE);
    return guardada === null ? true : guardada === "1";
  } catch {
    return naMemoria ?? true;
  }
}

function gravar(abertas: boolean | undefined) {
  naMemoria = abertas;
  try {
    if (abertas === undefined) window.localStorage.removeItem(CHAVE);
    else window.localStorage.setItem(CHAVE, abertas ? "1" : "0");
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

/**
 * A lateral das conversas: aberta ou recolhida, e o botão que alterna. Sem escolha guardada, ela
 * começa aberta, também no servidor e no primeiro desenho do navegador (o HTML bate dos dois lados).
 */
export function usePainelDeConversas(): [boolean, () => void] {
  const abertas = useSyncExternalStore(assinar, ler, () => true);
  return [abertas, () => gravar(!abertas)];
}

/** Apaga a escolha guardada: a lateral volta a abrir aberta. */
export function esquecerPainelDeConversas() {
  gravar(undefined);
}
