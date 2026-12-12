with fx as (select * from `football-data-pipeline-gcp.marts.mart_competition_fixtures` where league_code='BL1' and season_api_year=2026 and round_order in (12,13))
select c.fixture_sk, c.team_sk, c.league_rank, c.standing_points, c.standing_played, c.standing_goals_diff, c.standing_form
from fx join `football-data-pipeline-gcp.marts.mart_fixture_standing_context` c using (fixture_sk)
