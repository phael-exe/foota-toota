import {
  DataTable,
  InfoList,
  InsightBars,
  InsightCard,
  Notice,
  SectionHeader,
  StatBand,
} from "@soccer-hub/design-system";
import { Pagina, Secao } from "./partes";

// Os campeões de cada liga no conjunto de teste, medidos pelo time de dados (README do repositório
// foota-toota, seção "Modelo"). O mercado são as odds de fechamento, sem a margem da casa.
const TESTE = [
  {
    liga: "Brasileirão",
    versao: "4",
    partidas: "734",
    modelo: "53,4%",
    mercado: "53,1%",
    mandante: "49,6%",
  },
  {
    liga: "Premier League",
    versao: "3",
    partidas: "494",
    modelo: "48,0%",
    mercado: "48,2%",
    mandante: "42,3%",
  },
  {
    liga: "Serie A",
    versao: "1",
    partidas: "495",
    modelo: "57,8%",
    mercado: "56,4%",
    mandante: "41,2%",
  },
  {
    liga: "La Liga",
    versao: "1",
    partidas: "490",
    modelo: "53,7%",
    mercado: "55,1%",
    mandante: "46,9%",
  },
  {
    liga: "Bundesliga",
    versao: "1",
    partidas: "382",
    modelo: "56,5%",
    mercado: "55,9%",
    mandante: "45,3%",
  },
  {
    liga: "Ligue 1",
    versao: "1",
    partidas: "401",
    modelo: "53,4%",
    mercado: "54,7%",
    mandante: "45,9%",
  },
  {
    liga: "Eredivisie",
    versao: "1",
    partidas: "417",
    modelo: "50,6%",
    mercado: "52,5%",
    mandante: "41,7%",
  },
  {
    liga: "Primeira Liga",
    versao: "1",
    partidas: "395",
    modelo: "54,7%",
    mercado: "55,9%",
    mandante: "40,8%",
  },
  {
    liga: "Championship",
    versao: "1",
    partidas: "748",
    modelo: "46,8%",
    mercado: "46,8%",
    mandante: "42,4%",
  },
];

export function TelaSobreOModelo() {
  return (
    <Pagina>
      <SectionHeader
        eyebrow="Sobre o modelo"
        title={["Um palpite com números,", "não uma certeza."]}
        description="Um modelo por liga, que olha só o que se sabe antes do jogo: a força de cada time, a forma recente, o descanso e o que o mercado de apostas espera."
      />
      <StatBand
        items={[
          {
            value: "9",
            title: "ligas com modelo",
            description: "a Escócia, a Bélgica e a Champions ficam sem predição",
          },
          {
            value: "1",
            title: "modelo por liga",
            description: "cada um com a sua versão; o do Brasileirão está na 4",
          },
          {
            value: "1x",
            title: "por dia",
            description: "os próximos 7 dias são previstos de novo; o retreino é toda segunda",
          },
        ]}
      />
      <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-2">
        <Secao id="atributos" titulo="O que entra no modelo">
          <InfoList
            items={[
              { label: "Elo dos dois times", value: "a força de cada um antes do jogo" },
              { label: "Forma recente", value: "os pontos e os gols dos últimos jogos" },
              { label: "Dias de descanso", value: "de cada lado" },
              {
                label: "Probabilidades do mercado",
                value: "as odds sem a margem da casa, quando já existem",
              },
            ]}
          />
          <span className="text-caption text-ink-faint">
            Cada liga escolhe o conjunto que funciona melhor para ela. Todos os atributos usam só
            jogos que terminaram antes do jogo previsto. As odds saem 2 a 4 dias antes; até lá, o
            modelo segue sem elas.
          </span>
        </Secao>
        <Secao id="treino" titulo="Como foi treinado">
          <p className="text-body text-ink-soft">
            Árvores de decisão com boosting (o HistGradientBoosting do scikit-learn). A divisão é
            por temporada, nunca aleatória: os atributos e os ajustes são escolhidos na avaliação, e
            o teste mede o que veio depois, sem entrar em nenhuma escolha.
          </p>
          <DataTable
            caption="Acerto no conjunto de teste de cada liga"
            columns={[
              { key: "liga", label: "Liga" },
              { key: "versao", label: "Versão" },
              { key: "partidas", label: "Partidas" },
              { key: "modelo", label: "Modelo" },
              { key: "mercado", label: "Mercado" },
              { key: "mandante", label: "Sempre mandante" },
            ]}
            rows={TESTE}
          />
        </Secao>
        <Secao id="acerto" titulo="Quanto ele acerta">
          <InsightBars
            items={[
              { value: 0.534, text: "53,4%", label: "o modelo, no Brasileirão" },
              { value: 0.531, text: "53,1%", label: "as odds do mercado" },
              { value: 0.496, text: "49,6%", label: "prever sempre o mandante" },
            ]}
          />
          <span className="text-caption text-ink-faint">
            Todo modelo bate com folga o &quot;sempre mandante&quot;. No Brasileirão e na Premier
            League, com 13 a 20 temporadas de histórico, ele empata com o mercado; nas ligas
            europeias, com o histórico desde 2022/23, fica perto dele.
          </span>
        </Secao>
        <InsightCard label="Por que mostrar o empate">
          O empate quase nunca é o resultado mais provável, nem para o mercado. Esconder essa chance
          faria o favorito parecer mais certo do que é.
        </InsightCard>
      </div>
      <Notice title="Só entra predição feita antes do jogo">
        Uma versão nova só vai ao ar se bater, no teste, o &quot;sempre mandante&quot; e a versão
        atual. E a plataforma só mostra a predição que tem a prova de ter sido feita antes do jogo.
      </Notice>
    </Pagina>
  );
}
