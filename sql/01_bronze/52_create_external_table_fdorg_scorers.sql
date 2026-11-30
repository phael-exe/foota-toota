-- Artilharia, assistências e pênaltis das 10 competições do Football-Data.org (/scorers).
CREATE OR REPLACE EXTERNAL TABLE `PROJECT.bronze.ext_fdorg_scorers` (
    _competition_code STRING,
    _league_id        STRING,
    _season_start     STRING,
    player            JSON,
    team              JSON,
    played_matches    INT64,
    goals             INT64,
    assists           INT64,
    penalties         INT64
)
OPTIONS (
    format = 'NEWLINE_DELIMITED_JSON',
    uris = ['gs://BUCKET/bronze/fdorg_scorers/*'],
    ignore_unknown_values = true
);
