{#
    int_round_names — every distinct round text of a competition-season as its competition
    declares it, from dim_round.

    Grain: (league_code, season_api_year, round_name). assert_every_round_text_resolves fails on a
    round with no name.
#}

select
    league_code,
    season_api_year,
    round_name,
    round_label_i18n_key,
    round_stage_kind,
    round_number,
    round_letter,
    needs_number,
    needs_letter,
    decides_title,
    away_goals_rule
from {{ ref('dim_round') }}
