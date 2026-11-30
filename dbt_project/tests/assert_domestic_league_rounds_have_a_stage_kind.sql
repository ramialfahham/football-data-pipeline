-- Every round of a domestic league season with a finished match has a stage kind (round_names), in
-- every season. A round with no kind counts in no season total and builds no tie: right for a
-- play-off, wrong for a table round. The rows name each round a round_names row is missing for:
-- the work list of the round-type merge request that follows.
{{ config(store_failures = true, severity = 'warn') }}

select
    f.league_code,
    f.season_api_year,
    f.round_name,
    count(*) as finished_matches
from {{ ref('fct_fixture') }} as f
inner join {{ ref('dim_league') }} as l
    on f.league_code = l.league_code
where
    l.competition_type = 'domestic_league'
    and f.is_finished
    and f.round_stage_kind is null
group by f.league_code, f.season_api_year, f.round_name
