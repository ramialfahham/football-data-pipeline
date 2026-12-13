with fx as (select fixture_sk, round_order, home_team_sk, away_team_sk from `football-data-pipeline-gcp.marts.mart_competition_fixtures` where league_code='BL1' and season_api_year=2026 and round_order in (12,13))
select fx.round_order, count(distinct fx.fixture_sk) fixtures, count(c.fixture_sk) side_rows,
 countif(c.league_rank is not null) rank_rows, countif(c.standing_form is not null) form_rows, any_value(c.standing_played) played_sample
from fx left join `football-data-pipeline-gcp.marts.mart_fixture_standing_context` c using (fixture_sk) group by 1 order by 1
