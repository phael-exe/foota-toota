-- G11 (BLOCKING): every league in gold.league_catalog has a name. The platform lists the leagues
-- from this table; a league without a row in silver.leagues would show up with its raw id.
-- Fix: a seed row in silver.leagues (02_silver/01_create_table_leagues.sql).
ASSERT (
    SELECT COUNT(*) = 0
    FROM `PROJECT.gold.league_catalog`
    WHERE league_name IS NULL OR country IS NULL
) AS 'G11: league in silver.matches without a name in silver.leagues';
