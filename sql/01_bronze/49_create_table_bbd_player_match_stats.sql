-- Materializes incremental Big Balls Data player match statistics with provenance.
CREATE OR REPLACE TABLE `PROJECT.bronze.bbd_player_match_stats` AS
SELECT
    *,
    FORMAT_TIMESTAMP('%Y%m%d', CURRENT_TIMESTAMP()) AS batch_id,
    CURRENT_TIMESTAMP() AS ingested_at,
    _FILE_NAME AS source_file
FROM `PROJECT.bronze.ext_bbd_player_match_stats`;
