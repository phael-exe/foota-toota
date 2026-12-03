-- What the live stream knows that the last export does not: the current state of each game the
-- stream saw in the last 2 days, under the id silver.matches keeps for it (gold.partidas_ids).
-- The coleta_ao_vivo DAG publishes this every 5 minutes as ao_vivo/partidas.json in the public
-- bucket, and the platform lays it over silver/matches without waiting for the daily batch.
-- Only rows where the stream won in gold.partidas_atual (fresher than the batch, or finished)
-- come in; a game the batch already closed stays with the batch.
CREATE OR REPLACE VIEW `PROJECT.gold.partidas_ao_vivo` AS
SELECT
    i.match_id,
    a.league_id,
    a.status,
    a.score_home,
    a.score_away,
    a.updated_at AS atualizado_em
FROM `PROJECT.gold.partidas_atual` AS a
INNER JOIN `PROJECT.gold.partidas_ids` AS i
    ON i.id_origem = a.match_id
WHERE a.origem = 'stream'
  AND a.updated_at >= TIMESTAMP_SUB(CURRENT_TIMESTAMP(), INTERVAL 2 DAY)
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY i.match_id
    ORDER BY a.status = 'finished' DESC, a.updated_at DESC
) = 1;
