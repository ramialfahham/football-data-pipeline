{#
  The player floors of the ranking_rules doc block (models/docs/metric_rules.md), which grow with the
  matches the player's team has played and stop at the vars. team_matches is the column holding
  those matches (int_player_season__metrics.team_matches_played). A team season with no match
  count (its results disagree with the standings) keeps the var itself.
#}
{% macro player_minutes_floor(team_matches) -%}
    least({{ var('player_min_minutes') }}, 45 * coalesce({{ team_matches }}, {{ var('player_min_minutes') }}))
{%- endmacro %}

{% macro player_attempts_floor(floor_var, team_matches) -%}
    least({{ var(floor_var) }}, coalesce({{ team_matches }}, {{ var(floor_var) }}))
{%- endmacro %}
