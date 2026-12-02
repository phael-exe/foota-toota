import { useEffect } from "react";

// O mesmo modelo do `title.template` do layout: as telas com dado da API só sabem o nome no cliente.
const SITE = "Smart Soccer Hub";

/** Põe o título da aba ("Arsenal · Smart Soccer Hub") assim que o nome chega; antes, fica o do layout. */
export function useTitulo(titulo: string | undefined) {
  useEffect(() => {
    if (titulo) document.title = `${titulo} · ${SITE}`;
  }, [titulo]);
}
