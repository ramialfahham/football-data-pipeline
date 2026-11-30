{#
  The team-seasons of a finished domestic league season whose provider table counts only part of
  the season (not in whole_season_table_seasons), and that no standings row and no sum of rows can
  be compared with: the team-season has no row, or our games exceed every row and differ from their
  sum. Such a year holds two tournaments and the table holds one. Nothing is withheld; the list
  says which seasons the final-table check cannot reach.

  One row per team-season: league, season, team, our games, the most games a row counts, and the
  games of all its rows.
#}
{{ config(store_failures = true, severity = 'warn') }}

with leg_counts as (
    {{ team_season_counts_from_legs(ref('int_legs__team_match')) }}
),

completed as (
    {{ completed_domestic_league_seasons() }}
),

whole as (
    {{ whole_season_table_seasons('leg_counts', ref('fct_standings')) }}
),

seasons as (
    select distinct
        season_sk,
        league_code,
        season_api_year
    from {{ ref('fct_standings') }}
),

team_rows as (
    select
        team_sk,
        season_sk,
        max(played) as most_played,
        sum(played) as all_played
    from {{ ref('fct_standings') }}
    group by team_sk, season_sk
)

select
    s.league_code,
    s.season_api_year,
    o.team_sk,
    o.season_games_played,
    r.most_played,
    r.all_played
from leg_counts as o
inner join completed as c
    on o.season_sk = c.season_sk
inner join seasons as s
    on o.season_sk = s.season_sk
left join whole as w
    on o.season_sk = w.season_sk
left join team_rows as r
    on o.team_sk = r.team_sk and o.season_sk = r.season_sk
where
    w.season_sk is null
    and (
        r.team_sk is null
        or (o.season_games_played > r.most_played and o.season_games_played != r.all_played)
    )
