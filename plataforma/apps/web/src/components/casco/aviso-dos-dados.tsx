"use client";

import { getDataVersionOptions } from "@soccer-hub/api-client";
import { StatusChip } from "@soccer-hub/design-system";
import { useQuery } from "@tanstack/react-query";
import { diaCompleto, hora } from "@/lib/datas";

/** De quando são os dados: a exportação é manual, a cada rodada, e nem sempre é de hoje. */
export function AvisoDosDados() {
  const { data } = useQuery(getDataVersionOptions());
  if (!data) return null;
  const quando = `${diaCompleto(data.exportada_em)}, ${hora(data.exportada_em)}`;
  return (
    <p
      role="status"
      className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-line px-4 py-2.5 text-caption text-ink-muted lg:px-10"
    >
      <StatusChip tone="outline">{data.amostra ? "Amostra" : "Dados"}</StatusChip>
      <span>
        {data.amostra
          ? `Dados de amostra da exportação de ${quando}.`
          : `Dados da exportação de ${quando}, do time de dados.`}{" "}
        Horários de Brasília.
      </span>
    </p>
  );
}
