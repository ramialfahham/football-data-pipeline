{#
    dim_round — every provider round of every competition-season as its competition declares it:
    the round's name and stage kind (base_apif__fixture_rounds), whether its regulations play extra
    time before a penalty shoot-out, whether a national-team round is played at the teams' home
    grounds, the phase it belongs to, and what
    that phase decides in the round's season (competition_phases: the season's own row, else the
    phase's row for every season): whether its matches count in a team's and in a player's season
    totals, whether it decides the title, the other decisions it makes, and whether its two-legged
    ties use away goals. A round no row of its
    competition names has no phase and no decisions; assert_every_round_is_declared fails on it.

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
    rounds.extra_time_before_shootout,
    rounds.played_at_home_grounds,
    coalesce(
        season_phase.counts_in_team_totals,
        every_season_phase.counts_in_team_totals
    ) as counts_in_team_totals,
    coalesce(
        season_phase.counts_in_player_totals,
        every_season_phase.counts_in_player_totals
    ) as counts_in_player_totals,
    coalesce(
        season_phase.decides_title,
        every_season_phase.decides_title
    ) as decides_title,
    coalesce(
        season_phase.decides_placement,
        every_season_phase.decides_placement
    ) as decides_placement,
    coalesce(
        season_phase.decides_elimination,
        every_season_phase.decides_elimination
    ) as decides_elimination,
    coalesce(
        season_phase.decides_advancement,
        every_season_phase.decides_advancement
    ) as decides_advancement,
    coalesce(
        season_phase.decides_relegation,
        every_season_phase.decides_relegation
    ) as decides_relegation,
    coalesce(
        season_phase.decides_promotion,
        every_season_phase.decides_promotion
    ) as decides_promotion,
    coalesce(
        season_phase.decides_continental_place,
        every_season_phase.decides_continental_place
    ) as decides_continental_place,
    coalesce(
        season_phase.decides_tournament_qualification,
        every_season_phase.decides_tournament_qualification
    ) as decides_tournament_qualification,
    coalesce(
        season_phase.away_goals_rule,
        every_season_phase.away_goals_rule
    ) as away_goals_rule
from import_base_apif__fixture_rounds as rounds
left join import_competition_phases as season_phase
    on
        rounds.league_code = season_phase.league_code
        and rounds.phase = season_phase.phase
        and rounds.season_api_year = season_phase.season_api_year
left join import_competition_phases as every_season_phase
    on
        rounds.league_code = every_season_phase.league_code
        and rounds.phase = every_season_phase.phase
        and every_season_phase.season_api_year is null
