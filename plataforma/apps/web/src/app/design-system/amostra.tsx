import type { ReactNode } from "react";

/** Uma amostra da vitrine: o E2E de fidelidade a acha pelo `data-amostra`. */
export function Amostra({ nome, children }: { nome: string; children: ReactNode }) {
  return (
    <section data-amostra={nome} className="flex flex-col gap-3 border-t border-line pt-5">
      <h3 className="text-label text-ink-faint uppercase">{nome}</h3>
      <div className="flex flex-wrap items-start gap-4">{children}</div>
    </section>
  );
}
