# Atualização de dados para a plataforma (Smart Soccer Hub)

Guia direto para manter a plataforma sincronizada com os dados do Foota Toota pelo **bucket público**, que é o que ela lê. A leitura em tempo real pelo BigQuery (seção 3) foi avaliada e não foi adotada (ADR 0016 da plataforma).

> **Situação dos dados na origem (conferida em 30/11/2026):**
> - O bucket `gs://foota-toota-505511` é público (`HTTP 200` anônimo, `Cache-Control: no-cache`), com 12 ligas em `silver/matches.parquet`.
> - **Predições do modelo em 9 ligas**, todas em `gold/predictions.parquet`: `brasileirao_serie_a`, `epl`, `serie_a`, `la_liga`, `bundesliga`, `ligue_1`, `eredivisie`, `primeira_liga` e `championship`. Um modelo por liga no Vertex AI Model Registry; a repredição diária prevê os jogos dos próximos 7 dias, e o streaming prevê na hora cada jogo novo que o coletor vê. Escócia, Bélgica e Champions ficam sem predição (nenhuma fonte traz os jogos futuros das duas primeiras; a Champions não tem histórico de treino).
> - **Ids da Premier League:** desde 30/11, um jogo por jogar fica com o id do Football-Data.org (`fdorg_*`), que acompanha as mudanças de data e horário da TV (antes ficava com o id da Big Balls e o horário da tabela original: 88 dos 266 jogos estavam com outro horário). Encerrado, o jogo passa ao id do Football-Data.co.uk (`fduk_E0_*`) ou da Big Balls, como antes. As predições sempre saem no `match_id` que a silver tem no dia da exportação.
> - **Predições de jogos encerrados:** a predição guarda o id da época em que foi feita, e `gold.predicoes_publicas` a leva ao id que a silver tem hoje (`gold.partidas_ids`). Os jogos encerrados da Premier League não perdem mais a predição.

Uma liga nova com modelo aparece em `gold/predictions.parquet` com o mesmo esquema; uma liga nova nas partidas aparece em `silver/matches.parquet`. Nenhuma das duas exige mudança no contrato.

---

## 1. Atualização diária via bucket público (batch)

Os arquivos ficam públicos por HTTPS (sem conta no GCP), com `Cache-Control: no-cache`:

- **Manifesto:** `https://storage.googleapis.com/foota-toota-505511/_manifest.json`
- **Arquivos:** `https://storage.googleapis.com/foota-toota-505511/<path>`

O pipeline diário (`batch_diario`) roda todos os dias às **09:00 UTC** (**06:00 de Brasília**), grava todos os arquivos e só atualiza o `_manifest.json` por último. Depois disso, o Airflow consulta `GET /api/futebol/versao` da plataforma até ela acusar a versão nova e grava o aviso no log `foota-toota-avisos` (o e-mail desse aviso está desligado).

### Passo a passo da sincronização

1. **Consultar o manifesto:** buscar `https://storage.googleapis.com/foota-toota-505511/_manifest.json?t=<timestamp>` (a cada 30 min ou sob demanda/startup).
2. **Comparar `version`:** se `manifest.version == versao_em_uso`, não baixar nada.
3. **Baixar e substituir todos os 12 Parquets:** quando `version` mudar, baixar e substituir **integralmente** as tabelas (nunca fazer *append* nem atualizar só parte delas):

| Arquivo no bucket | O que traz | Observações |
| --- | --- | --- |
| `silver/matches.parquet` | Partidas das 12 ligas | `status`: `finished`, `scheduled`, `postponed` |
| `silver/teams.parquet` | Clubes com `team_id` canônico e escudo | Mesmos IDs de `matches`, `standings` e `gold` |
| `silver/standings.parquet` | Classificação oficial das 10 ligas do Football-Data.org | Já vem pronta com `rank`, `played`, `won`, `draw`, `lost`, `points`, `goal_difference` |
| `silver/news_articles.parquet` | Notícias esportivas (`pt-BR`, `en-GB`, `es-ES`) | Coletadas diariamente às 06:00 UTC |
| `silver/match_stats.parquet` | Estatísticas por partida | Só ligas europeias (`fduk_*`); tratar como opcional |
| `silver/match_odds.parquet` | Odds pré-jogo e de fechamento | Tratar como opcional |
| `silver/match_goals.parquet` | Gols por minuto | Subconjunto histórico |
| `silver/match_tactics.parquet` | Formações táticas e técnicos | Subconjunto histórico |
| `silver/match_weather.parquet` | Clima na arena | Subconjunto histórico |
| `gold/match_features_<liga>.parquet` | Features por partida de cada uma das 9 ligas com modelo (`brasileirao`, `epl`, `serie_a`, `la_liga`, `bundesliga`, `ligue_1`, `eredivisie`, `primeira_liga`, `championship`) | Inclui `elo_*`, `odds_p_*`, `features_ate` |
| `gold/predictions.parquet` | Predições das 9 ligas (`gold.predicoes_publicas`) | Uma por jogo, já no `match_id` da `silver.matches`, com `league_id`, `model_name`, `model_version`, `prob_*`, `predicted_at`, `mode`, `prevista_antes_do_jogo` e `prediction_id` |

