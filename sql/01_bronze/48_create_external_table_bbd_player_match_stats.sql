-- Estatísticas individuais incrementais por partida do Big Balls Data (Top-5 ligas europeias).
CREATE OR REPLACE EXTERNAL TABLE `PROJECT.bronze.ext_bbd_player_match_stats` (
    match_id      STRING,
    league_id     STRING,
    season        STRING,
    kickoff_utc   STRING,
    team_id       STRING,
    team_name     STRING,
    player_id     STRING,
    player_name   STRING,
    position      STRING,
    jersey_number STRING,
    stats_json    STRING
)
OPTIONS (
    format                = 'CSV',
    uris                  = ['gs://BUCKET/bronze/bbd_player_match_stats/*'],
    skip_leading_rows     = 1,
    field_delimiter       = ',',
    quote                 = '"',
    allow_quoted_newlines = TRUE,
    encoding              = 'UTF-8'
);
