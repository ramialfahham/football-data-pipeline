with src as (
    select *
    from {{ ref('stg_apif__fixtures_next') }}
    where fixture_id is not null
),

latest as (
    select *
    from src
    qualify row_number() over (
        partition by fixture_id
        order by raw_ingested_at desc
    ) = 1
),

-- A team id two clubs share, corrected inside the one fixture named, and a club's duplicate id,
-- replaced everywhere, from seeds/fixture_team_id_overrides.csv. The match feeds read their
-- participants from here.
fixture_overrides as (
    select
        cast(fixture_id as int64) as fixture_id,
        cast(wrong_team_api_id as int64) as wrong_team_api_id,
        cast(correct_team_api_id as int64) as correct_team_api_id
    from {{ ref('fixture_team_id_overrides') }}
    where mode = 'reattribute_in_fixture'
),

corrected as (
    select
        latest.* except (home_team_id, away_team_id, shootout_home, shootout_away),
        coalesce(home_override.correct_team_api_id, {{ team_id_override('latest.home_team_id') }}) as home_team_id,
        coalesce(away_override.correct_team_api_id, {{ team_id_override('latest.away_team_id') }}) as away_team_id,
        -- A shoot-out score exists only once a shoot-out is under way or decided; the provider can
        -- send one on a match that never reached it.
        if(latest.status_short in ('P', 'PEN'), latest.shootout_home, null) as shootout_home,
        if(latest.status_short in ('P', 'PEN'), latest.shootout_away, null) as shootout_away
    from latest
    left join fixture_overrides as home_override
        on
            latest.fixture_id = home_override.fixture_id
            and latest.home_team_id = home_override.wrong_team_api_id
    left join fixture_overrides as away_override
        on
            latest.fixture_id = away_override.fixture_id
            and latest.away_team_id = away_override.wrong_team_api_id
),

-- The league's official result where the provider's differs, from seeds/fixture_result_corrections.csv.
result_corrections as (
    select * from {{ ref('fixture_result_corrections') }}
),

-- The organiser's round where the provider files a fixture under another round's name, from
-- seeds/fixture_round_corrections.csv.
round_corrections as (
    select * from {{ ref('fixture_round_corrections') }}
),

cleaned as (
    select
        f.league_code,
        f.fixture_id,
        f.league_api_id,
        f.season,
        f.fixture_date,
        f.kickoff_datetime,
        f.kickoff_timezone,
        f.status_elapsed,
        f.round_name as provider_round_name,
        r.source as round_correction_source,
        f.home_team_id,
        f.away_team_id,
        c.awarded_to_team_id,
        c.award_kind,
        c.on_pitch_home,
        c.on_pitch_away,
        f.goals_home as provider_goals_home,
        f.goals_away as provider_goals_away,
        f.shootout_home as provider_shootout_home,
        f.shootout_away as provider_shootout_away,
        f.halftime_home,
        f.halftime_away,
        f.fulltime_home,
        f.fulltime_away,
        f.extratime_home,
        f.extratime_away,
        f.status_short as provider_status_short,
        c.source as result_correction_source,
        f.venue_id,
        f.venue_name,
        f.venue_city,
        f.raw_ingested_at,
        coalesce(r.round_name, f.round_name) as round_name,
        if(c.awarded, 'AWD', coalesce(c.status_short, f.status_short)) as status_short,
        if(c.awarded, 'Technical loss', if(c.status_short is null, f.status_long, 'Match Finished')) as status_long,
        coalesce(c.goals_home, f.goals_home) as goals_home,
        coalesce(c.goals_away, f.goals_away) as goals_away,
        coalesce(c.shootout_home, f.shootout_home) as shootout_home,
        coalesce(c.shootout_away, f.shootout_away) as shootout_away,
        case
            when c.awarded and c.awarded_to_team_id is not null then cast(c.awarded_to_team_id as int64)
            when not coalesce(c.awarded, false) and coalesce(c.status_short, f.status_short) = 'PEN'
                then case
                    when coalesce(c.shootout_home, f.shootout_home) > coalesce(c.shootout_away, f.shootout_away)
                        then f.home_team_id
                    when coalesce(c.shootout_away, f.shootout_away) > coalesce(c.shootout_home, f.shootout_home)
                        then f.away_team_id
                end
            when c.awarded or coalesce(c.status_short, f.status_short) in ('FT', 'AET', 'AWD', 'WO')
                then case
                    when coalesce(c.goals_home, f.goals_home) > coalesce(c.goals_away, f.goals_away) then f.home_team_id
                    when coalesce(c.goals_away, f.goals_away) > coalesce(c.goals_home, f.goals_home) then f.away_team_id
                end
        end as winner_team_id
    from corrected as f
    left join result_corrections as c
        on f.fixture_id = c.fixture_id
    left join round_corrections as r
        on f.fixture_id = r.fixture_id
),

-- A result that fails a result check, with no sourced correction that passes it, is withheld:
-- its goals, shoot-out and winner stay blank until research stands in fixture_result_corrections.
checked as (
    select
        *,
        coalesce(
            (
                status_short in ('FT', 'AET', 'PEN')
                and (
                    goals_home is null
                    or goals_away is null
                    or goals_home not between 0 and 20
                    or goals_away not between 0 and 20
                )
            )
            or (shootout_home is null) != (shootout_away is null)
            or (status_short = 'PEN' and (shootout_home is null or shootout_home = shootout_away)),
            false
        ) as result_needs_research,
        -- The provider's half-time, full-time and extra-time scores stand only where they add up to
        -- the goals, so a corrected result never carries the provider's stages.
        coalesce(
            halftime_home <= fulltime_home
            and halftime_away <= fulltime_away
            and fulltime_home + coalesce(extratime_home, 0) = goals_home
            and fulltime_away + coalesce(extratime_away, 0) = goals_away,
            false
        ) as score_stages_add_up
    from cleaned
)

-- The match's state, decided once here: every reader takes these columns and writes no status list.
-- Finished means the provider closed the match, a withheld result included; whether a scoreline
-- stands is a question of the goals columns.
select
    * except (
        goals_home, goals_away, shootout_home, shootout_away, winner_team_id, result_needs_research,
        halftime_home, halftime_away, fulltime_home, fulltime_away, extratime_home, extratime_away,
        score_stages_add_up
    ),
    result_needs_research,
    coalesce(status_short in ('FT', 'AET', 'PEN', 'AWD', 'WO'), false) as is_finished,
    coalesce(status_short in ('FT', 'AET', 'PEN'), false) as is_played,
    coalesce(status_short in ('AWD', 'WO'), false) as is_awarded_result,
    coalesce(status_short = 'PEN', false) as is_shootout,
    safe_cast(regexp_extract(round_name, r'(\d+)$') as int64) as round_order,
    if(result_needs_research, null, goals_home) as goals_home,
    if(result_needs_research, null, goals_away) as goals_away,
    if(result_needs_research, null, shootout_home) as shootout_home,
    if(result_needs_research, null, shootout_away) as shootout_away,
    if(result_needs_research, null, winner_team_id) as winner_team_id,
    if(result_needs_research or not score_stages_add_up, null, halftime_home) as halftime_home,
    if(result_needs_research or not score_stages_add_up, null, halftime_away) as halftime_away,
    if(result_needs_research or not score_stages_add_up, null, fulltime_home) as fulltime_home,
    if(result_needs_research or not score_stages_add_up, null, fulltime_away) as fulltime_away,
    if(result_needs_research or not score_stages_add_up, null, extratime_home) as extratime_home,
    if(result_needs_research or not score_stages_add_up, null, extratime_away) as extratime_away
from checked
