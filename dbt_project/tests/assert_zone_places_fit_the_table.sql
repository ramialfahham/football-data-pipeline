-- No phase place lies below the bottom of the league-season's largest table.
--
-- Returns a row (= fails) per league-season and phase whose lowest place exceeds its table size.
{{ config(store_failures = true) }}

with section_sizes as (
    select
        league_code,
        season_api_year,
        group_name,
        count(distinct team_sk) as teams
    from {{ ref('fct_standings') }}
    group by league_code, season_api_year, group_name
),

table_sizes as (
    select
        k.league_code,
        k.season_api_year,
        max(s.teams) as teams
    from {{ ref('int_standings__section_kinds') }} as k
    inner join section_sizes as s
        on
            k.league_code = s.league_code
            and k.season_api_year = s.season_api_year
            and k.group_name = s.group_name
    where k.table_kind != 'ranking'
    group by k.league_code, k.season_api_year
),

lowest_places as (
    select
        league_code,
        season_api_year,
        phase,
        max(place) as lowest_place
    from {{ ref('dim_phase_place') }}
    group by league_code, season_api_year, phase
)

select
    p.league_code,
    p.season_api_year,
    p.phase,
    p.lowest_place,
    t.teams
from lowest_places as p
inner join table_sizes as t
    on
        p.league_code = t.league_code
        and p.season_api_year = t.season_api_year
where p.lowest_place > t.teams
