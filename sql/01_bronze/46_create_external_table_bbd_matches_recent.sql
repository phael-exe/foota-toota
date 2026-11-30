-- Partidas encerradas recentes do Big Balls Data nas Top-5 ligas europeias (colunas em STRING).
CREATE OR REPLACE EXTERNAL TABLE `PROJECT.bronze.ext_bbd_matches_recent` (
    bbd_match_id   STRING,
    league_id      STRING,
    season         STRING,
    kickoff_utc    STRING,
    round          STRING,
    home_team_id   STRING,
    home_team_name STRING,
    away_team_id   STRING,
    away_team_name STRING,
    score_home     STRING,
    score_away     STRING,
    status         STRING
)
OPTIONS (
    format                = 'CSV',
    uris                  = ['gs://BUCKET/bronze/bbd_matches_recent/*'],
    skip_leading_rows     = 1,
    field_delimiter       = ',',
    quote                 = '"',
    allow_quoted_newlines = TRUE,
    encoding              = 'UTF-8'
);
