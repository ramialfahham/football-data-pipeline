-- is_match_that_matters is exactly "the match between two top teams of the next round, the better
-- position of the weaker team first, then the lower sum of positions, then the earlier kick-off,
-- flagged only while it is still upcoming": at most one flagged fixture per competition, it is
-- the one the rule picks among every fixture of the round played or not, and none is flagged
-- where that fixture is already played or the round has no match between two top teams. A top
-- team stands, by its rank in its one standings section that season, on a place of the round's
-- phase that decides the title or, directly, a continental place, or direct advancement in a
-- continental cup.
--
-- Recomputed from fct_fixture, dim_round, dim_phase_place and int_standings__official_rank with
-- the mart's own window definition, not from the mart's CTEs, so a rewrite of the mart that flags
-- by a different rule, flags twice, or flags a played match fails here even when the schema tests
-- stay green.
--
-- Returns a row (= fails) per competition where the property does not hold.
{{ config(store_failures = true) }}

with fixtures as (
    select
        fixture_sk,
        league_code,
        season_api_year,
        round_name,
        fixture_date,
        kickoff_datetime,
        status_short,
        home_team_sk,
        away_team_sk
    from {{ ref('fct_fixture') }}
),

next_round as (
    select
        league_code,
        season_api_year,
        round_name
    from fixtures
    where
        status_short in ('NS', 'TBD')
        and fixture_date >= current_date()
    qualify row_number() over (
        partition by league_code
        order by fixture_date asc, kickoff_datetime asc, fixture_sk asc
    ) = 1
),

positions as (
    select
        league_code,
        season_api_year,
        team_sk,
        standing_rank
    from {{ ref('int_standings__official_rank') }}
    qualify count(*) over (partition by league_code, season_api_year, team_sk) = 1
),

top_teams as (
    select
        s.league_code,
        s.season_api_year,
        p.phase,
        s.team_sk,
        s.standing_rank
    from positions as s
    inner join {{ ref('dim_phase_place') }} as p
        on
            s.league_code = p.league_code
            and s.season_api_year = p.season_api_year
            and s.standing_rank = p.place
    inner join {{ ref('dim_league') }} as l
        on s.league_code = l.league_code
    where
        not p.via_play_off
        and (
            p.decides_title
            or p.decides_continental_place
            or (l.competition_type = 'continental_cup' and p.decides_advancement)
        )
),

chosen as (
    select
        f.league_code,
        f.fixture_sk,
        f.status_short in ('NS', 'TBD') and f.fixture_date >= current_date() as is_upcoming
    from fixtures as f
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
    inner join top_teams as h
        on
            f.league_code = h.league_code
            and f.season_api_year = h.season_api_year
            and r.phase = h.phase
            and f.home_team_sk = h.team_sk
    inner join top_teams as a
        on
            f.league_code = a.league_code
            and f.season_api_year = a.season_api_year
            and r.phase = a.phase
            and f.away_team_sk = a.team_sk
    qualify row_number() over (
        partition by f.league_code
        order by
            greatest(h.standing_rank, a.standing_rank) asc,
            h.standing_rank + a.standing_rank asc,
            f.fixture_date asc,
            f.kickoff_datetime asc,
            f.fixture_sk asc
    ) = 1
),

expected as (
    select
        league_code,
        fixture_sk
    from chosen
    where is_upcoming
),

served as (
    select
        league_code,
        countif(is_match_that_matters) as n_flagged,
        max(if(is_match_that_matters, fixture_sk, null)) as flagged_fixture_sk
    from {{ ref('mart_next_matchday') }}
    group by league_code
)

select
    s.league_code,
    s.n_flagged,
    s.flagged_fixture_sk,
    e.fixture_sk as expected_fixture_sk
from served as s
left join expected as e
    on s.league_code = e.league_code
where
    s.n_flagged > 1
    or (e.fixture_sk is null and s.n_flagged != 0)
    or (e.fixture_sk is not null and s.flagged_fixture_sk is distinct from e.fixture_sk)
