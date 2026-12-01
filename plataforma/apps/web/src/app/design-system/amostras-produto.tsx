import {
  Button,
  Cell,
  DataTable,
  FactorList,
  GoalTimeline,
  HeadToHead,
  IconButton,
  IconTile,
  InfoList,
  InsightBars,
  InsightCard,
  KpiCard,
  MiniStat,
  PageHeader,
  SectionHeader,
  Select,
  Sidebar,
  StatBand,
  StatusChip,
  Tag,
  TeamBadge,
} from "@soccer-hub/design-system";
import { Amostra } from "./amostra";
import { ARS, AVL, CHE, LIV, MCI, NEW } from "./amostras";

// Os mesmos dados das prévias de referência (design-system/reference/previas/<Nome>.html).
const PARTIDAS_DA_TABELA = [
  [ARS, CHE, "Hoje, 12:30", "Agendado", [0.44, 0.27, 0.29]],
  [LIV, MCI, "Ao vivo, 67 min", "Ao vivo", [0.41, 0.26, 0.33]],
  [NEW, AVL, "Hoje, 14:00", "Encerrado", [0.41, 0.28, 0.31]],
] as const;

export function ComponentesDoProduto() {
  return (
    <>
      <Amostra nome="Sidebar">
        <Sidebar
          groups={[
            {
              label: "Visão geral",
              items: [{ icon: "grid", label: "Minha rodada", href: "#rodada" }],
            },
            {
              label: "Futebol",
              items: [
                { icon: "ball", label: "Partidas", href: "#partidas", active: true },
                { icon: "table", label: "Classificação", href: "#classificacao" },
                { icon: "shirt", label: "Times", href: "#times" },
              ],
            },
            {
              label: "Assistente",
              items: [
                { icon: "chat", label: "Nova pergunta", href: "#pergunta" },
                { icon: "notes", label: "Histórico", href: "#historico", badge: 2 },
              ],
            },
            {
              label: "CONTA",
              items: [
                { icon: "heart", label: "Times seguidos", href: "#seguidos" },
                { icon: "settings", label: "Preferências", href: "#preferencias" },
              ],
            },
          ]}
          user={{
            name: "Rafael Monteiro",
            role: "Torcedor do Arsenal",
            action: <IconButton icon="logout" label="Sair" />,
          }}
        />
      </Amostra>

      <Amostra nome="PageHeader">
        <PageHeader
          breadcrumb={["Partidas", "Rodada 8"]}
          date="19/10/2026, sábado"
          title="Partidas da rodada"
          subtitle="10 jogos · 3 hoje"
          actions={
            <>
              <Button size="sm" icon="chat">
                Perguntar
              </Button>
              <Button size="sm" variant="secondary" iconEnd="download">
                Exportar
              </Button>
            </>
          }
        />
      </Amostra>

      <Amostra nome="InfoList">
        <div className="w-full max-w-115">
          <InfoList
            title="Sobre a partida"
            columns={2}
            items={[
              { label: "Competição", value: "Premier League" },
              { label: "Rodada", value: "8" },
              { label: "Estádio", value: "Emirates Stadium" },
              { label: "Início", value: "19/10, 12:30" },
              { label: "Mandante", value: "Arsenal" },
              { label: "Status", value: <StatusChip tone="outline">Agendado</StatusChip> },
            ]}
          />
        </div>
      </Amostra>

      <Amostra nome="FactorList">
        <div className="w-full max-w-140">
          <FactorList
            homeLabel="Arsenal"
            awayLabel="Chelsea"
            factors={[
              { label: "Pontos nos últimos 5", home: 10, away: 11 },
              { label: "Pontos na temporada", home: 17, away: 15 },
              {
                label: "Gols marcados por jogo",
                home: 2.1,
                away: 1.6,
                homeText: "2,1",
                awayText: "1,6",
              },
              {
                label: "Gols sofridos por jogo",
                home: 0.8,
                away: 1.1,
                homeText: "0,8",
                awayText: "1,1",
                lowerIsBetter: true,
              },
              { label: "Dias de descanso", home: 6, away: 3 },
              { label: "Vitórias no confronto", home: 9, away: 7 },
            ]}
          />
        </div>
      </Amostra>

      <Amostra nome="DataTable">
        <DataTable
          caption="Partidas"
          columns={[
            { key: "jogo", label: "Partida" },
            { key: "quando", label: "Quando" },
            { key: "st", label: "Status" },
            { key: "pred", label: "Mandante · empate · visitante" },
            { key: "acao", label: "", align: "right" },
          ]}
          rows={PARTIDAS_DA_TABELA.map(([casa, fora, quando, status, pred]) => ({
            jogo: (
              <span className="flex items-center gap-2 whitespace-nowrap">
                <TeamBadge name={casa.name} code={casa.code} color={casa.color} size={26} />
                <span className="text-body-sm font-medium text-ink">{`${casa.name} × ${fora.name}`}</span>
                <TeamBadge name={fora.name} code={fora.code} color={fora.color} size={26} />
              </span>
            ),
            quando,
            st: (
              <StatusChip
                tone={
                  status === "Ao vivo" ? "solid" : status === "Encerrado" ? "neutral" : "outline"
                }
                dot={status === "Ao vivo"}
              >
                {status}
              </StatusChip>
            ),
            pred: pred.map((v) => `${Math.round(v * 100)}%`).join(" · "),
            acao: (
              <Button size="sm" variant="soft">
                Ver
              </Button>
            ),
          }))}
        />
      </Amostra>

      <Amostra nome="Select">
        <Select label="Rodada" options={[{ value: "8", label: "Rodada 8" }]} />
        <Select label="Time" options={[{ value: "todos", label: "Todos os times" }]} />
        <Select label="Dia" options={[{ value: "hoje", label: "Hoje" }]} />
      </Amostra>
      <Amostra nome="Tag">
        <Tag>Premier League</Tag>
        <Tag>Rodada 8</Tag>
        <Tag>Predição</Tag>
        <Tag tone="accent">Clássico</Tag>
      </Amostra>

      <Amostra nome="HeadToHead">
        <div className="w-full">
          <HeadToHead
            homeLabel="Arsenal"
            awayLabel="Chelsea"
            homeWins={9}
            draws={6}
            awayWins={7}
            last={[
              { date: "04/05/2026", score: "Arsenal 1 – 1 Chelsea", competition: "Premier League" },
              { date: "17/11/2025", score: "Chelsea 0 – 2 Arsenal", competition: "Premier League" },
              { date: "20/04/2025", score: "Arsenal 3 – 2 Chelsea", competition: "Premier League" },
            ]}
          />
        </div>
      </Amostra>

      <Amostra nome="SectionHeader">
        <SectionHeader
          eyebrow="Rodada 8"
          title={["Cada jogo,", "com o porquê."]}
          description="A predição do modelo para todas as partidas, com os fatores que levaram a ela."
        />
      </Amostra>

      <Amostra nome="InsightCard">
        <InsightCard label="O que o modelo diz">
          O Arsenal é favorito, mas o empate tem uma chance em quatro.
        </InsightCard>
      </Amostra>

      <Amostra nome="InsightBars">
        <div className="w-full max-w-130">
          <InsightBars
            title="Mandantes na temporada"
            items={[
              { value: 0.46, label: "Vitórias do mandante" },
              { value: 0.29, label: "Vitórias do visitante" },
              { value: 0.25, label: "Empates" },
            ]}
          />
        </div>
      </Amostra>

      <Amostra nome="StatBand">
        <StatBand
          items={[
            { value: "20", title: "Clubes", description: "Só a Premier League" },
            { value: "380", title: "Partidas por temporada", description: "Todas com predição" },
            {
              value: "3",
              title: "Probabilidades por jogo",
              description: "Mandante, empate e visitante",
            },
            { value: "1", title: "Evento de partida", description: "O gol" },
          ]}
        />
      </Amostra>

      <Amostra nome="KpiCard">
        <div className="flex w-full items-stretch gap-3">
          <KpiCard label="Jogos hoje" value="3" sub="Rodada 8" icon="ball" />
          <KpiCard label="Ao vivo" value="1" sub="Liverpool × City" icon="live" />
          <KpiCard label="Gols na rodada" value="14" sub="Média de 2,8 por jogo" icon="goal" />
          <KpiCard label="Acerto do modelo" value="54%" sub="Últimas 5 rodadas" icon="target" />
        </div>
      </Amostra>

      <Amostra nome="GoalTimeline">
        <div className="w-full">
          <GoalTimeline
            homeLabel="ARS"
            awayLabel="CHE"
            goals={[
              { minute: 12, side: "home", player: "Saka" },
              { minute: 38, side: "away", player: "Palmer" },
              { minute: 71, side: "home", player: "Havertz" },
            ]}
          />
        </div>
      </Amostra>

      <Amostra nome="MiniStat">
        <div className="flex w-full items-center gap-3">
          <MiniStat icon="goal" value="21" label="Gols marcados" />
          <MiniStat icon="trophy" value="6" label="Vitórias" />
        </div>
      </Amostra>

      <Amostra nome="IconTile">
        <IconTile icon="ball" size="lg" />
        <IconTile icon="trophy" size="lg" />
        <IconTile icon="stadium" size="md" />
        <IconTile icon="whistle" size="sm" />
        <IconTile icon="table" size="sm" />
        <IconTile icon="live" size="sm" />
      </Amostra>

      <Amostra nome="IconButton">
        <IconButton icon="logout" label="Sair" />
        <IconButton icon="filter" label="Filtrar" variant="outline" />
        <IconButton icon="download" label="Baixar" variant="outline" />
        <IconButton icon="plus" label="Adicionar" variant="solid" />
      </Amostra>

      <Amostra nome="Cell">
        <Cell avatar title="Bukayo Saka" sub="Arsenal · atacante" />
        <Cell title="Emirates Stadium" sub="Londres" />
      </Amostra>
    </>
  );
}
