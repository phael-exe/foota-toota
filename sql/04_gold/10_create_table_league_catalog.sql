-- The leagues the platform lists: one row per league with matches in silver.matches, with its
-- name, country and confederation (silver.leagues), how much history it holds and how many games
-- are still to play. A league that starts arriving in silver.matches shows up here, and on the
-- platform, with no change in the platform's code. The leagues with a model are the league_id
-- values of gold/predictions.parquet.
CREATE OR REPLACE TABLE `PROJECT.gold.league_catalog` AS
WITH leagues AS (
    -- silver.leagues still keeps rows of the first leagues.csv under other ids (seriea, ucl):
    -- one row per id, the seeded one first
    SELECT *
    FROM `PROJECT.silver.leagues`
    WHERE TRUE
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY league_id
        ORDER BY tier IS NULL, ingested_at DESC
    ) = 1
)
SELECT
    m.league_id,
    l.league_name,
    l.country,
    l.country_code,
    l.confederation,
    l.tier,
    COUNT(*) AS matches,
    MIN(m.season) AS first_season,
    MAX(m.season) AS current_season,
    COUNTIF(m.status = 'scheduled') AS scheduled_matches,
    MAX(IF(m.status = 'finished', m.kickoff_utc, NULL)) AS last_finished_kickoff,
    MIN(IF(m.status = 'scheduled', m.kickoff_utc, NULL)) AS next_kickoff
FROM `PROJECT.silver.matches` AS m
LEFT JOIN leagues AS l USING (league_id)
GROUP BY league_id, league_name, country, country_code, confederation, tier;
