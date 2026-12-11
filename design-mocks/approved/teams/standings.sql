with latest as (
    select league_code, max(season_api_year) as season_api_year
    from `football-data-pipeline-gcp.marts.mart_standings`
    where competition_type = 'domestic_league'
    group by league_code
)
select s.league_code, s.team_sk, min(s.standing_rank) as standing_rank
from `football-data-pipeline-gcp.marts.mart_standings` as s
join latest using (league_code, season_api_year)
where s.competition_type = 'domestic_league'
group by 1, 2
