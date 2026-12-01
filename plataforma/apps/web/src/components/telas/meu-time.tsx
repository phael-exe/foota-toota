"use client";

import {
  getStandingsOptions,
  getTeamOptions,
  listLeaguesOptions,
  listTeamNewsOptions,
  listTeamsOptions,
  type TimeResumo,
} from "@soccer-hub/api-client";
import {
  Alert,
  Button,
  FormGuide,
  MatchCard,
  Notice,
  PageHeader,
  Select,
  StandingsTable,
  TeamBadge,
} from "@soccer-hub/design-system";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";
import { diaCurto } from "@/lib/datas";
import { cardDaPartida, hrefLiga, hrefPartida, hrefTime, linhaDaTabela } from "@/lib/futebol";
import { LOGIN_URL, useConta, useEscolherTime } from "@/lib/meu-time";
import { Carregando, CardComLink, Consulta, LinkDeTexto, Pagina, Secao, Vazio } from "./partes";

// Na tabela do time: dois acima e dois abaixo, para ver contra quem ele disputa.
const VIZINHOS = 2;

export function TelaMeuTime() {
  const { carregando, usuario, meuTime } = useConta();
  const [trocando, setTrocando] = useState(false);

  if (carregando) {
    return (
      <Pagina>
        <Carregando o_que="a sua conta" />
      </Pagina>
    );
  }
  if (!usuario) {
    return (
      <Pagina className="max-w-3xl">
        <PageHeader breadcrumb={["Smart Soccer Hub"]} title="Meu time" />
        <div className="flex flex-col items-start gap-4">
          <Notice title="Entre para escolher seu time">
            O time do coração fica guardado na sua conta: a página dele, as notícias e o destaque
            nas tabelas.
          </Notice>
          <Button href={LOGIN_URL}>Entrar com Google</Button>
        </div>
      </Pagina>
    );
  }
  if (!meuTime || trocando) {
    return (
      <Pagina className="max-w-3xl">
        <PageHeader breadcrumb={["Smart Soccer Hub"]} title="Meu time" />
        <EscolherTime atual={meuTime} aoEscolher={() => setTrocando(false)} />
      </Pagina>
    );
  }
  return <PainelDoTime time={meuTime} aoTrocar={() => setTrocando(true)} />;
}

/** A liga e o time, nos seletores da biblioteca. */
function EscolherTime({ atual, aoEscolher }: { atual: TimeResumo | null; aoEscolher: () => void }) {
  const ligas = useQuery(listLeaguesOptions());
  const [ligaId, setLigaId] = useState<string>();
  const liga = ligaId ?? ligas.data?.[0]?.id;
  const times = useQuery({
    ...listTeamsOptions({ path: { liga_id: liga ?? "" } }),
    enabled: !!liga,
  });
  const [timeId, setTimeId] = useState<string>();
  const opcoes = [...(times.data ?? [])].sort((a, b) => a.nome_curto.localeCompare(b.nome_curto));
  const escolhido = timeId && opcoes.some((t) => t.id === timeId) ? timeId : opcoes[0]?.id;
  const { escolher, salvando, falhou } = useEscolherTime();

  return (
    <Secao id="escolher" titulo={atual ? "Trocar o seu time" : "Escolha o seu time"}>
      <div className="flex flex-wrap items-end gap-3">
        <Select
          label="Liga"
          value={liga ?? ""}
          onChange={(e) => {
            setLigaId(e.target.value);
            setTimeId(undefined);
          }}
          options={(ligas.data ?? []).map((l) => ({ value: l.id, label: l.nome }))}
        />
        <Select
          label="Time"
          value={escolhido ?? ""}
          onChange={(e) => setTimeId(e.target.value)}
          options={opcoes.map((t) => ({ value: t.id, label: t.nome_curto }))}
        />
        <Button
          disabled={!escolhido || salvando}
          onClick={() =>
            escolhido &&
            escolher(escolhido)
              .then(aoEscolher)
              .catch(() => undefined)
          }
        >
          {atual ? "Trocar" : "Escolher"}
        </Button>
      </div>
      {falhou ? (
        <Alert title="Não deu para salvar o seu time">Tente de novo em instantes.</Alert>
      ) : null}
    </Secao>
  );
}

