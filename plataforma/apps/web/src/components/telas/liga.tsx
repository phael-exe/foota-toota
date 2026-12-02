"use client";

import {
  getDataVersionOptions,
  getLeagueOptions,
  getStandingsOptions,
  listMatchCardsOptions,
  listMatchesOptions,
  type Liga,
} from "@soccer-hub/api-client";
import { cn, MatchCard, Notice, PageHeader, StandingsTable } from "@soccer-hub/design-system";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useConta } from "@/lib/meu-time";
import { cardDaPartida, emLinha, hrefLiga, linhaDaTabela } from "@/lib/futebol";
import { useTitulo } from "@/lib/titulo";
import { ListaDePredicoes } from "./predicoes";
import { CardComLink, depoisDe, Consulta, LinkDeTexto, Pagina, Secao, Vazio } from "./partes";

export type AbaDaLiga = "classificacao" | "jogos" | "predicoes";

const ABAS: { id: AbaDaLiga; nome: string }[] = [
  { id: "classificacao", nome: "Classificação" },
  { id: "jogos", nome: "Jogos" },
  { id: "predicoes", nome: "Predições" },
];

export function TelaLiga({
  ligaId,
  aba,
  temporada,
}: {
  ligaId: string;
  aba: AbaDaLiga;
  temporada?: number;
}) {
  const liga = useQuery(getLeagueOptions({ path: { liga_id: ligaId } }));
  useTitulo(liga.data?.nome);
  return (
    <Pagina>
      <Consulta consulta={liga} o_que="a liga">
        {(l) => (
          <>
            <PageHeader
              breadcrumb={[
                <Link key="ligas" href="/ligas">
                  Ligas
                </Link>,
                l.nome,
              ]}
              date={`Temporada ${l.temporada_atual.rotulo}`}
              title={l.nome}
              subtitle={emLinha(
                l.pais,
                `${l.temporadas.length} ${l.temporadas.length === 1 ? "temporada" : "temporadas"} na fonte`,
              )}
            />
            <nav aria-label="Seções da liga" className="flex flex-wrap gap-2">
              {ABAS.map((a) => (
                <Link
                  key={a.id}
                  href={a.id === "classificacao" ? hrefLiga(l.id) : hrefLiga(l.id, a.id)}
                  aria-current={a.id === aba ? "page" : undefined}
                  className={cn(
                    "inline-flex min-h-11 items-center rounded-md border px-4.5 text-body font-semibold",
                    a.id === aba
                      ? "border-accent-line bg-accent-wash text-accent-ink"
                      : "border-line text-ink-muted hover:text-ink",
                  )}
                >
                  {a.nome}
                </Link>
              ))}
            </nav>
            {aba === "classificacao" ? <AbaClassificacao liga={l} temporada={temporada} /> : null}
            {aba === "jogos" ? <AbaJogos liga={l} /> : null}
            {aba === "predicoes" ? <AbaPredicoes liga={l} /> : null}
          </>
        )}
      </Consulta>
    </Pagina>
  );
}

