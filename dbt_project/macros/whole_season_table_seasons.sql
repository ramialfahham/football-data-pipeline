{#
  The seasons whose provider table counts the whole season: one standings row of the season counts
  at least as many games as the fewest any team-season of the season played. A year of two
  tournaments whose table holds only one of them counts fewer games in every row, so it is not one.

  counts: a relation with team_sk, season_sk and season_games_played, one row per team-season.
  standings: a relation with season_sk and played.
  Returns a select of season_sk, so call it inside a CTE or a subquery.
#}
{% macro whole_season_table_seasons(counts, standings) -%}
    select t.season_sk
    from (
        select
            season_sk,
            max(played) as most_played
        from {{ standings }}
        group by season_sk
    ) as t
    inner join (
        select
            season_sk,
            min(season_games_played) as fewest_games
        from {{ counts }}
        group by season_sk
    ) as o
        on t.season_sk = o.season_sk
    where t.most_played >= o.fewest_games
{%- endmacro %}
