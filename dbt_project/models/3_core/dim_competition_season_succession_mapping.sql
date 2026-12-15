{#
  Which season of a competition follows which: one row per competition-season that has an earlier
  one, with that earlier season's key. The season before is the competition's previous row in
  dim_competition_season, unless competition_season_map names another. A competition's first season
  has no row.

  Grain: season_sk.
#}

with seasons as (
    select
        season_sk,
        league_code,
        league_api_id,
        season_api_year,
        lag(season_sk) over (partition by league_code order by season_api_year) as season_before_sk
    from {{ ref('dim_competition_season') }}
),

season_map as (
    select
        league_code,
        season_api_year,
        previous_season_api_year
    from {{ ref('competition_season_map') }}
),

successions as (
    select
        s.season_sk,
        s.league_code,
        if(
            m.previous_season_api_year is null,
            s.season_before_sk,
            {{ dbt_utils.generate_surrogate_key(['s.league_api_id', 'm.previous_season_api_year']) }}
        ) as previous_season_sk
    from seasons as s
    left join season_map as m
        on s.league_code = m.league_code and s.season_api_year = m.season_api_year
)

select
    season_sk,
    league_code,
    previous_season_sk
from successions
where previous_season_sk is not null