function AbaClassificacao({ liga, temporada }: { liga: Liga; temporada?: number }) {
  const router = useRouter();
  const { meuTime } = useConta();
  const ano = temporada ?? liga.temporada_atual.ano;
  const tabela = useQuery(
    getStandingsOptions({ path: { liga_id: liga.id }, query: { temporada: ano } }),
  );
  return (
    <Secao
      id="classificacao"
      titulo="Classificação"
      acao={
        <label className="flex items-center gap-2 text-body-sm text-ink-muted">
          Temporada
          <select
            value={ano}
            onChange={(e) => router.push(`${hrefLiga(liga.id)}?temporada=${e.target.value}`)}
            className="h-9.5 rounded-md border border-line bg-surface-raised px-3 text-body-sm text-ink-soft"
          >
            {[...liga.temporadas].reverse().map((t) => (
              <option key={t.ano} value={t.ano}>
                {t.rotulo}
              </option>
            ))}
          </select>
        </label>
      }
    >
      <Consulta consulta={tabela} o_que="a classificação">
        {(t) => (
          <>
            {!t.oficial ? (
              <Notice title="Calculada pela plataforma">
                A fonte não traz a classificação oficial desta temporada: ela foi calculada dos
                jogos (3 pontos por vitória; desempate por saldo e gols marcados). Os critérios
                oficiais da liga podem ordenar empates de outro jeito.
              </Notice>
            ) : null}
            <StandingsTable
              linkAs={Link}
              caption={`Classificação ${t.temporada.rotulo}`}
              rows={t.linhas.map((l) => linhaDaTabela(l, meuTime?.id))}
            />
            {liga.zonas.length ? (
              <p className="flex flex-wrap gap-x-5 gap-y-1 text-body-sm text-ink-muted">
                <span className="text-label text-ink-faint uppercase">Zonas</span>
                {liga.zonas.map((z) => (
                  <span key={z.nome}>
                    <strong className="font-semibold text-ink">
                      {z.de === z.ate ? `${z.de}º` : `${z.de}º a ${z.ate}º`}
                    </strong>{" "}
                    · {z.nome}
                  </span>
                ))}
              </p>
            ) : null}
          </>
        )}
      </Consulta>
    </Secao>
  );
}

function AbaJogos({ liga }: { liga: Liga }) {
  const versao = useQuery(getDataVersionOptions());
  const agora = versao.data?.agora;
  const proximos = useQuery({
    ...listMatchCardsOptions({
      query: { liga: liga.id, status: "agendada", de: agora, limite: 10 },
    }),
    enabled: !!agora,
  });
  const resultados = useQuery(
    listMatchesOptions({
      query: { liga: liga.id, status: "encerrada", recentes: true, limite: 10 },
    }),
  );
  return (
    <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-2">
      <Secao id="proximos" titulo="Próximos jogos">
        <Consulta consulta={depoisDe(versao, proximos)} o_que="os próximos jogos">
          {(lista) =>
            lista.length ? (
              lista.map((c) => (
                <CardComLink key={c.partida.id} partida={c.partida}>
                  <MatchCard {...cardDaPartida(c.partida, liga.nome, c)} />
                </CardComLink>
              ))
            ) : (
              <Vazio>Nenhum jogo agendado nesta fonte.</Vazio>
            )
          }
        </Consulta>
      </Secao>
      <Secao id="resultados" titulo="Últimos resultados">
        <Consulta consulta={resultados} o_que="os resultados">
          {(lista) =>
            lista.map((p) => (
              <CardComLink key={p.id} partida={p}>
                <MatchCard {...cardDaPartida(p, liga.nome)} />
              </CardComLink>
            ))
          }
        </Consulta>
      </Secao>
    </div>
  );
}

function AbaPredicoes({ liga }: { liga: Liga }) {
  const versao = useQuery(getDataVersionOptions());
  const agora = versao.data?.agora;
  const jogos = useQuery({
    ...listMatchesOptions({ query: { liga: liga.id, status: "agendada", de: agora, limite: 10 } }),
    enabled: !!agora && liga.cobertura.predicoes,
  });
  if (!liga.cobertura.predicoes) {
    return (
      <Notice title="Sem predição nesta liga">
        O modelo do time de dados ainda não tem uma versão para esta liga.
      </Notice>
    );
  }
  return (
    <Secao
      id="predicoes"
      titulo="Predições dos próximos jogos"
      acao={<LinkDeTexto href="/sobre-o-modelo">Como o modelo funciona</LinkDeTexto>}
    >
      <Consulta consulta={depoisDe(versao, jogos)} o_que="as predições">
        {(lista) => <ListaDePredicoes partidas={lista} />}
      </Consulta>
    </Secao>
  );
}
