with seasons as (
    select league_code, season_api_year
    from (
        select league_code, season_api_year,
               dense_rank() over (partition by league_code order by season_api_year desc) as n
        from `football-data-pipeline-gcp.marts.mart_competition_fixtures`
        where league_code in ('LIBER', 'AFCCL', 'CCCU', 'CAFCL')
        group by 1, 2
    )
    where n <= 5
),
finals as (
    select f.league_code, f.season_api_year, f.kickoff_datetime, f.winner_team_sk,
           f.home_team_sk, f.away_team_sk, f.goals_home, f.goals_away
    from `football-data-pipeline-gcp.marts.mart_competition_fixtures` as f
    join seasons using (league_code, season_api_year)
    where f.round_name in ('Final', 'Finals') and f.is_played
),
final_goals as (
    select league_code, season_api_year, team_sk, sum(g) as g
    from (
        select league_code, season_api_year, home_team_sk as team_sk, goals_home as g from finals
        union all
        select league_code, season_api_year, away_team_sk, goals_away from finals
    )
    group by 1, 2, 3
),
last_leg as (
    select league_code, season_api_year,
           array_agg(winner_team_sk order by kickoff_datetime desc limit 1)[offset(0)] as last_leg_winner
    from finals
    group by 1, 2
),
agg as (
    select league_code, season_api_year,
           if(max(g) > min(g), array_agg(team_sk order by g desc limit 1)[offset(0)], null) as agg_winner
    from final_goals
    group by 1, 2
),
champion as (
    select league_code, season_api_year, coalesce(a.agg_winner, l.last_leg_winner) as champion_sk
    from agg as a
    join last_leg as l using (league_code, season_api_year)
),
fx as (
    select f.league_code, f.season_api_year, f.home_team_sk, f.home_team_name, f.away_team_sk,
           f.away_team_name, c.champion_sk as winner_team_sk, f.is_played,
           case
               when f.round_name like 'Group%' or f.round_name like 'League Phase%'
                    or f.round_name like 'League Stage%' or f.round_name = 'Regular season'
                    or (f.league_code = 'CCCU' and f.round_name in ('1st Round', 'Round of 32')) then 1
               when f.round_name in ('Round of 16', '8th Finals') then 2
               when f.round_name = 'Quarter-finals' then 3
               when f.round_name = 'Semi-finals' then 4
               when f.round_name in ('Final', 'Finals') then 5
           end as stage
    from `football-data-pipeline-gcp.marts.mart_competition_fixtures` as f
    join seasons using (league_code, season_api_year)
    left join champion as c using (league_code, season_api_year)
),
sides as (
    select league_code, season_api_year, home_team_sk as team_sk, home_team_name as team_name,
           if(stage = 5 and is_played and winner_team_sk = home_team_sk, 6, stage) as stage
    from fx where stage is not null
    union all
    select league_code, season_api_year, away_team_sk, away_team_name,
           if(stage = 5 and is_played and winner_team_sk = away_team_sk, 6, stage)
    from fx where stage is not null
),
per_season as (
    select league_code, season_api_year, team_sk, any_value(team_name) as team_name, max(stage) as stage
    from sides
    group by 1, 2, 3
),
ranked as (
    select league_code, team_sk, any_value(team_name) as team_name, sum(stage) as total,
           max(season_api_year) as latest_season,
           string_agg(cast(stage as string), ' ' order by season_api_year) as by_season
    from per_season
    group by 1, 2
)
select r.*, t.team_country,
       row_number() over (partition by r.league_code order by r.total desc, r.latest_season desc, r.team_name) as pos
from ranked as r
left join `football-data-pipeline-gcp.core.dim_team` as t using (team_sk)
qualify pos <= 10
order by league_code, pos
