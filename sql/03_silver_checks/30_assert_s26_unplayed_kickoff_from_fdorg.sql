-- S26 (BLOCKING): a game not played yet carries the kickoff Football-Data.org gives it. The other
-- sources keep the fixture list as first published: the Big Balls snapshot of the EPL had a third
-- of the 2026 games on the original Saturday 15:00, before TV picks and postponements moved them,
-- and the platform showed those dates. Fix: silver.matches keeps the Football-Data.org row of a
-- fixture no source has finished (02_silver/04_create_table_matches.sql).
ASSERT (
    SELECT COUNT(*) = 0
    FROM `PROJECT.silver.matches` AS m
    INNER JOIN `PROJECT.silver.match_sources` AS o
        ON o.source_id = 'football_data_org'
        AND o.league_id = m.league_id
        AND o.season = m.season
        AND o.home_team_id = m.home_team_id
        AND o.away_team_id = m.away_team_id
    WHERE m.status != 'finished'
      AND o.status != 'finished'
      AND m.kickoff_utc != o.kickoff_utc
) AS 'S26: unplayed game with a kickoff other than the Football-Data.org one';
