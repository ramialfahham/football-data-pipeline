-- Every competition-season whose standings hold a league table, or a continental cup's league
-- phase played in regional tables, has the places of that table in dim_phase_place for that season.
--
-- Returns a row (= fails) per competition-season without any.
{{ config(store_failures = true) }}

with sections as (
    select
        k.league_code,
        k.season_api_year,
        k.table_kind,
        l.competition_type
    from {{ ref('int_standings__section_kinds') }} as k
    inner join {{ ref('dim_league') }} as l
        on k.league_code = l.league_code
),

tables as (
    select distinct
        league_code,
        season_api_year
    from sections
    where
        table_kind = 'league'
        or (table_kind = 'conference' and competition_type = 'continental_cup')
),

placed as (
    select distinct
        league_code,
        season_api_year
    from {{ ref('dim_phase_place') }}
)

select
    t.league_code,
    t.season_api_year
from tables as t
left join placed as p
    on
        t.league_code = p.league_code
        and t.season_api_year = p.season_api_year
where p.league_code is null
