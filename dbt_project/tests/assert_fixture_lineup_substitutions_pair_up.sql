{#
  Every substitution in a confirmed or researched line-up of fct_fixture_lineup pairs two players
  of one match. Returns one row per broken line-up row:
  - starter_came_on: a starter with a minute on;
  - replaced_not_off: a substitute whose replaced player has no minute off, or a different one;
  - pair_reversed: in a confirmed line-up, a substitute who goes off and never came on, where the
    substitution at that minute names him with a player who came on at another one.
#}
{{ config(store_failures = true) }}

with lineups as (
    select * from {{ ref('fct_fixture_lineup') }}
    where lineup_state in ('confirmed', 'researched')
)

select
    'starter_came_on' as problem,
    fixture_sk,
    team_sk,
    player_sk
from lineups
where is_starter and minute_on is not null

union all

select
    'replaced_not_off' as problem,
    came_on.fixture_sk,
    came_on.team_sk,
    came_on.player_sk
from lineups as came_on
left join lineups as went_off
    on
        came_on.fixture_sk = went_off.fixture_sk
        and came_on.replaced_player_sk = went_off.player_sk
where
    came_on.replaced_player_sk is not null
    and (
        went_off.minute_off is null
        or went_off.minute_off != came_on.minute_on
        or coalesce(went_off.minute_off_extra, 0) != coalesce(came_on.minute_on_extra, 0)
    )

union all

select distinct
    'pair_reversed' as problem,
    went_off.fixture_sk,
    went_off.team_sk,
    went_off.player_sk
from lineups as went_off
inner join {{ ref('fct_fixture_event') }} as events
    on
        went_off.fixture_sk = events.fixture_sk
        and went_off.minute_off = events.minute_elapsed
        and went_off.player_sk in (events.player_sk, events.assist_player_sk)
inner join lineups as partner
    on
        events.fixture_sk = partner.fixture_sk
        and partner.player_sk = if(went_off.player_sk = events.player_sk, events.assist_player_sk, events.player_sk)
where
    went_off.lineup_state = 'confirmed'
    and events.event_type = 'subst'
    and not went_off.is_starter
    and went_off.minute_on is null
    and partner.minute_on != went_off.minute_off
