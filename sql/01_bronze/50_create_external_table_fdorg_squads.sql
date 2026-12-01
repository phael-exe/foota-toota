-- Elencos e técnicos das 10 competições do Football-Data.org (/teams).
CREATE OR REPLACE EXTERNAL TABLE `PROJECT.bronze.ext_fdorg_squads` (
    _competition_code STRING,
    _league_id        STRING,
    _season_start     STRING,
    team_id           STRING,
    team_name         STRING,
    short_name        STRING,
    tla               STRING,
    crest             STRING,
    coach             JSON,
    squad             JSON,
    last_updated      STRING
)
OPTIONS (
    format = 'NEWLINE_DELIMITED_JSON',
    uris = ['gs://BUCKET/bronze/fdorg_squads/*'],
    ignore_unknown_values = true
);
