-- The team of a row the provider sends with the team's name and no id, from
-- seeds/standings_team_names.csv. A name no seed row holds keeps no team, and not_null on team_id
-- stops the build: a table without one of its teams is wrong.
with named_teams as (
    select * from {{ ref('standings_team_names') }}
),

-- A row the provider sends twice is one row: distinct covers every column read from staging.
src as (
    select distinct
        st.league_code,
        st.league_api_id,
        st.league_name,
        st.season,
        coalesce({{ team_id_override('st.team_id') }}, nt.team_id) as team_id,
        st.team_name,
        st.standing_rank,
        st.points,
        st.goals_diff,
        st.form,
        st.group_name,
        st.standing_section_order,
        st.group_description,
        st.played_all,
        st.wins_all,
        st.draws_all,
        st.losses_all,
        st.goals_for_all,
        st.goals_against_all,
        st.raw_ingested_at
    from {{ ref('stg_apif__standings') }} as st
    left join named_teams as nt
        on st.league_code = nt.league_code and st.team_name = nt.provider_team_name
    where st.season is not null
),

-- Grain includes group_name: split-season leagues put a team in more than one
-- section (e.g. a regular table plus a "Championship Round" table). Deduping on
-- (league, season, team) alone would drop one section arbitrarily.
-- rank() keeps two rows of one team in one section that differ, so the grain test stops the build:
-- nothing says which of them is right.
deduped_standings as (
    select *
    from src
    qualify rank() over (
        partition by league_code, season, team_id, group_name
        order by raw_ingested_at desc, standing_section_order asc
    ) = 1
),

-- The league's official figures and team where the provider's row differs, from
-- seeds/standings_corrections.csv.
table_corrections as (
    select * from {{ ref('standings_corrections') }}
)

select
    s.league_code,
    s.league_api_id,
    s.league_name,
    s.season,
    s.team_id as provider_team_id,
    s.team_name,
    s.form,
    s.group_name,
    s.standing_section_order,
    s.group_description,
    s.standing_rank as provider_standing_rank,
    s.points as provider_points,
    s.goals_diff as provider_goals_diff,
    s.played_all as provider_played_all,
    s.wins_all as provider_wins_all,
    s.draws_all as provider_draws_all,
    s.losses_all as provider_losses_all,
    s.goals_for_all as provider_goals_for_all,
    s.goals_against_all as provider_goals_against_all,
    c.source as result_correction_source,
    s.raw_ingested_at,
    coalesce(c.official_team_id, s.team_id) as team_id,
    coalesce(c.standing_rank, s.standing_rank) as standing_rank,
    coalesce(c.points, s.points) as points,
    if(c.team_id is null, s.goals_diff, c.goals_for - c.goals_against) as goals_diff,
    coalesce(c.played, s.played_all) as played_all,
    coalesce(c.wins, s.wins_all) as wins_all,
    coalesce(c.draws, s.draws_all) as draws_all,
    coalesce(c.losses, s.losses_all) as losses_all,
    coalesce(c.goals_for, s.goals_for_all) as goals_for_all,
    coalesce(c.goals_against, s.goals_against_all) as goals_against_all
from deduped_standings as s
left join table_corrections as c
    on
        s.league_code = c.league_code
        and s.season = c.season
        and s.team_id = c.team_id
        and s.group_name = c.group_name
