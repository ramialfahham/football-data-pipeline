{#
  The finished domestic league seasons: one row per season_sk of a domestic league whose every
  fixture is finished or cancelled. A postponed, suspended, abandoned or unplayed fixture keeps the
  season open. Returns a select, so call it inside a CTE or a subquery.
#}
{% macro completed_domestic_league_seasons() -%}
    select f.season_sk
    from {{ ref('fct_fixture') }} as f
    inner join {{ ref('dim_league') }} as l
        on f.league_code = l.league_code
    where l.competition_type = 'domestic_league'
    group by f.season_sk
    having logical_and(f.is_finished or f.status_short = 'CANC')
{%- endmacro %}
