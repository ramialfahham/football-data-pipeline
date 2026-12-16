{#
  A player in a finished match: every player of one finished fixture, both sides,
  that the stat lines or the confirmed or researched team sheets name. A match
  that kicked off and was awarded afterwards is one of them; an award not played
  is none. A
  projection of fct_fixture_player_stats and fct_fixture_lineup plus player / team
  identity and the match context (opponent, the team's score, the result) for
  display. Read from the match's side and from the player's side alike. The app
  reads this mart, never core.

  The stat line keeps the keys the export has always read. Its one derived
  value, passes_accuracy_percent, is the catalogue's pass accuracy over the
  player's own match (written by scripts/generate_metric_sql.py), as a whole
  percentage. ball_actions_player is the catalogue's ball actions over the same match. page_tab is
  the Player page tab the match belongs to; is_in_page_window marks a match of the season that tab
  shows, never an awarded one. match_involvement says whether the player played or stayed on the bench, blank when a row
  says neither.

  Many competitions do not provide statistics_players from the API, so a row
  without a stat line (has_stat_line false) is common: its statistics are
  unavailable, never zero, but for what its team sheet and the match events give.

  Grain: (fixture_sk, team_sk, player_sk).
#}

with stats as (
    select
        *,
        true as window_is_complete
    from {{ ref('fct_fixture_player_stats') }}
),

match_rates as (
    select
        fixture_sk,
        team_sk,
        player_sk,
        -- metric sql generated from metric_catalogue.csv by scripts/generate_metric_sql.py; edit the catalogue
        safe_divide(
            if(
                logical_and(window_is_complete and passes_accurate is not null) over w,
                sum(passes_accurate) over w,
                null
            ),
            if(
                logical_and(window_is_complete and passes is not null) over w,
                sum(passes) over w,
                null
            )
        ) as passes_accuracy_player_pct,
        if(
            logical_and(
                window_is_complete
                and (passes + shots + dribbles + tackles + interceptions + blocks + saves) is not null
            ) over w,
            sum(passes + shots + dribbles + tackles + interceptions + blocks + saves) over w,
            null
        ) as ball_actions_player
        -- end of generated metric sql
    from stats
    window w as (partition by fixture_sk, team_sk, player_sk)
),

fixtures as (
    select
        fixture_sk,
        season_sk,
        league_code,
        season_api_year,
        kickoff_datetime,
        round_name,
        home_team_sk,
        away_team_sk,
        goals_home,
        goals_away,
        is_played
    from {{ ref('fct_fixture') }}
    where is_played or award_kind in ('played', 'abandoned')
),

team_sides as (
    select
        fixture_sk,
        team_sk,
        shootout_for,
        shootout_against,
        result_after_shootout
    from {{ ref('fct_fixture_team_stats') }}
),

competition_tabs as (
    select
        leagues.league_code,
        if(leagues.entity_type = 'club', 'club', 'national_team') as page_tab
    from {{ ref('dim_league') }} as leagues
),

page_windows as (
    select
        player_sk,
        season_sk,
        team_sk
    from {{ ref('int_player_page__window_seasons') }}
    where window_type in ('this_season', 'current_competitions')
),

players as (
    select
        player_sk,
        player_name,
        player_photo_url
    from {{ ref('dim_player') }}
),

teams as (
    select
        team_sk,
        team_name,
        team_logo_url
    from {{ ref('dim_team') }}
),

lineups as (
    select
        fixture_sk,
        team_sk,
        player_sk,
        is_starter,
        shirt_number,
        position_code,
        minute_on,
        minute_on_extra,
        minute_off,
        minute_off_extra,
        replaced_player_sk,
        lineup_order
    from {{ ref('fct_fixture_lineup') }}
    where lineup_state in ('confirmed', 'researched')
),

appearances as (
    select
        lineups.minute_on,
        lineups.minute_on_extra,
        lineups.minute_off,
        lineups.minute_off_extra,
        lineups.replaced_player_sk,
        lineups.lineup_order,
        coalesce(stats.fixture_sk, lineups.fixture_sk) as fixture_sk,
        coalesce(stats.team_sk, lineups.team_sk) as team_sk,
        coalesce(stats.player_sk, lineups.player_sk) as player_sk,
        coalesce(not stats.is_from_lineups, false) as has_stat_line,
        coalesce(stats.position_code, lineups.position_code) as position_code,
        coalesce(stats.shirt_number, lineups.shirt_number) as shirt_number,
        if(lineups.player_sk is not null, not lineups.is_starter, stats.is_substitute) as is_substitute,
        if(lineups.player_sk is not null, lineups.is_starter, stats.is_starter) as is_starter
    from stats
    full outer join lineups
        on
            stats.fixture_sk = lineups.fixture_sk
            and stats.player_sk = lineups.player_sk
)

select
    a.fixture_sk,
    a.team_sk,
    a.player_sk,
    f.league_code,
    ct.page_tab,
    f.season_api_year,
    f.kickoff_datetime,
    f.round_name,
    t.team_name,
    t.team_logo_url,
    opp.team_name as opponent_name,
    opp.team_logo_url as opponent_logo_url,
    ts.shootout_for,
    ts.shootout_against,
    ts.result_after_shootout,
    p.player_name,
    p.player_photo_url,
    a.has_stat_line,
    a.position_code,
    a.shirt_number,
    s.minutes as minutes_played,
    s.is_captain,
    a.is_substitute,
    a.is_starter,
    a.minute_on,
    a.minute_on_extra,
    a.minute_off,
    a.minute_off_extra,
    a.replaced_player_sk,
    a.lineup_order,
    s.offsides,
    s.shots as shots_total,
    s.shots_on_target as shots_on,
    s.goals as goals_total,
    s.goals_against,
    s.assists as goals_assists,
    s.saves,
    s.passes as passes_total,
    s.passes_key,
    cast(round(100 * r.passes_accuracy_player_pct) as int64) as passes_accuracy_percent,
    r.ball_actions_player,
    s.tackles as tackles_total,
    s.blocks as tackles_blocks,
    s.interceptions as tackles_interceptions,
    s.duels as duels_total,
    s.duels_won,
    s.dribbles as dribbles_attempts,
    s.dribbles_success,
    s.dribbles_against as dribbles_past,
    s.fouls_against as fouls_drawn,
    s.fouls as fouls_committed,
    s.cards_yellow,
    s.cards_red,
    s.penalties_won as penalty_won,
    s.penalties_committed as penalty_committed,
    s.penalties_scored as penalty_scored,
    s.penalties_missed as penalty_missed,
    s.penalties_saved as penalty_saved,
    f.is_played and pw.player_sk is not null as is_in_page_window,
    a.team_sk = f.home_team_sk as is_home,
    if(a.team_sk = f.home_team_sk, f.away_team_sk, f.home_team_sk) as opponent_team_sk,
    if(a.team_sk = f.home_team_sk, f.goals_home, f.goals_away) as team_goals_for,
    if(a.team_sk = f.home_team_sk, f.goals_away, f.goals_home) as team_goals_against,
    case
        when s.minutes > 0 then 'played'
        when
            not a.is_starter
            and a.minute_on is null
            and not coalesce(s.is_from_lineups and s.minutes is null, false)
            then 'on_bench'
    end as match_involvement,
    case
        when f.goals_home is null or f.goals_away is null then null
        when f.goals_home > f.goals_away then if(a.team_sk = f.home_team_sk, 'W', 'L')
        when f.goals_home < f.goals_away then if(a.team_sk = f.home_team_sk, 'L', 'W')
        else 'D'
    end as result
from appearances as a
inner join fixtures as f
    on a.fixture_sk = f.fixture_sk
left join team_sides as ts
    on a.fixture_sk = ts.fixture_sk and a.team_sk = ts.team_sk
left join competition_tabs as ct
    on f.league_code = ct.league_code
left join page_windows as pw
    on
        a.player_sk = pw.player_sk
        and f.season_sk = pw.season_sk
        and (pw.team_sk is null or a.team_sk = pw.team_sk)
left join stats as s
    on a.fixture_sk = s.fixture_sk and a.team_sk = s.team_sk and a.player_sk = s.player_sk
left join match_rates as r
    on a.fixture_sk = r.fixture_sk and a.team_sk = r.team_sk and a.player_sk = r.player_sk
left join players as p
    on a.player_sk = p.player_sk
left join teams as t
    on a.team_sk = t.team_sk
left join teams as opp
    on if(a.team_sk = f.home_team_sk, f.away_team_sk, f.home_team_sk) = opp.team_sk
