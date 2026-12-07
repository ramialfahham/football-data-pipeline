{#
  One failing row per player-season whose player_age is not the age today from the birth date, or,
  without a birth date, the age on the newest squad list plus the whole years since that list was
  fetched. A birthday counts as passed once today's month and day reach it, so a 29 February
  birthday passes on 1 March.
#}
{{ config(store_failures = true, severity = 'error') }}

with players as (
    select
        player_sk,
        player_birth_date,
        player_squad_age,
        date(player_squad_age_at) as squad_age_on
    from {{ ref('dim_player') }}
),

expected as (
    select
        player_sk,
        coalesce(
            extract(year from current_date()) - extract(year from player_birth_date)
            - if(
                extract(month from current_date()) * 100 + extract(day from current_date())
                < extract(month from player_birth_date) * 100 + extract(day from player_birth_date),
                1, 0
            ),
            player_squad_age
            + extract(year from current_date()) - extract(year from squad_age_on)
            - if(
                extract(month from current_date()) * 100 + extract(day from current_date())
                < extract(month from squad_age_on) * 100 + extract(day from squad_age_on),
                1, 0
            )
        ) as expected_age
    from players
)

select
    m.player_sk,
    m.season_sk,
    m.player_age,
    e.expected_age
from {{ ref('mart_player_profile') }} as m
left join expected as e
    on m.player_sk = e.player_sk
where m.player_age is distinct from e.expected_age
