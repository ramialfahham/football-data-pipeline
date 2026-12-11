with played as (
    select *
    from `football-data-pipeline-gcp.marts.mart_competition_fixtures`
    where league_code like 'WCQ%' and league_code != 'WCQIP' and is_played
      and not regexp_contains(lower(round_name), r'semi|final|play-off')
      and not (league_code = 'WCQAS' and round_name = '1st Round')
),
sides as (
    select home_team_sk as team_sk,
           case when goals_home > goals_away then 3 when goals_home = goals_away then 1 else 0 end as pts
    from played
    union all
    select away_team_sk,
           case when goals_away > goals_home then 3 when goals_away = goals_home then 1 else 0 end
    from played
)
select team_sk, count(*) as matches, round(sum(pts) / count(*), 3) as ppm
from sides
group by team_sk
