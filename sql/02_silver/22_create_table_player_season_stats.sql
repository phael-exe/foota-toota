-- Per-player, per-league, per-season consolidated statistics.
-- Combines:
--   1. silver.player_match_stats (match-level BBD stats across EPL 2015-2026 + Top-5 Europe 2026);
--   2. bronze.fdorg_squads & bronze.fdorg_scorers (official squads + goals/assists/penalties across 10 leagues, including Brasileirao & Champions League);
--   3. bronze.fpl_season_players (EPL current-season xG, xA, clean sheets, FPL points).
CREATE OR REPLACE TABLE `PROJECT.silver.player_season_stats` AS
WITH pms_agg AS (
    SELECT
        pms.league_id,
        pms.season,
        pms.team_id,
        ANY_VALUE(pms.team_name) AS team_name,
        pms.player_id AS bbd_player_id,
        ARRAY_AGG(pms.player_name IGNORE NULLS ORDER BY pms.kickoff_utc DESC LIMIT 1)[SAFE_OFFSET(0)] AS player_name,
        ARRAY_AGG(pms.position IGNORE NULLS ORDER BY pms.kickoff_utc DESC LIMIT 1)[SAFE_OFFSET(0)] AS position,
        ARRAY_AGG(pms.position_raw IGNORE NULLS ORDER BY pms.kickoff_utc DESC LIMIT 1)[SAFE_OFFSET(0)] AS position_raw,
        CAST(ARRAY_AGG(pms.jersey_number IGNORE NULLS ORDER BY pms.kickoff_utc DESC LIMIT 1)[SAFE_OFFSET(0)] AS STRING) AS shirt_number,
        COUNTIF(COALESCE(pms.minutes, 0) > 0 OR NOT COALESCE(pms.substitute, TRUE)) AS appearances,
        COUNTIF(NOT COALESCE(pms.substitute, TRUE) AND COALESCE(pms.minutes, 0) > 0) AS starts,
        SUM(COALESCE(pms.minutes, 0)) AS minutes,
        SUM(COALESCE(pms.goals, 0)) AS goals,
        SUM(COALESCE(pms.assists, 0)) AS assists,
        SUM(COALESCE(pms.penalty_scored, 0)) AS penalties,
        SUM(COALESCE(pms.yellow_cards, 0)) AS yellow_cards,
        SUM(COALESCE(pms.red_cards, 0)) AS red_cards,
        ROUND(AVG(IF(pms.rating IS NOT NULL AND pms.rating > 0, pms.rating, NULL)), 2) AS avg_rating,
        SUM(COALESCE(pms.shots_total, 0)) AS shots_total,
        SUM(COALESCE(pms.shots_on, 0)) AS shots_on,
        SUM(COALESCE(pms.passes_total, 0)) AS passes_total,
        SUM(COALESCE(pms.passes_key, 0)) AS passes_key,
        ROUND(AVG(IF(pms.pass_accuracy IS NOT NULL AND pms.pass_accuracy > 0, pms.pass_accuracy, NULL)), 1) AS pass_accuracy_avg,
        SUM(COALESCE(pms.dribbles_attempts, 0)) AS dribbles_attempts,
        SUM(COALESCE(pms.dribbles_success, 0)) AS dribbles_success,
        SUM(COALESCE(pms.tackles_total, 0)) AS tackles_total,
        SUM(COALESCE(pms.interceptions, 0)) AS interceptions,
        SUM(COALESCE(pms.fouls_committed, 0)) AS fouls_committed,
        SUM(COALESCE(pms.fouls_drawn, 0)) AS fouls_drawn,
        SUM(COALESCE(pms.saves, 0)) AS saves
    FROM `PROJECT.silver.player_match_stats` pms
    WHERE pms.league_id IS NOT NULL
      AND pms.season IS NOT NULL
      AND pms.team_id IS NOT NULL
    GROUP BY pms.league_id, pms.season, pms.team_id, pms.player_id
),
pms_norm AS (
    SELECT
        p.*,
        REGEXP_REPLACE(
            TRIM(REGEXP_REPLACE(REGEXP_REPLACE(LOWER(NORMALIZE(p.player_name, NFD)), r'\pM', ''), r'[^a-z0-9]+', ' ')),
            r'(\s+(jr|junior|filho|neto|ii|iii))+$',
            ''
        ) AS norm_name
    FROM pms_agg p
),
pms_keys AS (
    SELECT
        *,
        SUBSTR(SPLIT(norm_name, ' ')[SAFE_OFFSET(0)], 1, 1) AS first_init,
        ARRAY_REVERSE(SPLIT(norm_name, ' '))[SAFE_OFFSET(0)] AS last_tok
    FROM pms_norm
),
fdorg_squad_rows AS (
    SELECT
        LOWER(s._league_id) AS league_id,
        EXTRACT(YEAR FROM SAFE_CAST(s._season_start AS DATE)) AS season,
        COALESCE(tm.team_id, s.team_id) AS team_id,
        COALESCE(tm.team_name, s.team_name) AS team_name,
        CONCAT('fdorg_', JSON_VALUE(pl, '$.id')) AS fdorg_player_id,
        JSON_VALUE(pl, '$.name') AS player_name,
        JSON_VALUE(pl, '$.position') AS position_raw,
        pm.canonical AS position,
        SAFE_CAST(JSON_VALUE(pl, '$.dateOfBirth') AS DATE) AS birth_date,
        JSON_VALUE(pl, '$.nationality') AS nationality
    FROM `PROJECT.bronze.fdorg_squads` s,
    UNNEST(JSON_EXTRACT_ARRAY(s.squad)) AS pl
    LEFT JOIN `PROJECT.silver.team_map` tm
           ON tm.source_id = 'football_data_org' AND tm.raw_team_id = s.team_id
    LEFT JOIN `PROJECT.silver.position_map` pm
           ON pm.raw = JSON_VALUE(pl, '$.position')
    WHERE JSON_VALUE(pl, '$.id') IS NOT NULL
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY LOWER(s._league_id), EXTRACT(YEAR FROM SAFE_CAST(s._season_start AS DATE)),
                     COALESCE(tm.team_id, s.team_id), JSON_VALUE(pl, '$.id')
        ORDER BY s.ingested_at DESC
    ) = 1
),
fdorg_scorer_rows AS (
    SELECT
        LOWER(sc._league_id) AS league_id,
        EXTRACT(YEAR FROM SAFE_CAST(sc._season_start AS DATE)) AS season,
        COALESCE(tm.team_id, CAST(JSON_VALUE(sc.team, '$.id') AS STRING)) AS team_id,
        COALESCE(tm.team_name, JSON_VALUE(sc.team, '$.name')) AS team_name,
        CONCAT('fdorg_', JSON_VALUE(sc.player, '$.id')) AS fdorg_player_id,
        JSON_VALUE(sc.player, '$.name') AS player_name,
        COALESCE(JSON_VALUE(sc.player, '$.position'), JSON_VALUE(sc.player, '$.section')) AS position_raw,
        pm.canonical AS position,
        SAFE_CAST(JSON_VALUE(sc.player, '$.dateOfBirth') AS DATE) AS birth_date,
        JSON_VALUE(sc.player, '$.nationality') AS nationality,
        CAST(JSON_VALUE(sc.player, '$.shirtNumber') AS STRING) AS shirt_number,
        sc.played_matches,
        sc.goals,
        sc.assists,
        sc.penalties
    FROM `PROJECT.bronze.fdorg_scorers` sc
    LEFT JOIN `PROJECT.silver.team_map` tm
           ON tm.source_id = 'football_data_org'
          AND tm.raw_team_id = CAST(JSON_VALUE(sc.team, '$.id') AS STRING)
    LEFT JOIN `PROJECT.silver.position_map` pm
           ON pm.raw = COALESCE(JSON_VALUE(sc.player, '$.position'), JSON_VALUE(sc.player, '$.section'))
    WHERE JSON_VALUE(sc.player, '$.id') IS NOT NULL
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY LOWER(sc._league_id), EXTRACT(YEAR FROM SAFE_CAST(sc._season_start AS DATE)),
                     COALESCE(tm.team_id, CAST(JSON_VALUE(sc.team, '$.id') AS STRING)),
                     JSON_VALUE(sc.player, '$.id')
        ORDER BY sc.ingested_at DESC
    ) = 1
),
fdorg_combined AS (
    SELECT
        COALESCE(sq.league_id, sc.league_id) AS league_id,
        COALESCE(sq.season, sc.season) AS season,
        COALESCE(sq.team_id, sc.team_id) AS team_id,
        COALESCE(sq.team_name, sc.team_name) AS team_name,
        COALESCE(sq.fdorg_player_id, sc.fdorg_player_id) AS fdorg_player_id,
        COALESCE(sq.player_name, sc.player_name) AS player_name,
        COALESCE(sq.position_raw, sc.position_raw) AS position_raw,
        COALESCE(sq.position, sc.position) AS position,
        COALESCE(sq.birth_date, sc.birth_date) AS birth_date,
        COALESCE(sq.nationality, sc.nationality) AS nationality,
        sc.shirt_number,
        sc.played_matches,
        sc.goals,
        sc.assists,
        sc.penalties
    FROM fdorg_squad_rows sq
    FULL OUTER JOIN fdorg_scorer_rows sc
      ON sc.league_id = sq.league_id
     AND sc.season = sq.season
     AND sc.team_id = sq.team_id
     AND sc.fdorg_player_id = sq.fdorg_player_id
),
fdorg_norm AS (
    SELECT
        f.*,
        REGEXP_REPLACE(
            TRIM(REGEXP_REPLACE(REGEXP_REPLACE(LOWER(NORMALIZE(f.player_name, NFD)), r'\pM', ''), r'[^a-z0-9]+', ' ')),
            r'(\s+(jr|junior|filho|neto|ii|iii))+$',
            ''
        ) AS norm_name
    FROM fdorg_combined f
),
fdorg_keys AS (
    SELECT
        *,
        SUBSTR(SPLIT(norm_name, ' ')[SAFE_OFFSET(0)], 1, 1) AS first_init,
        ARRAY_REVERSE(SPLIT(norm_name, ' '))[SAFE_OFFSET(0)] AS last_tok
    FROM fdorg_norm
),
-- 1-to-1 unique match inside (league_id, season, team_id) between FDOrg full names and BBD match stats
bbd_fdorg_candidates AS (
    SELECT
        f.league_id,
        f.season,
        f.team_id,
        f.fdorg_player_id,
        p.bbd_player_id,
        CASE
            WHEN f.norm_name = p.norm_name THEN 1
            WHEN f.first_init = p.first_init AND f.last_tok = p.last_tok AND LENGTH(f.last_tok) >= 3 THEN 2
            ELSE 3
        END AS match_tier
    FROM fdorg_keys f
    JOIN pms_keys p
      ON p.league_id = f.league_id
     AND p.season = f.season
     AND p.team_id = f.team_id
     AND (
         f.norm_name = p.norm_name
         OR (f.first_init = p.first_init AND f.last_tok = p.last_tok AND LENGTH(f.last_tok) >= 3)
         OR (f.last_tok = p.last_tok AND LENGTH(f.last_tok) >= 5)
         OR (ARRAY_LENGTH(SPLIT(f.norm_name, ' ')) = 1 AND LENGTH(f.norm_name) >= 5 AND f.norm_name IN UNNEST(SPLIT(p.norm_name, ' ')))
         OR (ARRAY_LENGTH(SPLIT(p.norm_name, ' ')) = 1 AND LENGTH(p.norm_name) >= 5 AND p.norm_name IN UNNEST(SPLIT(f.norm_name, ' ')))
     )
),
bbd_fdorg_tier_best AS (
    SELECT
        *,
        MIN(match_tier) OVER (PARTITION BY league_id, season, team_id, fdorg_player_id) AS best_f,
        MIN(match_tier) OVER (PARTITION BY league_id, season, team_id, bbd_player_id) AS best_p
    FROM bbd_fdorg_candidates
    QUALIFY match_tier = best_f AND match_tier = best_p
),
bbd_fdorg_unique AS (
    SELECT league_id, season, team_id, fdorg_player_id, bbd_player_id
    FROM bbd_fdorg_tier_best
    QUALIFY COUNT(*) OVER (PARTITION BY league_id, season, team_id, fdorg_player_id) = 1
        AND COUNT(*) OVER (PARTITION BY league_id, season, team_id, bbd_player_id) = 1
),
fpl_clean AS (
    SELECT
        'epl' AS league_id,
        SAFE_CAST(f.season AS INT64) AS season,
        t.team_id,
        f.fpl_player_id,
        f.web_name,
        CONCAT(f.first_name, ' ', f.second_name) AS full_name,
        REGEXP_REPLACE(
            TRIM(REGEXP_REPLACE(REGEXP_REPLACE(LOWER(NORMALIZE(CONCAT(f.first_name, ' ', f.second_name), NFD)), r'\pM', ''), r'[^a-z0-9]+', ' ')),
            r'(\s+(jr|junior|filho|neto|ii|iii))+$',
            ''
        ) AS norm_full,
        REGEXP_REPLACE(
            TRIM(REGEXP_REPLACE(REGEXP_REPLACE(LOWER(NORMALIZE(f.web_name, NFD)), r'\pM', ''), r'[^a-z0-9]+', ' ')),
            r'(\s+(jr|junior|filho|neto|ii|iii))+$',
            ''
        ) AS norm_web,
        pm.canonical AS position,
        SAFE_CAST(f.minutes AS INT64) AS minutes,
        SAFE_CAST(f.starts AS INT64) AS starts,
        SAFE_CAST(f.goals_scored AS INT64) AS goals_scored,
        SAFE_CAST(f.assists AS INT64) AS assists,
        SAFE_CAST(f.yellow_cards AS INT64) AS yellow_cards,
        SAFE_CAST(f.red_cards AS INT64) AS red_cards,
        SAFE_CAST(f.clean_sheets AS INT64) AS clean_sheets,
        SAFE_CAST(f.saves AS INT64) AS saves,
        ROUND(SAFE_CAST(f.expected_goals AS FLOAT64), 2) AS expected_goals,
        ROUND(SAFE_CAST(f.expected_assists AS FLOAT64), 2) AS expected_assists,
        ROUND(SAFE_CAST(f.ict_index AS FLOAT64), 1) AS ict_index,
        SAFE_CAST(f.total_points AS INT64) AS fpl_points
    FROM `PROJECT.bronze.fpl_season_players` f
    JOIN `PROJECT.silver.teams` t
      ON t.league_id = 'epl'
     AND (
         UPPER(t.tla) = UPPER(f.team_short_name)
         OR LOWER(t.short_name) = LOWER(f.team_name)
     )
    LEFT JOIN `PROJECT.silver.position_map` pm ON pm.raw = f.position
    WHERE `PROJECT.silver.blank_to_null`(f.fpl_player_id) IS NOT NULL
    QUALIFY ROW_NUMBER() OVER (PARTITION BY f.season, f.fpl_player_id ORDER BY t.team_id) = 1
),
fpl_keys AS (
    SELECT
        *,
        SUBSTR(SPLIT(norm_full, ' ')[SAFE_OFFSET(0)], 1, 1) AS first_init,
        ARRAY_REVERSE(SPLIT(norm_full, ' '))[SAFE_OFFSET(0)] AS last_tok
    FROM fpl_clean
),
merged_players AS (
    -- 1. All FDOrg rows (linked to BBD match stats where available)
    SELECT
        f.league_id,
        f.season,
        f.team_id,
        COALESCE(f.fdorg_player_id, p.bbd_player_id) AS player_id,
        f.fdorg_player_id,
        p.bbd_player_id,
        COALESCE(f.player_name, p.player_name) AS player_name,
        COALESCE(p.position, f.position) AS position,
        COALESCE(p.position_raw, f.position_raw) AS position_raw,
        f.birth_date,
        f.nationality,
        COALESCE(p.shirt_number, f.shirt_number) AS shirt_number,
        CASE
            WHEN p.bbd_player_id IS NOT NULL THEN GREATEST(COALESCE(p.appearances, 0), COALESCE(f.played_matches, 0))
            ELSE f.played_matches
        END AS appearances,
        p.starts,
        COALESCE(p.minutes, 0) AS bbd_minutes,
        IF(p.bbd_player_id IS NOT NULL, GREATEST(COALESCE(p.goals, 0), COALESCE(f.goals, 0)), COALESCE(f.goals, 0)) AS goals,
        IF(p.bbd_player_id IS NOT NULL, GREATEST(COALESCE(p.assists, 0), COALESCE(f.assists, 0)), COALESCE(f.assists, 0)) AS assists,
        COALESCE(f.penalties, p.penalties, 0) AS penalties,
        p.yellow_cards,
        p.red_cards,
        p.avg_rating,
        p.shots_total,
        p.shots_on,
        p.passes_total,
        p.passes_key,
        p.pass_accuracy_avg,
        p.dribbles_attempts,
        p.dribbles_success,
        p.tackles_total,
        p.interceptions,
        p.fouls_committed,
        p.fouls_drawn,
        p.saves,
        IF(p.bbd_player_id IS NOT NULL, 'bbd+fdorg', 'fdorg') AS data_source,
        p.bbd_player_id IS NOT NULL AS has_match_stats,
        f.norm_name,
        f.first_init,
        f.last_tok
    FROM fdorg_keys f
    LEFT JOIN bbd_fdorg_unique lnk
      ON lnk.league_id = f.league_id
     AND lnk.season = f.season
     AND lnk.team_id = f.team_id
     AND lnk.fdorg_player_id = f.fdorg_player_id
    LEFT JOIN pms_keys p
      ON p.league_id = lnk.league_id
     AND p.season = lnk.season
     AND p.team_id = lnk.team_id
     AND p.bbd_player_id = lnk.bbd_player_id

    UNION ALL

    -- 2. Historical EPL & any unmatched BBD-only players
    SELECT
        p.league_id,
        p.season,
        p.team_id,
        p.bbd_player_id AS player_id,
        CAST(NULL AS STRING) AS fdorg_player_id,
        p.bbd_player_id,
        p.player_name,
        p.position,
        p.position_raw,
        CAST(NULL AS DATE) AS birth_date,
        CAST(NULL AS STRING) AS nationality,
        p.shirt_number,
        p.appearances,
        p.starts,
        p.minutes AS bbd_minutes,
        p.goals,
        p.assists,
        p.penalties,
        p.yellow_cards,
        p.red_cards,
        p.avg_rating,
        p.shots_total,
        p.shots_on,
        p.passes_total,
        p.passes_key,
        p.pass_accuracy_avg,
        p.dribbles_attempts,
        p.dribbles_success,
        p.tackles_total,
        p.interceptions,
        p.fouls_committed,
        p.fouls_drawn,
        p.saves,
        'bbd' AS data_source,
        TRUE AS has_match_stats,
        p.norm_name,
        p.first_init,
        p.last_tok
    FROM pms_keys p
    LEFT JOIN bbd_fdorg_unique lnk
      ON lnk.league_id = p.league_id
     AND lnk.season = p.season
     AND lnk.team_id = p.team_id
     AND lnk.bbd_player_id = p.bbd_player_id
    WHERE lnk.fdorg_player_id IS NULL
),
fpl_candidates AS (
    SELECT
        m.league_id,
        m.season,
        m.team_id,
        m.player_id,
        f.fpl_player_id,
        CASE
            WHEN m.norm_name = f.norm_full OR m.norm_name = f.norm_web THEN 1
            WHEN m.first_init = f.first_init AND m.last_tok = f.last_tok AND LENGTH(f.last_tok) >= 3 THEN 2
            ELSE 3
        END AS match_tier
    FROM merged_players m
    JOIN fpl_keys f
      ON f.league_id = m.league_id
     AND f.season = m.season
     AND f.team_id = m.team_id
     AND (
         m.norm_name = f.norm_full
         OR m.norm_name = f.norm_web
         OR (m.first_init = f.first_init AND m.last_tok = f.last_tok AND LENGTH(f.last_tok) >= 3)
         OR (m.last_tok = f.last_tok AND LENGTH(f.last_tok) >= 5)
         OR (ARRAY_LENGTH(SPLIT(f.norm_web, ' ')) = 1 AND LENGTH(f.norm_web) >= 5 AND f.norm_web IN UNNEST(SPLIT(m.norm_name, ' ')))
     )
),
fpl_tier_best AS (
    SELECT
        *,
        MIN(match_tier) OVER (PARTITION BY league_id, season, team_id, player_id) AS best_m,
        MIN(match_tier) OVER (PARTITION BY league_id, season, team_id, fpl_player_id) AS best_f
    FROM fpl_candidates
    QUALIFY match_tier = best_m AND match_tier = best_f
),
fpl_links AS (
    SELECT
        league_id,
        season,
        team_id,
        player_id,
        fpl_player_id
    FROM fpl_tier_best
    QUALIFY COUNT(*) OVER (PARTITION BY league_id, season, team_id, player_id) = 1
        AND COUNT(*) OVER (PARTITION BY league_id, season, team_id, fpl_player_id) = 1
)
SELECT
    m.league_id,
    m.season,
    m.team_id,
    m.player_id,
    m.fdorg_player_id,
    m.bbd_player_id,
    f.fpl_player_id,
    m.player_name,
    COALESCE(m.position, f.position) AS position,
    m.position_raw,
    COALESCE(m.birth_date, sp.birth_date) AS birth_date,
    COALESCE(m.nationality, sp.nationality) AS nationality,
    m.shirt_number,
    sp.photo_url,
    COALESCE(m.appearances, f.starts, 0) AS appearances,
    COALESCE(m.starts, f.starts) AS starts,
    IF(m.has_match_stats, m.bbd_minutes, f.minutes) AS minutes,
    IF(m.has_match_stats, m.goals, GREATEST(COALESCE(m.goals, 0), COALESCE(f.goals_scored, 0))) AS goals,
    IF(m.has_match_stats, m.assists, GREATEST(COALESCE(m.assists, 0), COALESCE(f.assists, 0))) AS assists,
    IF(m.has_match_stats, m.goals, GREATEST(COALESCE(m.goals, 0), COALESCE(f.goals_scored, 0)))
        + IF(m.has_match_stats, m.assists, GREATEST(COALESCE(m.assists, 0), COALESCE(f.assists, 0))) AS goal_contributions,
    m.penalties,
    COALESCE(m.yellow_cards, f.yellow_cards) AS yellow_cards,
    COALESCE(m.red_cards, f.red_cards) AS red_cards,
    m.avg_rating,
    m.shots_total,
    m.shots_on,
    m.passes_total,
    m.passes_key,
    m.pass_accuracy_avg,
    m.dribbles_attempts,
    m.dribbles_success,
    m.tackles_total,
    m.interceptions,
    m.fouls_committed,
    m.fouls_drawn,
    COALESCE(m.saves, f.saves) AS saves,
    f.clean_sheets,
    f.expected_goals,
    f.expected_assists,
    f.ict_index,
    f.fpl_points,
    m.has_match_stats,
    (m.has_match_stats OR f.fpl_player_id IS NOT NULL) AS has_cards,
    (m.avg_rating IS NOT NULL) AS has_rating,
    IF(f.fpl_player_id IS NOT NULL, CONCAT(m.data_source, '+fpl'), m.data_source) AS data_source,
    CURRENT_TIMESTAMP() AS transformed_at
FROM merged_players m
LEFT JOIN fpl_links fl
  ON fl.league_id = m.league_id
 AND fl.season = m.season
 AND fl.team_id = m.team_id
 AND fl.player_id = m.player_id
LEFT JOIN fpl_keys f
  ON f.fpl_player_id = fl.fpl_player_id
 AND f.season = fl.season
LEFT JOIN `PROJECT.silver.players` sp
  ON sp.player_id = COALESCE(m.bbd_player_id, m.fdorg_player_id);
