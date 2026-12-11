-- A published birth date under 13 years ago, or the provider's placeholder 1 January 1970, cannot be true.
select
    player_api_id,
    player_birth_date
from {{ ref('dim_player') }}
where
    player_birth_date > date_sub(current_date(), interval 13 year)
    or player_birth_date = date '1970-01-01'
