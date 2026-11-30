-- Every player with a match row has a profile row, so a season rule that leaves out some of his
-- matches never takes his profile away. Returns the players without one.
{{ config(store_failures = true, severity = 'error') }}

select distinct legs.player_sk
from {{ ref('int_legs__player_match') }} as legs
left join {{ ref('mart_player_profile') }} as profile
    on legs.player_sk = profile.player_sk
where profile.player_sk is null
