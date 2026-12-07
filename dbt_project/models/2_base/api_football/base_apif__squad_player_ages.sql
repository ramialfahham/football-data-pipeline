{#
  Each player's age from the newest squad list that gives one, over every fetch of every team.
  An age under 13 or over 100 is the provider's placeholder and is empty. Grain: (player_api_id).
#}

with src as (
    select
        {{ player_id_override('player_id') }} as player_api_id,
        {{ team_id_override('team_id') }} as team_api_id,
        age as player_age,
        raw_ingested_at
    from {{ ref('stg_apif__squads') }}
    where player_id is not null and team_id is not null and age between 13 and 100
)

select
    player_api_id,
    player_age,
    raw_ingested_at
from src
qualify row_number() over (
    partition by player_api_id
    order by raw_ingested_at desc, team_api_id asc
) = 1
