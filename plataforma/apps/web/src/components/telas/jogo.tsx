"use client";

import {
  type DetalhePartida,
  type Fator,
  getLeagueOptions,
  getMatchOptions,
  getStandingsOptions,
  type Liga,
  type Partida,
} from "@soccer-hub/api-client";
import {
  Button,
  type Factor,
  FactorList,
  FormGuide,
  GoalTimeline,
  HeadToHead,
  InfoList,
  MiniStat,
  PageHeader,
  PredictionBar,
  StandingsTable,
  StatusChip,
  TeamBadge,
} from "@soccer-hub/design-system";
import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import { useState } from "react";
import { useConta } from "@/lib/meu-time";
import { data, diaCompleto, diaCurto, hora } from "@/lib/datas";
import {
  confronto,
  decimal,
  hrefLiga,
  hrefPartida,
  hrefTime,
  linhaDaTabela,
  rotuloStatus,
} from "@/lib/futebol";
import { useTitulo } from "@/lib/titulo";
import { Consulta, LinkDeTexto, Pagina, Secao } from "./partes";

const MENOR_E_MELHOR = new Set(["avg_goals_against_last_5"]);

export function TelaJogo({
  ligaId,
  dia,
  confronto: par,
}: {
  ligaId: string;
  dia: string;
  confronto: string;
}) {
  const detalhe = useQuery(getMatchOptions({ path: { liga_id: ligaId, dia, confronto: par } }));
  const liga = useQuery(getLeagueOptions({ path: { liga_id: ligaId } }));
  useTitulo(detalhe.data && confronto(detalhe.data.partida));
  return (
    <Pagina>
      <Consulta consulta={detalhe} o_que="o jogo">
        {(d) => <Jogo detalhe={d} liga={liga.data} />}
      </Consulta>
    </Pagina>
  );
}

