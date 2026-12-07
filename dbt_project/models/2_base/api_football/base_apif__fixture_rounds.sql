{#
    base_apif__fixture_rounds — every distinct round text of a competition-season named by its own
    competition.

    The lower-cased text takes the competition's round_names pattern that matches it: the
    competition-season's own row first, then the competition's row for every season, each by
    lowest priority. The row gives the copy key the page names the round by, its number and group
    letter read from the text with the row's own expressions, its stage kind (a round played for a
    table, a final, a placement match, a best-of-three series, or another round of ties), the
    phase of the competition the round belongs to, whether its regulations play extra time
    before a penalty shoot-out, and whether a national-team round is played at the teams' home
    grounds. A text no row of its competition matches has no phase.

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
        names.phase,
        names.extra_time_before_shootout,
        names.played_at_home_grounds
    from fixture_rounds as rounds
    inner join import_round_names as names
        on
            regexp_contains(lower(trim(rounds.round_name)), names.pattern)
            and rounds.league_code = names.league_code
            and (names.season_api_year is null or rounds.season_api_year = names.season_api_year)
    qualify row_number() over (
        partition by rounds.league_code, rounds.season_api_year, rounds.round_name
        order by names.season_api_year is null, names.priority
    ) = 1
)

select
    rounds.league_code,
    rounds.season_api_year,
    rounds.round_name,
    matched.label_i18n_key as round_label_i18n_key,
    matched.stage_kind as round_stage_kind,
    matched.phase,
    matched.extra_time_before_shootout,
    matched.played_at_home_grounds,
    safe_cast(regexp_extract(lower(trim(rounds.round_name)), matched.n_regex) as int64) as round_number,
    upper(regexp_extract(lower(trim(rounds.round_name)), matched.g_regex)) as round_letter,
    matched.n_regex is not null as needs_number,
    matched.g_regex is not null as needs_letter
from fixture_rounds as rounds
left join matched
    on
        rounds.league_code = matched.league_code
        and rounds.season_api_year = matched.season_api_year
        and rounds.round_name = matched.round_name
