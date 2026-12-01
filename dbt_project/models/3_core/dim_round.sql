{#
    dim_round — every provider round of every competition-season as its competition declares it:
    the round's name and stage kind (base_apif__fixture_rounds), the phase it belongs to, and what
    that phase decides (competition_phases): whether its matches count in a team's and in a
    player's season totals, and whether it decides the title. A round no row of its competition
    names has no phase and no decisions; assert_every_round_is_declared fails on it.

    Grain: (league_code, season_api_year, round_name).
#}

with import_base_apif__fixture_rounds as (
    select * from {{ ref('base_apif__fixture_rounds') }}
),

import_competition_phases as (
    select * from {{ ref('competition_phases') }}
)

select
    rounds.league_code,
    rounds.season_api_year,
    rounds.round_name,
    rounds.round_label_i18n_key,
    rounds.round_stage_kind,
    rounds.round_number,
    rounds.round_letter,
    rounds.needs_number,
    rounds.needs_letter,
    rounds.phase,
    phases.counts_in_team_totals,
    phases.counts_in_player_totals,
    phases.decides_title
from import_base_apif__fixture_rounds as rounds
left join import_competition_phases as phases
    on
        rounds.league_code = phases.league_code
        and rounds.phase = phases.phase
