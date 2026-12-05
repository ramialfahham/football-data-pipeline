{#
  The team-seasons whose results disagree with the provider's standings. One row per team-season and
  reason, four reasons:
    counts_differ - a standings row that counts the same games as our season (its played equals our
        games played) carries other wins, draws, losses, goals or goals against, or other points
        than ours plus the points the league took, declared in fct_standings_points_adjustment. In a
        finished season where no single row counts our games, the sum of the team-season's rows is
        compared the same way: a year of two tournaments, such as Apertura and Clausura, has a
        table for each. The results and goals also agree when the table counts a league-round
        shoot-out as a win by one goal for its winner (shootouts), as some providers' tables do;
    games_short - our games played are fewer than the most any standings row of the team-season
        counts. The maximum is used because one team-season can hold several standings rows (a
        group table and a play-off table) that count different numbers of games, and any one of
        them says the team played that many;
    games_ahead - in a finished season whose table counts the whole season
        (whole_season_table_seasons), our games played exceed every standings row of the
        team-season and differ from their sum, so no table holds all our games;
    not_in_table - in a finished season whose table counts the whole season, the team-season has
        no standings row.
  A finished season whose table counts only part of it is compared only where a row or the sum
  counts our games; assert_team_season_table_counts_part_of_season lists the rest.
  In a season still running, a standings row that counts other games, a snapshot older than our last
  match or a section that counts other games, is not compared: ours being ahead of it is the normal
  state.

  counts: a relation with team_sk, season_sk, season_games_played, wins, draws, losses, goals,
      goals_against and points_won, one row per team-season.
  standings: a relation with team_sk, season_sk, league_code, season_api_year, team_api_id,
      group_name, played, wins, draws, losses, goals_scored, goals_conceded and points.
  adjustments: a relation with league_code, season_api_year, team_api_id, group_name and
      points_taken.
  completed: a relation with the season_sk of every finished season the last two reasons and the
      sum apply to; by default the finished domestic league seasons (completed_domestic_league_seasons).
  shootouts: a relation with team_sk, season_sk, shootouts and shootout_wins, the league-round
      shoot-outs of each team-season; by default counted from int_legs__team_match.
  Returns a select, so call it inside a CTE or a subquery.
#}
{% macro team_seasons_off_standings(counts, standings, adjustments, completed=none, shootouts=none) -%}
    {%- set completed = completed or 'off_completed' -%}
    {%- set shootouts = shootouts or 'off_shootouts' -%}
    with off_completed as (
        {{ completed_domestic_league_seasons() }}
    ),

    off_shootouts as (
        select
            team_sk,
            season_sk,
            countif(is_table_shootout) as shootouts,
            countif(is_table_shootout_win) as shootout_wins
        from {{ ref('int_legs__team_match') }}
        where counts_in_season
        group by team_sk, season_sk
    ),

    off_adjusted as (
        select
            league_code,
            season_api_year,
            team_api_id,
            trim(group_name) as group_name,
            sum(points_taken) as points_taken
        from {{ adjustments }}
        group by league_code, season_api_year, team_api_id, trim(group_name)
    ),

    off_rows as (
        select
            t.team_sk,
            t.season_sk,
            t.played,
            t.wins,
            t.draws,
            t.losses,
            t.goals_scored,
            t.goals_conceded,
            t.points + coalesce(a.points_taken, 0) as points
        from {{ standings }} as t
        left join off_adjusted as a
            on
                t.league_code = a.league_code
                and t.season_api_year = a.season_api_year
                and t.team_api_id = a.team_api_id
                and trim(t.group_name) = a.group_name
    ),

    off_summed as (
        select
            team_sk,
            season_sk,
            max(played) as most_played,
            sum(played) as played,
            sum(wins) as wins,
            sum(draws) as draws,
            sum(losses) as losses,
            sum(goals_scored) as goals_scored,
            sum(goals_conceded) as goals_conceded,
            sum(points) as points
        from off_rows
        group by team_sk, season_sk
    ),

    off_whole_season as (
        {{ whole_season_table_seasons(counts, 'off_rows') }}
    ),

    off_compared as (
        select
            o.team_sk,
            o.season_sk,
            o.season_games_played,
            o.wins,
            o.draws,
            o.losses,
            o.goals,
            o.goals_against,
            o.points_won,
            r.played,
            r.wins as table_wins,
            r.draws as table_draws,
            r.losses as table_losses,
            r.goals_scored,
            r.goals_conceded,
            r.points
        from {{ counts }} as o
        inner join off_rows as r
            on
                o.team_sk = r.team_sk
                and o.season_sk = r.season_sk
                and o.season_games_played = r.played
        union all
        select
            o.team_sk,
            o.season_sk,
            o.season_games_played,
            o.wins,
            o.draws,
            o.losses,
            o.goals,
            o.goals_against,
            o.points_won,
            s.played,
            s.wins,
            s.draws,
            s.losses,
            s.goals_scored,
            s.goals_conceded,
            s.points
        from {{ counts }} as o
        inner join off_summed as s
            on
                o.team_sk = s.team_sk
                and o.season_sk = s.season_sk
                and o.season_games_played = s.played
                and o.season_games_played > s.most_played
        inner join {{ completed }} as c
            on o.season_sk = c.season_sk
    ),

    off_same_games as (
        select distinct
            x.team_sk,
            x.season_sk,
            'counts_differ' as reason
        from off_compared as x
        left join {{ shootouts }} as so
            on x.team_sk = so.team_sk and x.season_sk = so.season_sk
        where
            (
                (
                    x.wins is distinct from x.table_wins
                    or x.draws is distinct from x.table_draws
                    or x.losses is distinct from x.table_losses
                    or x.goals is distinct from x.goals_scored
                    or x.goals_against is distinct from x.goals_conceded
                )
                and (
                    x.wins + coalesce(so.shootout_wins, 0) is distinct from x.table_wins
                    or x.draws - coalesce(so.shootouts, 0) is distinct from x.table_draws
                    or x.losses + coalesce(so.shootouts, 0) - coalesce(so.shootout_wins, 0)
                    is distinct from x.table_losses
                    or x.goals + coalesce(so.shootout_wins, 0) is distinct from x.goals_scored
                    or x.goals_against + coalesce(so.shootouts, 0) - coalesce(so.shootout_wins, 0)
                    is distinct from x.goals_conceded
                )
            )
            or x.points_won is distinct from x.points
    ),

    off_short as (
        select
            o.team_sk,
            o.season_sk,
            'games_short' as reason
        from {{ counts }} as o
        inner join off_summed as s
            on o.team_sk = s.team_sk and o.season_sk = s.season_sk
        where s.most_played is not null and o.season_games_played < s.most_played
    ),

    off_ahead as (
        select
            o.team_sk,
            o.season_sk,
            'games_ahead' as reason
        from {{ counts }} as o
        inner join off_summed as s
            on o.team_sk = s.team_sk and o.season_sk = s.season_sk
        inner join {{ completed }} as c
            on o.season_sk = c.season_sk
        inner join off_whole_season as w
            on o.season_sk = w.season_sk
        where o.season_games_played > s.most_played and o.season_games_played != s.played
    ),

    off_missing as (
        select
            o.team_sk,
            o.season_sk,
            'not_in_table' as reason
        from {{ counts }} as o
        inner join {{ completed }} as c
            on o.season_sk = c.season_sk
        inner join off_whole_season as w
            on o.season_sk = w.season_sk
        left join off_summed as s
            on o.team_sk = s.team_sk and o.season_sk = s.season_sk
        where s.team_sk is null
    )

    select * from off_same_games
    union all
    select * from off_short
    union all
    select * from off_ahead
    union all
    select * from off_missing
{%- endmacro %}