4. **Troca atômica e `/api/futebol/versao`:** só passe o ponteiro/banco da aplicação para a nova carga e passe a responder a nova `version` em `GET /api/futebol/versao` (com `"amostra": false`) **depois** que todos os 12 arquivos tiverem sido carregados com sucesso.
5. **Se usar Cloud Run com múltiplas instâncias ou DuckDB local:** garanta que o reload atualize o armazenamento compartilhado (ou ocorra em memória em cada instância quando `version` mudar), inclusive o índice/base usada pelo **chat**.

### Novos Parquets opcionais para estatísticas de times e jogadores

O job diário de estatísticas (`foota-toota-stats-job`, às **07:00 UTC**) também publica no mesmo bucket e no `_manifest.json` as tabelas prontas para as abas de times e jogadores:

| Arquivo no bucket | Granularidade e uso | Cobertura |
| --- | --- | --- |
| `gold/team_season_stats.parquet` | 1 linha por `(league_id, season, team_id)` para a aba de times | Todas as 12 ligas (`rank`, campanha, gols, *clean sheets*, casa/fora); chutes, escanteios, faltas e cartões nas 10 ligas europeias (`has_match_stats = true`) |
| `gold/player_season_stats.parquet` | 1 linha por `(league_id, season, team_id, player_id)` para ranking de jogadores | 10 competições FDOrg com elenco, jogos, gols, assistências e pênaltis (inclui **Brasileirão** e **Champions**). Cartões e `avg_rating` disponíveis nas **Top-5 europeias** (`has_cards`, `has_rating`); EPL inclui `expected_goals`, `expected_assists`, `clean_sheets` e `fpl_points` |
| `silver/players.parquet` | Cadastro de jogadores (IDs, posição, nacionalidade, nascimento) | Histórico + Top-5 BBD + elencos atuais FDOrg |
| `silver/player_match_stats.parquet` | Estatísticas individuais por jogo (`goals`, `assists`, cartões, `rating`, minutos, chutes, passes) | EPL histórico + Top-5 europeias (`2026`) |

---

## 1a. Placar ao vivo (a cada 5 min)

Entre uma exportação e outra, o DAG `coleta_ao_vivo` grava a cada 5 minutos `ao_vivo/partidas.json` no mesmo bucket (`Cache-Control: no-cache`), sem mexer no manifesto:

```json
{"gerado_em": "2026-12-03T02:20:00+00:00",
 "partidas": [{"match_id": "fduk_E0_...", "league_id": "epl", "status": "in_play",
               "score_home": 1, "score_away": 0, "atualizado_em": "2026-12-03T02:16:15+00:00"}]}
```

- Vem da view `gold.partidas_ao_vivo`: os jogos que o streaming viu nos últimos 2 dias e em que ele está à frente da exportação, já no `match_id` de `silver/matches`.
- `status` no vocabulário da silver, mais `in_play` (jogo em andamento, com o placar parcial).
- A plataforma relê o arquivo a cada minuto e põe as linhas por cima de `silver/matches` da versão carregada; um arquivo ausente ou ilegível só mantém o que está na tela.

## 2. Por que classificação ou jogos podem parecer desatualizados

Ao conferir os dados no bucket e na plataforma, estes são os pontos para checar no backend/front:

