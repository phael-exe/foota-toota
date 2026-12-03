# Orquestração

O Airflow aciona as peças que já existem: os Cloud Run Jobs (coletor, replay,
notícias, estatísticas, a atualização do batch e o retreino dos modelos), o job
de streaming no Dataflow e a escala da API do modelo. Ele não
processa dados. O trabalho fica nos serviços, e o Airflow decide quando cada um
roda e confere se deu certo.

## Onde roda

- **Airflow 3.3.2** com LocalExecutor e Postgres, em `docker compose`
  (`orquestracao/docker-compose.yaml`), numa VM `e2-standard-2` (`foota-toota-airflow`,
  `us-central1-a`).
- A VM roda com a service account `airflow-orquestrador`, que tem só os papéis que os DAGs usam
  (`orquestracao/infra.sh`). Nenhuma credencial pessoal fica na VM: as tasks pegam o token pelo
  metadata server.
- A interface escuta só em `127.0.0.1:8080` na VM. O acesso é por túnel SSH via IAP, com o
  usuário `admin` e uma senha aleatória gerada na própria VM.
- Os DAGs ficam em `orquestracao/dags/`. As regras de decisão (validar o replay, julgar a saúde)
  ficam em `orquestracao/dags/foota/`, em Python puro e testadas sem Airflow
  (`tests/test_orquestracao.py`).

## DAGs

| DAG | Quando | O que faz | O que é falha |
| --- | --- | --- | --- |
| `coleta_ao_vivo` | a cada 5 min | Executa o Job `foota-toota-coletor` em modo `live` para as 9 competições com modelo (`COMPETICOES` em `foota/config.py`): 9 chamadas ao Football-Data.org, dentro das 10 por minuto do plano gratuito. Depois, mesmo com o coletor falhando, grava `gold.partidas_ao_vivo` em `ao_vivo/partidas.json` no bucket público (o placar e o status que o streaming viu nos últimos 2 dias, no `match_id` da silver), que a plataforma relê a cada minuto | Execução do Job com erro. Não há nova tentativa: a próxima execução, 5 min depois, faz esse papel. O upload do placar ao vivo com erro também é falha |
| `streaming_janela` | a cada 15 min | Lê em `gold.partidas_atual` o início dos jogos não encerrados dessas ligas. Janela aberta (um jogo começa em até 1 h ou começou há menos de 3 h) e nenhum job: sobe o Dataflow com o rótulo `ligado_por=janela` e deixa 1 instância quente na API. Janela fechada e o job é da janela: drena e volta a API para 0 | Erro ao consultar, lançar, drenar ou mudar a escala |
| `coleta_noticias` | 06:00 UTC | Executa o Job `foota-toota-news-job` (notícias para o bronze) | Execução do Job com erro, depois de 1 nova tentativa |
| `stats_diario` | 07:00 UTC | Executa o Job `foota-toota-stats-job`: coleta estatísticas de times e jogadores (Big Balls Data Top-5 incremental, Football-Data.org elencos/artilheiros das 10 ligas e FPL), reconstrói silver/gold de estatísticas e reexporta o bucket | Job com erro (sem nova tentativa, para preservar as cotas das APIs) |
| `batch_diario` | 09:00 UTC | Executa o Job `foota-toota-batch` no modo `dados`, que atualiza o batch e reexporta o bucket público, e emite o ativo do bucket. Quando a API já relê a gold nova, roda o mesmo Job no modo `repredizer`. Em paralelo, espera a plataforma carregar a versão nova e registra o aviso no log | Job com erro (sem nova tentativa: a coleta gasta a cota do Football-Data.org), manifesto na mesma versão depois do job, repredição com erro depois de 1 nova tentativa, ou a plataforma sem a versão nova em 60 min |
| `treino_semanal` | segunda 10:00 UTC, ou disparado pelo `monitoramento_modelo` | Espera a exportação do dia no bucket, executa o Job `foota-toota-treino` (`modelo/treinar.py`) com as ligas do parâmetro `ligas` (vazio é todas), promove no Model Registry só a versão que bate o "sempre mandante", as frequências e o campeão atual, com e sem odds, grava cada liga no Vertex AI Experiments e, 11 min depois, prevê de novo os próximos jogos | Bucket sem a exportação do dia em 3 h, liga desconhecida no parâmetro ou Job com erro. Liga reprovada não é falha: é um resultado previsto, e fica no Experiments |
| `monitoramento_modelo` | a cada publicação do `batch_diario` (ativo `gs://foota-toota-505511/_manifest.json`) | Mede o campeão de cada liga nos jogos encerrados que ele previu antes do início, grava as métricas no log `foota-toota-desempenho` e dispara o `treino_semanal` com as ligas que degradaram | Erro ao consultar o BigQuery ou ao disparar. Liga degradada não é falha: vira retreino |
| `disparar_eventos` | manual | Gera os eventos da demo: executa o coletor em modo `replay` com competição, temporada, rodadas e intervalo como parâmetros | Temporada dentro de TRAIN/EVAL do modelo, rodadas malformadas ou rodada sem partidas no bronze |
| `saude` | a cada 15 min | Confere a API (`/health`), as execuções dos Jobs, o job do Dataflow e o atraso entre evento e predição | Qualquer uma das checagens abaixo |
| `dataflow_liga_desliga` | manual | `ligar`: sobe o streaming pelo Flex Template (rótulo `ligado_por=manual`) e deixa a API com 1 instância quente. `desligar`: drena o job e volta a API para 0. A janela nunca desliga um job ligado aqui | Erro ao lançar, drenar ou mudar a escala |

