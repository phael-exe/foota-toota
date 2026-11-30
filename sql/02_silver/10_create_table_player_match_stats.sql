-- Per-player match statistics (historical BBD EPL + incremental Top-5 European leagues).
-- S14: stats_json is unpacked with JSON_VALUE; invalid JSON is quarantined by silver checks.
-- S15: every non-null position_raw translates through silver.position_map.
-- C2: these are statistics OF the match itself, never pre-match model features.
CREATE OR REPLACE TABLE `PROJECT.silver.player_match_stats` AS
WITH bbd_team_votes AS (
    SELECT
        b.league_id,
        `PROJECT.silver.blank_to_null`(b.home_team_id) AS bbd_team_id,
        `PROJECT.silver.blank_to_null`(b.home_team_name) AS bbd_team_name,
        m.home_team_id AS canonical_team_id,
        m.home_team_name AS canonical_team_name,
        COUNT(*) AS votes
    FROM `PROJECT.bronze.bbd_matches_recent` b
    JOIN `PROJECT.silver.matches` m
      ON m.league_id = b.league_id
     AND ABS(DATE_DIFF(DATE(m.kickoff_utc), DATE(SAFE_CAST(b.kickoff_utc AS TIMESTAMP)), DAY)) <= 1
     AND m.status = 'finished'
     AND m.score_home = SAFE_CAST(b.score_home AS INT64)
     AND m.score_away = SAFE_CAST(b.score_away AS INT64)
    GROUP BY 1, 2, 3, 4, 5
    UNION ALL
    SELECT
        b.league_id,
        `PROJECT.silver.blank_to_null`(b.away_team_id),
        `PROJECT.silver.blank_to_null`(b.away_team_name),
        m.away_team_id,
        m.away_team_name,
        COUNT(*)
    FROM `PROJECT.bronze.bbd_matches_recent` b
    JOIN `PROJECT.silver.matches` m
      ON m.league_id = b.league_id
     AND ABS(DATE_DIFF(DATE(m.kickoff_utc), DATE(SAFE_CAST(b.kickoff_utc AS TIMESTAMP)), DAY)) <= 1
     AND m.status = 'finished'
     AND m.score_home = SAFE_CAST(b.score_home AS INT64)
     AND m.score_away = SAFE_CAST(b.score_away AS INT64)
    GROUP BY 1, 2, 3, 4, 5
),
bbd_team_map AS (
    SELECT league_id, bbd_team_id, canonical_team_id, canonical_team_name
    FROM (
        SELECT
            league_id,
            bbd_team_id,
            canonical_team_id,
            ANY_VALUE(bbd_team_name) AS bbd_team_name,
            ANY_VALUE(canonical_team_name) AS canonical_team_name,
            SUM(votes) AS total_votes,
            IF(
                LOWER(REGEXP_REPLACE(NORMALIZE(ANY_VALUE(bbd_team_name), NFD), r'\pM|[^a-zA-Z0-9]', ''))
                  = LOWER(REGEXP_REPLACE(NORMALIZE(ANY_VALUE(canonical_team_name), NFD), r'\pM|[^a-zA-Z0-9]', '')),
                1,
                0
            ) AS exact_name,
            ROW_NUMBER() OVER (
                PARTITION BY league_id, bbd_team_id
                ORDER BY
                    SUM(votes) DESC,
                    IF(
                        LOWER(REGEXP_REPLACE(NORMALIZE(ANY_VALUE(bbd_team_name), NFD), r'\pM|[^a-zA-Z0-9]', ''))
                          = LOWER(REGEXP_REPLACE(NORMALIZE(ANY_VALUE(canonical_team_name), NFD), r'\pM|[^a-zA-Z0-9]', '')),
                        1,
                        0
                    ) DESC
            ) AS rn
        FROM bbd_team_votes
        WHERE bbd_team_id IS NOT NULL
        GROUP BY league_id, bbd_team_id, canonical_team_id
    )
    WHERE rn = 1
),
bbd_match_map AS (
    SELECT
        b.bbd_match_id,
        COALESCE(direct.match_id, fixture.match_id, b.bbd_match_id) AS canonical_match_id,
        b.league_id,
        COALESCE(direct.season, fixture.season, SAFE_CAST(b.season AS INT64)) AS season,
        COALESCE(
            direct.kickoff_utc,
            fixture.kickoff_utc,
            SAFE_CAST(`PROJECT.silver.blank_to_null`(b.kickoff_utc) AS TIMESTAMP)
        ) AS kickoff_utc
    FROM `PROJECT.bronze.bbd_matches_recent` b
    LEFT JOIN bbd_team_map th
           ON th.league_id = b.league_id AND th.bbd_team_id = b.home_team_id
    LEFT JOIN bbd_team_map ta
           ON ta.league_id = b.league_id AND ta.bbd_team_id = b.away_team_id
    LEFT JOIN `PROJECT.silver.matches` direct
           ON direct.match_id = b.bbd_match_id
    LEFT JOIN `PROJECT.silver.matches` fixture
           ON direct.match_id IS NULL
          AND fixture.league_id = b.league_id
          AND fixture.season = SAFE_CAST(b.season AS INT64)
          AND fixture.home_team_id = th.canonical_team_id
          AND fixture.away_team_id = ta.canonical_team_id
),
static_raw AS (
    SELECT DISTINCT
        `PROJECT.silver.blank_to_null`(s.match_id) AS match_id,
        `PROJECT.silver.blank_to_null`(s.match_id) AS bbd_match_id,
        COALESCE(m.league_id, 'epl') AS league_id,
        m.season,
        m.kickoff_utc,
        `PROJECT.silver.blank_to_null`(s.team_id) AS team_id,
        `PROJECT.silver.blank_to_null`(s.team_id) AS bbd_team_id,
        `PROJECT.silver.blank_to_null`(s.team_name) AS team_name,
        `PROJECT.silver.blank_to_null`(s.player_id) AS player_id,
        `PROJECT.silver.blank_to_null`(s.player_name) AS player_name,
        `PROJECT.silver.blank_to_null`(s.position) AS position_raw,
        SAFE_CAST(`PROJECT.silver.blank_to_null`(s.jersey_number) AS INT64) AS jersey_number,
        `PROJECT.silver.blank_to_null`(s.stats_json) AS stats_json,
        2 AS source_priority
    FROM `PROJECT.bronze.stored_matches_stats_players` s
    LEFT JOIN `PROJECT.silver.matches` m
           ON m.match_id = `PROJECT.silver.blank_to_null`(s.match_id)
),
recent_raw AS (
    SELECT
        COALESCE(mm.canonical_match_id, `PROJECT.silver.blank_to_null`(p.match_id)) AS match_id,
        `PROJECT.silver.blank_to_null`(p.match_id) AS bbd_match_id,
        LOWER(`PROJECT.silver.blank_to_null`(p.league_id)) AS league_id,
        COALESCE(mm.season, SAFE_CAST(`PROJECT.silver.blank_to_null`(p.season) AS INT64)) AS season,
        COALESCE(mm.kickoff_utc, SAFE_CAST(`PROJECT.silver.blank_to_null`(p.kickoff_utc) AS TIMESTAMP)) AS kickoff_utc,
        COALESCE(tm.canonical_team_id, `PROJECT.silver.blank_to_null`(p.team_id)) AS team_id,
        `PROJECT.silver.blank_to_null`(p.team_id) AS bbd_team_id,
        COALESCE(tm.canonical_team_name, `PROJECT.silver.blank_to_null`(p.team_name)) AS team_name,
        `PROJECT.silver.blank_to_null`(p.player_id) AS player_id,
        `PROJECT.silver.blank_to_null`(p.player_name) AS player_name,
        `PROJECT.silver.blank_to_null`(p.position) AS position_raw,
        SAFE_CAST(`PROJECT.silver.blank_to_null`(p.jersey_number) AS INT64) AS jersey_number,
        `PROJECT.silver.blank_to_null`(p.stats_json) AS stats_json,
        1 AS source_priority
    FROM `PROJECT.bronze.bbd_player_match_stats` p
    LEFT JOIN bbd_match_map mm
           ON mm.bbd_match_id = `PROJECT.silver.blank_to_null`(p.match_id)
    LEFT JOIN bbd_team_map tm
           ON tm.league_id = LOWER(`PROJECT.silver.blank_to_null`(p.league_id))
          AND tm.bbd_team_id = `PROJECT.silver.blank_to_null`(p.team_id)
),
combined AS (
    SELECT * FROM recent_raw
    UNION ALL
    SELECT * FROM static_raw
),
deduplicated AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY match_id, team_id, player_id
            ORDER BY source_priority ASC
        ) AS rn
    FROM combined
    WHERE match_id IS NOT NULL AND player_id IS NOT NULL
)
SELECT
    d.match_id,
    d.team_id,
    d.team_name,
    d.player_id,
    d.player_name,
    d.position_raw,
    pm.canonical AS position,
    d.jersey_number,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.minutes.value')           AS INT64) AS minutes,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.goals.value')             AS INT64) AS goals,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.assists.value')           AS INT64) AS assists,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.shots_total.value')       AS INT64) AS shots_total,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.shots_on.value')          AS INT64) AS shots_on,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.passes_total.value')      AS INT64) AS passes_total,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.pass_accuracy.value')     AS FLOAT64) AS pass_accuracy,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.yellow_cards.value')      AS INT64) AS yellow_cards,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.red_cards.value')         AS INT64) AS red_cards,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.rating.value')            AS FLOAT64) AS rating,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.substitute.value')        AS BOOL) AS substitute,
    d.stats_json,
    d.league_id,
    d.season,
    d.kickoff_utc,
    d.bbd_match_id,
    d.bbd_team_id,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.penalty_scored.value')    AS INT64) AS penalty_scored,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.passes_key.value')        AS INT64) AS passes_key,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.dribbles_attempts.value') AS INT64) AS dribbles_attempts,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.dribbles_success.value')  AS INT64) AS dribbles_success,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.tackles_total.value')     AS INT64) AS tackles_total,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.interceptions.value')     AS INT64) AS interceptions,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.fouls_committed.value')   AS INT64) AS fouls_committed,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.fouls_drawn.value')       AS INT64) AS fouls_drawn,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.saves.value')             AS INT64) AS saves,
    SAFE_CAST(JSON_VALUE(d.stats_json, '$.captain.value')           AS BOOL) AS captain
FROM deduplicated d
LEFT JOIN `PROJECT.silver.position_map` pm
  ON pm.raw = d.position_raw
WHERE d.rn = 1;
