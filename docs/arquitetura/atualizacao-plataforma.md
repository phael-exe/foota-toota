# Atualização de dados para a plataforma (Smart Soccer Hub)

Guia direto para manter a plataforma sincronizada com os dados do Foota Toota — tanto na atualização diária (**bucket público**) quanto em **tempo real** (**BigQuery**).

> **Situação dos dados na origem (conferida em 16/11/2026):**
> O bucket `gs://foota-toota-505511` está **público** (`HTTP 200` anônimo e `Cache-Control: no-cache` em todos os 12 arquivos e no `_manifest.json`) e atualizado até a última exportação (`version: 20261116T143751Z`, `16/11/2026 11:37` de Brasília).
> - **Brasileirão (`brasileirao_serie_a` / `BSA`):** todos os 341 jogos já disputados até `14/11/2026` estão como `finished` com placar (incluindo `Mirassol 0 x 0 Atlético-MG` e `Chapecoense 0 x 2 Vasco`), 39 agendados a partir de `18/11/2026`, e `silver/standings.parquet` batendo 100% na rodada 35 (Flamengo 76 pts em 34j, Palmeiras 73 em 34j, Atlético-MG 51 em 35j, Mirassol 41 em 35j).
> - **Champions League (`champions_league` / `CL`):** atualizada — 72 jogos `finished` (rodadas 1–4 até `04/11/2026`), 72 `scheduled` (rodadas 5–8 de `24/11/2026` a `27/01/2027`) e os 36 clubes em `silver/standings.parquet` com 4 jogos disputados (`current_matchday = 5`: PSG 12 pts, Real Madrid 12, Arsenal 10).
> - **Demais ligas europeias:** todas atualizadas até `07–08/11/2026` (pausa de Data FIFA; próximos jogos entre `20` e `27/11/2026`): `epl` (100 encerrados / 280 agendados; Arsenal 27 pts), `la_liga` (119 / 260 + 1 cancelado; Barcelona 33), `bundesliga` (81 / 225; Bayern 21), `serie_a` (110 / 270; Lazio 29), `ligue_1` (90 / 216; PSG 23), `eredivisie` (108 / 198; PSV 26), `primeira_liga` (98 / 208; Porto 33) e `championship` (180 / 372; Birmingham 29). `belgian_pro_league` (99) e `scottish_premiership` (75) vêm só do Football-Data.co.uk até `08/11/2026` (sem jogos futuros nem linhas em `standings`).
>
> Se a classificação ou alguns placares ainda aparecem desatualizados na tela, **não é falta de dado nem bloqueio do bucket**: algum ponto da plataforma está servindo cache/amostra antiga, recarregando só parte dos 12 arquivos ou filtrando com chave incorreta (veja a seção [Por que classificação ou jogos podem parecer desatualizados](#por-que-classificação-ou-jogos-podem-parecer-desatualizados)).

---

## 1. Atualização diária via bucket público (batch)

Os arquivos ficam públicos por HTTPS (sem conta no GCP), com `Cache-Control: no-cache`:

- **Manifesto:** `https://storage.googleapis.com/foota-toota-505511/_manifest.json`
- **Arquivos:** `https://storage.googleapis.com/foota-toota-505511/<path>`

O pipeline diário (`batch_diario`) roda todos os dias às **09:00 UTC** (**06:00 de Brasília**), grava todos os arquivos e só atualiza o `_manifest.json` por último. Depois disso, o Airflow consulta `GET /api/futebol/versao` da plataforma até ela acusar a versão nova e dispara o e-mail de aviso para o time.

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
| `gold/match_features_brasileirao.parquet` | Features por partida do Brasileirão | Inclui `elo_*`, `odds_p_*`, `features_ate` |
| `gold/match_features_epl.parquet` | Features por partida da Premier League | Mesma estrutura da gold do Brasileirão |
| `gold/predictions.parquet` | Predições (`gold.predicoes_publicas`) | Já vem no `match_id` da `silver.matches` |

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
   - Os números atuais de avaliação em `TEST` (v3, com Elo, descanso e odds) são:
     - **Brasileirão (`brasileirao_serie_a`):** acurácia **53,6%** / log loss **0,976** (mercado: 53,3% / 0,978).
     - **Premier League (`epl`):** acurácia **47,9%** / log loss **1,024** (mercado: 48,1% / 1,023).
5. **Ligas disponíveis (`league_id`):** hoje existem **12** ligas em `silver/matches.parquet`:
   `brasileirao_serie_a`, `epl`, `la_liga`, `serie_a`, `bundesliga`, `ligue_1`, `champions_league`, `championship`, `eredivisie`, `primeira_liga`, `belgian_pro_league`, `scottish_premiership`.

---

## 3. Tempo real na demo e em janela de jogo (BigQuery)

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
