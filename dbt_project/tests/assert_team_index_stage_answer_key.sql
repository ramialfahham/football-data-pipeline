{#
  mart_team_index's cup_points, world_cup_stage and championship_stage, checked through the
  per-season value the mart sums: a team's reached round in a competition-season
  (mart_team_competitions), valued by int_team_index__round_values, a final won counting 6 for a
  club and 7 for a national team.

  key: every team_index_answer_key row equals that value, in whichever season it falls, and its
  team has a mart_team_index row.
  window: without the key, cup_points is the sum of a club's values over its region's top club
  competition's last five finished seasons, world_cup_stage its value at the latest finished World
  Cup, championship_stage its value at its region's latest finished championship. A season is
  finished once its final is played, the rule of the mart and assert_team_index_cup_rounds_scored.
#}

with answer_key as (
    select * from {{ ref('team_index_answer_key') }}
),

regions as (
    select
        confederation,
        top_club_competition,
        continental_championship
    from {{ ref('confederations') }}
),

world_championships as (
    select league_code
    from {{ ref('dim_league') }}
    where competition_type = 'world_championship'
),

team_index as (
    select * from {{ ref('mart_team_index') }}
),

team_competitions as (
    select * from {{ ref('mart_team_competitions') }}
),

round_values as (
    select * from {{ ref('int_team_index__round_values') }}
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

season_values as (
    select
        tc.team_sk,
        tc.league_code,
        tc.season_api_year,
        if(tc.cup_status = 'winners', 6, v.club_points) as club_value,
        if(tc.cup_status = 'winners', 7, v.national_stage) as national_value
    from team_competitions as tc
    left join round_values as v
        on tc.reached_round_label_i18n_key = v.round_key
),

counted_competitions as (
    select
        top_club_competition as league_code,
        'club' as scale,
        confederation,
        5 as seasons_counted
    from regions
    where top_club_competition is not null
    union all
    select
        continental_championship as league_code,
        'championship' as scale,
        confederation,
        1 as seasons_counted
    from regions
    where continental_championship is not null
    union all
    select
        league_code,
        'world_cup' as scale,
        cast(null as string) as confederation,
        1 as seasons_counted
    from world_championships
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

counted_seasons as (
    select
        s.league_code,
        s.season_api_year,
        c.scale,
        c.confederation
    from finished_seasons as s
    inner join counted_competitions as c
        on s.league_code = c.league_code
    where s.recency <= c.seasons_counted
),

key_mismatches as (
    select
        'key' as check_name,
        k.team_id as team_sk,
        k.league_code,
        k.season as season_api_year,
        if(t.team_sk is null, 'mart_team_index row', 'season value') as served_column,
        k.stage_value as expected_value,
        if(c.scale = 'club', sv.club_value, sv.national_value) as served_value
    from answer_key as k
    left join counted_competitions as c
        on k.league_code = c.league_code
    left join season_values as sv
        on
            k.league_code = sv.league_code
            and k.season = sv.season_api_year
            and k.team_id = sv.team_sk
    left join team_index as t
        on k.team_id = t.team_sk
    where
        t.team_sk is null
        or k.stage_value is distinct from if(c.scale = 'club', sv.club_value, sv.national_value)
),

window_values as (
    select
        t.team_sk,
        t.cup_points,
        t.world_cup_stage,
        t.championship_stage,
        sum(if(cs.scale = 'club', sv.club_value, null)) as expected_cup_points,
        max(if(cs.scale = 'world_cup', sv.national_value, null)) as expected_world_cup_stage,
        max(
            if(cs.scale = 'championship' and cs.confederation = t.region_key, sv.national_value, null)
        ) as expected_championship_stage
    from team_index as t
    left join season_values as sv
        on t.team_sk = sv.team_sk
    left join counted_seasons as cs
        on
            sv.league_code = cs.league_code
            and sv.season_api_year = cs.season_api_year
    group by t.team_sk, t.cup_points, t.world_cup_stage, t.championship_stage
),

window_mismatches as (
    select
        'window' as check_name,
        w.team_sk,
        cast(null as string) as league_code,
        cast(null as int64) as season_api_year,
        col.served_column,
        col.expected_value,
        col.served_value
    from window_values as w
    cross join
        unnest([
            struct(
                'cup_points' as served_column,
                if(w.expected_cup_points > 0, w.expected_cup_points, null) as expected_value,
                w.cup_points as served_value
            ),
            struct('world_cup_stage', w.expected_world_cup_stage, w.world_cup_stage),
            struct('championship_stage', w.expected_championship_stage, w.championship_stage)
        ]) as col
    where col.served_value is distinct from col.expected_value
)

select * from key_mismatches
union all
select * from window_mismatches
