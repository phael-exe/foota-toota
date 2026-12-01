-- S25 (BLOCKING): aggregated player season stats must be valid and cover current PoC leagues.
ASSERT (
    SELECT
        COUNTIF(league_id = 'brasileirao_serie_a' AND season = 2026) > 0
        AND COUNTIF(league_id = 'epl' AND season = 2026) > 0
        AND COUNTIF(goals < 0 OR assists < 0 OR minutes < 0) = 0
        AND COUNTIF(avg_rating IS NOT NULL AND (avg_rating < 0 OR avg_rating > 10)) = 0
    FROM `PROJECT.silver.player_season_stats`
) AS 'S25: invalid or missing player season stats in silver.player_season_stats';
