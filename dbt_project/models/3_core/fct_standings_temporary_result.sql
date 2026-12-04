{#
  A result a league's official table held for a time and later annulled, such as a match
  awarded by a sports judge and then ordered replayed. Published from the
  standings_temporary_results seed. Grain: (league_code, season_api_year, home_team_sk,
  away_team_sk, from_date).
#}

with import_standings_temporary_results as (
    select * from {{ ref('standings_temporary_results') }}
)

select
    league_code,
    season as season_api_year,
    home_team_id as home_team_sk,
    away_team_id as away_team_sk,
    home_goals as goals_home,
    away_goals as goals_away,
    from_date,
    to_date
from import_standings_temporary_results
