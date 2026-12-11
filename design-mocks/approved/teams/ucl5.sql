with seasons as (
    select distinct season_api_year
    from `football-data-pipeline-gcp.marts.mart_competition_fixtures`
    where league_code = 'UCL'
    order by season_api_year desc
    limit 5
),
played as (
    select f.*
    from `football-data-pipeline-gcp.marts.mart_competition_fixtures` as f
    join seasons using (season_api_year)
    where f.league_code = 'UCL' and f.is_played
      and f.round_name not like '%Qualifying%'
      and f.round_name not in ('Preliminary Round', 'Play-offs')
),
sides as (
    select home_team_sk as team_sk, home_team_name as team_name,
           case when goals_home > goals_away then 3 when goals_home = goals_away then 1 else 0 end as pts
    from played
    union all
    select away_team_sk, away_team_name,
           case when goals_away > goals_home then 3 when goals_away = goals_home then 1 else 0 end
    from played
)
select team_sk, any_value(team_name) as team_name, count(*) as matches, sum(pts) as points
from sides
group by team_sk
order by points desc, matches desc
limit 40