### `disparar_eventos` só aceita dados fora da amostra

O treino separa TRAIN, EVAL e TEST por temporada (`gold.match_training_*`). Antes de executar o
Job, o DAG lê a primeira temporada de TEST da competição e recusa qualquer temporada anterior a
ela. Assim o acerto mostrado no replay nunca vem de partidas que o modelo viu no treino.

### Checagens do `saude`

| Task | Checa | Falha quando |
| --- | --- | --- |
| `api_modelo` | `GET /health` da API privada, com ID token, timeout de 60 s (cobre o cold start) | Status diferente de 200 ou nenhuma liga carregada. Liga sem campeão não é falha: é um estado previsto |
| `jobs_cloud_run` | Execuções recentes do coletor, notícias, estatísticas, batch e retreino | Alguma execução falhou nos últimos 30 min, mesmo que outra tenha passado depois |
| `dataflow` | O job mais recente do streaming | O job falhou nos últimos 30 min. Drenado ou cancelado não é falha: é o estado normal fora das janelas de jogo |
| `atraso_predicao` | Com o job rodando, eventos de jogo agendado ainda sem saída do Dataflow ([consulta](../../orquestracao/dags/foota/sql/eventos_sem_predicao.sql)) | Algum evento espera há mais de 10 min. Com o job desligado, a task é pulada: os eventos esperam na assinatura de propósito |
| `exportacao_publica` | O `exported_at` do `_manifest.json` público | O bucket que a plataforma lê está há mais de 36 h sem exportação |

### `batch_diario`: do batch à tela da plataforma

A plataforma (Smart Soccer Hub) lê o bucket público por HTTPS. A cada 30 min, a próxima
requisição relê o `_manifest.json`, e se a `version` mudou ela troca os dados sem deploy. O
manifesto é o último arquivo que a exportação grava, então a troca só acontece com todos os
arquivos no lugar. A plataforma carrega 12 arquivos (`TABELAS_PLATAFORMA` em
`orquestracao/dags/foota/config.py`), e um arquivo que falte derruba a carga inteira.

