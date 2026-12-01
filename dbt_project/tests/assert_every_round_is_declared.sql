-- Every round of every fixture, in every competition and season, scheduled or played, is declared
-- by its own competition: a round_names row of the competition names it and gives its phase, and
-- competition_phases declares that phase. An undeclared round would count in no season total and
-- crown no one, so it fails the build until it is declared. One row per round.
{{ config(store_failures = true, severity = 'error') }}

select
    league_code,
    season_api_year,
    round_name,
    phase
from {{ ref('dim_round') }}
where
    phase is null
    or counts_in_team_totals is null
    or counts_in_player_totals is null
    or decides_title is null
