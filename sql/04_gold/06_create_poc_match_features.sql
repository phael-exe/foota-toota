-- Dedicated feature tables for isolated Proof of Concept (PoC) per league.
-- Provides Andre and the Data Science team with ready-to-train feature stores without cross-league noise.

-- 1. Brasileirao Serie A Feature Store
CREATE OR REPLACE TABLE `PROJECT.gold.match_features_brasileirao` AS
SELECT * FROM `PROJECT.gold.match_features`
WHERE league_id = 'brasileirao_serie_a';

-- 2. English Premier League Feature Store
CREATE OR REPLACE TABLE `PROJECT.gold.match_features_epl` AS
SELECT * FROM `PROJECT.gold.match_features`
WHERE league_id = 'epl';

-- 3. La Liga Feature Store
CREATE OR REPLACE TABLE `PROJECT.gold.match_features_la_liga` AS
SELECT * FROM `PROJECT.gold.match_features`
WHERE league_id = 'la_liga';

-- 4. Serie A (Italy) Feature Store
CREATE OR REPLACE TABLE `PROJECT.gold.match_features_serie_a` AS
SELECT * FROM `PROJECT.gold.match_features`
WHERE league_id = 'serie_a';

-- 5. Bundesliga (Germany) Feature Store
CREATE OR REPLACE TABLE `PROJECT.gold.match_features_bundesliga` AS
SELECT * FROM `PROJECT.gold.match_features`
WHERE league_id = 'bundesliga';

-- 6. Ligue 1 (France) Feature Store
CREATE OR REPLACE TABLE `PROJECT.gold.match_features_ligue_1` AS
SELECT * FROM `PROJECT.gold.match_features`
WHERE league_id = 'ligue_1';

-- 7. Eredivisie (Netherlands) Feature Store
CREATE OR REPLACE TABLE `PROJECT.gold.match_features_eredivisie` AS
SELECT * FROM `PROJECT.gold.match_features`
WHERE league_id = 'eredivisie';

-- 8. Primeira Liga (Portugal) Feature Store
CREATE OR REPLACE TABLE `PROJECT.gold.match_features_primeira_liga` AS
SELECT * FROM `PROJECT.gold.match_features`
WHERE league_id = 'primeira_liga';

-- 9. Championship (England, second tier) Feature Store
CREATE OR REPLACE TABLE `PROJECT.gold.match_features_championship` AS
SELECT * FROM `PROJECT.gold.match_features`
WHERE league_id = 'championship';
