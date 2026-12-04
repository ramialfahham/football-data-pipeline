{#
  Every knockout tie seen from each of its two teams: the fixtures of one round of ties (a
  knockout round, a final or a third-place match by int_round_names' round_stage_kind) between
  the same two teams, one leg or two, or the games of a series. Once every leg
  is played, the tie goes to the team with more goals over its legs; a level tie goes to the
  winner of its last leg when that leg was decided by a shoot-out or awarded, else, for a tie of
  two legs, one at each team's ground, in a phase whose competition used away goals that season
  (int_round_names' away_goals_rule), to the team with more goals in its away leg. A level tie
  without either stays undecided (won NULL): an FA Cup draw is decided by its replay, which is a
  round of its own. A tie with a leg still to play is undecided too, and so is one with a leg whose result is
  withheld: a leg is played only with both its goals. A best-of-three series (round_stage_kind
  series) goes instead to the first team to win two of its games, a drawn game going to its
  shoot-out winner; a game left unplayed once the series is won does not hold it open.
  Grain: (league_code, season_api_year, round_name, team_sk, opponent_team_sk).
#}

with rounds as (
    select
        league_code,
        season_api_year,
        round_name,
        round_stage_kind,
        away_goals_rule
    from {{ ref('int_round_names') }}
    where round_stage_kind in ('knockout', 'final', 'placement', 'series')
),

fixtures as (
    select
        f.fixture_sk,
        f.league_code,
        f.season_api_year,
        f.round_name,
        r.round_stage_kind,
        r.away_goals_rule,
        f.home_team_sk,
        f.away_team_sk,
        f.goals_home,
        f.goals_away,
        f.is_shootout,
        f.is_awarded_result,
        f.winner_team_sk,
        f.kickoff_datetime,
        f.is_finished
        and f.goals_home is not null
        and f.goals_away is not null as is_played
    from {{ ref('fct_fixture') }} as f
    inner join rounds as r
        on
            f.league_code = r.league_code
            and f.season_api_year = r.season_api_year
            and f.round_name = r.round_name
    where f.home_team_sk is not null and f.away_team_sk is not null
),

sides as (
    select
        fixture_sk,
        league_code,
        season_api_year,
        round_name,
        round_stage_kind,
        home_team_sk as team_sk,
        away_team_sk as opponent_team_sk,
        if(is_played, goals_home, null) as goals_for,
        if(is_played, goals_away, null) as goals_against,
        if(is_played, 0, null) as away_goals_for,
        if(is_played, goals_away, null) as away_goals_against,
        true as is_home,
        away_goals_rule,
        is_shootout,
        is_awarded_result,
        winner_team_sk,
        kickoff_datetime,
        is_played
    from fixtures
    union all
    select
        fixture_sk,
        league_code,
        season_api_year,
        round_name,
        round_stage_kind,
        away_team_sk as team_sk,
        home_team_sk as opponent_team_sk,
        if(is_played, goals_away, null) as goals_for,
        if(is_played, goals_home, null) as goals_against,
        if(is_played, goals_away, null) as away_goals_for,
        if(is_played, 0, null) as away_goals_against,
        false as is_home,
        away_goals_rule,
        is_shootout,
        is_awarded_result,
        winner_team_sk,
        kickoff_datetime,
        is_played
    from fixtures
),

ties as (
    select
        league_code,
        season_api_year,
        round_name,
        team_sk,
        opponent_team_sk,
        count(*) as legs,
        countif(is_played) as legs_played,
        sum(goals_for) as goals_for,
        sum(goals_against) as goals_against,
        sum(away_goals_for) as away_goals_for,
        sum(away_goals_against) as away_goals_against,
        countif(is_home) as home_legs,
        logical_or(away_goals_rule) as away_goals_rule,
        countif(is_played and winner_team_sk = team_sk) as games_won,
        countif(is_played and winner_team_sk = opponent_team_sk) as games_lost,
        max(round_stage_kind) as round_stage_kind,
        array_agg(
            if(is_played, struct(fixture_sk, is_shootout, is_awarded_result, winner_team_sk, kickoff_datetime), null)
            ignore nulls order by kickoff_datetime desc, fixture_sk desc limit 1
        )[safe_offset(0)] as last_played_leg,
        max(kickoff_datetime) as last_kickoff_datetime
    from sides
    group by league_code, season_api_year, round_name, team_sk, opponent_team_sk
)

select
    league_code,
    season_api_year,
    round_name,
    team_sk,
    opponent_team_sk,
    legs,
    legs_played,
    goals_for,
    goals_against,
    last_played_leg.fixture_sk as last_played_fixture_sk,
    last_kickoff_datetime,
    case
        when round_stage_kind = 'series' then if(greatest(games_won, games_lost) >= 2, 'games', null)
        when legs_played < legs then null
        when goals_for != goals_against then 'goals'
        when
            (last_played_leg.is_shootout or last_played_leg.is_awarded_result)
            and last_played_leg.winner_team_sk is not null
            then if(last_played_leg.is_shootout, 'shootout', 'award')
        when
            away_goals_rule and legs = 2 and home_legs = 1
            and away_goals_for != away_goals_against
            then 'away_goals'
    end as decided_by,
    case
        when round_stage_kind = 'series'
            then if(greatest(games_won, games_lost) >= 2, games_won >= 2, null)
        when legs_played < legs then null
        when goals_for != goals_against then goals_for > goals_against
        when
            (last_played_leg.is_shootout or last_played_leg.is_awarded_result)
            and last_played_leg.winner_team_sk is not null
            then last_played_leg.winner_team_sk = team_sk
        when
            away_goals_rule and legs = 2 and home_legs = 1
            and away_goals_for != away_goals_against
            then away_goals_for > away_goals_against
    end as won
from ties
