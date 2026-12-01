-- The predictions the public bucket exports (gold/predictions.parquet): one row per match, under
-- the match_id of silver.matches, which is the id the platform joins on.
-- A prediction is keyed on the id the game had when it was made (fdorg_* for a coming game);
-- once the game is over, silver.matches may keep another source's id, and gold.partidas_ids
-- leads the prediction back to it.
-- Per match, the prediction made before the kickoff wins, then a replay whose features stop
-- before it, then the newest. stream_match_id keeps the id the prediction was made on.
CREATE OR REPLACE VIEW `PROJECT.gold.predicoes_publicas` AS
SELECT
    COALESCE(i.match_id, p.match_id) AS match_id,
    p.match_id AS stream_match_id,
    p.* EXCEPT (match_id)
FROM `PROJECT.gold.predicoes` AS p
LEFT JOIN `PROJECT.gold.partidas_ids` AS i
    ON i.id_origem = p.match_id
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY COALESCE(i.match_id, p.match_id)
    ORDER BY
        COALESCE(p.prevista_antes_do_jogo, FALSE) DESC,
        COALESCE(p.features_antes_do_jogo, FALSE) DESC,
        p.predicted_at DESC
) = 1;
