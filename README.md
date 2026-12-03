# Smart Soccer Hub (Foota Toota)

Plataforma de informações para fãs de futebol com chat de IA. Reúne partidas, estatísticas,
odds, notícias, transferências e valores de mercado de 12 ligas desde 2003,
organiza tudo em camadas medalhão no BigQuery, acompanha em tempo real as 9
ligas com jogos futuros e prevê o resultado de cada partida com um modelo por
liga, servido por uma API REST no Cloud Run. Cada predição fica registrada no
Cloud Logging, com a liga, o modelo e quem a pediu.

[![CI][ci-badge]][ci]
[![Python][python-badge]][python]
[![License: MIT][license-badge]][license]
[![uv][uv-badge]][uv]
[![Ruff][ruff-badge]][ruff]
[![pre-commit][pre-commit-badge]][pre-commit]

**Plataforma em produção:** <https://soccer-hub-web-259292887756.us-central1.run.app> (código em [`plataforma/`](plataforma/README.md))  
**API do modelo em produção:** <https://modelo-api-6rohqft3pa-uc.a.run.app> (privada,
[como chamar](#api-do-modelo))

## Arquitetura

Dois caminhos de dados se encontram no BigQuery. O **batch** reconstrói o
histórico de todas as fontes nas camadas bronze, silver e gold. O
**streaming** traz cada mudança de partida das 9 ligas com modelo poucos
minutos depois de ela acontecer, e o Dataflow chama a API do modelo para cada
jogo por jogar. O modelo é treinado sobre a gold do batch e responde tanto a
chamadas HTTP quanto aos eventos do stream. Um **Airflow** dispara os
coletores, o batch e o gerador de eventos, liga o streaming na janela dos
jogos e confere a saúde de tudo. A plataforma
([Smart Soccer Hub](https://soccer-hub-web-259292887756.us-central1.run.app))
lê só o bucket público.

```mermaid
flowchart LR
    subgraph batch ["Batch"]
        FON["Fontes: Football-Data.co.uk e .org,<br>Big Balls, Transfermarkt, FPL, RSS"] --> BRZ[("bronze<br>GCS + BigQuery")]
        BRZ --> SIL[("silver<br>modelo canônico")]
        SIL --> GLD[("gold<br>features por partida")]
        GLD --> PUB["bucket público<br>Parquet"]
    end
    subgraph stream ["Streaming"]
        FDO["Football-Data.org"] --> COL["coletor e replay<br>Cloud Run Job"]
        COL --> EVT{{"Pub/Sub: eventos"}}
        EVT -->|"assinatura BigQuery"| EBR[("stream.eventos_brutos")]
        EVT -->|"pull"| DFL["Dataflow<br>Apache Beam"]
        DFL --> SPA[("stream.partidas<br>evento + predição")]
        DFL --> SRJ[("stream.partidas_rejeitadas")]
        DFL --> SFA[("stream.predicoes_falhas")]
    end
    subgraph orq ["Orquestração"]
        AIR["Airflow na VM<br>coleta, batch e estatísticas diárias,<br>janela do streaming, replay, saúde"]
    end
    subgraph ml ["Modelo"]
        TRN["modelo/treinar.py"] --> REG["Vertex AI<br>Model Registry<br>um campeão por liga"]
        REG --> API["API no Cloud Run<br>/predict e /predict/lote"]
    end
    subgraph obs ["Observabilidade"]
        LOG["Cloud Logging<br>uma linha por predição"] --> MON["Cloud Monitoring<br>métricas por liga e painel"]
    end
    PUB --> TRN
    PUB --> API
    PUB --> WEB["Smart Soccer Hub<br>plataforma"]
    DFL -->|"POST /predict/lote<br>partidas agendadas"| API
    BJ["Job do batch<br>repredição diária"] -->|"POST /predict/lote"| API
    API --> LOG
    AIR -->|"executa"| COL
    AIR -->|"executa"| BJ
    AIR -->|"liga / drena na janela dos jogos"| DFL
    AIR -.->|"/health"| API
    SIL --> UNI["gold.partidas_unificadas"]
    SPA --> UNI
    UNI --> ATU["gold.partidas_atual"]
    SPA --> PRE["gold.predicoes"]
    PRE --> AVA["gold.predicoes_avaliadas"]
    SPA --> AVA
```

### Batch

1. **Bronze.** Os scripts de `scripts/` baixam cada fonte para `data/bronze/`
   e sobem os arquivos para `gs://GCS_BUCKET_BRONZE/bronze/`, um bucket
   privado (o público só recebe silver, gold e o manifesto). Em
   `sql/01_bronze`, cada fonte vira uma tabela externa sobre o bucket e uma
   tabela nativa.
2. **Silver.** `sql/02_silver` monta o modelo canônico: partidas, clubes,
   jogadores, odds, estatísticas, classificação, notícias, transferências.
   Os ids de clube das várias fontes são unificados: `silver.team_map` liga
   os ids casando jogos por liga, data e placar. As regras de
   `sql/03_silver_checks` são `ASSERT` bloqueantes; linhas com problema vão
   para a quarentena `quality.occurrences`.
3. **Gold.** `sql/04_gold` calcula os atributos de cada partida (forma nos
   últimos 5 jogos, média de pontos na temporada, dias de descanso, confronto
   direto) usando só jogos anteriores ao início dela, e separa as partidas em
   `TRAIN`, `EVAL`, `TEST` e `PREDICT`. `sql/05_gold_checks` prova que não há
   vazamento temporal.
4. **Exportação.** Silver e gold vão em Parquet para o bucket público, de
   onde a API do modelo e a plataforma leem sem precisar de conta no GCP.

`scripts/atualizar_partidas.sh` refaz esse caminho para as fontes de
partidas e roda todo dia como o Cloud Run Job `foota-toota-batch`. Outro Cloud
Run Job diário coleta as notícias.

### Streaming

O coletor (`streaming/producer.py live`) roda como Cloud Run Job a cada 5
minutos: consulta no Football-Data.org as 9 competições com modelo e publica
no tópico `eventos` só as partidas que mudaram (status, placar ou horário). Cada evento
é um JSON com um `event_id` que identifica aquela versão da partida. O modo
`replay` reproduz rodadas já jogadas, para demonstrar o fluxo a qualquer
hora.

Duas assinaturas consomem o tópico:

| Assinatura | Tipo | Destino |
| --- | --- | --- |
| `eventos-bigquery` | BigQuery | `stream.eventos_brutos`: cada mensagem como chegou, o bronze do stream |
| `eventos-dataflow` | Pull | Dataflow: valida, limpa, prevê as partidas agendadas e grava em `stream.partidas`; o que for recusado vai para `stream.partidas_rejeitadas` com o motivo |

O pipeline do Dataflow (`streaming/pipeline.py`) recusa eventos sem campos
obrigatórios, com competição ou status desconhecido, com mandante igual ao
visitante, com placar negativo ou partida encerrada sem placar. Os ids de
liga e o status saem no mesmo formato da silver.

Para cada partida **ainda não iniciada**, o pipeline chama `POST /predict/lote`
da API do modelo, em lotes de até 100, e grava o evento já com a predição
(`prediction_id`, probabilidades, versão do modelo, `predicted_at` e
`features_ate`). Partidas em andamento ou encerradas seguem sem chamada: são o
resultado real. A API é privada; os workers mandam um ID token da conta deles,
que tem `roles/run.invoker` no serviço. Timeout, erro de conexão, 429 e 5xx
são tentados de novo até 4 vezes, com espera de 1, 2 e 4 s; um 4xx não. A
partida que fica sem predição chega em `stream.partidas` mesmo assim, e vai
também para `stream.predicoes_falhas` com o motivo (`sem_campeao`,
`fora_da_gold`, `timeout`, `nao_autorizado`...).

No BigQuery, três views juntam o histórico do batch com o stream:

| View | O que mostra |
| --- | --- |
| `gold.partidas_unificadas` | Partidas da silver (`origem = 'batch'`) e o último estado de cada partida do stream (`origem = 'stream'`), com os mesmos ids de clube |
| `gold.partidas_atual` | O estado mais recente de cada partida entre batch e stream ao vivo (a plataforma não lê o BigQuery: lê só o bucket público) |
| `gold.predicoes` | Uma linha por predição, lida de `stream.partidas`, com `kickoff_utc` e a prova de que veio antes do jogo: `prevista_antes_do_jogo` (ao vivo) e `features_antes_do_jogo` (replay) |
| `gold.predicoes_avaliadas` | Cada predição ao lado do resultado real, quando a partida termina, e se o modelo acertou |

### Modelo

`modelo/treinar.py` treina um modelo por liga, para as 9 ligas com jogos
futuros, um `HistGradientBoostingClassifier` do scikit-learn sobre a gold
pública: escolhe o conjunto de features (a forma recente, o Elo dos clubes com
o descanso, e ele com as probabilidades do mercado) e os hiperparâmetros pela
log loss em `EVAL`, retreina em `TRAIN + EVAL` e mede em `TEST`. O Elo de cada
clube antes de cada jogo sai da gold (`gold.match_elo`), calculado só com jogos
anteriores, e as odds dos próximos jogos entram no bronze todo dia.

As odds só saem de 2 a 4 dias antes do jogo. Quando o melhor conjunto usa odds
e um conjunto sem elas é melhor em `EVAL` na falta delas, o treino monta um
**modelo composto** (`api.Composto`): por partida, usa o ramo com odds se elas
existem e o ramo sem odds se faltam. Uma versão nova só é promovida se, em
`TEST`, bater o "sempre mandante" em acurácia, as frequências do treino em log
loss e o modelo em produção, com e sem as odds. A versão aprovada é registrada
no Vertex AI Model Registry com o alias `campeao`, e cada execução, aprovada ou
não, vira um run no Vertex AI Experiments. O retreino roda toda segunda pelo
Airflow (`treino_semanal`, Cloud Run Job `foota-toota-treino`), só depois da
exportação do dia, e também quando o campeão de uma liga degrada em produção.

O ciclo é automático de ponta a ponta (nível 1 de maturidade de MLOps):

- **dados novos → predição nova:** o `batch_diario` atualiza a gold e, quando a
  API já a relê, prevê de novo os jogos dos próximos 7 dias e reexporta as
  predições;
- **monitoramento:** cada publicação dispara o `monitoramento_modelo`, que
  avalia o campeão de cada liga nos últimos 100 jogos que ele previu antes do
  início. Degradou quando os resultados surpreendem o modelo mais do que ele
  mesmo previa (z > 2,33 da log loss contra a entropia das próprias
  predições) ou quando ele fica pior que as frequências, com pelo menos 50
  jogos. A métrica de cada liga vai para o log `foota-toota-desempenho`;
- **degradação → retreino:** a liga degradada dispara o `treino_semanal` só
  com ela (no máximo uma vez a cada 7 dias), e o portão de promoção decide;
- **modelo novo → predição nova:** o fim do retreino espera a API trocar de
  versão e prevê de novo os próximos jogos.

Os campeões em `TEST`, as partidas que nenhuma escolha viu, ao lado dos
baselines e do mercado (as odds de fechamento, sem a margem da casa), o teto
de referência:

| Liga | Versão | Jogos | Acurácia | Log loss | Sempre mandante | Frequências (log loss) | Mercado |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Brasileirão | 4 | 734 | 53,4% | 0,977 | 49,6% | 1,043 | 53,1% · 0,977 |
| Premier League | 3 | 494 | 48,0% | 1,027 | 42,3% | 1,088 | 48,2% · 1,026 |
| Serie A | 1 | 495 | 57,8% | 0,982 | 41,2% | 1,079 | 56,4% · 0,959 |
| La Liga | 1 | 490 | 53,7% | 0,964 | 46,9% | 1,058 | 55,1% · 0,954 |
| Bundesliga | 1 | 382 | 56,5% | 0,980 | 45,3% | 1,064 | 55,9% · 0,953 |
| Ligue 1 | 1 | 401 | 53,4% | 0,994 | 45,9% | 1,063 | 54,7% · 0,973 |
| Eredivisie | 1 | 417 | 50,6% | 0,987 | 41,7% | 1,082 | 52,5% · 0,982 |
| Primeira Liga | 1 | 395 | 54,7% | 0,944 | 40,8% | 1,085 | 55,9% · 0,918 |
| Championship | 1 | 748 | 46,8% | 1,045 | 42,4% | 1,079 | 46,8% · 1,039 |

Todo campeão bate com folga os dois baselines. No Brasileirão e na Premier
League, com 13 a 20 temporadas de histórico, o modelo empata com o mercado; nas
ligas europeias, com o histórico do Football-Data.co.uk desde 2022/23, fica
perto dele na acurácia e um pouco atrás na log loss. Em 30/11/2026 o retreino
promoveu o composto do Brasileirão (v4: log loss sem odds de 1,011 para 1,004,
igual com odds) e reprovou o da Premier League, 0,0002 pior que o v3 com odds.

Tudo mora no projeto `pdm-bia-505511`: Registry, Experiments, bucket dos
artefatos (`gs://pdm-bia-505511-modelos`), o Job de retreino e a API. Cada versão guarda, ao lado
do `model.joblib`, um `features.json` com as features que ela recebe, em
ordem: um candidato com outras features entra sem mudar a API.

A API (pacote `modelo/api/`, FastAPI) carrega a versão `campeao` de cada liga e
confere a cada 10 minutos se ela mudou, então trocar o modelo não exige novo
deploy. Uma liga sem versão `campeao` fica sem predição: nenhum modelo
reprovado é servido.

### Orquestração

Um Airflow 3 numa VM (`orquestracao/`) aciona os serviços e não processa
dados:

| DAG | Quando | O que faz |
| --- | --- | --- |
| `coleta_ao_vivo` | a cada 5 min | coletor das 9 ligas com modelo → Pub/Sub; publica o placar ao vivo (`ao_vivo/partidas.json`) para a plataforma |
| `streaming_janela` | a cada 15 min | liga o Dataflow de 1 h antes de um jogo até 3 h depois e o drena fora da janela |
| `coleta_noticias` | 06:00 UTC | notícias para o bronze, e o resumo de uma linha de cada uma para o letreiro da plataforma |
| `stats_diario` | 07:00 UTC | estatísticas de times e jogadores, silver/gold e bucket |
| `batch_diario` | 09:00 UTC | batch completo e bucket, depois a repredição com a gold nova; espera a plataforma carregar e registra o aviso no log |
| `treino_semanal` | segunda 10:00 UTC, ou pelo monitoramento | espera a gold do dia, retreina (todas ou as ligas degradadas), promove só quem bate o campeão e prevê de novo |
| `monitoramento_modelo` | a cada publicação do batch | desempenho ao vivo do campeão de cada liga; dispara o retreino da liga que degradou |
| `saude` | a cada 15 min | API, execuções dos Jobs, Dataflow, atraso evento→predição, idade do bucket |
| `disparar_eventos` | manual | replay de rodadas jogadas, para a demo (só temporadas fora do treino) |
| `dataflow_liga_desliga` | manual | liga ou drena o streaming à mão; a janela não desliga o que foi ligado à mão |

Toda task que falha grava um alerta no Cloud Logging, que vira e-mail.
Detalhes em [docs/arquitetura/orquestracao.md](docs/arquitetura/orquestracao.md).

### Observabilidade

Cada predição da API vira uma linha JSON no Cloud Logging (`jsonPayload`) com a
liga, a partida, o `prediction_id`, o modelo e a versão, as probabilidades,
quem pediu (o e-mail do token: a conta dos workers do Dataflow, a do Job do
batch, uma pessoa) e a origem que o chamador declara (`dataflow`,
`repredicao_diaria`). O log vai preso ao trace da requisição, e pedido sem
predição vira `WARNING` com o motivo. `orquestracao/observabilidade.sh` cria as
métricas de log `foota_predicoes` (por liga, versão, origem e conta) e
`foota_predicoes_falhas` (por motivo) e o painel **foota-toota: pipeline e
modelo** no Cloud Monitoring: predições por liga e por origem, falhas,
requisições e latência da API, eventos esperando o Dataflow, execuções dos
Jobs, atraso do streaming e as últimas linhas de log de predição.

Para achar uma predição no Logs Explorer:

```text
resource.type="cloud_run_revision" resource.labels.service_name="modelo-api"
jsonPayload.evento="predicao" jsonPayload.liga="serie_a"
```

Troque o último filtro por `jsonPayload.match_id="fdorg_558517"` para ver todas
as predições de um jogo, ou por `jsonPayload.prediction_id="..."` para achar a
que a plataforma mostra.

### Escolhas técnicas

- **Particionamento por dia.** As tabelas do stream são particionadas pela
  data de publicação do evento, de processamento ou da predição: o stream só
  escreve na partição do dia, e as consultas por período leem só as partições
  do intervalo. `silver.matches` é particionada pela data do jogo.
- **Clusterização pela chave de leitura.** `stream.partidas` é clusterizada
  por liga e partida e `silver.matches` por
  liga e clubes: a página de um jogo lê poucos blocos.
- **Bronze do stream sem código.** A assinatura BigQuery grava toda mensagem
  mesmo com o Dataflow desligado, e a assinatura do Dataflow guarda os eventos
  por 7 dias. Ao religar o job, ele processa o acumulado sem perder nada.
- **Quarentena em vez de descarte.** Eventos inválidos, e linhas que o próprio
  BigQuery recusa, vão para `stream.partidas_rejeitadas` com o motivo e a
  mensagem original.
- **Reentrega sem duplicar.** O Pub/Sub entrega pelo menos uma vez. O
  `event_id` identifica a versão da partida, e o `prediction_id` é o mesmo
  para o mesmo evento e a mesma versão do modelo.
- **Cache velho da fonte.** A API do Football-Data.org às vezes devolve por
  alguns minutos uma rodada já jogada como agendada. As views dão preferência
  à versão encerrada de cada partida, mesmo que chegue uma mais nova.
- **Serverless e barato.** O coletor é um job que roda e termina, não um
  serviço sempre ligado; a API escala a zero. Só o Dataflow cobra por hora, e
  por isso ele pode ser desligado sem perda de dados.

## Requisitos

- Python 3.12 ou superior
- [uv](https://docs.astral.sh/uv/) para gerenciar o ambiente
- O [Google Cloud SDK][gcloud] (`gcloud` e `bq`) autenticado em um projeto
  com BigQuery, Cloud Storage, Pub/Sub, Dataflow, Cloud Run e Vertex AI
- Uma chave gratuita do [Football-Data.org][fdorg]
- Uma chave da Big Balls Data, gratuita em [bigballsdata.com][keys], para o
  cliente da API e a captura da Premier League

## Instalação

```bash
make install
cp .env.template .env
```

Preencha o `.env`:

| Variável | Para quê |
| --- | --- |
| `GCP_PROJECT_ID` | Projeto do BigQuery, Pub/Sub, Dataflow e do coletor |
| `GCS_BUCKET` | Bucket público: silver, gold e o manifesto |
| `GCS_BUCKET_BRONZE` | Bucket privado do bronze e dos backups; sem ela, `<GCS_BUCKET>-raw` |
| `FOOTBALLDATA_API_KEY` | Chave do Football-Data.org, usada pelo batch e pelo coletor |
| `BIGBALLSDATA_API_KEY` | Chave da Big Balls Data |
| `MODELO_PROJECT_ID` | Projeto dos modelos e da API; sem ela, vale `GCP_PROJECT_ID` |
| `MODELOS_BUCKET` | Bucket dos artefatos dos modelos |

No Windows com Git Bash, troque `BQ_BIN=bq` por `BQ_BIN=bq.cmd`. O `.env`
está ignorado pelo Git. Nunca versione uma chave real.

## Como executar

### Executar o batch

```bash
gcloud auth login
uv run python scripts/fetch_bronze.py                 # Football-Data.co.uk e .org, Brasileirão, RSS
uv run python scripts/fetch_transfers_and_fantasy.py  # Transfermarkt, FPL, classificação
cd sql
./ingest.sh                   # captura da Big Balls (data/epl ou a cópia no bucket) -> gs://GCS_BUCKET_BRONZE
./run.sh [0-9]*               # bronze -> silver -> gold, com as regras de qualidade
cd ..
scripts/exportar_tabelas_publicas.sh                  # silver e gold -> bucket público
```

A captura da Big Balls de 2026-09-08 fica guardada em
`gs://GCS_BUCKET_BRONZE/captura/bigballs_20260908/` (os CSVs em `epl/` e o
estado da coleta em `state/`): sem `data/epl` no disco, o `ingest.sh` copia
de lá, sem baixar nada.

`sql/run.sh` executa cada `.sql` na ordem das pastas, um statement por
arquivo, trocando `PROJECT` e `BUCKET` pelos valores do `.env`. Aceita pastas
ou arquivos: `./run.sh 04_gold 05_gold_checks` refaz só a gold. Uma regra que
falha (`ASSERT`) para a execução ali, e a saída de cada script fica em
`sql/out/`. `./run.sh healthcheck.sql` confere em segundos, sem alterar
nada, se o pipeline está de pé.

Para manter as partidas em dia, `scripts/atualizar_partidas.sh` coleta de
novo o Football-Data.org e o Football-Data.co.uk, leva as notícias do bucket
para o bronze, reconstrói a silver e a gold e reexporta as tabelas públicas.
`batch/deploy_job.sh` publica esse script como o Cloud Run Job
`foota-toota-batch`, que o DAG `batch_diario` executa todo dia no modo
`dados`. Quando a API já relê a gold nova, o DAG roda o mesmo Job no modo
`repredizer`: prevê de novo os jogos dos próximos 7 dias
(`scripts/repredizer.py`) e exporta só as predições
(`exportar_tabelas_publicas.sh --so-predicoes`), para a predição que a
plataforma mostra levar os resultados da noite, o Elo e as odds de hoje. Sem
argumento (o agendamento de reserva, sem Airflow), o script prevê antes da
coleta, com a gold da véspera.

| Pasta | O que cria |
| --- | --- |
| `00_setup` | Datasets `bronze`, `silver`, `gold`, `quality`; UDF `blank_to_null`; apelidos de clubes. |
| `01_bronze` | Tabelas externas e nativas de cada fonte. |
| `02_silver` | Modelo canônico: `matches`, `teams`, `team_map`, `players`, `stats`, `odds`, `standings`, `news`, `transfers`... |
| `03_silver_checks` | Regras S1 a S26 como `ASSERT` bloqueantes; quarentenas em `quality.occurrences`. |
| `04_gold` | `match_features`, as tabelas de features e treino de cada uma das 9 ligas com modelo e as estatísticas de times e jogadores. |
| `05_gold_checks` | Regras G1 a G10, incluindo a prova de zero vazamento temporal. |
| `06_model` a `08_prediction` | Modelos de referência em BigQuery ML, avaliação e previsões. |
| `09_report` | View `quality.report`. |
| `10_stream` | Dataset `stream`, tabelas do streaming e views que juntam batch e stream. |

### Executar o streaming

```bash
streaming/infra.sh               # tópicos, assinaturas, dataset stream e views
streaming/deploy_coletor.sh      # imagem do coletor no Cloud Run Job
streaming/dataflow.sh template   # Flex Template do pipeline (o Airflow liga por ele)
streaming/dataflow.sh iniciar    # ou: liga direto daqui, sem Airflow (cobra por hora)
streaming/dataflow.sh status
streaming/dataflow.sh parar      # drena e encerra
```

Com o Airflow (veja [orquestração](docs/arquitetura/orquestracao.md)):

```bash
orquestracao/infra.sh            # service account, firewall do IAP, alerta de falha por e-mail
batch/deploy_job.sh              # Job foota-toota-batch (o batch_diario executa)
orquestracao/vm.sh criar         # VM do Airflow (uma vez)
orquestracao/vm.sh enviar        # publica os DAGs e sobe o Airflow
orquestracao/vm.sh tunel         # interface em http://localhost:8080
```

Para ver o fluxo sem esperar uma rodada, reproduza rodadas já jogadas:

```bash
uv run python streaming/producer.py replay --rodadas 28-30 --intervalo 1
uv run python streaming/producer.py --sem-publicar replay --rodadas 30 --intervalo 0  # só mostra
```

E acompanhe no BigQuery o batch e o stream lado a lado:

```sql
SELECT origem, mode, COUNT(*) FROM gold.partidas_unificadas GROUP BY 1, 2;

SELECT model_version, AVG(IF(hit, 1, 0)) AS acerto, COUNT(hit) AS partidas
FROM gold.predicoes_avaliadas
WHERE hit IS NOT NULL
GROUP BY 1;

-- cada predição com o horário do jogo
SELECT match_id, predicted_at, kickoff_utc, features_ate,
       prevista_antes_do_jogo, features_antes_do_jogo
FROM gold.predicoes
ORDER BY predicted_at DESC;
```

### Treinar e publicar o modelo

```bash
# treina, avalia e registra no Vertex AI
uv run --no-project --with-requirements modelo/requirements-treino.txt \
    python modelo/treinar.py

# build da imagem (modelo/Dockerfile) e deploy no Cloud Run
modelo/deploy_api.sh

```

O serviço é privado: quem chama precisa de `roles/run.invoker` e de um ID
token.

### API do modelo

| Rota | O que faz |
| --- | --- |
| `POST /predict` | Recebe o `match_id` de uma partida (ou as features, para simular) e devolve as probabilidades de vitória do mandante, empate e vitória do visitante |
| `POST /predict/lote` | Até 100 pedidos numa chamada, um resultado por pedido com o status de cada um |
| `GET /health` | Versão do modelo e partidas carregadas de cada liga |

```bash
TOKEN=$(gcloud auth print-identity-token)

curl -s -H "Authorization: Bearer $TOKEN" https://modelo-api-6rohqft3pa-uc.a.run.app/health

curl -s -X POST https://modelo-api-6rohqft3pa-uc.a.run.app/predict \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"match_id": "fdorg_555095"}'
```

```json
{
  "prediction_id": "e9408307-341e-59e3-a69f-74d446f11b5f",
  "event_id": null,
  "match_id": "fdorg_555095",
  "league_id": "brasileirao_serie_a",
  "model_name": "boosted_tree_brasileirao",
  "model_version": "1",
  "prob_home": 0.2861,
  "prob_draw": 0.1943,
  "prob_away": 0.5196,
  "predicted_outcome": "away",
  "predicted_at": "2026-11-11T19:18:59Z",
  "features_ate": null
}
```

Para simular uma partida, envie as features:

```bash
curl -s -X POST https://modelo-api-6rohqft3pa-uc.a.run.app/predict \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"match_id": "simulada", "league_id": "brasileirao_serie_a",
       "features": {"home_avg_points_season": 2.3, "away_avg_points_season": 0.8,
                    "diff_avg_points_season": 1.5}}'
```

O serviço escala a zero: a primeira chamada depois de um tempo parado leva
cerca de 25 segundos, porque carrega a gold e os modelos; as seguintes
respondem em menos de meio segundo. Formatos das mensagens, tabelas e permissões estão
em [docs/arquitetura/contratos.md](docs/arquitetura/contratos.md).

### Cliente da API Big Balls

```python
from footatoota import AppConfig, configure_logging, create_client

configure_logging(AppConfig())

with create_client() as client:
    table = client.standings.get(league="epl")[0]
    for row in table.top(5):
        print(row.rank, row.team_name, row.league_points)
```

`create_async_client` devolve o equivalente assíncrono. Para inspecionar de
onde veio cada opção antes de conectar, use `load_settings().explain()`.

O comando `footatoota` verifica a configuração e a conexão, imprimindo a
procedência de cada opção, o plano da conta e a saúde do serviço:

```bash
uv run footatoota
```

O que não é segredo é versionado em `config/bigballsdata.toml`. As chaves de
topo configuram o cliente HTTP ([pitchside][pitchside]), e a tabela
`[footatoota]` configura a aplicação. A precedência é: argumento explícito,
depois variável de ambiente, depois o arquivo, depois os padrões. As chaves
do cliente aceitam o prefixo `PITCHSIDE_` e as da aplicação o prefixo
`FOOTATOOTA_`.

## Estrutura

| Caminho | Conteúdo |
| --- | --- |
| `plataforma/` | Monorepo da plataforma Smart Soccer Hub: `apps/web` (Next.js), `apps/api` (FastAPI), `apps/agents` (LangGraph + Claude), `apps/mcp` (servidor MCP), `design-system/` e `infra/` |
| `scripts/` | O que roda dentro dos jobs: coletas, atualização das partidas e das estatísticas, exportação pública |
| `sql/` | Camadas bronze, silver e gold, regras de qualidade e tabelas do stream |
| `streaming/` | Coletor, pipeline Apache Beam, infraestrutura e deploy |
| `batch/` | Imagem e deploy do Job diário que atualiza o batch e o bucket público |
| `stats/` | Imagem e deploy do Job diário de estatísticas de times e jogadores |
| `treino/` | Imagem e deploy do Job de retreino semanal dos modelos |
| `noticias/` | Imagem e deploy do Job diário de notícias |
| `resumos/` | Imagem e deploy do Job que resume as notícias com o Claude (API da Anthropic) |
| `orquestracao/` | Airflow: DAGs, docker compose, VM, alerta, aviso, métricas e painel |
| `modelo/` | API, treino, Dockerfile e deploy no Cloud Run |
| `infra/` | Preparo do projeto feito à mão: federação do CI (`ci.sh`), segredos (`segredos.sh`) e a leitura das chaves pelos deploys |
| `config/` | Configuração versionada: os nomes do projeto e dos buckets (`gcp.env`) e a da Big Balls Data |
| `src/footatoota/` | Configuração do cliente da Big Balls Data |
| `tests/` | Testes do cliente, do streaming, do modelo e da orquestração |
| `docs/` | Contratos do pipeline, camada silver e [catálogo de 129 fontes de futebol](docs/fontes-futebol/README.md) |

## Desenvolvimento

| Comando | O que faz |
| --- | --- |
| `make install` | Sincroniza dependências e instala os hooks. |
| `make format` | Aplica `ruff check --fix` e `ruff format`. |
| `make lint` | Verifica lint e formatação. |
| `make typecheck` | Roda o `ty`. |
| `make test` | Roda a suíte, sem os testes marcados `live`. |
| `make test-cov` | Roda a suíte com cobertura. |
| `make check` | Lint, tipos e testes, o mesmo que o primeiro job da CI. |
| `make clean` | Esvazia o cache em disco do cliente. |

As respostas HTTP nos testes são simuladas com `respx`. Um teste marcado
com `@pytest.mark.live` só roda com `uv run pytest -m live` e exige uma
chave válida.

### CI/CD

A CI ([`ci.yml`](.github/workflows/ci.yml)) roda em todo push, de qualquer
branch, e em todo PR. Ela tem quatro jobs:

- **Lint, tipos e testes:** o mesmo que o `make check`.
- **`shellcheck`:** checa todos os scripts de shell.
- **DAGs:** carrega os DAGs dentro da imagem do Airflow do docker compose
  (`orquestracao/testar_dags.sh`).
- **Imagens:** faz o build das seis imagens que vão para o Cloud Run
  (Jobs do batch, das estatísticas e do retreino, API do modelo, coletor e
  notícias).

O deploy ([`deploy.yml`](.github/workflows/deploy.yml)) roda depois que a CI
passa num push para a `main`, ou à mão pela aba Actions, e publica só o que
mudou:

| Mudou | Publica |
| --- | --- |
| `batch/`, `scripts/`, `sql/` | Cloud Run Job `foota-toota-batch` |
| `stats/`, `scripts/`, `sql/` | Cloud Run Job `foota-toota-stats-job` |
| `modelo/`, `treino/` | Cloud Run Job `foota-toota-treino` |
| `modelo/` | Cloud Run `modelo-api` (imagem e revisão) |
| `streaming/` | Cloud Run Job `foota-toota-coletor` |
| `noticias/`, `scripts/` | Cloud Run Job `foota-toota-news-job` |
| `resumos/`, `scripts/` | Cloud Run Job `foota-toota-resumos` |

O GitHub entra no GCP sem chave de conta de serviço: o token OIDC do Actions
vira credencial da conta `github-deployer` por Workload Identity Federation, e
só para este repositório. A conta tem só os papéis de publicar. A
infraestrutura (APIs, contas, IAM) segue nos `infra.sh` e no `deploy_api.sh`
completo, rodados à mão. Nenhum segredo fica no GitHub: a chave do
Football-Data.org e a da Big Balls moram no Secret Manager, e os Jobs as leem
como variáveis de ambiente (`--update-secrets`). Para preparar uma vez:

```bash
infra/ci.sh                                    # conta, federação e variáveis do repositório
infra/segredos.sh                              # segredos e leitura pela conta dos jobs
infra/segredos.sh valor footballdata-api-key   # o valor, lido sem eco
infra/segredos.sh valor bigballsdata-api-key
```

Com o segredo gravado, o próximo deploy de cada job troca a variável literal
pelo segredo.

As imagens vão para o Artifact Registry, no repositório `foota-toota` em `us-central1`
(o `gcr.io` foi descontinuado). O Dataflow (Flex Template) e os DAGs na VM continuam com
`streaming/dataflow.sh template` e `orquestracao/vm.sh enviar`.

## Licença

MIT. Ver [LICENSE](LICENSE).

[ci]: https://github.com/phael-exe/smart-soccer-hub/actions/workflows/ci.yml
[ci-badge]: https://github.com/phael-exe/smart-soccer-hub/actions/workflows/ci.yml/badge.svg
[fdorg]: https://www.football-data.org/client/register
[gcloud]: https://cloud.google.com/sdk/docs/install
[keys]: https://bigballsdata.com/dashboard/keys
[license]: LICENSE
[license-badge]: https://img.shields.io/badge/license-MIT-green.svg
[pitchside]: https://pypi.org/project/pitchside/
[pre-commit]: https://github.com/pre-commit/pre-commit
[pre-commit-badge]: https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit&logoColor=white
[python]: https://www.python.org/downloads/
[python-badge]: https://img.shields.io/badge/python-3.12+-blue.svg
[ruff]: https://github.com/astral-sh/ruff
[ruff-badge]: https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json
[uv]: https://github.com/astral-sh/uv
[uv-badge]: https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json
