"use client";

import {
  getDataVersionOptions,
  listLeaguesOptions,
  listMatchCardsOptions,
} from "@soccer-hub/api-client";
import { MatchCard, PageHeader } from "@soccer-hub/design-system";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { diaCompleto, diaIso, meioDia, somarDias } from "@/lib/datas";
import { cardDaPartida } from "@/lib/futebol";
import { CardComLink, depoisDe, Consulta, Pagina, Secao, Vazio } from "./partes";

/** Os jogos de um dia, de todas as ligas; sem dia, o de hoje (o "agora" dos dados). */
export function TelaPartidas({ dia }: { dia?: string }) {
  const versao = useQuery(getDataVersionOptions());
  const ligas = useQuery(listLeaguesOptions());
  const alvo = dia ?? (versao.data ? diaIso(versao.data.agora) : undefined);
  const jogos = useQuery({
    ...listMatchCardsOptions({ query: { data: alvo, limite: 200 } }),
    enabled: !!alvo,
  });
  const nome = (id: string) => ligas.data?.find((l) => l.id === id)?.nome ?? id;
  // As seções na ordem das ligas (a da API), não na do primeiro jogo do dia.
  const posicao = (id: string) => {
    const i = ligas.data?.findIndex((l) => l.id === id) ?? -1;
    return i < 0 ? Number.MAX_SAFE_INTEGER : i;
  };

  return (
    <Pagina>
      <PageHeader
        breadcrumb={["Smart Soccer Hub"]}
        date={alvo ? diaCompleto(meioDia(alvo)) : undefined}
        title="Partidas"
        subtitle="Os jogos do dia, de todas as ligas (horário de Brasília)"
        actions={
          alvo ? (
            <nav aria-label="Outros dias" className="flex gap-2">
              <Link
                href={`/partidas?data=${somarDias(alvo, -1)}`}
                className="rounded-md border border-line px-3 py-2 text-body-sm text-ink-soft hover:bg-surface-raised"
              >
                Dia anterior
              </Link>
              <Link
                href={`/partidas?data=${somarDias(alvo, 1)}`}
                className="rounded-md border border-line px-3 py-2 text-body-sm text-ink-soft hover:bg-surface-raised"
              >
                Dia seguinte
              </Link>
            </nav>
          ) : null
        }
      />
      {alvo ? (
        <Consulta consulta={dia ? jogos : depoisDe(versao, jogos)} o_que="as partidas">
          {(lista) => {
            if (!lista.length) return <Vazio>Nenhum jogo neste dia.</Vazio>;
            const porLiga = new Map<string, typeof lista>();
            for (const c of lista)
              porLiga.set(c.partida.liga_id, [...(porLiga.get(c.partida.liga_id) ?? []), c]);
            const secoes = [...porLiga].sort(([a], [b]) => posicao(a) - posicao(b));
            return secoes.map(([ligaId, cartoes]) => (
              <Secao key={ligaId} id={`liga-${ligaId}`} titulo={nome(ligaId)}>
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2 2xl:grid-cols-3">
                  {cartoes.map((c) => (
                    <CardComLink key={c.partida.id} partida={c.partida}>
                      <MatchCard {...cardDaPartida(c.partida, nome(ligaId), c)} />
                    </CardComLink>
                  ))}
                </div>
              </Secao>
            ));
          }}
        </Consulta>
      ) : null}
    </Pagina>
  );
}
