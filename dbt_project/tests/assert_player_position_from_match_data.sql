{#
  One failing row per player whose position_group is empty although a match that counts in one of
  his seasons gives him a position, or is set although none does.
#}
{{ config(store_failures = true, severity = 'error') }}

with match_positions as (
    select distinct player_sk
    from {{ ref('int_legs__player_match') }}
    where counts_in_player_season and position_code in ('G', 'D', 'M', 'F')
)

select
    m.player_sk,
    m.position_group
from {{ ref('mart_player_profile') }} as m
left join match_positions as mp
    on m.player_sk = mp.player_sk
where m.is_featured_season and (m.position_group is null) = (mp.player_sk is not null)
