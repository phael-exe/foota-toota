-- Players dimension.
-- Integrates BBD EPL players, incremental Top-5 BBD players, Football-Data.org 10-league squads,
-- and the Transfermarkt global directory. Uses only bronze and 00..02 silver tables so it never
-- depends on downstream tables like silver.matches.
CREATE OR REPLACE TABLE `PROJECT.silver.players` AS
WITH bbd_static_players AS (
    SELECT
        `PROJECT.silver.blank_to_null`(id) AS player_id,
        `PROJECT.silver.blank_to_null`(team_id) AS team_id,
        `PROJECT.silver.blank_to_null`(name) AS player_name,
        CAST(NULL AS STRING) AS first_name,
        CAST(NULL AS STRING) AS last_name,
        CAST(NULL AS DATE) AS birth_date,
        `PROJECT.silver.blank_to_null`(position) AS position_raw,
        `PROJECT.silver.blank_to_null`(nationality) AS nationality,
        `PROJECT.silver.blank_to_null`(jersey_number) AS shirt_number,
        CAST(NULL AS INT64) AS height_cm,
        CAST(NULL AS STRING) AS preferred_foot,
        CAST(NULL AS FLOAT64) AS market_value_eur,
        CAST(NULL AS FLOAT64) AS highest_market_value_eur,
        `PROJECT.silver.blank_to_null`(headshot_url) AS photo_url,
        'bigballs' AS source_id,
        source_file,
        ingested_at
    FROM `PROJECT.bronze.players`
),
bbd_recent_players AS (
    SELECT
        latest.player_id,
        COALESCE(t.team_id, latest.raw_team_id) AS team_id,
        latest.player_name,
        CAST(NULL AS STRING) AS first_name,
        CAST(NULL AS STRING) AS last_name,
        CAST(NULL AS DATE) AS birth_date,
        latest.position_raw,
        CAST(NULL AS STRING) AS nationality,
        latest.shirt_number,
        CAST(NULL AS INT64) AS height_cm,
        CAST(NULL AS STRING) AS preferred_foot,
        CAST(NULL AS FLOAT64) AS market_value_eur,
        CAST(NULL AS FLOAT64) AS highest_market_value_eur,
        CAST(NULL AS STRING) AS photo_url,
        'bigballs' AS source_id,
        latest.source_file,
        latest.ingested_at
    FROM (
        SELECT
            `PROJECT.silver.blank_to_null`(p.player_id) AS player_id,
            `PROJECT.silver.blank_to_null`(p.league_id) AS league_id,
            `PROJECT.silver.blank_to_null`(p.team_id) AS raw_team_id,
            `PROJECT.silver.blank_to_null`(p.team_name) AS raw_team_name,
            `PROJECT.silver.blank_to_null`(p.player_name) AS player_name,
            `PROJECT.silver.blank_to_null`(p.position) AS position_raw,
            `PROJECT.silver.blank_to_null`(p.jersey_number) AS shirt_number,
            p.source_file,
            p.ingested_at,
            ROW_NUMBER() OVER (
                PARTITION BY p.player_id
                ORDER BY SAFE_CAST(p.kickoff_utc AS TIMESTAMP) DESC
            ) AS rn
        FROM `PROJECT.bronze.bbd_player_match_stats` p
        WHERE `PROJECT.silver.blank_to_null`(p.player_id) IS NOT NULL
    ) latest
    LEFT JOIN `PROJECT.silver.teams` t
      ON t.team_id = latest.raw_team_id
      OR (
          t.league_id = latest.league_id
          AND LOWER(REGEXP_REPLACE(NORMALIZE(t.short_name, NFD), r'\pM|[^a-zA-Z0-9]', ''))
            = LOWER(REGEXP_REPLACE(NORMALIZE(latest.raw_team_name, NFD), r'\pM|[^a-zA-Z0-9]', ''))
      )
    WHERE latest.rn = 1
    QUALIFY ROW_NUMBER() OVER (PARTITION BY latest.player_id ORDER BY t.team_id IS NOT NULL DESC) = 1
),
fdorg_players AS (
    SELECT
        player_id,
        team_id,
        player_name,
        CAST(NULL AS STRING) AS first_name,
        CAST(NULL AS STRING) AS last_name,
        birth_date,
        position_raw,
        nationality,
        CAST(NULL AS STRING) AS shirt_number,
        CAST(NULL AS INT64) AS height_cm,
        CAST(NULL AS STRING) AS preferred_foot,
        CAST(NULL AS FLOAT64) AS market_value_eur,
        CAST(NULL AS FLOAT64) AS highest_market_value_eur,
        CAST(NULL AS STRING) AS photo_url,
        'football_data_org' AS source_id,
        source_file,
        ingested_at
    FROM (
        SELECT
            CONCAT('fdorg_', JSON_VALUE(pl, '$.id')) AS player_id,
            COALESCE(tm.team_id, s.team_id) AS team_id,
            JSON_VALUE(pl, '$.name') AS player_name,
            SAFE_CAST(JSON_VALUE(pl, '$.dateOfBirth') AS DATE) AS birth_date,
            JSON_VALUE(pl, '$.position') AS position_raw,
            JSON_VALUE(pl, '$.nationality') AS nationality,
            s.source_file,
            s.ingested_at,
            ROW_NUMBER() OVER (
                PARTITION BY JSON_VALUE(pl, '$.id')
                ORDER BY s._competition_code = 'CL' ASC, s.ingested_at DESC
            ) AS rn
        FROM `PROJECT.bronze.fdorg_squads` s,
        UNNEST(JSON_EXTRACT_ARRAY(s.squad)) AS pl
        LEFT JOIN `PROJECT.silver.team_map` tm
               ON tm.source_id = 'football_data_org' AND tm.raw_team_id = s.team_id
        WHERE JSON_VALUE(pl, '$.id') IS NOT NULL
    )
    WHERE rn = 1
),
tm_players AS (
    SELECT
        CAST(`PROJECT.silver.blank_to_null`(player_id) AS STRING) AS player_id,
        CAST(`PROJECT.silver.blank_to_null`(current_club_id) AS STRING) AS team_id,
        `PROJECT.silver.blank_to_null`(name) AS player_name,
        `PROJECT.silver.blank_to_null`(first_name) AS first_name,
        `PROJECT.silver.blank_to_null`(last_name) AS last_name,
        SAFE_CAST(`PROJECT.silver.blank_to_null`(date_of_birth) AS DATE) AS birth_date,
        COALESCE(`PROJECT.silver.blank_to_null`(position), `PROJECT.silver.blank_to_null`(sub_position)) AS position_raw,
        COALESCE(`PROJECT.silver.blank_to_null`(country_of_citizenship), `PROJECT.silver.blank_to_null`(country_of_birth)) AS nationality,
        CAST(NULL AS STRING) AS shirt_number,
        SAFE_CAST(`PROJECT.silver.blank_to_null`(height_in_cm) AS INT64) AS height_cm,
        `PROJECT.silver.blank_to_null`(foot) AS preferred_foot,
        SAFE_CAST(`PROJECT.silver.blank_to_null`(market_value_in_eur) AS FLOAT64) AS market_value_eur,
        SAFE_CAST(`PROJECT.silver.blank_to_null`(highest_market_value_in_eur) AS FLOAT64) AS highest_market_value_eur,
        `PROJECT.silver.blank_to_null`(image_url) AS photo_url,
        'transfermarkt' AS source_id,
        source_file,
        ingested_at
    FROM `PROJECT.bronze.transfermarkt_players`
    WHERE `PROJECT.silver.blank_to_null`(player_id) IS NOT NULL
),
combined AS (
    SELECT
        COALESCE(r.player_id, b.player_id) AS player_id,
        COALESCE(r.team_id, b.team_id) AS team_id,
        COALESCE(b.player_name, r.player_name) AS player_name,
        b.first_name,
        b.last_name,
        b.birth_date,
        COALESCE(r.position_raw, b.position_raw) AS position_raw,
        b.nationality,
        COALESCE(r.shirt_number, b.shirt_number) AS shirt_number,
        b.height_cm,
        b.preferred_foot,
        b.market_value_eur,
        b.highest_market_value_eur,
        b.photo_url,
        'bigballs' AS source_id,
        COALESCE(r.source_file, b.source_file) AS source_file,
        COALESCE(r.ingested_at, b.ingested_at) AS ingested_at
    FROM bbd_static_players b
    FULL OUTER JOIN bbd_recent_players r USING (player_id)
    UNION ALL
    SELECT * FROM fdorg_players
    UNION ALL
    SELECT t.*
    FROM tm_players t
    WHERE NOT EXISTS (SELECT 1 FROM bbd_static_players b WHERE b.player_id = t.player_id)
      AND NOT EXISTS (SELECT 1 FROM bbd_recent_players r WHERE r.player_id = t.player_id)
)
SELECT
    player_id,
    team_id,
    player_name,
    first_name,
    last_name,
    birth_date,
    position_raw,
    nationality,
    shirt_number,
    height_cm,
    preferred_foot,
    market_value_eur,
    highest_market_value_eur,
    photo_url,
    source_id,
    source_file,
    ingested_at,
    CURRENT_TIMESTAMP() AS transformed_at
FROM combined
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY player_id
    ORDER BY source_id = 'bigballs' DESC, source_id = 'football_data_org' DESC, ingested_at DESC
) = 1;
