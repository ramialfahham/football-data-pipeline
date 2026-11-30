{#
  A season total counts only the matches the competition itself counts in its official totals: a
  team's those with counts_in_team_season (its official table), a player's those with
  counts_in_player_season (its official player statistics), as round_names declares them per
  league and season. Any other match stays a match row and counts in no season total, unless its
  team-season or player-season has no other match (docs/metrics_context_model.md section 4).
  Returns every season-record row and biggest win or heaviest defeat of a match that does not
  count, and every shown team-season
  games count, player-season appearance count and club-season appearance count that differs from
  the count of its counting matches.
#}
{{ config(store_failures = true, severity = 'error') }}

with team_legs as (
    select
        team_sk,
        season_sk,
        count(*) as matches
    from {{ ref('int_legs__team_match') }}
    where counts_in_team_season
    group by team_sk, season_sk
),

player_legs as (
    select
        player_sk,
        team_sk,
        season_sk,
        countif(minutes > 0) as appearances
    from {{ ref('int_legs__player_match') }}
    where counts_in_player_season
    group by player_sk, team_sk, season_sk
),

player_season_legs as (
    select
        player_sk,
        season_sk,
        sum(appearances) as appearances
    from player_legs
    group by player_sk, season_sk
)

select
    'int_team_season_record' as model_name,
    r.team_sk,
    cast(null as int64) as player_sk,
    r.fixture_sk,
    cast(null as int64) as shown,
    cast(null as int64) as counted
from {{ ref('int_team_season_record') }} as r
inner join {{ ref('int_legs__team_match') }} as l
    on r.fixture_sk = l.fixture_sk and r.team_sk = l.team_sk
where not l.counts_in_team_season
union all
select
    'int_player_season_record',
    r.team_sk,
    r.player_sk,
    r.fixture_sk,
    null,
    null
from {{ ref('int_player_season_record') }} as r
inner join {{ ref('int_legs__player_match') }} as l
    on r.fixture_sk = l.fixture_sk and r.player_sk = l.player_sk
where not l.counts_in_player_season
union all
select
    'int_team_season__metrics',
    m.team_sk,
    null,
    null,
    m.season_games_played,
    l.matches
from {{ ref('int_team_season__metrics') }} as m
left join team_legs as l
    on m.team_sk = l.team_sk and m.season_sk = l.season_sk
where not m.counts_withheld and m.season_games_played is distinct from l.matches
union all
select
    'int_player_season__metrics',
    null,
    m.player_sk,
    null,
    m.appearances,
    l.appearances
from {{ ref('int_player_season__metrics') }} as m
left join player_season_legs as l
    on m.player_sk = l.player_sk and m.season_sk = l.season_sk
where m.appearances is not null and m.appearances is distinct from l.appearances
union all
select
    'int_player_club_season__metrics',
    m.team_sk,
    m.player_sk,
    null,
    m.appearances,
    l.appearances
from {{ ref('int_player_club_season__metrics') }} as m
left join player_legs as l
    on m.player_sk = l.player_sk and m.team_sk = l.team_sk and m.season_sk = l.season_sk
where m.appearances is not null and m.appearances is distinct from l.appearances
union all
select
    'int_team_season__biggest_results',
    b.team_sk,
    null,
    b.fixture_sk,
    null,
    null
from (
    select
        team_sk,
        biggest_win_fixture_sk as fixture_sk
    from {{ ref('int_team_season__biggest_results') }}
    union all
    select
        team_sk,
        heaviest_defeat_fixture_sk
    from {{ ref('int_team_season__biggest_results') }}
) as b
inner join {{ ref('int_legs__team_match') }} as l
    on b.fixture_sk = l.fixture_sk and b.team_sk = l.team_sk
where not l.counts_in_team_season
