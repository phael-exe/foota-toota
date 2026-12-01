-- Materializes current-season Fantasy Premier League player summary with provenance.
CREATE OR REPLACE TABLE `PROJECT.bronze.fpl_season_players` AS
SELECT
    *,
    FORMAT_TIMESTAMP('%Y%m%d', CURRENT_TIMESTAMP()) AS batch_id,
    CURRENT_TIMESTAMP() AS ingested_at,
    _FILE_NAME AS source_file
FROM `PROJECT.bronze.ext_fpl_season_players`;
