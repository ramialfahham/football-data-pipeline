{#
  mart_next_matchday — every competition's next matchday: one row per upcoming fixture in the
  round of that competition's earliest fixture not yet started. The Home page's Next matches
  block reads it whole; the export filters nothing and decides nothing (GAP-32 closed here —
  the matchday used to be chosen in the export's own query).

  "Upcoming" is a scheduled status (NS / TBD) AND a date on or after the build day: a fixture
  the provider never advanced past NS but dated in the past is not a next matchday. The build
  is nightly, so the table is correct as of the morning it was built and the export runs after
  it in the same run.

  A postponed match keeps its original round name, so between a round's end and its
  rescheduled straggler the competition's next matchday is that one match. That is the ruled
  definition; the straggler counts and the alternative are on GitLab #143.

  Every competition with an upcoming fixture is present, cups and tournaments alike; nothing is
  capped here, and the page folds rows past the third. league_code discriminates the competition
  and is not a BigQuery partition or cluster key.

  competition_order is the order the competitions are shown in: the day the competition's
  matchday starts, then its region rank (Europe first), then its earliest kick-off, then
  league_code. Soonest first, so a cup playing Tuesday sits above the weekend leagues.

  is_match_that_matters flags, per competition, at most one fixture of the matchday: a match
  between two top teams. A top team stands on a place whose zone (dim_phase_place, for the phase of
  the fixture's round) decides the title or, directly, a continental place; in a continental cup's
  league phase, direct advancement to the next round. Every fixture of the round competes, played
  or not, on table positions as of the build: the better position of the weaker team wins, then
  the lower sum of positions, then the earlier kick-off, then fixture_sk. The flag shows only while
  the chosen fixture is still upcoming, so a round whose chosen match is played has no flag, and
  so does a round with no match between two top teams. A team's position is its rank in the one
  standings section it belongs to that season; a team in several sections (a split season) or in
  none has no position and is no top team. Chosen here, not in the export: which match matters is
  a ranking, and rankings live in the warehouse.

  kickoff_local and kickoff_zone_label are the kick-off on its venue's clock and the label printed
  beside it, as fct_fixture serves them; the page prints both and converts nothing.

  Grain: fixture_sk.
#}

with upcoming as (
    select
        fixture_sk,
        league_code,
        season_api_year,
        round_name,
        kickoff_datetime,
        kickoff_local,
        kickoff_zone_label,
        fixture_date,
        status_short,
        home_team_sk,
        away_team_sk
    from {{ ref('fct_fixture') }}
    where
        status_short in ('NS', 'TBD')
        and fixture_date >= current_date()
),

-- The round of each competition's earliest upcoming fixture; kickoff then fixture_sk break a
-- same-day tie deterministically (the round is the same either way on a normal matchday).
next_round as (
    select
        league_code,
        season_api_year,
        round_name
    from upcoming
    qualify row_number() over (
        partition by league_code
        order by fixture_date asc, kickoff_datetime asc, fixture_sk asc
    ) = 1
),

next_matchday as (
    select
        u.fixture_sk,
        u.league_code,
        u.season_api_year,
        u.round_name,
        u.kickoff_datetime,
        u.kickoff_local,
        u.kickoff_zone_label,
        u.fixture_date,
        u.status_short,
        u.home_team_sk,
        u.away_team_sk
    from upcoming as u
    inner join next_round as n
        on
            u.league_code = n.league_code
            and u.season_api_year = n.season_api_year
            and u.round_name = n.round_name
),

competition_keys as (
    select
        m.league_code,
        min(m.fixture_date) as first_date,
        min(c.region_rank) as region_rank,
        min(m.kickoff_datetime) as first_kickoff
    from next_matchday as m
    left join {{ ref('dim_league') }} as r
        on m.league_code = r.league_code
    left join {{ ref('confederations') }} as c
        on r.confederation = c.confederation
    group by m.league_code
),

competition_order as (
    select
        league_code,
        dense_rank() over (
            order by
                first_date asc,
                region_rank asc nulls last,
                first_kickoff asc nulls last,
                league_code asc
        ) as competition_order
    from competition_keys
),

-- A team's table position, only where it sits in exactly one standings section that season.
positions as (
    select
        league_code,
        season_api_year,
        team_sk,
        standing_rank
    from {{ ref('int_standings__official_rank') }}
    qualify count(*) over (partition by league_code, season_api_year, team_sk) = 1
),

top_places as (
    select
        p.league_code,
        p.season_api_year,
        p.phase,
        p.place
    from {{ ref('dim_phase_place') }} as p
    inner join {{ ref('dim_league') }} as l
        on p.league_code = l.league_code
    where
        not p.via_play_off
        and (
            p.decides_title
            or p.decides_continental_place
            or (l.competition_type = 'continental_cup' and p.decides_advancement)
        )
),

-- Every fixture of the next round, played or not, with both teams' positions where both are top.
top_matches as (
    select
        f.league_code,
        f.fixture_sk,
        f.fixture_date,
        f.kickoff_datetime,
        h.standing_rank as home_rank,
        a.standing_rank as away_rank
    from {{ ref('fct_fixture') }} as f
    inner join next_round as n
        on
            f.league_code = n.league_code
            and f.season_api_year = n.season_api_year
            and f.round_name = n.round_name
    inner join {{ ref('dim_round') }} as r
        on
            f.league_code = r.league_code
            and f.season_api_year = r.season_api_year
            and f.round_name = r.round_name
    inner join positions as h
        on
            f.league_code = h.league_code
            and f.season_api_year = h.season_api_year
            and f.home_team_sk = h.team_sk
    inner join positions as a
        on
            f.league_code = a.league_code
            and f.season_api_year = a.season_api_year
            and f.away_team_sk = a.team_sk
    inner join top_places as th
        on
            r.league_code = th.league_code
            and r.season_api_year = th.season_api_year
            and r.phase = th.phase
            and h.standing_rank = th.place
    inner join top_places as ta
        on
            r.league_code = ta.league_code
            and r.season_api_year = ta.season_api_year
            and r.phase = ta.phase
            and a.standing_rank = ta.place
),

match_that_matters as (
    select
        league_code,
        fixture_sk
    from top_matches
    qualify row_number() over (
        partition by league_code
        order by
            greatest(home_rank, away_rank) asc,
            home_rank + away_rank asc,
            fixture_date asc,
            kickoff_datetime asc,
            fixture_sk asc
    ) = 1
),

round_names as (
    select
        league_code,
        season_api_year,
        round_name,
        round_label_i18n_key,
        round_number,
        round_letter
    from {{ ref('int_round_names') }}
)

select
    m.fixture_sk,
    m.league_code,
    m.season_api_year,
    m.round_name,
    rn.round_label_i18n_key,
    rn.round_number,
    rn.round_letter,
    m.kickoff_datetime,
    m.kickoff_local,
    m.kickoff_zone_label,
    m.fixture_date,
    m.status_short,
    m.home_team_sk,
    m.away_team_sk,
    o.competition_order,
    t.fixture_sk is not null as is_match_that_matters
from next_matchday as m
inner join competition_order as o
    on m.league_code = o.league_code
left join round_names as rn
    on
        m.league_code = rn.league_code
        and m.season_api_year = rn.season_api_year
        and m.round_name = rn.round_name
left join match_that_matters as t
    on m.fixture_sk = t.fixture_sk