| Task | O que faz |
| --- | --- |
| `versao_anterior` | Lê a versão publicada antes de rodar |
| `atualizar` | Executa o Job `foota-toota-batch` ([`scripts/atualizar_partidas.sh`](../../scripts/atualizar_partidas.sh)) no modo `dados`: a coleta do Football-Data.org e do Football-Data.co.uk (com as odds dos próximos jogos), as notícias do bucket para o bronze, silver e gold reconstruídas com as checagens e a exportação. Uma checagem que falha para o job antes da exportação, e a plataforma continua com a versão anterior |
| `versao_nova` | Confere que o manifesto mudou de versão e emite o ativo do bucket público, que dispara o `monitoramento_modelo` |
| `api_recarregou` | Sensor: espera 11 min desde a exportação. A API relê a gold a cada 10 min, na próxima requisição, então depois disso toda instância lê a gold nova no primeiro pedido |
| `repredizer` | O mesmo Job no modo `repredizer`: prevê de novo os jogos dos próximos 7 dias (`scripts/repredizer.py`, em `stream.predicoes_lote`) e exporta só `gold/predictions.parquet`, com um manifesto que mantém as outras entradas. Não espera nem segura o aviso |
| `plataforma_carregou` | Sensor: a cada 2 min, pergunta a versão a `GET /api/futebol/versao` da plataforma, até ela ser a nova ou uma mais nova (a da repredição). A própria consulta é a requisição que faz a plataforma reler o manifesto |
| `avisar_time` | Grava no log `foota-toota-avisos` o que mudou (linhas por tabela que a plataforma lê). O e-mail desse aviso está desligado (veja abaixo) |

As predições vão para a plataforma por `gold.predicoes_publicas`, com uma por jogo e no
`match_id` da silver. A predição guarda o id que o jogo tinha quando foi feita (`fdorg_` para um
jogo por jogar), mas a silver pode guardar o jogo encerrado com o id de outra fonte. A view
`gold.partidas_ids` leva qualquer id, do batch (`silver.match_sources`) ou do stream, ao id da
silver, e `gold.predicoes_avaliadas` usa o mesmo de-para para achar o resultado.

### `treino_semanal` e `monitoramento_modelo`: o ciclo do modelo

O retreino, a promoção e a repredição não dependem de ninguém. O `treino_semanal` roda toda
segunda e quando o `monitoramento_modelo` o dispara:

| Task | O que faz |
| --- | --- |
| `gold_do_dia` | Sensor: a cada 10 min, até 3 h, espera o `exported_at` do manifesto ter menos de 12 h. O treino lê a gold pública, e a de ontem repetiria o modelo de ontem |
| `argumentos` | Valida o parâmetro `ligas` (vazio é todas) e monta `--ligas ...` para o Job |
| `retreino` | Executa o Job `foota-toota-treino`, sem nova tentativa |
| `fim_do_retreino`, `api_recarregou` | Espera 11 min: a API confere o alias `campeao` a cada 10 min, na próxima requisição |
| `repredizer` | O Job do batch no modo `repredizer`. Sem promoção, refaz as mesmas predições: mais barato que perguntar ao Registry o que mudou |

O `monitoramento_modelo` roda a cada publicação do batch ([consulta](../../orquestracao/dags/foota/sql/desempenho_modelo.sql), regras em [`foota/modelo.py`](../../orquestracao/dags/foota/modelo.py)):

| Task | O que faz |
| --- | --- |
| `desempenho` | Por liga, os últimos 100 jogos encerrados com a predição que a plataforma mostrou (a última antes do início, `live` ou `lote`), só do campeão de hoje: acurácia, log loss, a log loss que o próprio modelo esperava (a entropia das predições), a das frequências desses jogos e os dois z. Grava uma entrada por liga no log `foota-toota-desempenho` |
| `decidir` | Degradou, com pelo menos 50 jogos: a log loss passa da esperada com z > 2,33 (os resultados surpreendem o modelo mais do que ele previa: o mundo mudou desde o treino) ou é pior que a das frequências num teste pareado jogo a jogo com o mesmo limite. Cada liga retreina por desempenho no máximo uma vez a cada 7 dias (a Variable `foota_retreino_por_desempenho`): reprovado, o campeão fica e a degradação continua. Sem liga para retreinar, as tasks seguintes são puladas |
| `retreinar` | Dispara o `treino_semanal` com `ligas` e o `motivo` |

