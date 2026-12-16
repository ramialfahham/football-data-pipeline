{#
  A match's events are those of its latest fetch that has events, and the substitutions only an
  earlier fetch holds where the cleaning_rules doc block keeps them, at event_index 30000 and up. A
  goal corrected by hand is no provider event and is not checked here. Returns one row per:
  - not_in_latest_fetch: an event of base_apif__fixture_events or fct_fixture_event at a position
    that fetch does not have;
  - not_lacking: a kept substitution that is none, or whose player goes off or comes on in another
    substitution of the match;
  - not_confirmed: a kept substitution of a match whose latest fetch holds some, where the stat
    line of either player does not fit its minute;
  - dropped: a match without a substitution where an earlier fetch holds one.
#}
{{ config(store_failures = true, severity = 'error') }}

with fetches as (
    select
        league_code,
        fixture_id,
        raw_ingested_at,
        max(event_index) + 1 as event_count,
        countif(event_type = 'subst') as substitutions
    from {{ ref('stg_apif__fixture_events') }}
    where fixture_id is not null
    group by league_code, fixture_id, raw_ingested_at
),

latest_fetch as (
    select
        league_code,
        fixture_id,
        array_agg(event_count order by raw_ingested_at desc limit 1)[offset(0)] as event_count,
        array_agg(substitutions order by raw_ingested_at desc limit 1)[offset(0)] as substitutions,
        max(substitutions) as most_substitutions
    from fetches
    group by league_code, fixture_id
),

held as (
    select
        'base_apif__fixture_events' as model_name,
        league_code,
        fixture_id,
        event_index,
        event_type,
        player_id,
        assist_player_id,
        minute_elapsed
    from {{ ref('base_apif__fixture_events') }}
    where goal_correction_source is null and card_correction_source is null
    union all
    select
        'fct_fixture_event' as model_name,
        league_code,
        fixture_api_id as fixture_id,
        event_index,
        event_type,
        player_api_id as player_id,
        assist_player_api_id as assist_player_id,
        minute_elapsed
    from {{ ref('fct_fixture_event') }}
    where goal_correction_source is null and card_correction_source is null
),

kept as (
    select * from held
    where event_index >= 30000
),

line_minutes as (
    select distinct
        fixture_id,
        {{ fixture_player_id(
            'stat_line.player_id', 'stat_line.fixture_id', 'stat_line.team_id', 'stat_line.shirt_number'
        ) }} as player_id,
        minutes_played,
        max(minutes_played) over (partition by fixture_id) as longest_minutes
    from {{ ref('stg_apif__fixture_players') }} as stat_line
    where minutes_played is not null
),

kept_with_minutes as (
    select
        kept.model_name,
        kept.league_code,
        kept.fixture_id,
        kept.event_index,
        coalesce(logical_or(abs(went_off.minutes_played - kept.minute_elapsed) <= 1), false)
        and coalesce(
            logical_or(abs(came_on.longest_minutes - kept.minute_elapsed - came_on.minutes_played) <= 1), false
        ) as is_confirmed
    from kept
    left join line_minutes as went_off
        on kept.fixture_id = went_off.fixture_id and kept.player_id = went_off.player_id
    left join line_minutes as came_on
        on kept.fixture_id = came_on.fixture_id and kept.assist_player_id = came_on.player_id
    group by kept.model_name, kept.league_code, kept.fixture_id, kept.event_index
)

select
    'not_in_latest_fetch' as problem,
    held.model_name,
    held.league_code,
    held.fixture_id,
    held.event_index
from held
inner join latest_fetch
    on
        held.league_code = latest_fetch.league_code
        and held.fixture_id = latest_fetch.fixture_id
where held.event_index >= latest_fetch.event_count and held.event_index < 30000

union all

select distinct
    'not_lacking' as problem,
    kept.model_name,
    kept.league_code,
    kept.fixture_id,
    kept.event_index
from kept
left join held as other
    on
        kept.model_name = other.model_name
        and kept.fixture_id = other.fixture_id
        and other.event_type = 'subst'
        and other.event_index < 30000
        and (kept.player_id = other.player_id or kept.assist_player_id = other.assist_player_id)
where kept.event_type != 'subst' or other.fixture_id is not null

union all

select
    'not_confirmed' as problem,
    kept.model_name,
    kept.league_code,
    kept.fixture_id,
    kept.event_index
from kept_with_minutes as kept
inner join latest_fetch
    on
        kept.league_code = latest_fetch.league_code
        and kept.fixture_id = latest_fetch.fixture_id
where latest_fetch.substitutions > 0 and not kept.is_confirmed

union all

select
    'dropped' as problem,
    'base_apif__fixture_events' as model_name,
    latest_fetch.league_code,
    latest_fetch.fixture_id,
    cast(null as int64) as event_index
from latest_fetch
left join kept
    on
        latest_fetch.fixture_id = kept.fixture_id
        and kept.model_name = 'base_apif__fixture_events'
where latest_fetch.substitutions = 0 and latest_fetch.most_substitutions > 0 and kept.fixture_id is null
