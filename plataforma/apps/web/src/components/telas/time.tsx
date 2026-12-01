"use client";

import {
  getLeagueOptions,
  getStandingsOptions,
  getTeamOptions,
  listTeamNewsOptions,
} from "@soccer-hub/api-client";
import { FormGuide, InfoList, KpiCard, MatchCard, TeamBadge } from "@soccer-hub/design-system";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { diaCurto } from "@/lib/datas";
import { cardDaPartida, hrefLiga, hrefPartida } from "@/lib/futebol";
import { useTitulo } from "@/lib/titulo";
import { BotaoMeuTime } from "./botao-meu-time";
import { CardComLink, Consulta, Pagina, Secao, Vazio } from "./partes";

export function TelaTime({ timeId }: { timeId: string }) {
  const detalhe = useQuery(getTeamOptions({ path: { time_id: timeId } }));
  useTitulo(detalhe.data?.time.nome_curto);
  const ligaId = detalhe.data?.time.liga_id;
  const liga = useQuery({
    ...getLeagueOptions({ path: { liga_id: ligaId ?? "" } }),
    enabled: !!ligaId,
  });
  const tabela = useQuery({
    ...getStandingsOptions({ path: { liga_id: ligaId ?? "" } }),
    enabled: !!ligaId,
  });
  const noticias = useQuery(
    listTeamNewsOptions({ path: { time_id: timeId }, query: { limite: 5 } }),
  );

  return (
    <Pagina>
      <Consulta consulta={detalhe} o_que="o time">
        {(d) => {
          const linha = tabela.data?.linhas.find((l) => l.time.id === d.time.id);
          const doTime = noticias.data ?? [];
          return (
            <>
              <section aria-label="Time" className="flex flex-wrap items-center gap-6">
                <TeamBadge
                  name={d.time.nome}
                  code={d.time.sigla ?? undefined}
                  crest={d.time.escudo_url}
                  size={88}
                  shape="shield"
                  decorative
                />
                <div className="flex flex-col gap-1.5">
                  {liga.data ? (
                    <Link
                      href={hrefLiga(liga.data.id)}
                      className="text-kicker text-accent-ink uppercase"
                    >
                      {liga.data.nome}
                    </Link>
                  ) : null}
                  <h1 className="text-title-xl">{d.time.nome_curto}</h1>
                  <span className="text-body text-ink-muted">
                    {d.time.nome}
                    {d.posicao ? ` · ${d.posicao}º na temporada ${d.temporada.rotulo}` : ""}
                  </span>
                </div>
                <div className="ml-auto flex flex-wrap items-center gap-3">
                  <BotaoMeuTime time={d.time} />
                  <Link
                    href={`/perguntar?pergunta=${encodeURIComponent(`Como o ${d.time.nome_curto} está na temporada?`)}`}
                    className="inline-flex min-h-11 items-center rounded-pill border border-line-strong px-4.5 text-body font-semibold text-ink"
                  >
                    Pergunte sobre o {d.time.nome_curto}
                  </Link>
                </div>
              </section>

              {linha ? (
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
                  <KpiCard
                    label="Posição"
                    value={`${linha.posicao}º`}
                    sub={linha.zona?.nome ?? `de ${tabela.data?.linhas.length}`}
                    icon="table"
                  />
                  <KpiCard
                    label="Pontos"
                    value={String(linha.pontos)}
                    sub={`${linha.vitorias} V · ${linha.empates} E · ${linha.derrotas} D`}
                    icon="ball"
                  />
                  <KpiCard
                    label="Aproveitamento"
                    value={`${Math.round((linha.pontos / Math.max(1, linha.jogos * 3)) * 100)}%`}
                    sub={`${linha.pontos} de ${linha.jogos * 3} pontos`}
                    icon="grid"
                  />
                  <KpiCard
                    label="Saldo de gols"
                    value={linha.saldo > 0 ? `+${linha.saldo}` : String(linha.saldo)}
                    sub={`${linha.gols_pro} pró · ${linha.gols_contra} contra`}
                    icon="shirt"
                  />
                </div>
              ) : null}

              <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-2">
                <Secao id="proximos" titulo="Próximos jogos">
                  {d.proximas.length ? (
                    d.proximas.map((p) => (
                      <CardComLink key={p.id} partida={p}>
                        <MatchCard {...cardDaPartida(p, liga.data?.nome ?? "")} />
                      </CardComLink>
                    ))
                  ) : (
                    <Vazio>Nenhum jogo agendado nesta fonte.</Vazio>
                  )}
                </Secao>
                <div className="flex min-w-0 flex-col gap-6">
                  <Secao
                    id="forma"
                    titulo="Forma recente"
                    acao={
                      <FormGuide
                        results={d.forma.slice(-5).map((f) => f.resultado)}
                        label={`Últimos jogos de ${d.time.nome_curto}`}
                      />
                    }
                  >
                    {[...d.forma].reverse().map((f) => (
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
                  <Secao id="mando" titulo={`Em casa e fora, ${d.temporada.rotulo}`}>
                    <InfoList
                      columns={2}
                      items={[
                        {
                          label: "Em casa",
                          value: `${d.em_casa.jogos} jogos · ${d.em_casa.vitorias} V ${d.em_casa.empates} E ${d.em_casa.derrotas} D`,
                        },
                        {
                          label: "Fora",
                          value: `${d.fora.jogos} jogos · ${d.fora.vitorias} V ${d.fora.empates} E ${d.fora.derrotas} D`,
                        },
                        {
                          label: "Gols em casa",
                          value: `${d.em_casa.gols_pro} pró · ${d.em_casa.gols_contra} contra`,
                        },
                        {
                          label: "Gols fora",
                          value: `${d.fora.gols_pro} pró · ${d.fora.gols_contra} contra`,
                        },
                      ]}
                    />
                  </Secao>
                  <Secao id="noticias-time" titulo={`Notícias do ${d.time.nome_curto}`}>
                    {doTime.length ? (
                      <ul className="flex flex-col">
                        {doTime.map((n) => (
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
                      <Vazio>
                        Nenhuma notícia recente cita o {d.time.nome_curto} no título, pelo nome ou
                        por um apelido.
                      </Vazio>
                    )}
                  </Secao>
                </div>
              </div>
            </>
          );
        }}
      </Consulta>
    </Pagina>
  );
}