Um campeão recém-promovido começa sem jogos avaliados e só é julgado depois dos 50 primeiros.

Para ver o ciclo ao vivo sem esperar uma degradação, dispare o `monitoramento_modelo` à mão com
os parâmetros de demonstração: `forcar_ligas` (por exemplo `["epl"]`) retreina essas ligas como se
tivessem degradado; `minimo` e `z_limite` baixam a exigência sobre os dados reais;
`ignorar_intervalo` passa por cima dos 7 dias. Nada disso entra na Variable, e a execução pelo
ativo usa sempre os valores de produção. O `treino_semanal` disparado continua exigindo a
exportação do dia (menos de 12 h): fora da manhã, dispare o `batch_diario` antes.

## Observabilidade

A API do modelo grava uma linha JSON por predição no Cloud Logging (`modelo/api/registro.py`):
liga, partida, `prediction_id`, modelo e versão, probabilidades, quem pediu (o e-mail do token,
que o Cloud Run repassa sem a assinatura) e a origem declarada no `X-Origem` (`dataflow` no
streaming, `repredicao_diaria` no batch). Pedido sem predição vira `WARNING` com o motivo, e cada
lote ganha uma linha de resumo. O trace da requisição vai junto: no Logs Explorer, as predições
aparecem dentro da chamada que as pediu.

`orquestracao/observabilidade.sh` (idempotente) cria as métricas de log `foota_predicoes` (por
liga, versão, origem e conta) e `foota_predicoes_falhas` (por motivo) e o painel
**foota-toota: pipeline e modelo** no Cloud Monitoring, com predições por liga e por origem,
falhas por motivo, requisições e latência p95 da API, eventos esperando o Dataflow na assinatura,
execuções dos Cloud Run Jobs, atraso do streaming e as últimas linhas de log de predição.

```bash
# as predições de uma liga na última hora
gcloud logging read 'resource.labels.service_name="modelo-api" AND jsonPayload.evento="predicao"
    AND jsonPayload.liga="serie_a"' --project=pdm-bia-505511 --freshness=1h \
    --format='value(timestamp,jsonPayload.message,jsonPayload.solicitante,jsonPayload.origem)'
```

## Alertas e avisos

Toda task que falha grava uma entrada `ERROR` no log `foota-toota-alertas` do Cloud Logging, com
o DAG, a task e a mensagem. Uma política do Cloud Monitoring baseada nesse log manda e-mail para
`ALERTA_EMAIL`, no máximo um a cada 5 minutos. Sem `ALERTA_EMAIL` no `.env`, as falhas continuam
no log e na interface do Airflow.

```bash
gcloud logging read 'logName="projects/pdm-bia-505511/logs/foota-toota-alertas"' \
    --project=pdm-bia-505511 --limit=5 --format='value(timestamp,jsonPayload.mensagem)'
```

O aviso de dados novos fica no log. O `batch_diario` grava uma entrada `NOTICE` no log
`foota-toota-avisos` com a versão, a data da exportação e quantas linhas cada tabela da plataforma
ganhou. A política "foota-toota: dados atualizados", que mandava isso por e-mail para
`AVISO_EMAILS`, está desligada (`"enabled": false` em `orquestracao/aviso.json`): só as falhas
viram e-mail. Para religar, troque para `true` e rode `orquestracao/infra.sh`.

```bash
gcloud logging read 'logName="projects/pdm-bia-505511/logs/foota-toota-avisos"' \
    --project=pdm-bia-505511 --limit=3 --format='value(timestamp,jsonPayload.mensagem)'
```

## Operação

