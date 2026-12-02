"use client";

import {
  getDataVersionOptions,
  getStandingsOptions,
  getTeamOptions,
  listLeaguesOptions,
  listMatchCardsOptions,
  listMatchesOptions,
  listNewsOptions,
  type Liga,
} from "@soccer-hub/api-client";
import { Alert, MatchCard, PageHeader, StandingsTable, TeamBadge } from "@soccer-hub/design-system";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useConta } from "@/lib/meu-time";
import { diaCompleto, diaCurto, hora } from "@/lib/datas";
import { cardDaPartida, confronto, hrefLiga, hrefPartida, linhaDaTabela } from "@/lib/futebol";
import { ListaDePredicoes } from "./predicoes";
import { CardComLink, Consulta, Falha, LinkDeTexto, Pagina, Secao, Vazio } from "./partes";

const LIGA_EM_DESTAQUE = "brasileirao_serie_a";
const PERGUNTAS = [
  "Como está a briga pelo título do Brasileirão?",
  "Quem está na zona de rebaixamento?",
  "Como o Arsenal foi nos últimos 5 jogos?",
];

/** "12 ligas, 9 com predição do modelo": o que a plataforma cobre vem da API, não de uma lista fixa. */
function resumoDasLigas(ligas: Liga[]): string {
  const comPredicao = ligas.filter((l) => l.cobertura.predicoes).length;
  const total = `${ligas.length} ${ligas.length === 1 ? "liga" : "ligas"}`;
  return comPredicao ? `${total}, ${comPredicao} com predição do modelo` : total;
}

export function TelaInicio({ loginFalhou }: { loginFalhou?: boolean }) {
  const versao = useQuery(getDataVersionOptions());
  const ligas = useQuery(listLeaguesOptions());
  const agora = versao.data?.agora;
  const nomeDaLiga = (id: string) => ligas.data?.find((l) => l.id === id)?.nome ?? id;

  return (
    <Pagina>
      <PageHeader
        breadcrumb={["Smart Soccer Hub"]}
        date={agora ? diaCompleto(agora) : undefined}
        title="Início"
        subtitle={ligas.data ? resumoDasLigas(ligas.data) : undefined}
      />
      {loginFalhou ? (
        <Alert title="Não foi possível entrar com o Google">Tente de novo.</Alert>
      ) : null}
      {versao.isError ? (
        <Falha o_que="a versão dos dados" tentarDeNovo={() => versao.refetch()} />
      ) : null}
      <SeuTime />
      {agora ? <ProximasPredicoes agora={agora} /> : null}
      {agora ? <ProximosJogos agora={agora} nomeDaLiga={nomeDaLiga} /> : null}
      <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-2">
        <UltimosResultados nomeDaLiga={nomeDaLiga} />
        <div className="flex min-w-0 flex-col gap-6">
          <DestaquesDaTabela />
          <UltimasNoticias />
          <Secao id="pergunte" titulo="Pergunte ao Smart Soccer Hub">
            <p className="text-body text-ink-soft">
              O assistente responde com os dados da plataforma e diz de onde veio cada número.
            </p>
            <div className="flex flex-col gap-2">
              {PERGUNTAS.map((pergunta) => (
                <Link
                  key={pergunta}
                  href={`/perguntar?pergunta=${encodeURIComponent(pergunta)}`}
                  className="rounded-md border border-line px-4 py-3 text-body-sm text-ink-soft hover:bg-surface-raised hover:text-ink"
                >
                  {pergunta}
                </Link>
              ))}
            </div>
          </Secao>
        </div>
      </div>
    </Pagina>
  );
}

/** As três próximas predições; a lista inteira fica na página de predições. */
function ProximasPredicoes({ agora }: { agora: string }) {
  const jogos = useQuery(
    listMatchesOptions({ query: { status: "agendada", de: agora, limite: 40 } }),
  );
  const previstos = (jogos.data ?? []).filter((p) => p.predicao).slice(0, 3);
  if (!previstos.length) return null;
  return (
    <Secao
      id="proximas-predicoes"
      titulo="Predições dos próximos jogos"
      acao={<LinkDeTexto href="/predicoes">Ver todas as predições</LinkDeTexto>}
    >
      <ListaDePredicoes partidas={previstos} compacta />
    </Secao>
  );
}

function ProximosJogos({
  agora,
  nomeDaLiga,
}: {
  agora: string;
  nomeDaLiga: (id: string) => string;
}) {
  const cartoes = useQuery(
    listMatchCardsOptions({
      query: { liga: LIGA_EM_DESTAQUE, status: "agendada", de: agora, limite: 6 },
    }),
  );
  const rodadas = new Set(cartoes.data?.map((c) => c.partida.rodada));
  const rodada = rodadas.size === 1 ? [...rodadas][0] : undefined;
  return (
    <Secao
      id="proximos"
      titulo={`Próximos jogos · ${nomeDaLiga(LIGA_EM_DESTAQUE)}${rodada ? `, rodada ${rodada}` : ""}`}
      acao={
        <LinkDeTexto href={hrefLiga(LIGA_EM_DESTAQUE, "jogos")}>Ver os jogos da liga</LinkDeTexto>
      }
    >
      <Consulta consulta={cartoes} o_que="os próximos jogos">
        {(lista) =>
          lista.length ? (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2 2xl:grid-cols-3">
              {lista.map((c) => (
                <CardComLink key={c.partida.id} partida={c.partida}>
                  <MatchCard {...cardDaPartida(c.partida, nomeDaLiga(c.partida.liga_id), c)} />
                </CardComLink>
              ))}
            </div>
          ) : (
            <Vazio>Nenhum jogo agendado nos próximos dias.</Vazio>
          )
        }
      </Consulta>
    </Secao>
  );
}

