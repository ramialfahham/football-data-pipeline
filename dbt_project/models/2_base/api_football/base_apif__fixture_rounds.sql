{#
    base_apif__fixture_rounds — every distinct round text of a competition-season named the way the
    competition names it.

    The lower-cased text takes the round_names pattern that matches it: the competition-season's
    own row first (a cup whose early rounds change with each season's format), then the
    competition's own (Veikkausliiga's Mestaruussarja, the Premier League's Matchweek), then the
    general one, each by lowest priority. The row gives the copy key the page names the round by;
    its number and group letter are read from the text with the row's own expressions, and its
    stage kind says whether the round is played for a table, is a final, a third-place match, or
    another round of knockout ties.

    Grain: (league_code, season_api_year, round_name).
#}

with fixture_rounds as (
    select distinct
        league_code,
        season as season_api_year,
        round_name
    from {{ ref('base_apif__fixtures_next') }}
    where round_name is not null
),

import_round_names as (
    select * from {{ ref('round_names') }}
),

matched as (
    select
        rounds.league_code,
        rounds.season_api_year,
        rounds.round_name,
        names.label_i18n_key,
        names.n_regex,
        names.g_regex,
        names.stage_kind,
        names.counts_in_team_totals,
        names.counts_in_player_totals,
        names.league_code is not null as is_named_by_competition
    from fixture_rounds as rounds
    inner join import_round_names as names
        on
            regexp_contains(lower(trim(rounds.round_name)), names.pattern)
            and (names.league_code is null or rounds.league_code = names.league_code)
            and (names.season_api_year is null or rounds.season_api_year = names.season_api_year)
    qualify row_number() over (
        partition by rounds.league_code, rounds.season_api_year, rounds.round_name
        order by names.season_api_year is null, names.league_code is null, names.priority
    ) = 1
)

select
    rounds.league_code,
    rounds.season_api_year,
    rounds.round_name,
    matched.label_i18n_key as round_label_i18n_key,
    matched.stage_kind as round_stage_kind,
    safe_cast(regexp_extract(lower(trim(rounds.round_name)), matched.n_regex) as int64) as round_number,
    upper(regexp_extract(lower(trim(rounds.round_name)), matched.g_regex)) as round_letter,
    matched.n_regex is not null as needs_number,
    matched.g_regex is not null as needs_letter,
    coalesce(matched.is_named_by_competition, false) as is_named_by_competition,
    coalesce(matched.counts_in_team_totals, false) as counts_in_team_totals,
    coalesce(matched.counts_in_player_totals, false) as counts_in_player_totals
from fixture_rounds as rounds
left join matched
    on
        rounds.league_code = matched.league_code
        and rounds.season_api_year = matched.season_api_year
        and rounds.round_name = matched.round_name
