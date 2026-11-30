{#
  Real football facts, each with its source in reference_facts, against the marts the site reads.
  - title: the team carries cup_status winners in mart_team_competitions, and no other team of a
    league-season in the seed carries it.
  - table_first, table_last: the team alone holds the lowest or the highest standing_rank of the
    named table in mart_standings.
  - played, wins, draws, losses, goals_for, goals_against, points: the team's row of the named
    table in mart_standings and in mart_team_competitions, and in mart_team_profile where the team
    stands in that table only. The profile's points are the points won on the pitch, so they are
    checked as 3 per seeded win and 1 per seeded draw.
  - top_scorer: the player holds rank 1 of the season goals board in mart_leaderboards, and no
    other player of a league-season in the seed holds it.
  - goals: the player's goals on that board.
  One row per fact a mart shows differently or not at all.
#}
{{ config(store_failures = true, severity = 'error') }}

with facts as (
    select
        league_code,
        season,
        fact,
        subject_id,
        expected_value,
        trim(table_name) as table_name
    from {{ ref('reference_facts') }}
),

record_facts as (
    select * from facts
    where fact in ('played', 'wins', 'draws', 'losses', 'goals_for', 'goals_against', 'points')
),

standings as (
    select
        league_code,
        season_api_year,
        team_sk,
        standing_rank,
        played,
        wins,
        draws,
        losses,
        goals_scored as goals_for,
        goals_conceded as goals_against,
        points,
        trim(group_name) as table_name
    from {{ ref('mart_standings') }}
),

team_competitions as (
    select
        league_code,
        season_api_year,
        team_sk,
        played,
        wins,
        draws,
        losses,
        goals_for,
        goals_against,
        points,
        cup_status,
        trim(standing_group_name) as table_name
    from {{ ref('mart_team_competitions') }}
),

profile as (
    select
        league_code,
        season_api_year,
        team_sk,
        played,
        wins,
        draws,
        losses,
        goals_for,
        goals_against,
        points
    from {{ ref('mart_team_profile') }}
),

goals_board as (
    select
        league_code,
        season_api_year,
        player_sk,
        rank,
        goals_player
    from {{ ref('mart_leaderboards') }}
    where window_type = 'season_to_date' and metric_key = 'goals_player'
),

seeded_seasons as (
    select distinct
        league_code,
        season
    from facts
),

winners as (
    select
        league_code,
        season_api_year,
        team_sk
    from team_competitions
    where cup_status = 'winners'
),

title_mismatches as (
    select
        f.league_code,
        f.season,
        f.fact,
        f.table_name,
        f.subject_id,
        'mart_team_competitions.cup_status' as served_in,
        'winners' as expected_value,
        cast(null as string) as served_value
    from facts as f
    left join winners as w
        on
            f.league_code = w.league_code
            and f.season = w.season_api_year
            and f.subject_id = w.team_sk
    where f.fact = 'title' and w.team_sk is null
    union all
    select
        w.league_code,
        w.season_api_year,
        'title' as fact,
        cast(null as string) as table_name,
        w.team_sk,
        'mart_team_competitions.cup_status' as served_in,
        cast(null as string) as expected_value,
        'winners' as served_value
    from winners as w
    inner join seeded_seasons as s
        on w.league_code = s.league_code and w.season_api_year = s.season
    left join facts as f
        on
            w.league_code = f.league_code
            and w.season_api_year = f.season
            and w.team_sk = f.subject_id
            and f.fact = 'title'
    where f.subject_id is null
),

table_ends as (
    select
        league_code,
        season_api_year,
        table_name,
        min(standing_rank) as first_rank,
        max(standing_rank) as last_rank
    from standings
    group by league_code, season_api_year, table_name
),

end_teams as (
    select
        s.league_code,
        s.season_api_year,
        s.table_name,
        if(s.standing_rank = e.first_rank, 'table_first', 'table_last') as fact,
        string_agg(cast(s.team_sk as string), ',' order by s.team_sk) as team_ids
    from standings as s
    inner join table_ends as e
        on
            s.league_code = e.league_code
            and s.season_api_year = e.season_api_year
            and s.table_name = e.table_name
            and s.standing_rank in (e.first_rank, e.last_rank)
    group by s.league_code, s.season_api_year, s.table_name, fact
),

place_mismatches as (
    select
        f.league_code,
        f.season,
        f.fact,
        f.table_name,
        f.subject_id,
        'mart_standings.standing_rank' as served_in,
        cast(f.subject_id as string) as expected_value,
        e.team_ids as served_value
    from facts as f
    left join end_teams as e
        on
            f.league_code = e.league_code
            and f.season = e.season_api_year
            and f.table_name = e.table_name
            and f.fact = e.fact
    where
        f.fact in ('table_first', 'table_last')
        and e.team_ids is distinct from cast(f.subject_id as string)
),

standing_values as (
    select
        s.league_code,
        s.season_api_year,
        s.table_name,
        s.team_sk,
        v.fact,
        v.served_value
    from standings as s
    cross join
        unnest([
            struct('played' as fact, s.played as served_value),
            struct('wins', s.wins),
            struct('draws', s.draws),
            struct('losses', s.losses),
            struct('goals_for', s.goals_for),
            struct('goals_against', s.goals_against),
            struct('points', s.points)
        ]) as v
),

competition_values as (
    select
        c.league_code,
        c.season_api_year,
        c.table_name,
        c.team_sk,
        v.fact,
        v.served_value
    from team_competitions as c
    cross join
        unnest([
            struct('played' as fact, c.played as served_value),
            struct('wins', c.wins),
            struct('draws', c.draws),
            struct('losses', c.losses),
            struct('goals_for', c.goals_for),
            struct('goals_against', c.goals_against),
            struct('points', c.points)
        ]) as v
),

single_table_teams as (
    select
        league_code,
        season_api_year,
        team_sk,
        min(table_name) as only_table_name
    from standings
    group by league_code, season_api_year, team_sk
    having count(distinct table_name) = 1
),

profile_values as (
    select
        t.league_code,
        t.season_api_year,
        t.only_table_name as table_name,
        p.team_sk,
        v.fact,
        v.served_value
    from single_table_teams as t
    inner join profile as p
        on
            t.league_code = p.league_code
            and t.season_api_year = p.season_api_year
            and t.team_sk = p.team_sk
    cross join
        unnest([
            struct('played' as fact, p.played as served_value),
            struct('wins', p.wins),
            struct('draws', p.draws),
            struct('losses', p.losses),
            struct('goals_for', p.goals_for),
            struct('goals_against', p.goals_against),
            struct('points', p.points)
        ]) as v
),

seeded_points_won as (
    select
        league_code,
        season,
        table_name,
        subject_id,
        3 * sum(if(fact = 'wins', expected_value, 0)) + sum(if(fact = 'draws', expected_value, 0)) as points_won
    from record_facts
    group by league_code, season, table_name, subject_id
    having countif(fact = 'wins') = 1 and countif(fact = 'draws') = 1
),

profile_facts as (
    select
        league_code,
        season,
        fact,
        table_name,
        subject_id,
        expected_value
    from record_facts
    where fact != 'points'
    union all
    select
        league_code,
        season,
        'points' as fact,
        table_name,
        subject_id,
        points_won as expected_value
    from seeded_points_won
),

record_mismatches as (
    select
        f.league_code,
        f.season,
        f.fact,
        f.table_name,
        f.subject_id,
        'mart_standings.' || f.fact as served_in,
        cast(f.expected_value as string) as expected_value,
        cast(v.served_value as string) as served_value
    from record_facts as f
    left join standing_values as v
        on
            f.league_code = v.league_code
            and f.season = v.season_api_year
            and f.table_name = v.table_name
            and f.subject_id = v.team_sk
            and f.fact = v.fact
    where v.served_value is distinct from f.expected_value
    union all
    select
        f.league_code,
        f.season,
        f.fact,
        f.table_name,
        f.subject_id,
        'mart_team_competitions.' || f.fact as served_in,
        cast(f.expected_value as string) as expected_value,
        cast(v.served_value as string) as served_value
    from record_facts as f
    left join competition_values as v
        on
            f.league_code = v.league_code
            and f.season = v.season_api_year
            and f.table_name = v.table_name
            and f.subject_id = v.team_sk
            and f.fact = v.fact
    where v.served_value is distinct from f.expected_value
    union all
    select
        f.league_code,
        f.season,
        f.fact,
        f.table_name,
        f.subject_id,
        'mart_team_profile.' || f.fact as served_in,
        cast(f.expected_value as string) as expected_value,
        cast(v.served_value as string) as served_value
    from profile_facts as f
    inner join single_table_teams as t
        on
            f.league_code = t.league_code
            and f.season = t.season_api_year
            and f.subject_id = t.team_sk
            and f.table_name = t.only_table_name
    left join profile_values as v
        on
            f.league_code = v.league_code
            and f.season = v.season_api_year
            and f.subject_id = v.team_sk
            and f.fact = v.fact
    where v.served_value is distinct from f.expected_value
),

leaders as (
    select
        league_code,
        season_api_year,
        player_sk
    from goals_board
    where rank = 1
),

scorer_seasons as (
    select distinct
        league_code,
        season
    from facts
    where fact = 'top_scorer'
),

scorer_mismatches as (
    select
        f.league_code,
        f.season,
        f.fact,
        f.table_name,
        f.subject_id,
        'mart_leaderboards.rank' as served_in,
        '1' as expected_value,
        cast(null as string) as served_value
    from facts as f
    left join leaders as l
        on
            f.league_code = l.league_code
            and f.season = l.season_api_year
            and f.subject_id = l.player_sk
    where f.fact = 'top_scorer' and l.player_sk is null
    union all
    select
        l.league_code,
        l.season_api_year,
        'top_scorer' as fact,
        cast(null as string) as table_name,
        l.player_sk,
        'mart_leaderboards.rank' as served_in,
        cast(null as string) as expected_value,
        '1' as served_value
    from leaders as l
    inner join scorer_seasons as s
        on l.league_code = s.league_code and l.season_api_year = s.season
    left join facts as f
        on
            l.league_code = f.league_code
            and l.season_api_year = f.season
            and l.player_sk = f.subject_id
            and f.fact = 'top_scorer'
    where f.subject_id is null
    union all
    select
        f.league_code,
        f.season,
        f.fact,
        f.table_name,
        f.subject_id,
        'mart_leaderboards.goals_player' as served_in,
        cast(f.expected_value as string) as expected_value,
        cast(b.goals_player as string) as served_value
    from facts as f
    left join goals_board as b
        on
            f.league_code = b.league_code
            and f.season = b.season_api_year
            and f.subject_id = b.player_sk
    where f.fact = 'goals' and b.goals_player is distinct from f.expected_value
)

select * from title_mismatches
union all
select * from place_mismatches
union all
select * from record_mismatches
union all
select * from scorer_mismatches
