{#
  The points a league took from a team in its official table: a dated deduction, or the halving
  some leagues apply between phases. Published from the standings_points_adjustments seed.
  Grain: (league_code, season_api_year, team_api_id, group_name, effective_date).
#}

with import_standings_points_adjustments as (
    select * from {{ ref('standings_points_adjustments') }}
)

select
    league_code,
    season as season_api_year,
    team_id as team_api_id,
    team_id as team_sk,
    group_name,
    effective_date,
    points_taken,
    rule,
    source_kind
from import_standings_points_adjustments
