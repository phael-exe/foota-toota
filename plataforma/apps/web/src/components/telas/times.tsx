"use client";

import { listLeaguesOptions, listTeamsOptions, type Liga } from "@soccer-hub/api-client";
import { PageHeader, TeamBadge } from "@soccer-hub/design-system";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { hrefTime } from "@/lib/futebol";
import { Consulta, Pagina, Secao } from "./partes";

export function TelaTimes() {
  const ligas = useQuery(listLeaguesOptions());
  return (
    <Pagina>
      <PageHeader
        breadcrumb={["Smart Soccer Hub"]}
        title="Times"
        subtitle="Os times da temporada atual de cada liga"
      />
      <Consulta consulta={ligas} o_que="as ligas">
        {(lista) => lista.map((l) => <TimesDaLiga key={l.id} liga={l} />)}
      </Consulta>
    </Pagina>
  );
}

function TimesDaLiga({ liga }: { liga: Liga }) {
  const times = useQuery(listTeamsOptions({ path: { liga_id: liga.id } }));
  return (
    <Secao id={`times-${liga.id}`} titulo={liga.nome}>
      <Consulta consulta={times} o_que="os times">
        {(lista) => (
          <ul className="grid grid-cols-1 gap-2 sm:grid-cols-2 xl:grid-cols-4">
            {lista.map((t) => (
              <li key={t.id}>
                <Link
                  href={hrefTime(t.id)}
                  className="flex rounded-md px-2 py-2 hover:bg-surface-raised"
                >
                  <TeamBadge
                    name={t.nome_curto}
                    code={t.sigla ?? undefined}
                    crest={t.escudo_url}
                    size={30}
                    showName
                  />
                </Link>
              </li>
            ))}
          </ul>
        )}
      </Consulta>
    </Secao>
  );
}
