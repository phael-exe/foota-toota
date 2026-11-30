-- G10 (BLOCKING): gold stats tables must hold non-negative metrics for PoC and European competitions.
ASSERT (
    (
        SELECT COUNTIF(league_id = 'brasileirao_serie_a' AND season = 2026) > 0
           AND COUNTIF(league_id = 'epl' AND season = 2026) > 0
           AND COUNTIF(matches_played < 0 OR goals_for < 0 OR goals_against < 0) = 0
        FROM `PROJECT.gold.team_season_stats`
    )
    AND
    (
        SELECT COUNTIF(league_id = 'brasileirao_serie_a' AND season = 2026) > 0
           AND COUNTIF(league_id = 'epl' AND season = 2026) > 0
           AND COUNTIF(league_id = 'champions_league' AND season = 2026) > 0
           AND COUNTIF(goals < 0 OR assists < 0 OR minutes < 0) = 0
        FROM `PROJECT.gold.player_season_stats`
    )
) AS 'G10: gold team/player season stats empty or holding invalid values';
