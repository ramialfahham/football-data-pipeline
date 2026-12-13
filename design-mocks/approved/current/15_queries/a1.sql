select standing_rank, team_sk, team_name, team_slug, played, wins, draws, losses, goals_scored, goals_conceded, goals_diff, points, group_description, group_name, table_kind, season_api_year
from `football-data-pipeline-gcp.marts.mart_standings` where league_code='BL1' and season_api_year=2024 order by standing_rank