function Jogo({ detalhe, liga }: { detalhe: DetalhePartida; liga?: Liga }) {
  const p = detalhe.partida;
  const { meuTime } = useConta();
  const atual = liga && p.temporada === liga.temporada_atual.ano;
  const tabela = useQuery({
    ...getStandingsOptions({ path: { liga_id: p.liga_id } }),
    enabled: !!atual,
  });
  const linha = (id: string) => tabela.data?.linhas.find((l) => l.time.id === id);
  const naTabela = [linha(p.mandante.id), linha(p.visitante.id)].filter((l) => l !== undefined);

  return (
    <>
      <PageHeader
        breadcrumb={[
          <Link key="liga" href={hrefLiga(p.liga_id)}>
            {liga?.nome ?? p.liga_id}
          </Link>,
          p.rodada != null
            ? `Rodada ${p.rodada}`
            : (liga?.temporadas.find((t) => t.ano === p.temporada)?.rotulo ?? p.temporada),
        ]}
        date={diaCompleto(p.inicio)}
        title={confronto(p)}
        subtitle={[
          p.rodada != null ? `Rodada ${p.rodada}` : null,
          `${hora(p.inicio)} (Brasília)`,
          detalhe.estadio,
        ]
          .filter(Boolean)
          .join(" · ")}
      />
      <Placar partida={p} posicao={(id) => linha(id)} />

      {p.predicao ? (
        <Secao id="predicao" titulo="Predição">
          {/* No celular, a faixa fina do protótipo; as barras grossas a partir da tela média. */}
          <div className="md:hidden">
            <PredictionBar
              variant="compact"
              home={p.predicao.probabilidades.mandante}
              draw={p.predicao.probabilidades.empate}
              away={p.predicao.probabilidades.visitante}
              homeLabel={p.mandante.nome_curto}
              awayLabel={p.visitante.nome_curto}
            />
          </div>
          <div className="hidden md:block">
            <PredictionBar
              title={false}
              home={p.predicao.probabilidades.mandante}
              draw={p.predicao.probabilidades.empate}
              away={p.predicao.probabilidades.visitante}
              homeLabel={p.mandante.nome_curto}
              awayLabel={p.visitante.nome_curto}
            />
          </div>
          <p className="text-body-sm text-ink-muted">
            {`Modelo ${p.predicao.modelo}, versão ${p.predicao.versao}, feita em ${diaCompleto(p.predicao.feita_em)}, antes do jogo.`}
          </p>
          {p.predicao.id ? <IdDaPredicao id={p.predicao.id} /> : null}
          <LinkDeTexto
            href={`/perguntar?pergunta=${encodeURIComponent(`O que o modelo acha de ${confronto(p)}?`)}`}
          >
            Pergunte sobre este jogo
          </LinkDeTexto>
        </Secao>
      ) : null}

      <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-2">
        {detalhe.gols.length ? <Gols detalhe={detalhe} /> : null}
        {detalhe.estatisticas ? <Estatisticas detalhe={detalhe} /> : null}
        {detalhe.fatores.length ? <Fatores partida={p} fatores={detalhe.fatores} /> : null}
        <Forma detalhe={detalhe} />
        {detalhe.confronto.partidas.length ? <ConfrontoDireto detalhe={detalhe} /> : null}
        {detalhe.mercado ? (
          <Secao id="mercado" titulo="O mercado">
            <PredictionBar
              variant="compact"
              home={detalhe.mercado.probabilidades.mandante}
              draw={detalhe.mercado.probabilidades.empate}
              away={detalhe.mercado.probabilidades.visitante}
              homeLabel={p.mandante.nome_curto}
              awayLabel={p.visitante.nome_curto}
            />
            <p className="text-body-sm text-ink-muted">
              A chance implícita nas odds de fechamento ({detalhe.mercado.fonte}), para comparar com
              o modelo. Nada de link ou dica de aposta.
            </p>
          </Secao>
        ) : null}
        {detalhe.escalacao ? (
          <Secao id="escalacao" titulo="Escalação">
            <InfoList
              columns={2}
              items={[
                {
                  label: `Formação ${p.mandante.nome_curto}`,
                  value: detalhe.escalacao.formacao_mandante ?? "não informada",
                },
                {
                  label: `Formação ${p.visitante.nome_curto}`,
                  value: detalhe.escalacao.formacao_visitante ?? "não informada",
                },
                {
                  label: `Técnico ${p.mandante.nome_curto}`,
                  value: detalhe.escalacao.tecnico_mandante ?? "não informado",
                },
                {
                  label: `Técnico ${p.visitante.nome_curto}`,
                  value: detalhe.escalacao.tecnico_visitante ?? "não informado",
                },
              ]}
            />
            <p className="text-caption text-ink-faint">
              A fonte traz a formação e o técnico, sem os jogadores.
            </p>
          </Secao>
        ) : null}
        {detalhe.clima ? (
          <Secao id="clima" titulo="Clima na hora do jogo">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {detalhe.clima.temperatura_c != null ? (
                <MiniStat
                  icon="sun"
                  value={`${decimal(detalhe.clima.temperatura_c)} °C`}
                  label="Temperatura"
                />
              ) : null}
              {detalhe.clima.sensacao_c != null ? (
                <MiniStat
                  icon="sun"
                  value={`${decimal(detalhe.clima.sensacao_c)} °C`}
                  label="Sensação térmica"
                />
              ) : null}
              {detalhe.clima.umidade_pct != null ? (
                <MiniStat
                  icon="cloud"
                  value={`${Math.round(detalhe.clima.umidade_pct)}%`}
                  label="Umidade"
                />
              ) : null}
              {detalhe.clima.chuva_mm != null ? (
                <MiniStat
                  icon="cloud"
                  value={`${decimal(detalhe.clima.chuva_mm)} mm`}
                  label="Chuva"
                />
              ) : null}
            </div>
            {detalhe.clima.condicao ? (
              <span className="text-body-sm text-ink-muted">{detalhe.clima.condicao}</span>
            ) : null}
          </Secao>
        ) : null}
        {naTabela.length ? (
          <Secao
            id="tabela"
            titulo="Na tabela"
            acao={<LinkDeTexto href={hrefLiga(p.liga_id)}>Ver a classificação</LinkDeTexto>}
          >
            <StandingsTable
              linkAs={Link}
              caption="Os dois times na tabela"
              rows={naTabela.map((l) => linhaDaTabela(l, meuTime?.id))}
            />
          </Secao>
        ) : null}
        {liga ? <Cobertura liga={liga} /> : null}
      </div>
    </>
  );
}

