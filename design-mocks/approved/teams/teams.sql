with latest as (
    select league_code, max(season_api_year) as season_api_year
    from `football-data-pipeline-gcp.marts.mart_competition_fixtures`
    group by league_code
),
sides as (
    select f.league_code, f.home_team_sk as team_sk, f.home_team_name as team_name,
           f.home_team_slug as team_slug, f.home_team_logo_url as logo_url
    from `football-data-pipeline-gcp.marts.mart_competition_fixtures` as f
    join latest using (league_code, season_api_year)
    union distinct
    select f.league_code, f.away_team_sk, f.away_team_name, f.away_team_slug, f.away_team_logo_url
    from `football-data-pipeline-gcp.marts.mart_competition_fixtures` as f
    join latest using (league_code, season_api_year)
)
select s.*, t.team_country
from sides as s
left join `football-data-pipeline-gcp.core.dim_team` as t using (team_sk)
