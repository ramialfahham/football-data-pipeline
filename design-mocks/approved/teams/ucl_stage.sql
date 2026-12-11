with seasons as (
    select distinct season_api_year
    from `football-data-pipeline-gcp.marts.mart_competition_fixtures`
    where league_code = 'UCL'
    order by season_api_year desc
    limit 5
),
fx as (
    select f.season_api_year, f.round_name, f.home_team_sk, f.home_team_name, f.away_team_sk,
           f.away_team_name, f.winner_team_sk, f.is_played,
           case
               when f.round_name like 'Group %' or f.round_name like 'League Stage%' then 1
               when f.round_name in ('Knockout Round Play-offs', 'Round of 32', 'Round of 16') then 2
               when f.round_name = 'Quarter-finals' then 3
               when f.round_name = 'Semi-finals' then 4
               when f.round_name = 'Final' then 5
           end as stage
    from `football-data-pipeline-gcp.marts.mart_competition_fixtures` as f
    join seasons using (season_api_year)
    where f.league_code = 'UCL'
),
sides as (
    select season_api_year, home_team_sk as team_sk, home_team_name as team_name,
           if(stage = 5 and is_played and winner_team_sk = home_team_sk, 6, stage) as stage
    from fx where stage is not null
    union all
    select season_api_year, away_team_sk, away_team_name,
           if(stage = 5 and is_played and winner_team_sk = away_team_sk, 6, stage)
    from fx where stage is not null
),
per_season as (
    select season_api_year, team_sk, any_value(team_name) as team_name, max(stage) as stage
    from sides
    group by 1, 2
)
select team_sk, any_value(team_name) as team_name, sum(stage) as total,
       count(*) as seasons,
       max(if(season_api_year = (select max(season_api_year) from seasons), stage, 0)) as latest_stage,
       string_agg(cast(stage as string), ' ' order by season_api_year) as by_season
from per_season
group by team_sk
order by total desc, latest_stage desc, team_name
limit 40