function Placar({
  partida: p,
  posicao,
}: {
  partida: Partida;
  posicao: (id: string) => { posicao: number; pontos: number } | undefined;
}) {
  const lado = (t: Partida["mandante"]) => {
    const pos = posicao(t.id);
    return (
      <Link href={hrefTime(t.id)} className="flex min-w-0 flex-col items-center gap-3 text-center">
        <TeamBadge
          name={t.nome}
          code={t.sigla ?? undefined}
          crest={t.escudo_url}
          size={72}
          shape="shield"
          decorative
        />
        <span className="text-title">{t.nome_curto}</span>
        {pos ? (
          <span className="text-body-sm text-ink-muted">
            {pos.posicao}º · {pos.pontos} pts
          </span>
        ) : null}
      </Link>
    );
  };
  return (
    <section
      aria-label="Placar"
      className="grid grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] items-center gap-6 rounded-2xl border border-line bg-surface p-6 lg:p-8"
    >
      {lado(p.mandante)}
      <div className="flex flex-col items-center gap-2">
        <StatusChip
          tone={p.status === "encerrada" ? "neutral" : p.status === "ao_vivo" ? "solid" : "outline"}
          dot={p.status === "ao_vivo"}
        >
          {rotuloStatus(p)}
        </StatusChip>
        <span
          className={
            p.placar
              ? "text-number-lg text-accent-ink tabular-nums lg:text-number-xl"
              : "text-number tabular-nums"
          }
        >
          {p.placar ? `${p.placar.mandante} – ${p.placar.visitante}` : hora(p.inicio)}
        </span>
        {p.intervalo ? (
          <span className="text-caption text-ink-muted">
            Intervalo: {p.intervalo.mandante} – {p.intervalo.visitante}
          </span>
        ) : null}
        {p.publico ? (
          <span className="text-caption text-ink-muted">
            Público: {p.publico.toLocaleString("pt-BR")}
          </span>
        ) : null}
      </div>
      {lado(p.visitante)}
    </section>
  );
}

function Gols({ detalhe }: { detalhe: DetalhePartida }) {
  const p = detalhe.partida;
  const nome = (lado: "mandante" | "visitante") =>
    (lado === "mandante" ? p.mandante : p.visitante).nome_curto;
  return (
    <Secao id="gols" titulo="Gols" className="xl:col-span-2">
      <GoalTimeline
        homeLabel={p.mandante.sigla ?? p.mandante.nome_curto.slice(0, 3)}
        awayLabel={p.visitante.sigla ?? p.visitante.nome_curto.slice(0, 3)}
        goals={detalhe.gols.map((g) => ({
          minute: g.minuto,
          side: g.lado === "mandante" ? "home" : "away",
          player: g.autor ?? undefined,
        }))}
      />
      <ol className="flex flex-col">
        {detalhe.gols.map((g, i) => (
          <li
            key={i}
            className="grid grid-cols-[calc(var(--spacing)*12)_calc(var(--spacing)*30)_minmax(0,1fr)] items-center gap-3 border-t border-line py-2.5 text-body"
          >
            <span className="font-semibold text-accent-ink tabular-nums">
              {g.minuto}
              {g.acrescimo ? `+${g.acrescimo}` : ""}&apos;
            </span>
            <span className="text-ink-muted">{nome(g.lado)}</span>
            <span>
              <strong className="font-semibold">{g.autor ?? "Autor não informado"}</strong>
              {g.tipo === "penalti" ? <span className="text-ink-muted"> · pênalti</span> : null}
              {g.tipo === "contra" ? <span className="text-ink-muted"> · contra</span> : null}
              {g.assistencia ? (
                <span className="text-ink-muted"> · assistência de {g.assistencia}</span>
              ) : null}
            </span>
          </li>
        ))}
      </ol>
    </Secao>
  );
}

function Estatisticas({ detalhe }: { detalhe: DetalhePartida }) {
  const p = detalhe.partida;
  const e = detalhe.estatisticas!;
  const itens: [string, keyof typeof e.mandante, boolean][] = [
    ["Chutes", "chutes", false],
    ["Chutes no alvo", "chutes_no_alvo", false],
    ["Escanteios", "escanteios", false],
    ["Faltas", "faltas", true],
    ["Cartões amarelos", "amarelos", true],
    ["Cartões vermelhos", "vermelhos", true],
  ];
  const fatores: Factor[] = itens.flatMap(([label, chave, menor]) => {
    const casa = e.mandante[chave];
    const fora = e.visitante[chave];
    return casa != null && fora != null
      ? [{ label, home: casa, away: fora, lowerIsBetter: menor }]
      : [];
  });
  return (
    <Secao id="estatisticas" titulo="Estatísticas do jogo">
      <FactorList
        title=""
        homeLabel={p.mandante.nome_curto}
        awayLabel={p.visitante.nome_curto}
        factors={fatores}
      />
      {e.arbitro ? <span className="text-body-sm text-ink-muted">Árbitro: {e.arbitro}</span> : null}
    </Secao>
  );
}

