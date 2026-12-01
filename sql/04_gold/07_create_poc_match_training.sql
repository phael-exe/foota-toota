-- Training tables for the PoC leagues: the feature store plus the goal labels, so a goal
-- model needs no join. The goals are labels only (label_*), never features: rule G3 keeps the
-- match's own score out of gold.match_features, and G8 checks these labels against the outcome.
-- Rows still to be played (split_set = 'PREDICT') carry NULL labels.

-- 1. Brasileirao Serie A
CREATE OR REPLACE TABLE `PROJECT.gold.match_training_brasileirao` AS
SELECT
    f.*,
    IF(m.status = 'finished', m.score_home, NULL) AS label_goals_home,
    IF(m.status = 'finished', m.score_away, NULL) AS label_goals_away
FROM `PROJECT.gold.match_features_brasileirao` f
LEFT JOIN `PROJECT.silver.matches` m USING (match_id);

-- 2. English Premier League
CREATE OR REPLACE TABLE `PROJECT.gold.match_training_epl` AS
SELECT
    f.*,
    IF(m.status = 'finished', m.score_home, NULL) AS label_goals_home,
    IF(m.status = 'finished', m.score_away, NULL) AS label_goals_away
FROM `PROJECT.gold.match_features_epl` f
LEFT JOIN `PROJECT.silver.matches` m USING (match_id);

-- 3. La Liga
CREATE OR REPLACE TABLE `PROJECT.gold.match_training_la_liga` AS
SELECT
    f.*,
    IF(m.status = 'finished', m.score_home, NULL) AS label_goals_home,
    IF(m.status = 'finished', m.score_away, NULL) AS label_goals_away
FROM `PROJECT.gold.match_features_la_liga` f
LEFT JOIN `PROJECT.silver.matches` m USING (match_id);

-- 4. Serie A (Italy)
CREATE OR REPLACE TABLE `PROJECT.gold.match_training_serie_a` AS
SELECT
    f.*,
    IF(m.status = 'finished', m.score_home, NULL) AS label_goals_home,
    IF(m.status = 'finished', m.score_away, NULL) AS label_goals_away
FROM `PROJECT.gold.match_features_serie_a` f
LEFT JOIN `PROJECT.silver.matches` m USING (match_id);

-- 5. Bundesliga (Germany)
CREATE OR REPLACE TABLE `PROJECT.gold.match_training_bundesliga` AS
SELECT
    f.*,
    IF(m.status = 'finished', m.score_home, NULL) AS label_goals_home,
    IF(m.status = 'finished', m.score_away, NULL) AS label_goals_away
FROM `PROJECT.gold.match_features_bundesliga` f
LEFT JOIN `PROJECT.silver.matches` m USING (match_id);

-- 6. Ligue 1 (France)
CREATE OR REPLACE TABLE `PROJECT.gold.match_training_ligue_1` AS
SELECT
    f.*,
    IF(m.status = 'finished', m.score_home, NULL) AS label_goals_home,
    IF(m.status = 'finished', m.score_away, NULL) AS label_goals_away
FROM `PROJECT.gold.match_features_ligue_1` f
LEFT JOIN `PROJECT.silver.matches` m USING (match_id);

-- 7. Eredivisie (Netherlands)
CREATE OR REPLACE TABLE `PROJECT.gold.match_training_eredivisie` AS
SELECT
    f.*,
    IF(m.status = 'finished', m.score_home, NULL) AS label_goals_home,
    IF(m.status = 'finished', m.score_away, NULL) AS label_goals_away
FROM `PROJECT.gold.match_features_eredivisie` f
LEFT JOIN `PROJECT.silver.matches` m USING (match_id);

-- 8. Primeira Liga (Portugal)
CREATE OR REPLACE TABLE `PROJECT.gold.match_training_primeira_liga` AS
SELECT
    f.*,
    IF(m.status = 'finished', m.score_home, NULL) AS label_goals_home,
    IF(m.status = 'finished', m.score_away, NULL) AS label_goals_away
FROM `PROJECT.gold.match_features_primeira_liga` f
LEFT JOIN `PROJECT.silver.matches` m USING (match_id);

-- 9. Championship (England, second tier)
CREATE OR REPLACE TABLE `PROJECT.gold.match_training_championship` AS
SELECT
    f.*,
    IF(m.status = 'finished', m.score_home, NULL) AS label_goals_home,
    IF(m.status = 'finished', m.score_away, NULL) AS label_goals_away
FROM `PROJECT.gold.match_features_championship` f
LEFT JOIN `PROJECT.silver.matches` m USING (match_id);