| Tarefa | Comando |
| --- | --- |
| Service account, firewall, alerta e aviso (uma vez, ou para conferir) | `orquestracao/infra.sh` |
| Publicar o Job `foota-toota-batch` e o agendamento de reserva | `batch/deploy_job.sh` |
| Publicar o Job `foota-toota-stats-job` e o agendamento de reserva | `stats/deploy_job.sh` |
| Publicar o Job de retreino `foota-toota-treino` | `treino/deploy_job.sh` |
| Retreinar agora, fora do horário | Disparar o `treino_semanal` (com `ligas` para só algumas), ou `treino/deploy_job.sh rodar` (sem a repredição depois) |
| Prever de novo os próximos jogos agora | `gcloud run jobs execute foota-toota-batch --args=repredizer --region=us-central1` |
| Liberar o retreino por desempenho de uma liga antes dos 7 dias | Apagar a liga da Variable `foota_retreino_por_desempenho` na interface do Airflow |
| Métricas de log e o painel do Cloud Monitoring | `orquestracao/observabilidade.sh` |
| Atualizar as estatísticas agora, fora do horário | `stats/deploy_job.sh rodar`, ou disparar o `stats_diario` |
| Atualizar o batch e a plataforma agora, fora do horário | `batch/deploy_job.sh rodar`, ou disparar o `batch_diario` |
| Criar a VM (uma vez) | `orquestracao/vm.sh criar` |
| Publicar os DAGs e subir o Airflow | `orquestracao/vm.sh enviar` |
| Abrir a interface em `localhost:8080` | `orquestracao/vm.sh tunel` |
| Senha do `admin` | `orquestracao/vm.sh senha` |
| Ligar ou parar a VM | `orquestracao/vm.sh ligar` / `parar` |
| Publicar o Flex Template do Dataflow (precisa de Docker local) | `streaming/dataflow.sh template` |
| Testar se os DAGs carregam | `orquestracao/testar_dags.sh` |
| Rodar o Airflow na máquina local, com o ADC | `orquestracao/gerar_segredos.sh $(id -u)` e depois `docker compose -f docker-compose.yaml -f docker-compose.local.yaml up -d` em `orquestracao/` |

Com o Airflow no ar, os agendamentos antigos do Cloud Scheduler (`foota-toota-coletor-5min`,
`foota-toota-daily-run` e `foota-toota-batch-diario`) ficam pausados. Se a VM estiver parada,
eles são o plano B: `streaming/deploy_coletor.sh retomar` e `batch/deploy_job.sh retomar`. O plano
B do batch atualiza a plataforma, mas sem a conferência e sem o aviso.

## Roteiro de demonstração

1. `dataflow_liga_desliga` com `ligar`: o job sobe em ~3 min e a API fica quente.
2. `disparar_eventos` com uma rodada já jogada da temporada atual (por exemplo `BSA`, `2026`,
   `36`, ou `SA`, `2026` e uma rodada da Serie A): o log da task mostra cada evento publicado.
3. No BigQuery, as predições chegam em `gold.predicoes` em menos de 1 min. Depois que o replay
   publica os resultados, `gold.predicoes_avaliadas` mostra os acertos. No Logs Explorer e no
   painel, cada predição aparece com a liga, o modelo e `origem=dataflow`.
4. Para provocar uma falha, execute o coletor com uma rodada que não existe
   (`gcloud run jobs execute foota-toota-coletor --args=python,producer.py,replay,--rodadas,99 ...`)
   e dispare o `saude`: `jobs_cloud_run` falha com o nome da execução, e o alerta chega.
5. `dataflow_liga_desliga` com `desligar`.

## Custos

- A VM custa ~US$ 1,6 por dia ligada (e2-standard-2). Com `vm.sh parar` o custo cai para o disco.
- O Dataflow cobra por hora enquanto roda: o `streaming_janela` o liga só de 1 h antes de um jogo
  até 3 h depois, e a demo o liga à mão.
- A API com 1 instância mínima (no serviço, não na revisão) cobra a instância parada. Fora da
  janela e no `desligar`, volta para 0.
