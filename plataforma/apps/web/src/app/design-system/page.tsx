import {
  Alert,
  Avatar,
  Button,
  ChatComposer,
  ChatMessage,
  FormGuide,
  IconButton,
  ICONS,
  Icon,
  type IconName,
  MatchCard,
  Notice,
  PredictionBar,
  StandingsTable,
  StatusChip,
  TeamBadge,
  ToolActivity,
  VideoCard,
} from "@soccer-hub/design-system";
import type { Metadata } from "next";
import { Amostra } from "./amostra";
import { AmostraDeConversas } from "./amostra-conversas";
import { ARS, CHE, CLASSIFICACAO, CLUBES, PARTIDAS } from "./amostras";
import { ComponentesDoProduto } from "./amostras-produto";

export const metadata: Metadata = {
  title: "Design system",
  description: "Os componentes do Smart Soccer Hub nos dois temas.",
  robots: { index: false },
};

function Componentes() {
  return (
    <>
      <Amostra nome="Button">
        <div className="flex flex-col gap-4.5">
          <div className="flex flex-wrap items-center gap-3">
            <Button size="lg" iconEnd="arrowRight">
              Perguntar ao assistente
            </Button>
            <Button>Ver partida</Button>
            <Button variant="secondary" iconEnd="download">
              Exportar
            </Button>
            <Button variant="ghost">Cancelar</Button>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <Button size="sm" icon="plus">
              Seguir time
            </Button>
            <Button size="sm">Comparar</Button>
            <Button size="sm" variant="accent">
              Deixar de seguir
            </Button>
            <Button size="sm" variant="soft">
              Ver
            </Button>
            <Button size="sm" variant="secondary" icon="arrowLeft">
              Rodada 7
            </Button>
            <Button size="sm" iconEnd="arrowRight">
              Rodada 9
            </Button>
          </div>
        </div>
      </Amostra>

      <Amostra nome="StatusChip">
        <StatusChip tone="outline">Agendado</StatusChip>
        <StatusChip tone="solid" dot>
          Ao vivo
        </StatusChip>
        <StatusChip tone="neutral">Encerrado</StatusChip>
        <StatusChip>Zona de Champions</StatusChip>
        <StatusChip tone="neutral">ARS</StatusChip>
        <StatusChip tone="danger">Falhou</StatusChip>
      </Amostra>

      <Amostra nome="Alert">
        <div className="grid w-full max-w-155 gap-3">
          <Alert
            title="Não deu para carregar as partidas"
            action={
              <Button variant="secondary" size="sm">
                Tentar de novo
              </Button>
            }
          >
            A API não respondeu. Os dados voltam assim que ela subir.
          </Alert>
          <Alert title="Login recusado">A conta do Google não autorizou o acesso.</Alert>
        </div>
      </Amostra>

      <Amostra nome="Notice">
        <div className="w-full max-w-155">
          <Notice title="Só antes do apito">
            A predição usa apenas dados anteriores à partida. Depois do jogo começar, ela não muda.
          </Notice>
        </div>
      </Amostra>

      <Amostra nome="ChatMessage">
        <div className="flex w-full max-w-155 flex-col gap-5">
          <ChatMessage role="user">Quem lidera a Premier League?</ChatMessage>
          <ChatMessage role="assistant">
            <p>
              O <strong>Arsenal</strong> lidera com 29 pontos, três a mais que o City.
            </p>
            <table>
              <thead>
                <tr>
                  <th>Clube</th>
                  <th>Pts</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Arsenal</td>
                  <td>29</td>
                </tr>
                <tr>
                  <td>Manchester City</td>
                  <td>26</td>
                </tr>
              </tbody>
            </table>
            <p>Dados da exportação de 19/10/2026.</p>
          </ChatMessage>
        </div>
      </Amostra>

      <Amostra nome="ToolActivity">
        <ToolActivity label="Consultando a classificação" />
        <ToolActivity label="Buscando o time" status="done" />
        <ToolActivity label="Lendo os jogos" status="failed" />
      </Amostra>

      <Amostra nome="VideoCard">
        <VideoCard
          videoId="dQw4w9WgXcQ"
          titulo="Flamengo: notícias de hoje"
          canal="Canal de exemplo"
        />
      </Amostra>

      <Amostra nome="ConversationList">
        <AmostraDeConversas />
      </Amostra>

      <Amostra nome="ChatComposer">
        <div className="w-full max-w-155">
          <ChatComposer>
            <textarea
              rows={1}
              aria-label="Sua pergunta"
              placeholder="Pergunte sobre ligas, jogos e times…"
            />
            <IconButton icon="send" label="Enviar" variant="solid" />
          </ChatComposer>
        </div>
      </Amostra>

      <Amostra nome="Avatar">
        <Avatar name="Sara Al-Maliki" size={88} />
        <Avatar name="Ahmed Al-Rashidi" size={44} />
        <Avatar name="Laila Al-Harbi" size={32} />
        <Avatar name="Grupo Al-Rashidi" initials="AR" size={56} shape="square" />
      </Amostra>

      <Amostra nome="Icon">
        <div className="grid w-full grid-cols-4 gap-3.5 sm:grid-cols-8 lg:grid-cols-10">
          {(Object.keys(ICONS) as IconName[]).map((name) => (
            <span key={name} className="flex flex-col items-center gap-1.5">
              <Icon name={name} size={22} />
              <span className="text-caption text-ink-muted">{name}</span>
            </span>
          ))}
        </div>
      </Amostra>

      <Amostra nome="TeamBadge">
        <div className="flex flex-col gap-4.5">
          <div className="flex items-center gap-3.5">
            {CLUBES.map((t) => (
              <TeamBadge key={t.code} {...t} size={44} />
            ))}
          </div>
          <div className="flex items-center gap-3.5">
            {CLUBES.map((t) => (
              <TeamBadge key={t.code} {...t} size={40} shape="shield" />
            ))}
          </div>
          <TeamBadge {...ARS} size={32} showName />
        </div>
      </Amostra>

      {/* Fora da referência: o selo sem a cor do clube, com a sigla no tom do tema. */}
      <Amostra nome="TeamBadge sem cor">
        <TeamBadge name="Brentford" code="BRE" size={44} />
        <TeamBadge name="Brentford" code="BRE" size={40} shape="shield" />
      </Amostra>

      <Amostra nome="FormGuide">
        <FormGuide results={["V", "V", "E", "D", "V"]} />
        <FormGuide results={["D", "E", "E", "V", "D"]} />
        <FormGuide results={["V", "V", "V", "E", "V"]} size="sm" />
      </Amostra>

      <Amostra nome="PredictionBar">
        <div className="flex w-full max-w-140 flex-col gap-8">
          <PredictionBar
            home={0.44}
            draw={0.27}
            away={0.29}
            homeLabel={ARS.name}
            awayLabel={CHE.name}
          />
          <PredictionBar
            variant="compact"
            home={0.44}
            draw={0.27}
            away={0.29}
            homeLabel={ARS.name}
            awayLabel={CHE.name}
          />
        </div>
      </Amostra>

      <Amostra nome="MatchCard">
        <MatchCard
          competition="Premier League"
          round="Rodada 8"
          status="scheduled"
          date="Sáb, 19/10"
          time="12:30"
          {...PARTIDAS.agendada}
          prediction={{ home: 0.44, draw: 0.27, away: 0.29 }}
        />
        <div className="flex min-w-0 flex-1 flex-col gap-4">
          <MatchCard
            competition="Premier League"
            round="Rodada 8"
            status="live"
            minute={67}
            {...PARTIDAS.aoVivo}
          />
          <MatchCard
            competition="Premier League"
            round="Rodada 7"
            status="finished"
            date="Sáb, 12/10"
            {...PARTIDAS.encerrada}
          />
        </div>
      </Amostra>

      <Amostra nome="StandingsTable">
        <StandingsTable rows={CLASSIFICACAO} />
      </Amostra>
    </>
  );
}

export default function DesignSystemPage() {
  return (
    <main className="mx-auto flex max-w-6xl flex-col gap-8 px-4 py-12">
      <header className="flex flex-col gap-2">
        <h1 className="text-title-lg">Design system</h1>
        <p className="text-body text-ink-soft">
          Os componentes de @soccer-hub/design-system, nos dois temas. As regras estão no DESIGN.md.
        </p>
      </header>
      {(["dark", "light"] as const).map((tema) => (
        <div
          key={tema}
          data-theme={tema}
          className="flex flex-col gap-6 rounded-2xl border border-line bg-canvas p-6 text-ink"
        >
          <h2 className="text-title">{tema === "dark" ? "Tema escuro" : "Tema claro"}</h2>
          <Componentes />
          <ComponentesDoProduto />
        </div>
      ))}
    </main>
  );
}
