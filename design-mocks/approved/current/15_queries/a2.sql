select round_order, round_name, count(*) n, countif(is_played) played, cast(min(fixture_date) as string) d0, cast(max(fixture_date) as string) d1
from `football-data-pipeline-gcp.marts.mart_competition_fixtures` where league_code='BL1' and season_api_year=2024 group by 1,2 order by 1
