select league_code, season_api_year, group_name, table_kind, team_sk, team_name, team_logo_url,
       standing_rank, played, points
from `football-data-pipeline-gcp.marts.mart_standings`
where league_code = 'UCL'
  and season_api_year = (
      select max(season_api_year) from `football-data-pipeline-gcp.marts.mart_standings`
      where league_code = 'UCL'
  )
order by group_name, standing_rank
