{#
  mart_home_rotation — which league sits in which Home slot, in which season, whether that slot
  is in season, and which leagues and seasons Home's Top players and Top teams show this build.

  Two rows per league at most, told apart by board_role:
  - 'current': the league's latest season with a finished match. The league is in season when
    that season has at least home_rotation_min_finished_matches finished matches, so a league
    whose new season has started but has played less is out, never shown with last season's
    leaders. A slot is in season when one of its leagues is.
  - 'fallback': the league's latest season that has finished matches and is no longer the
    provider's current one, for the slot named as the fallback when no slot is in season.

  The slot and its weight come from the home_rotation_slots seed through the competition_group of
  the row's own season, so a league that changes group between seasons moves slot with it. A league
  whose season carries no group in the seed has no row. A finished match is a match of
  int_legs__team_match, the one definition. The in-season flags are NULL on 'fallback' rows.

  Home's boards follow the ranking rule of every board (ranking_rules in models/docs/metric_rules.md):
  a board is shown only when every league in its field has its leader on it. The field of a slot's
  Home boards is its in-season leagues, in their current season; the fallback's is the fallback
  slot's leagues, in their last completed season. The Home boards are the home_boards seed;
  home_boards lists those shown for the row's field.

  The draw: one slot per build among the slots in season whose Top players and Top teams each have
  a board to show, each with probability its weight over the sum of those weights. It takes the
  slot with the smallest -ln(u) / weight, u uniform, which is that weighted draw. The table is the
  build's draw, so every reader sees the same slot. is_shown_on_home marks the drawn slot's leagues
  that are in season, on their 'current' rows; when no slot can be drawn it marks the fallback
  slot's 'fallback' rows.

  Grain: (league_code, board_role). league_code discriminates the competition and is not a
  BigQuery partition or cluster key.
#}


with legs as (
    select
        fixture_sk,
        league_code,
        season_api_year
    from {{ ref('int_legs__team_match') }}
    where home_away = 'home'
),

finished as (
    select
        league_code,
        season_api_year,
        count(*) as finished_matches
    from legs
    group by league_code, season_api_year
),

seasons as (
    select
        finished.league_code,
        finished.season_api_year,
        finished.finished_matches,
        dim.competition_group,
        dim.season_label,
        coalesce(dim.season_is_current, false) as season_is_current
    from finished
    inner join {{ ref('dim_competition_season') }} as dim
        on finished.league_code = dim.league_code and finished.season_api_year = dim.season_api_year
),

chosen as (
    select
        *,
        'current' as board_role
    from seasons
    qualify row_number() over (partition by league_code order by season_api_year desc) = 1

    union all

    select
        *,
        'fallback' as board_role
    from seasons
    where not season_is_current
    qualify row_number() over (partition by league_code order by season_api_year desc) = 1
),

slotted as (
    select
        chosen.league_code,
        chosen.board_role,
        slots.slot,
        chosen.competition_group,
        slots.slot_weight,
        slots.is_fallback_slot,
        chosen.season_api_year,
        chosen.season_label,
        chosen.finished_matches,
        if(
            chosen.board_role = 'current',
            chosen.finished_matches >= {{ var('home_rotation_min_finished_matches') }},
            null
        ) as is_in_season
    from chosen
    inner join {{ ref('home_rotation_slots') }} as slots
        on chosen.competition_group = slots.competition_group
),

gated as (
    select
        *,
        if(
            board_role = 'current',
            max(if(is_in_season, 1, 0)) over (partition by board_role, slot) = 1,
            null
        ) as slot_is_in_season
    from slotted
),

fields as (
    select
        league_code,
        board_role,
        slot,
        season_api_year
    from gated
    where (board_role = 'current' and is_in_season) or (board_role = 'fallback' and is_fallback_slot)
),

leaders as (
    select
        'player' as block,
        metric_key,
        league_code,
        season_api_year
    from {{ ref('mart_leaderboards') }}
    where window_type = 'season_to_date' and league_leader_order = 1

    union all

    select
        'team' as block,
        metric_key,
        league_code,
        season_api_year
    from {{ ref('mart_team_leaderboards') }}
    where league_leader_order = 1
),

boards as (
    select
        fields.board_role,
        fields.slot,
        board.block,
        board.metric_key
    from fields
    cross join {{ ref('home_boards') }} as board
    left join leaders
        on
            fields.league_code = leaders.league_code
            and fields.season_api_year = leaders.season_api_year
            and board.block = leaders.block
            and board.metric_key = leaders.metric_key
    group by fields.board_role, fields.slot, board.block, board.metric_key
    having countif(leaders.league_code is null) = 0
),

field_boards as (
    select
        board_role,
        slot,
        array_agg(metric_key order by metric_key) as home_boards,
        count(distinct block) = 2 as both_blocks_have_a_board
    from boards
    group by board_role, slot
),

drawable_slots as (
    select distinct
        gated.slot,
        gated.slot_weight
    from gated
    inner join field_boards
        on gated.board_role = field_boards.board_role and gated.slot = field_boards.slot
    where gated.slot_is_in_season and field_boards.both_blocks_have_a_board
),

-- One row whatever the number of drawable slots, read once below, so the draw is made once.
draw as (
    select array_agg(slot order by -ln(1 - rand()) / slot_weight limit 1)[safe_offset(0)] as drawn_slot
    from drawable_slots
)

select
    gated.league_code,
    gated.board_role,
    gated.slot,
    gated.competition_group,
    gated.slot_weight,
    gated.is_fallback_slot,
    gated.season_api_year,
    gated.season_label,
    gated.finished_matches,
    gated.is_in_season,
    gated.slot_is_in_season,
    if(
        (gated.board_role = 'current' and gated.is_in_season)
        or (gated.board_role = 'fallback' and gated.is_fallback_slot),
        coalesce(field_boards.home_boards, []),
        []
    ) as home_boards,
    coalesce(
        if(
            draw.drawn_slot is null,
            gated.board_role = 'fallback' and gated.is_fallback_slot,
            gated.board_role = 'current' and gated.slot = draw.drawn_slot and gated.is_in_season
        ),
        false
    ) as is_shown_on_home
from gated
left join field_boards
    on gated.board_role = field_boards.board_role and gated.slot = field_boards.slot
cross join draw
