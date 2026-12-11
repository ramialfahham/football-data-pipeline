with fx as (
    select f.league_code, f.home_team_sk, f.away_team_sk, f.winner_team_sk, f.is_played,
           case
               when f.round_name like 'Group%' then 1
               when f.round_name = 'Round of 32' then 2
               when f.round_name = 'Round of 16' then 3
               when f.round_name = 'Quarter-finals' then 4
               when f.round_name in ('Semi-finals', '3rd place', '3rd Place Final') then 5
               when f.round_name = 'Final' then 6
           end as stage,
           f.round_name = 'Final' as is_final
    from `football-data-pipeline-gcp.marts.mart_competition_fixtures` as f
    where (f.league_code = 'WC' and f.season_api_year = 2026)
       or (f.league_code in ('EURO', 'COAM') and f.season_api_year = 2024)
       or (f.league_code in ('AFCON', 'GCUP') and f.season_api_year = 2025)
),
sides as (
    select league_code, home_team_sk as team_sk,
           if(is_final and is_played and winner_team_sk = home_team_sk, 7, stage) as stage
    from fx where stage is not null
    union all
    select league_code, away_team_sk,
           if(is_final and is_played and winner_team_sk = away_team_sk, 7, stage)
    from fx where stage is not null
)
select team_sk,
       max(if(league_code = 'WC', stage, 0)) as wc_stage,
       max(if(league_code != 'WC', stage, 0)) as continental_stage
from sides
group by team_sk