function UltimosResultados({ nomeDaLiga }: { nomeDaLiga: (id: string) => string }) {
  const jogos = useQuery(
    listMatchesOptions({ query: { status: "encerrada", recentes: true, limite: 4 } }),
  );
  return (
    <Secao id="resultados" titulo="Últimos resultados">
      <Consulta consulta={jogos} o_que="os resultados">
        {(lista) => (
          <div className="flex flex-col gap-4">
            {lista.map((p) => (
              <CardComLink key={p.id} partida={p}>
                <MatchCard {...cardDaPartida(p, nomeDaLiga(p.liga_id))} />
              </CardComLink>
            ))}
          </div>
        )}
      </Consulta>
    </Secao>
  );
}

function DestaquesDaTabela() {
  const { meuTime } = useConta();
  const tabela = useQuery(getStandingsOptions({ path: { liga_id: LIGA_EM_DESTAQUE } }));
  return (
    <Secao
      id="tabela"
      titulo="Brasileirão · topo e zona de rebaixamento"
      acao={<LinkDeTexto href={hrefLiga(LIGA_EM_DESTAQUE)}>Tabela</LinkDeTexto>}
    >
      <Consulta consulta={tabela} o_que="a classificação">
        {(t) => (
          <>
            <StandingsTable
              linkAs={Link}
              caption="Topo da tabela"
              rows={t.linhas.slice(0, 4).map((l) => linhaDaTabela(l, meuTime?.id))}
            />
            <span className="text-label text-ink-faint uppercase">Zona de rebaixamento</span>
            <StandingsTable
              linkAs={Link}
              caption="Zona de rebaixamento"
              rows={t.linhas
                .filter((l) => l.zona?.tipo === "rebaixamento")
                .map((l) => linhaDaTabela(l, meuTime?.id))}
            />
          </>
        )}
      </Consulta>
    </Secao>
  );
}

function UltimasNoticias() {
  const noticias = useQuery(listNewsOptions({ query: { limite: 4, futebol: true } }));
  return (
    <Secao
      id="noticias"
      titulo="Últimas notícias"
      acao={<LinkDeTexto href="/noticias">Todas</LinkDeTexto>}
    >
      <Consulta consulta={noticias} o_que="as notícias">
        {(lista) => (
          <ul className="flex flex-col">
            {lista.map((n) => (
              <li key={n.id} className="flex flex-col gap-1 border-t border-line py-3">
                <a
                  href={n.url}
                  target="_blank"
                  rel="noreferrer"
                  className="text-body text-ink hover:text-accent-ink"
                >
                  {n.titulo}
                </a>
                <span className="text-caption text-ink-muted">
                  {n.fonte} · {diaCurto(n.publicada_em)}, {hora(n.publicada_em)} · {n.idioma}
                </span>
              </li>
            ))}
          </ul>
        )}
      </Consulta>
    </Secao>
  );
}

/** Só para quem escolheu o time do coração: ele e o próximo jogo, com o atalho para a aba. */
function SeuTime() {
  const { meuTime } = useConta();
  const detalhe = useQuery({
    ...getTeamOptions({ path: { time_id: meuTime?.id ?? "" } }),
    enabled: !!meuTime,
  });
  if (!meuTime) return null;
  const proximo = detalhe.data?.proximas[0];
  return (
    <section
      aria-label="Seu time"
      className="flex flex-wrap items-center gap-x-6 gap-y-3 rounded-xl border border-accent-line bg-accent-wash px-5 py-4"
    >
      <span className="flex items-center gap-3">
        <TeamBadge
          name={meuTime.nome_curto}
          code={meuTime.sigla ?? undefined}
          crest={meuTime.escudo_url}
          size={36}
          decorative
        />
        <span className="flex flex-col">
          <span className="text-caption text-accent-ink">Seu time</span>
          <span className="text-title-sm">{meuTime.nome_curto}</span>
        </span>
      </span>
      {proximo ? (
        <Link href={hrefPartida(proximo.id)} className="text-body-sm text-ink-soft hover:underline">
          Próximo jogo: {confronto(proximo)}, {diaCurto(proximo.inicio)} às {hora(proximo.inicio)}
        </Link>
      ) : null}
      <LinkDeTexto href="/meu-time" className="ml-auto">
        Ver meu time
      </LinkDeTexto>
    </section>
  );
}
