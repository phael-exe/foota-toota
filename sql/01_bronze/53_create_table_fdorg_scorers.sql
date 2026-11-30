-- Materializes Football-Data.org scorers with provenance.
CREATE OR REPLACE TABLE `PROJECT.bronze.fdorg_scorers` AS
SELECT
    *,
    FORMAT_TIMESTAMP('%Y%m%d', CURRENT_TIMESTAMP()) AS batch_id,
    CURRENT_TIMESTAMP() AS ingested_at,
    _FILE_NAME AS source_file
FROM `PROJECT.bronze.ext_fdorg_scorers`;
