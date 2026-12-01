-- Consolidated team season statistics for the platform teams tab (all 12 covered leagues).
-- Combines silver.team_matches, official standings, club metadata, and FDUK match stats.
CREATE OR REPLACE TABLE `PROJECT.gold.team_season_stats` AS
WITH tm_agg AS (
    SELECT
        tm.league_id,
        tm.season,
        tm.team_id,
        COUNT(*) AS matches_played,
        COUNTIF(tm.points = 3) AS wins,
        COUNTIF(tm.points = 1) AS draws,
        COUNTIF(tm.points = 0) AS losses,
        SUM(tm.points) AS points,
        SUM(tm.goals_for) AS goals_for,
        SUM(tm.goals_against) AS goals_against,
        SUM(tm.goals_for) - SUM(tm.goals_against) AS goal_difference,
        ROUND(SAFE_DIVIDE(100 * SUM(IF(tm.is_home, tm.points, 0)), 3 * COUNTIF(tm.is_home)), 1) AS home_points_pct,
        ROUND(SAFE_DIVIDE(100 * SUM(IF(NOT tm.is_home, tm.points, 0)), 3 * COUNTIF(NOT tm.is_home)), 1) AS away_points_pct,
        COUNTIF(tm.goals_against = 0) AS clean_sheets,
        COUNTIF(tm.goals_for = 0) AS failed_to_score,
        COUNTIF(tm.goals_for > 0 AND tm.goals_against > 0) AS btts_matches,
        COUNTIF(tm.goals_for + tm.goals_against >= 3) AS over_2_5_matches
    FROM `PROJECT.silver.team_matches` tm
    WHERE tm.status = 'finished'
    GROUP BY tm.league_id, tm.season, tm.team_id
),
match_stats_exploded AS (
    SELECT
        m.league_id,
        m.season,
        m.home_team_id AS team_id,
        ms.home_shots AS shots_for,
        ms.away_shots AS shots_against,
        ms.home_shots_on_target AS shots_on_target_for,
        ms.away_shots_on_target AS shots_on_target_against,
        ms.home_corners AS corners_for,
        ms.away_corners AS corners_against,
        ms.home_fouls AS fouls_committed,
        ms.away_fouls AS fouls_drawn,
        ms.home_yellow_cards AS yellow_cards,
        ms.home_red_cards AS red_cards
    FROM `PROJECT.silver.match_stats` ms
    JOIN `PROJECT.silver.matches` m USING (match_id)
    WHERE m.status = 'finished'
    UNION ALL
    SELECT
        m.league_id,
        m.season,
        m.away_team_id AS team_id,
        ms.away_shots,
        ms.home_shots,
        ms.away_shots_on_target,
        ms.home_shots_on_target,
        ms.away_corners,
        ms.home_corners,
        ms.away_fouls,
        ms.home_fouls,
        ms.away_yellow_cards,
        ms.away_red_cards
    FROM `PROJECT.silver.match_stats` ms
    JOIN `PROJECT.silver.matches` m USING (match_id)
    WHERE m.status = 'finished'
),
ms_agg AS (
    SELECT
        league_id,
        season,
        team_id,
        COUNT(*) AS matches_with_stats,
        SUM(COALESCE(shots_for, 0)) AS shots_for,
        SUM(COALESCE(shots_against, 0)) AS shots_against,
        SUM(COALESCE(shots_on_target_for, 0)) AS shots_on_target_for,
        SUM(COALESCE(shots_on_target_against, 0)) AS shots_on_target_against,
        SUM(COALESCE(corners_for, 0)) AS corners_for,
        SUM(COALESCE(corners_against, 0)) AS corners_against,
        SUM(COALESCE(fouls_committed, 0)) AS fouls_committed,
        SUM(COALESCE(fouls_drawn, 0)) AS fouls_drawn,
        SUM(COALESCE(yellow_cards, 0)) AS yellow_cards,
        SUM(COALESCE(red_cards, 0)) AS red_cards
    FROM match_stats_exploded
    GROUP BY league_id, season, team_id
),
standings_latest AS (
    SELECT
        league_id,
        season,
        team_id,
        rank,
        played,
        won,
        draw,
        lost,
        points,
        goals_for,
        goals_against,
        goal_difference,
        current_matchday
    FROM `PROJECT.silver.standings`
    QUALIFY ROW_NUMBER() OVER (PARTITION BY league_id, season, team_id ORDER BY rank ASC) = 1
)
SELECT
    a.league_id,
    l.league_name,
    a.season,
    a.team_id,
    t.team_name,
    t.short_name,
    t.tla AS team_tla,
    t.crest_url AS team_crest_url,
    t.country,
    st.rank,
    st.current_matchday,
    COALESCE(st.played, a.matches_played) AS matches_played,
    COALESCE(st.won, a.wins) AS wins,
    COALESCE(st.draw, a.draws) AS draws,
    COALESCE(st.lost, a.losses) AS losses,
    COALESCE(st.points, a.points) AS points,
    COALESCE(st.goals_for, a.goals_for) AS goals_for,
    COALESCE(st.goals_against, a.goals_against) AS goals_against,
    COALESCE(st.goal_difference, a.goal_difference) AS goal_difference,
    ROUND(SAFE_DIVIDE(COALESCE(st.goals_for, a.goals_for), COALESCE(st.played, a.matches_played)), 2) AS goals_for_per_game,
    ROUND(SAFE_DIVIDE(COALESCE(st.goals_against, a.goals_against), COALESCE(st.played, a.matches_played)), 2) AS goals_against_per_game,
    a.home_points_pct,
    a.away_points_pct,
    a.clean_sheets,
    ROUND(SAFE_DIVIDE(100 * a.clean_sheets, a.matches_played), 1) AS clean_sheets_pct,
    a.failed_to_score,
    a.btts_matches,
    a.over_2_5_matches,
    COALESCE(m.matches_with_stats, 0) AS matches_with_stats,
    COALESCE(m.matches_with_stats, 0) > 0 AS has_match_stats,
    m.shots_for,
    m.shots_against,
    m.shots_on_target_for,
    m.shots_on_target_against,
    ROUND(SAFE_DIVIDE(m.shots_for, m.matches_with_stats), 2) AS shots_for_per_game,
    ROUND(SAFE_DIVIDE(m.shots_on_target_for, m.matches_with_stats), 2) AS shots_on_target_for_per_game,
    m.corners_for,
    m.corners_against,
    ROUND(SAFE_DIVIDE(m.corners_for, m.matches_with_stats), 2) AS corners_for_per_game,
    m.fouls_committed,
    m.fouls_drawn,
    ROUND(SAFE_DIVIDE(m.fouls_committed, m.matches_with_stats), 2) AS fouls_per_game,
    m.yellow_cards,
    m.red_cards,
    ROUND(SAFE_DIVIDE(m.yellow_cards, m.matches_with_stats), 2) AS yellow_cards_per_game
FROM tm_agg a
JOIN `PROJECT.silver.teams` t ON t.team_id = a.team_id
LEFT JOIN `PROJECT.silver.leagues` l ON l.league_id = a.league_id
LEFT JOIN standings_latest st
  ON st.league_id = a.league_id AND st.season = a.season AND st.team_id = a.team_id
LEFT JOIN ms_agg m
  ON m.league_id = a.league_id AND m.season = a.season AND m.team_id = a.team_id;
