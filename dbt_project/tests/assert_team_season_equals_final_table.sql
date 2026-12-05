{#
  In a finished domestic league season whose table counts the whole season
  (whole_season_table_seasons), every team-season we show equals the final table. Its games, wins, draws, losses and points equal one standings row of the team-season, or the
  sum of its rows when the season holds a table per tournament (Apertura and Clausura). A table
  that counts a league-round shoot-out as a win and a loss agrees in that form too. Points are
  the table's plus the points the league took (standings_points_adjustments). A team-season that is
  withheld (counts_withheld) shows nothing and is not compared, nor is a team-season none of whose
  matches counts in the season (counts_in_season). Every team of the table also has a
  team-season. Read from the model's shown values and fct_standings directly, never from the
  withhold flag's own comparison.

  Returns one row per shown team-season that equals no table, and one per table team without a
  team-season.
#}
{{ config(store_failures = true, severity = 'error') }}

with leg_counts as (
    {{ team_season_counts_from_legs(ref('int_legs__team_match')) }}
),

completed as (
    (
        {{ completed_domestic_league_seasons() }}
    )
    intersect distinct
    (
        {{ whole_season_table_seasons('leg_counts', ref('fct_standings')) }}
    )
),

adjustments as (
    select
        league_code,
        season_api_year,
        team_api_id,
        trim(group_name) as group_name,
        sum(points_taken) as points_taken
    from {{ ref('fct_standings_points_adjustment') }}
    group by league_code, season_api_year, team_api_id, trim(group_name)
),

table_rows as (
    select
        s.team_sk,
        s.season_sk,
        s.played,
        s.wins,
        s.draws,
        s.losses,
        s.points + coalesce(a.points_taken, 0) as points
    from {{ ref('fct_standings') }} as s
    inner join completed as c
        on s.season_sk = c.season_sk
    left join adjustments as a
        on
            s.league_code = a.league_code
            and s.season_api_year = a.season_api_year
            and s.team_api_id = a.team_api_id
            and trim(s.group_name) = a.group_name
),

tables as (
    select * from table_rows
    union all
    select
        team_sk,
        season_sk,
        sum(played),
        sum(wins),
        sum(draws),
        sum(losses),
        sum(points)
    from table_rows
    group by team_sk, season_sk
),

shootouts as (
    select
        team_sk,
        season_sk,
        countif(is_table_shootout) as shootouts,
        countif(is_table_shootout_win) as shootout_wins
    from {{ ref('int_legs__team_match') }}
    where counts_in_season
    group by team_sk, season_sk
),

shown as (
    select
        m.team_sk,
        m.season_sk,
        m.season_games_played,
        m.wins_sum_season,
        m.draws_sum_season,
        m.losses_sum_season,
        m.points_won
    from {{ ref('int_team_season__metrics') }} as m
    inner join (select distinct season_sk from table_rows) as w
        on m.season_sk = w.season_sk
    inner join (
        select distinct
            team_sk,
            season_sk
        from {{ ref('int_legs__team_match') }}
        where counts_in_season
    ) as c
        on m.team_sk = c.team_sk and m.season_sk = c.season_sk
    where not m.counts_withheld
),

unequal as (
    select
        sh.team_sk,
        sh.season_sk,
        'shown_counts_equal_no_table' as failure,
        sh.season_games_played,
        sh.wins_sum_season,
        sh.draws_sum_season,
        sh.losses_sum_season,
        sh.points_won
    from shown as sh
    left join shootouts as so
        on sh.team_sk = so.team_sk and sh.season_sk = so.season_sk
    left join tables as t
        on
            sh.team_sk = t.team_sk
            and sh.season_sk = t.season_sk
            and sh.season_games_played = t.played
            and (
                (
                    sh.wins_sum_season = t.wins
                    and sh.draws_sum_season = t.draws
                    and sh.losses_sum_season = t.losses
                )
                or (
                    sh.wins_sum_season + coalesce(so.shootout_wins, 0) = t.wins
                    and sh.draws_sum_season - coalesce(so.shootouts, 0) = t.draws
                    and sh.losses_sum_season + coalesce(so.shootouts, 0) - coalesce(so.shootout_wins, 0) = t.losses
                )
            )
            and sh.points_won = t.points
    where t.team_sk is null
),

missing as (
    select distinct
        t.team_sk,
        t.season_sk,
        'table_team_without_team_season' as failure,
        cast(null as int64) as season_games_played,
        cast(null as int64) as wins_sum_season,
        cast(null as int64) as draws_sum_season,
        cast(null as int64) as losses_sum_season,
        cast(null as int64) as points_won
    from table_rows as t
    left join {{ ref('int_team_season__metrics') }} as m
        on t.team_sk = m.team_sk and t.season_sk = m.season_sk
    where m.team_sk is null
)

select * from unequal
union all
select * from missing
