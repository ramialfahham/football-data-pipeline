select standing_rank, team_sk, team_name, team_slug, team_logo_url, played, wins, draws, losses, goals_scored, goals_conceded, goals_diff, points, form, group_description
from `football-data-pipeline-gcp.marts.mart_standings` where league_code='BL1' and season_api_year=2026 order by standing_rank