1. **Amostra antiga ainda ativa em alguma rota (ex.: 19/10):** verificar se o chat, a classificação ou alguma view está apontando para um arquivo/banco local congelado em vez dos dados carregados do bucket.
2. **Standings sendo recalculado ou filtrado errado:**
   - Use **`silver/standings.parquet`** diretamente em vez de tentar somar pontos a partir de `matches`.
   - `silver/standings.parquet` tem `league_id`, `competition_code`, `season`, `rank` e `team_id` canônico (o mesmo de `silver/teams.parquet`). Para temporada atual, tanto Brasileirão 2026 quanto Europa 2026/27 usam `season = 2026`.
   - As 2 ligas que vêm só do Football-Data.co.uk (`belgian_pro_league` e `scottish_premiership`) não entram em `silver/standings.parquet` (estão em `matches`, `match_stats` e `match_odds`).
3. **Coluna `round` na Premier League (`epl`, temporada 2026):**
   - As 3 primeiras rodadas vêm da Big Balls Data com `round = "Regular Season - 1"`, `"Regular Season - 2"`, `"Regular Season - 3"`.
   - Da rodada 4 em diante vêm com `"4"`, `"5"`, ..., `"38"`.
   - Se alguma consulta faz `CAST(round AS INT)` sem `TRY_CAST` ou filtra por formato fixo, jogos novos ou antigos da EPL somem ou quebram ordenação. Prefira ordenar por `kickoff_utc`.
4. **Selo de predições e números do modelo:**
   - Em `gold/predictions.parquet`, predições com `mode = 'live'` ou `mode = 'lote'` são **predições reais** (não são simuladas). Só devem aparecer como prova pré-jogo quando `prevista_antes_do_jogo = true` (ou `features_antes_do_jogo = true` no `replay`).
   - Os números de avaliação em `TEST` de cada liga (acurácia, log loss, baselines e o mercado) estão na seção Modelo do [README](../../README.md#modelo). Exemplos: Brasileirão v4 com **53,4%** (mercado 53,1%), Premier League v3 com **48,0%** (mercado 48,2%), Serie A v1 com **57,8%** (sempre mandante 41,2%).
   - O `prediction_id` de cada predição é o mesmo do log da API no Cloud Logging (`jsonPayload.prediction_id`): dá para ir da tela à chamada que a gerou.
5. **Ligas disponíveis (`league_id`):** hoje existem **12** ligas em `silver/matches.parquet`:
   `brasileirao_serie_a`, `epl`, `la_liga`, `serie_a`, `bundesliga`, `ligue_1`, `champions_league`, `championship`, `eredivisie`, `primeira_liga`, `belgian_pro_league`, `scottish_premiership`.

---

## 3. Tempo real pelo BigQuery (não adotado)

> **Não adotado.** A plataforma lê só o bucket público (ADRs 0010 e 0016 dela) e não tem acesso ao BigQuery. As consultas abaixo ficam como referência para o time de dados.

O bucket público é atualizado no batch diário (e a plataforma relê o manifesto a cada 30 min). Para mostrar **eventos e predições em tempo real** (segundos após o Dataflow processar um evento no Pub/Sub), o backend da plataforma deve consultar o BigQuery no projeto **`pdm-bia-505511`**:

```sql
-- Estado mais recente de cada partida (junta batch + stream ao vivo, com os mesmos team_id da silver)
SELECT *
FROM `pdm-bia-505511.gold.partidas_atual`
WHERE league_id = 'brasileirao_serie_a' AND season = 2026
ORDER BY kickoff_utc;

-- Predições mais recentes (inclui live, replay e repredição diária em lote)
SELECT *
FROM `pdm-bia-505511.gold.predicoes_publicas`
ORDER BY predicted_at DESC;

-- Taxa de acerto por versão do modelo quando a partida termina
SELECT model_version, COUNT(*) AS n, AVG(IF(hit, 1, 0)) AS acerto
FROM `pdm-bia-505511.gold.predicoes_avaliadas`
WHERE hit IS NOT NULL
GROUP BY 1;
```

### Permissão para o backend ler o BigQuery

Basta enviar o **e-mail da Service Account** do backend da plataforma (`Cloud Run`) para concedermos `roles/bigquery.jobUser` no projeto `pdm-bia-505511` e `roles/bigquery.dataViewer` nos datasets `stream`, `gold` e `silver` (`PLATAFORMA_SA=<email> streaming/infra.sh`).
