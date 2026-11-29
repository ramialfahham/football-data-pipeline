-- mart_team_index against team_index_answer_key: a club's cup_points is the sum of its rows in its
-- region's top club competition; a national team's world_cup_stage and championship_stage are
-- its World Cup row and its championship row. Only the seasons the mart counts are compared: a
-- top club competition's last five finished seasons, the latest finished World Cup and
-- championship.

with answer_key as (
    select * from {{ ref('team_index_answer_key') }}
),

regions as (
    select
        top_club_competition,
        continental_championship
    from {{ ref('confederations') }}
),

registry as (
    select
        league_code,
        competition_type
    from {{ ref('dim_league') }}
),

team_index as (
    select * from {{ ref('mart_team_index') }}
),

fixtures as (
    select
        league_code,
        season_api_year,
        round_name,
        status_short in ('FT', 'AET', 'PEN', 'AWD', 'WO') as is_finished
    from {{ ref('fct_fixture') }}
),

round_names as (
    select
        league_code,
        season_api_year,
        round_name,
        round_stage_kind
    from {{ ref('int_round_names') }}
),

finished_seasons as (
    select
        f.league_code,
        f.season_api_year,
        row_number() over (
            partition by f.league_code order by f.season_api_year desc
        ) as recency
    from fixtures as f
    inner join round_names as r
        on
            f.league_code = r.league_code
            and f.season_api_year = r.season_api_year
            and f.round_name = r.round_name
    where r.round_stage_kind = 'final'
    group by f.league_code, f.season_api_year
    having logical_and(f.is_finished)
),

club_expected as (
    select
        k.team_id,
        sum(k.stage_value) as expected_cup_points
    from answer_key as k
    inner join regions as g
        on k.league_code = g.top_club_competition
    inner join finished_seasons as s
        on
            k.league_code = s.league_code
            and k.season = s.season_api_year
    where s.recency <= 5
    group by k.team_id
),

national_expected as (
    select
        k.team_id,
        max(if(r.competition_type = 'world_championship', k.stage_value, null))
            as expected_world_cup_stage,
        max(if(g.continental_championship is not null, k.stage_value, null))
            as expected_championship_stage
    from answer_key as k
    inner join registry as r
        on k.league_code = r.league_code
    inner join finished_seasons as s
        on
            k.league_code = s.league_code
            and k.season = s.season_api_year
    left join regions as g
        on k.league_code = g.continental_championship
    where
        s.recency = 1
        and (r.competition_type = 'world_championship' or g.continental_championship is not null)
    group by k.team_id
)

select
    c.team_id,
    'cup_points' as served_column,
    c.expected_cup_points as expected_value,
    t.cup_points as served_value
from club_expected as c
left join team_index as t
    on c.team_id = t.team_sk
where t.cup_points is distinct from c.expected_cup_points

union all

select
    n.team_id,
    'world_cup_stage' as served_column,
    n.expected_world_cup_stage as expected_value,
    t.world_cup_stage as served_value
from national_expected as n
left join team_index as t
    on n.team_id = t.team_sk
where t.world_cup_stage is distinct from n.expected_world_cup_stage

union all

select
    n.team_id,
    'championship_stage' as served_column,
    n.expected_championship_stage as expected_value,
    t.championship_stage as served_value
from national_expected as n
left join team_index as t
    on n.team_id = t.team_sk
where t.championship_stage is distinct from n.expected_championship_stage
