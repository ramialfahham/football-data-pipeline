{#
    dim_phase_place — what each final place of a phase's table leads to in a season
    (competition_phase_places): the title, a continental place, advancement to a later stage,
    promotion, relegation or a tournament place, and whether the place gets it directly or through
    a play-off. A row holds only for the season its source names; a season without rows has no
    places here, and a place with no outcome has no row. Joins dim_round on
    (league_code, season_api_year, phase) and dim_competition_season on (league_code, season_api_year).

    Grain: (league_code, season_api_year, phase, place).
#}

with import_competition_phase_places as (
    select * from {{ ref('competition_phase_places') }}
)

select
    league_code,
    season_api_year,
    phase,
    place,
    decides_title,
    decides_continental_place,
    decides_advancement,
    decides_promotion,
    decides_relegation,
    decides_tournament_qualification,
    via_play_off,
    target_competition,
    target_stage
from import_competition_phase_places
