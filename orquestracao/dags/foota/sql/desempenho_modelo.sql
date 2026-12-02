-- Os jogos já encerrados que o campeão de cada liga previu antes do início, os mais recentes
-- primeiro (no máximo @jogos por liga): a evidência do desempenho ao vivo (foota/modelo.py).
-- Por jogo vale a última predição antes do início, a que a plataforma mostrou, e ela só conta se
-- veio do campeão de hoje (a versão da predição mais recente da liga): um modelo recém-promovido
-- começa sem jogos e não é julgado pelo anterior. O replay da demo fica fora: não é produção.
WITH ultima AS (
    SELECT
        league_id,
        match_id,
        model_version,
        kickoff_utc,
        prob_home,
        prob_draw,
        prob_away,
        real_outcome
    FROM `PROJECT.gold.predicoes_avaliadas`
    WHERE league_id IN UNNEST(@ligas)
        AND mode IN ('live', 'lote')
        AND prevista_antes_do_jogo
        AND real_outcome IS NOT NULL
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY league_id, match_id ORDER BY predicted_at DESC
    ) = 1
),
campeao AS (
    SELECT
        league_id,
        ARRAY_AGG(model_version ORDER BY predicted_at DESC LIMIT 1)[OFFSET(0)] AS versao
    FROM `PROJECT.gold.predicoes`
    WHERE league_id IN UNNEST(@ligas)
        AND mode IN ('live', 'lote')
    GROUP BY league_id
)
SELECT
    u.league_id,
    u.model_version,
    u.prob_home,
    u.prob_draw,
    u.prob_away,
    u.real_outcome
FROM ultima AS u
JOIN campeao AS c
    ON c.league_id = u.league_id
    AND c.versao = u.model_version
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY u.league_id ORDER BY u.kickoff_utc DESC
) <= @jogos
