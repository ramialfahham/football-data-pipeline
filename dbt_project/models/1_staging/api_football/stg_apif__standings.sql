with src as (
    select *
    from {{ source('api_football', 'raw_apif_standings') }}
    qualify row_number() over (partition by league_code order by ingested_at desc) = 1
),

expanded_standings as (
    select
        src.league_code,
        src.ingested_at as raw_ingested_at,
        league_block,
        stage_group,
        league_block_offset,
        section_offset,
        row_offset,
        team_row,
        to_json_string(json_query(src.payload, '$.errors')) as api_errors_json,
        safe_cast(json_value(src.payload, '$.results') as int64) as api_reported_result_count,
        to_json_string(json_query(src.payload, '$.parameters')) as request_parameters_json
    from src,
        unnest(json_query_array(json_query(src.payload, '$.response'), '$')) as league_block
        with offset as league_block_offset,
        unnest(json_query_array(json_query(league_block, '$.league.standings'), '$')) as stage_group
        with offset as section_offset,
        unnest(json_query_array(stage_group, '$')) as team_row
        with offset as row_offset
)

select
    league_code,
    raw_ingested_at,
    api_errors_json,
    api_reported_result_count,
    request_parameters_json,
    safe_cast(json_value(league_block, '$.league.id') as int64) as league_api_id,
    {{ decode_html_entities("json_value(league_block, '$.league.name')") }} as league_name,
    safe_cast(json_value(league_block, '$.league.season') as int64) as season,
    safe_cast(json_value(team_row, '$.rank') as int64) as standing_rank,
    safe_cast(json_value(team_row, '$.team.id') as int64) as team_id,
    {{ decode_html_entities("json_value(team_row, '$.team.name')") }} as team_name,
    safe_cast(json_value(team_row, '$.points') as int64) as points,
    safe_cast(json_value(team_row, '$.goalsDiff') as int64) as goals_diff,
    json_value(team_row, '$.form') as form,
    -- $.group is the standings section/table name: the league name for a single-table
    -- league ("Premier League"), the group for a group stage ("Group A"), or a phase
    -- for split-season leagues ("… Championship Round"). It is the true table identity.
    json_value(team_row, '$.group') as group_name,
    -- The provider lists a season's current or final phase first.
    section_offset + 1 as standing_section_order,
    league_block_offset + 1 as league_block_order,
    row_offset + 1 as standing_row_order,
    -- $.description is zone annotation text ("Promotion - Champions League",
    -- "Relegation"), NOT a group identity. Kept as an attribute; never a grain key.
    json_value(team_row, '$.description') as group_description,
    safe_cast(json_value(team_row, '$.all.played') as int64) as played_all,
    safe_cast(json_value(team_row, '$.all.win') as int64) as wins_all,
    safe_cast(json_value(team_row, '$.all.draw') as int64) as draws_all,
    safe_cast(json_value(team_row, '$.all.lose') as int64) as losses_all,
    safe_cast(json_value(team_row, '$.all.goals.for') as int64) as goals_for_all,
    safe_cast(json_value(team_row, '$.all.goals.against') as int64) as goals_against_all
from expanded_standings