function Fatores({ partida: p, fatores }: { partida: Partida; fatores: Fator[] }) {
  const comparaveis: Factor[] = fatores
    .filter((f) => f.mandante != null && f.visitante != null)
    .map((f) => ({
      label: f.rotulo,
      home: f.mandante!,
      away: f.visitante!,
      homeText: f.chave === "rest_days" ? String(f.mandante) : decimal(f.mandante!),
      awayText: f.chave === "rest_days" ? String(f.visitante) : decimal(f.visitante!),
      lowerIsBetter: MENOR_E_MELHOR.has(f.chave),
    }));
  const confrontos = fatores.find((f) => f.chave === "h2h_avg_points_last_5");
  return (
    <Secao id="fatores" titulo="Por que o modelo acha isso">
      <FactorList
        title="Atributos pré-jogo"
        homeLabel={p.mandante.nome_curto}
        awayLabel={p.visitante.nome_curto}
        factors={comparaveis}
      />
      {confrontos?.mandante != null ? (
        <p className="text-body-sm text-ink-soft">
          Nos últimos 5 confrontos, o {p.mandante.nome_curto} fez {decimal(confrontos.mandante)}{" "}
          ponto(s) por jogo.
        </p>
      ) : null}
      <span className="text-caption text-ink-faint">
        Só atributos conhecidos antes do jogo, calculados com partidas que já terminaram.
      </span>
    </Secao>
  );
}

function Forma({ detalhe }: { detalhe: DetalhePartida }) {
  const p = detalhe.partida;
  const lados = [
    { time: p.mandante, forma: detalhe.forma_mandante },
    { time: p.visitante, forma: detalhe.forma_visitante },
  ];
  return (
    <Secao id="forma" titulo="Forma recente">
      {lados.map(({ time, forma }) => (
        <div key={time.id} className="flex flex-col gap-1">
          <div className="flex items-center gap-3 py-1">
            <Link href={hrefTime(time.id)} className="text-title-sm hover:underline">
              {time.nome_curto}
            </Link>
            <FormGuide
              results={forma.map((f) => f.resultado)}
              label={`Últimos jogos de ${time.nome_curto}`}
            />
          </div>
          {[...forma].reverse().map((f) => (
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
        </div>
      ))}
    </Secao>
  );
}

function ConfrontoDireto({ detalhe }: { detalhe: DetalhePartida }) {
  const c = detalhe.confronto;
  return (
    <Secao id="confronto" titulo="Confronto direto">
      <HeadToHead
        homeLabel={c.a.nome_curto}
        awayLabel={c.b.nome_curto}
        homeWins={c.vitorias_a}
        draws={c.empates}
        awayWins={c.vitorias_b}
        linkAs={Link}
        last={c.partidas.map((p) => ({
          date: data(p.inicio),
          score: confronto(p),
          href: hrefPartida(p.id),
        }))}
      />
      <span className="text-caption text-ink-faint">
        Os últimos {c.partidas.length} confrontos da fonte, todos antes deste jogo.
      </span>
    </Secao>
  );
}

function Cobertura({ liga }: { liga: Liga }) {
  const c = liga.cobertura;
  const sim = (v: boolean) => (v ? "sim" : "não");
  return (
    <Secao id="cobertura" titulo={`O que a fonte traz para a ${liga.nome}`}>
      <InfoList
        columns={2}
        items={[
          { label: "Gols com autor", value: sim(c.gols) },
          { label: "Estatísticas do jogo", value: sim(c.estatisticas) },
          { label: "Odds de fechamento", value: sim(c.odds) },
          { label: "Escalação e técnico", value: sim(c.escalacao) },
          { label: "Clima no estádio", value: sim(c.clima) },
          { label: "Predição do modelo", value: sim(c.predicoes) },
        ]}
      />
      <LinkDeTexto href="/ligas">Ver a cobertura de cada liga</LinkDeTexto>
    </Secao>
  );
}

const ROTULO_DA_COPIA = { copiado: "Copiado", falhou: "Selecione e copie" } as const;

/** O id da predição, o mesmo do log da API do modelo no GCP: copiado, acha a chamada que a gerou. */
function IdDaPredicao({ id }: { id: string }) {
  const [copia, setCopia] = useState<keyof typeof ROTULO_DA_COPIA>();
  // Sem a permissão da área de transferência, o id se seleciona inteiro num clique.
  const copiar = () =>
    navigator.clipboard
      .writeText(id)
      .then(() => setCopia("copiado"))
      .catch(() => setCopia("falhou"));
  return (
    <p className="flex flex-wrap items-center gap-2 text-caption text-ink-faint">
      <span>
        ID da predição: <span className="break-all text-ink-muted select-all">{id}</span>
      </span>
      <Button size="sm" variant="ghost" onClick={copiar}>
        {copia ? ROTULO_DA_COPIA[copia] : "Copiar"}
      </Button>
    </p>
  );
}
