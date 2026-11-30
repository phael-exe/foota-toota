-- Every id a game went by, mapped to the id silver.matches keeps for it (match_id).
-- A prediction is keyed on the id the game had when it was made: fdorg_* for a coming game,
-- in the stream and in the daily re-prediction alike. Once the game is over, silver.matches may
-- keep another source's row (Big Balls or Football-Data.co.uk in the EPL, Football-Data.co.uk in
-- the Brasileirao), and the prediction finds its game again here.
-- The ids come from every source row of the batch (silver.match_sources) and from the stream
-- (a replay of a past season is only there). A game is (league, season, home, away); where a
-- pairing repeats within a season (the Scottish split, the Belgian play-offs), the nearest
-- kickoff decides.
CREATE OR REPLACE VIEW `PROJECT.gold.partidas_ids` AS
WITH ids AS (
    SELECT
        match_id, league_id, season, home_team_id, away_team_id, kickoff_utc,
        1 AS prioridade, ingested_at AS atualizado_em
    FROM `PROJECT.silver.match_sources`
    UNION ALL
    SELECT
        match_id, league_id, season, home_team_id, away_team_id, kickoff_utc,
        2 AS prioridade, updated_at AS atualizado_em
    FROM `PROJECT.gold.partidas_unificadas`
    WHERE origem = 'stream'
),

origem AS (
    SELECT * EXCEPT (prioridade, atualizado_em)
    FROM ids
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY match_id
        ORDER BY prioridade, atualizado_em DESC
    ) = 1
)

SELECT
    o.match_id AS id_origem,
    m.match_id
FROM origem AS o
INNER JOIN `PROJECT.silver.matches` AS m
    ON m.league_id = o.league_id
    AND m.season = o.season
    AND m.home_team_id = o.home_team_id
    AND m.away_team_id = o.away_team_id
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY o.match_id
    ORDER BY ABS(TIMESTAMP_DIFF(m.kickoff_utc, o.kickoff_utc, MINUTE)) ASC NULLS LAST
) = 1;
