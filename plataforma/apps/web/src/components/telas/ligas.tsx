"use client";

import { listLeaguesOptions } from "@soccer-hub/api-client";
import { DataTable, PageHeader, StatusChip } from "@soccer-hub/design-system";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { emLinha, hrefLiga } from "@/lib/futebol";
import { Consulta, Pagina, Secao } from "./partes";

export function TelaLigas() {
  const ligas = useQuery(listLeaguesOptions());
  const sim = (v: boolean) => (v ? "sim" : "não");
  return (
    <Pagina>
      <PageHeader
        breadcrumb={["Smart Soccer Hub"]}
        title="Ligas"
        subtitle="O que cada competição tem nesta fonte"
      />
      <Consulta consulta={ligas} o_que="as ligas">
        {(lista) => (
          <>
            <section aria-label="Ligas" className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {lista.map((l) => (
                <Link
                  key={l.id}
                  href={hrefLiga(l.id)}
                  className="flex flex-col gap-2 rounded-xl border border-line bg-surface p-6 hover:bg-surface-raised"
                >
                  <StatusChip tone={l.cobertura.predicoes ? "accent" : "neutral"}>
                    {l.cobertura.predicoes ? "Com predição" : "Sem predição"}
                  </StatusChip>
                  <span className="text-title">{l.nome}</span>
                  <span className="text-body-sm text-ink-muted">
                    {emLinha(l.pais, `temporada ${l.temporada_atual.rotulo}`)}
                  </span>
                </Link>
              ))}
            </section>
            <Secao id="cobertura" titulo="O que cada liga tem">
              <DataTable
                caption="Cobertura de cada liga"
                columns={[
                  { key: "liga", label: "Liga" },
                  { key: "temporadas", label: "Temporadas" },
                  { key: "tabela", label: "Classificação oficial" },
                  { key: "predicao", label: "Predição" },
                  { key: "gols", label: "Gols" },
                  { key: "estatisticas", label: "Estatísticas" },
                  { key: "odds", label: "Odds" },
                ]}
                rows={lista.map((l) => ({
                  liga: (
                    <Link href={hrefLiga(l.id)} className="font-medium text-ink">
                      {l.nome}
                    </Link>
                  ),
                  temporadas: `${l.temporadas[0]?.rotulo} a ${l.temporada_atual.rotulo}`,
                  tabela: l.cobertura.classificacao_oficial ? "sim" : "calculada dos jogos",
                  predicao: sim(l.cobertura.predicoes),
                  gols: sim(l.cobertura.gols),
                  estatisticas: sim(l.cobertura.estatisticas),
                  odds: sim(l.cobertura.odds),
                }))}
              />
            </Secao>
          </>
        )}
      </Consulta>
    </Pagina>
  );
}
