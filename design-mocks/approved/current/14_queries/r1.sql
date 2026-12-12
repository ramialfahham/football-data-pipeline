select fixture_sk, round_order, venue_name, halftime_home, halftime_away, is_match_that_matters,
 to_json_string(goals) goals_json, home_team_sk, away_team_sk, home_team_logo_url, away_team_logo_url
from `football-data-pipeline-gcp.marts.mart_competition_fixtures` where league_code='BL1' and season_api_year=2026 and round_order in (12,13)
