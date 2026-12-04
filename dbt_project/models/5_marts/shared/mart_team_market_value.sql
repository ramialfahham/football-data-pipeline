{#
  A team's latest squad market value estimate in a competition (EUR), with its identity.
  Grain: (team_sk, league_code). Canonical metric name: market_value_eur.
#}

with latest as (
    select * from {{ ref('int_team__market_value_latest') }}
),

dim_team as (
    select
        team_sk,
        team_api_id,
        team_name,
        team_country
    from {{ ref('dim_team') }}
)

select
    l.team_sk,
    d.team_api_id,
    l.league_code,
    d.team_name,
    d.team_country,
    l.as_of_date,
    l.market_value_eur,
    l.source_code,
    l.prompt_version
from latest as l
inner join dim_team as d
    on l.team_sk = d.team_sk