function PainelDoTime({ time, aoTrocar }: { time: TimeResumo; aoTrocar: () => void }) {
  const detalhe = useQuery(getTeamOptions({ path: { time_id: time.id } }));
  const ligaId = detalhe.data?.time.liga_id;
  const tabela = useQuery({
    ...getStandingsOptions({ path: { liga_id: ligaId ?? "" } }),
    enabled: !!ligaId,
  });
  const noticias = useQuery(
    listTeamNewsOptions({ path: { time_id: time.id }, query: { limite: 6 } }),
  );

  return (
    <Pagina>
      <Consulta consulta={detalhe} o_que="o seu time">
        {(d) => {
          const proximo = d.proximas[0];
          const linhas = tabela.data?.linhas ?? [];
          const posicao = linhas.findIndex((l) => l.time.id === time.id);
          const recorte =
            posicao >= 0
              ? linhas.slice(Math.max(0, posicao - VIZINHOS), posicao + VIZINHOS + 1)
              : [];
          return (
            <>
              <section aria-label="Seu time" className="flex flex-wrap items-center gap-6">
                <TeamBadge
                  name={d.time.nome}
                  code={d.time.sigla ?? undefined}
                  crest={d.time.escudo_url}
                  size={88}
                  shape="shield"
                  decorative
                />
                <div className="flex flex-col gap-1.5">
                  <span className="text-kicker text-accent-ink uppercase">Meu time</span>
                  <h1 className="text-title-xl">{d.time.nome_curto}</h1>
                  <span className="text-body text-ink-muted">
                    {d.posicao ? `${d.posicao}º na temporada ${d.temporada.rotulo}` : d.time.nome}
                  </span>
                </div>
                <div className="ml-auto flex flex-wrap items-center gap-3">
                  <LinkDeTexto href={hrefTime(d.time.id)}>Página do time</LinkDeTexto>
                  <Button variant="secondary" size="sm" onClick={aoTrocar}>
                    Trocar time
                  </Button>
                </div>
              </section>

              <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-2">
                <Secao id="proximo-jogo" titulo="Próximo jogo">
                  {proximo ? (
                    <CardComLink partida={proximo}>
                      <MatchCard {...cardDaPartida(proximo, "")} />
                    </CardComLink>
                  ) : (
                    <Vazio>Nenhum jogo agendado nesta fonte.</Vazio>
                  )}
                </Secao>
                <Secao
                  id="na-tabela"
                  titulo="Na tabela"
                  acao={
                    ligaId ? (
                      <LinkDeTexto href={hrefLiga(ligaId)}>Tabela completa</LinkDeTexto>
                    ) : null
                  }
                >
                  {recorte.length ? (
                    <StandingsTable
                      linkAs={Link}
                      caption={`O ${d.time.nome_curto} e os vizinhos na tabela`}
                      rows={recorte.map((l) => linhaDaTabela(l, time.id))}
                    />
                  ) : (
                    <Vazio>Sem classificação desta temporada na fonte.</Vazio>
                  )}
                </Secao>
                <Secao
                  id="forma"
                  titulo="Forma recente"
                  acao={
                    <FormGuide
                      results={d.forma.slice(-5).map((f) => f.resultado)}
                      label={`Últimos jogos do ${d.time.nome_curto}`}
                    />
                  }
                >
                  {[...d.forma]
                    .reverse()
                    .slice(0, 5)
                    .map((f) => (
                      <Link
                        key={f.partida_id}
                        href={hrefPartida(f.partida_id)}
                        className="grid grid-cols-[calc(var(--spacing)*14)_calc(var(--spacing)*7)_minmax(0,1fr)_auto] items-center gap-2.5 border-t border-line py-2 text-body-sm hover:bg-surface-raised"
                      >
                        <span className="text-ink-faint tabular-nums">{diaCurto(f.inicio)}</span>
                        <span className="font-semibold text-accent-ink">{f.resultado}</span>
                        <span className="text-ink-soft">
                          {f.adversario.nome_curto}, {f.em_casa ? "em casa" : "fora"}
                        </span>
                        <span className="tabular-nums">
                          {f.placar.mandante} – {f.placar.visitante}
                        </span>
                      </Link>
                    ))}
                </Secao>
                <Secao
                  id="noticias-do-time"
                  titulo={`Notícias do ${d.time.nome_curto}`}
                  acao={
                    <LinkDeTexto
                      href={`/perguntar?pergunta=${encodeURIComponent(`Como o ${d.time.nome_curto} está na temporada?`)}`}
                    >
                      Pergunte sobre o seu time
                    </LinkDeTexto>
                  }
                >
                  <Consulta consulta={noticias} o_que="as notícias">
                    {(lista) =>
                      lista.length ? (
                        <ul className="flex flex-col">
                          {lista.map((n) => (
                            <li key={n.id} className="border-t border-line py-2.5">
                              <a
                                href={n.url}
                                target="_blank"
                                rel="noreferrer"
                                className="text-body hover:text-accent-ink"
                              >
                                {n.titulo}
                              </a>
                            </li>
                          ))}
                        </ul>
                      ) : (
                        <Vazio>Nenhuma notícia recente cita o {d.time.nome_curto} no título.</Vazio>
                      )
                    }
                  </Consulta>
                </Secao>
              </div>
            </>
          );
        }}
      </Consulta>
    </Pagina>
  );
}
