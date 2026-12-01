"use client";

import {
  getDataVersionOptions,
  listLeaguesOptions,
  listMatchesOptions,
  type Partida,
} from "@soccer-hub/api-client";
import { Notice, PageHeader, PredictionBar, Select, TeamBadge } from "@soccer-hub/design-system";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";
import { dia, hora } from "@/lib/datas";
import { hrefPartida, hrefTime } from "@/lib/futebol";
import { useLigaSalva } from "@/lib/liga-das-predicoes";
import { Consulta, depoisDe, LinkDeTexto, Pagina, Secao, Vazio } from "./partes";

/**
 * Os próximos jogos com predição: cada time leva à página dele, e o jogo à página do jogo.
 * `compacta` usa a faixa fina, para a lista caber num resumo (a Início).
 */
export function ListaDePredicoes({
  partidas,
  compacta = false,
}: {
  partidas: readonly Partida[];
  compacta?: boolean;
}) {
  return (
    <ol className="flex flex-col">
      {partidas.map((p) =>
        p.predicao ? (
          <li key={p.id} className="flex flex-col gap-4 border-t border-line py-5">
            <div className="flex flex-wrap items-center gap-3">
              {[p.mandante, p.visitante].map((t, i) => (
                <span key={t.id} className="flex items-center gap-3">
                  {i === 1 ? <span className="text-ink-faint">x</span> : null}
                  <Link href={hrefTime(t.id)} className="rounded-sm hover:underline">
                    <TeamBadge
                      name={t.nome_curto}
                      code={t.sigla ?? undefined}
                      crest={t.escudo_url}
                      size={30}
                      showName
                    />
                  </Link>
                </span>
              ))}
              <span className="ml-auto flex items-center gap-4 text-caption text-ink-muted">
                {dia(p.inicio)}, {hora(p.inicio)}
                <LinkDeTexto href={hrefPartida(p.id)}>Ver partida</LinkDeTexto>
              </span>
            </div>
            <PredictionBar
              variant={compacta ? "compact" : "bars"}
              title={false}
              home={p.predicao.probabilidades.mandante}
              draw={p.predicao.probabilidades.empate}
              away={p.predicao.probabilidades.visitante}
              homeLabel={p.mandante.nome_curto}
              awayLabel={p.visitante.nome_curto}
            />
          </li>
        ) : null,
      )}
    </ol>
  );
}

/**
 * As predições dos próximos jogos, de todas as ligas que o modelo cobre. O seletor de liga filtra
 * a lista: a escolha vai para o endereço (`?liga=`, que a página lê) e fica guardada no navegador
 * para a próxima visita. Filtrada, o pedido leva a liga à API, e a lista dela vem completa.
 */
export function TelaPredicoes({ liga: ligaDoEndereco }: { liga?: string }) {
  const versao = useQuery(getDataVersionOptions());
  const ligas = useQuery({
    ...listLeaguesOptions(),
    // Só as ligas com predição do modelo: as outras não teriam o que listar.
    select: (todas) => todas.filter((l) => l.cobertura.predicoes),
  });
  const agora = versao.data?.agora;
  const [salva, guardar] = useLigaSalva();
  const [escolhaAgora, setEscolhaAgora] = useState<string>();
  // A escolha desta visita vale mais que o endereço, e o endereço mais que a última visita.
  const candidata = escolhaAgora ?? ligaDoEndereco ?? salva;
  // Uma liga que a API não conhece (um link velho) vale como "todas". Sem a lista de ligas (o
  // pedido falhou), não há como conferir a escolha: também vale "todas", em vez de esperar sempre.
  const conhecida = !ligas.data || ligas.data.some((l) => l.id === candidata);
  const escolhida = ligas.isError || !conhecida ? "" : candidata;
  const jogos = useQuery({
    ...listMatchesOptions({
      query: { status: "agendada", de: agora, limite: 200, liga: escolhida || undefined },
    }),
    // Com uma liga pedida, espera a lista de ligas dizer se ela existe (ou falhar).
    enabled: !!agora && (!candidata || !!ligas.data || ligas.isError),
  });

  const escolher = (ligaId: string) => {
    setEscolhaAgora(ligaId);
    guardar(ligaId);
    const endereco = new URL(window.location.href);
    if (ligaId) endereco.searchParams.set("liga", ligaId);
    else endereco.searchParams.delete("liga");
    window.history.replaceState(null, "", endereco);
  };

  return (
    <Pagina>
      <PageHeader
        breadcrumb={["Smart Soccer Hub"]}
        title="Predições"
        subtitle="Mandante, empate e visitante nos próximos jogos (horário de Brasília)"
      />
      <Notice title="Do modelo do time de dados">
        Um modelo por liga, atualizado uma vez por dia com os dados novos. Liga sem modelo fica sem
        predição. <LinkDeTexto href="/sobre-o-modelo">Como o modelo funciona</LinkDeTexto>
      </Notice>
      {ligas.data && ligas.data.length > 1 ? (
        <div className="flex flex-wrap items-center gap-3">
          <Select
            label="Liga"
            value={escolhida}
            onChange={(e) => escolher(e.target.value)}
            options={[
              { value: "", label: "Todas as ligas" },
              ...ligas.data.map((l) => ({ value: l.id, label: l.nome })),
            ]}
          />
        </div>
      ) : null}
      <Consulta consulta={depoisDe(versao, jogos)} o_que="as predições">
        {(lista) => {
          const comPredicao = lista.filter((p) => p.predicao);
          if (!comPredicao.length)
            return (
              <Vazio>
                {escolhida
                  ? "Nenhum jogo agendado com predição nesta liga."
                  : "Nenhum jogo agendado com predição."}
              </Vazio>
            );
          const porLiga = new Map<string, Partida[]>();
          for (const p of comPredicao)
            porLiga.set(p.liga_id, [...(porLiga.get(p.liga_id) ?? []), p]);
          return [...porLiga].map(([ligaId, partidas]) => {
            const liga = ligas.data?.find((l) => l.id === ligaId);
            return (
              <Secao key={ligaId} id={`predicoes-${ligaId}`} titulo={liga?.nome ?? ligaId}>
                <ListaDePredicoes partidas={partidas} compacta />
              </Secao>
            );
          });
        }}
      </Consulta>
    </Pagina>
  );
}
