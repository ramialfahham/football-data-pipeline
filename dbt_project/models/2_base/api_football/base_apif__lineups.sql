-- One row per player the team sheets name for a match: the starting eleven and the bench, from
-- base_apif__lineup_sheets or, for a researched match, from fixture_lineup_corrections, with the
-- minute a substitution brought each player on or took them off, the player's place on the sheet,
-- the match's line-up state, and the minutes the player played.
-- Grain: (league_code, fixture_id, team_id, player_id).
with fixture_participants as (
    select
        league_code,
        fixture_id,
        season,
        fixture_date,
        cast(home_team_id as int64) as home_team_id,
        cast(away_team_id as int64) as away_team_id
    from {{ ref('base_apif__fixtures_next') }}
    where
        home_team_id is not null
        and away_team_id is not null
),

parsed as (
    select * except (sheet_player_id)
    from {{ ref('base_apif__lineup_sheets') }}
),

-- A paired player's sheet id, for the substitutions that still name him by it.
shirt_pairs as (
    select
        league_code,
        fixture_id,
        team_id,
        sheet_player_id,
        player_id as stats_player_id
    from {{ ref('base_apif__lineup_sheets') }}
    where sheet_player_id != player_id
),

-- Some sheets name the position in words (cut to ten letters): each maps to G, D, M or F, a winger
-- and a starter sent without a position by the row on the grid against the formation. Any other
-- code names no position.
positioned as (
    select
        * except (provider_position),
        case
            when provider_position in ('G', 'D', 'M', 'F') then provider_position
            when provider_position = 'goalkeeper' then 'G'
            when provider_position in ('left_back', 'right_back', 'central_de') then 'D'
            when provider_position = 'central_mi' then 'M'
            when provider_position = 'striker' then 'F'
            when provider_position in ('left_winge', 'right_wing') or (provider_position is null and is_starter)
                then case safe_cast(split(grid_position, ':')[safe_offset(0)] as int64)
                    when 1 then 'G'
                    when 2 then 'D'
                    when array_length(split(formation, '-')) + 1 then 'F'
                    else if(safe_cast(split(grid_position, ':')[safe_offset(0)] as int64) is null, null, 'M')
                end
        end as position_code,
        provider_position is null as sheet_names_no_position
    from parsed
),

provider_sheets as (
    select
        league_code,
        fixture_id,
        team_id,
        countif(is_starter) as n_starters_listed,
        countif(is_starter and player_id is null) as n_starters_without_id,
        count(distinct if(is_starter, player_id, null)) as n_distinct_starters
    from parsed
    group by league_code, fixture_id, team_id
),

-- A sheet that names two people under one id cannot say which of them played.
shared_ids as (
    select
        league_code,
        fixture_id,
        team_id,
        player_id
    from parsed
    where player_id is not null
    group by league_code, fixture_id, team_id, player_id
    having count(distinct player_name) > 1
),

-- One person listed twice keeps his first listing: the starters before the bench, then sheet order.
provider_players as (
    select *
    from positioned
    where player_id is not null
    qualify row_number() over (
        partition by league_code, fixture_id, team_id, player_id
        order by is_starter desc, sheet_index asc
    ) = 1
),

starters as (
    select distinct
        league_code,
        fixture_id,
        player_id
    from provider_players
    where is_starter
),

-- A substitution names the players as the sheet does, so a paired player takes his pair here too.
substitutions as (
    select
        events.league_code,
        events.fixture_id,
        events.event_index,
        events.minute_elapsed,
        events.minute_extra,
        coalesce(player_pair.stats_player_id, events.player_id) as player_id,
        coalesce(assist_pair.stats_player_id, events.assist_player_id) as assist_player_id
    from {{ ref('base_apif__fixture_events') }} as events
    left join shirt_pairs as player_pair
        on
            events.league_code = player_pair.league_code
            and events.fixture_id = player_pair.fixture_id
            and events.player_id = player_pair.sheet_player_id
    left join shirt_pairs as assist_pair
        on
            events.league_code = assist_pair.league_code
            and events.fixture_id = assist_pair.fixture_id
            and events.assist_player_id = assist_pair.sheet_player_id
    where events.event_type = 'subst'
),

with_starters as (
    select
        substitutions.*,
        player_starter.player_id is not null as player_starts,
        assist_starter.player_id is not null as assist_starts
    from substitutions
    left join starters as player_starter
        on
            substitutions.league_code = player_starter.league_code
            and substitutions.fixture_id = player_starter.fixture_id
            and substitutions.player_id = player_starter.player_id
    left join starters as assist_starter
        on
            substitutions.league_code = assist_starter.league_code
            and substitutions.fixture_id = assist_starter.fixture_id
            and substitutions.assist_player_id = assist_starter.player_id
),

-- Each change with the substitutes who came on for a starter in an earlier change of the match.
with_earlier_entries as (
    select
        *,
        array_agg(
            case
                when player_starts and not assist_starts then assist_player_id
                when assist_starts and not player_starts then player_id
            end
        ) over (
            partition by league_code, fixture_id
            order by minute_elapsed, coalesce(minute_extra, 0), event_index
            rows between unbounded preceding and 1 preceding
        ) as on_before
    from with_starters
),

-- The event's player goes off and its assist comes on, unless the line-ups say the reverse: the
-- assist is a starter and the player is not, or neither is one and only the assist is on the pitch.
directed as (
    select
        * except (on_before, player_starts, assist_starts),
        not player_starts
        and (
            assist_starts
            or (
                player_id is not null
                and coalesce(assist_player_id in unnest(on_before), false)
                and not coalesce(player_id in unnest(on_before), false)
            )
        ) as is_reversed
    from with_earlier_entries
),

paired as (
    select
        league_code,
        fixture_id,
        event_index,
        minute_elapsed,
        minute_extra,
        if(is_reversed, assist_player_id, player_id) as off_player_id,
        if(is_reversed, player_id, assist_player_id) as on_player_id
    from directed
),

came_on as (
    select
        league_code,
        fixture_id,
        on_player_id as player_id,
        minute_elapsed as minute_on,
        minute_extra as minute_on_extra,
        off_player_id as replaced_player_id,
        event_index as on_event_index
    from paired
    where on_player_id is not null
    qualify row_number() over (
        partition by league_code, fixture_id, on_player_id
        order by minute_elapsed, coalesce(minute_extra, 0), event_index
    ) = 1
),

went_off as (
    select
        league_code,
        fixture_id,
        off_player_id as player_id,
        minute_elapsed as minute_off,
        minute_extra as minute_off_extra
    from paired
    where off_player_id is not null
    qualify row_number() over (
        partition by league_code, fixture_id, off_player_id
        order by minute_elapsed, coalesce(minute_extra, 0), event_index
    ) = 1
),

sheet_formations as (
    select distinct
        league_code,
        fixture_id,
        team_id,
        formation
    from parsed
),

-- A researched side whose rows carry no formation takes the provider's, and nothing else of its sheet.
researched as (
    select
        fixture_participants.league_code,
        corrections.fixture_id,
        corrections.team_id,
        corrections.player_id,
        corrections.player_name,
        corrections.is_starter,
        corrections.shirt_number,
        corrections.position_code,
        corrections.grid_position,
        corrections.minute_on,
        corrections.minute_on_extra,
        corrections.replaced_player_id,
        corrections.minute_off,
        corrections.minute_off_extra,
        coalesce(corrections.team_formation, sheet_formations.formation) as team_formation
    from {{ ref('fixture_lineup_corrections') }} as corrections
    inner join fixture_participants
        on corrections.fixture_id = fixture_participants.fixture_id
    left join sheet_formations
        on
            fixture_participants.league_code = sheet_formations.league_code
            and corrections.fixture_id = sheet_formations.fixture_id
            and corrections.team_id = sheet_formations.team_id
),

researched_fixtures as (
    select distinct
        league_code,
        fixture_id
    from researched
),

lined as (
    select
        provider_players.league_code,
        provider_players.fixture_id,
        provider_players.team_id,
        provider_players.player_id,
        provider_players.player_name,
        provider_players.is_starter,
        provider_players.shirt_number,
        provider_players.position_code,
        provider_players.sheet_names_no_position,
        provider_players.grid_position,
        provider_players.formation as team_formation,
        came_on.minute_on,
        came_on.minute_on_extra,
        came_on.replaced_player_id,
        came_on.on_event_index,
        went_off.minute_off,
        went_off.minute_off_extra,
        provider_players.raw_ingested_at,
        provider_players.sheet_index,
        false as is_researched
    from provider_players
    left join came_on
        on
            provider_players.league_code = came_on.league_code
            and provider_players.fixture_id = came_on.fixture_id
            and provider_players.player_id = came_on.player_id
    left join went_off
        on
            provider_players.league_code = went_off.league_code
            and provider_players.fixture_id = went_off.fixture_id
            and provider_players.player_id = went_off.player_id
    left join researched_fixtures
        on
            provider_players.league_code = researched_fixtures.league_code
            and provider_players.fixture_id = researched_fixtures.fixture_id
    where researched_fixtures.fixture_id is null
    union all
    select
        league_code,
        fixture_id,
        team_id,
        player_id,
        player_name,
        is_starter,
        shirt_number,
        position_code,
        position_code is null as sheet_names_no_position,
        grid_position,
        team_formation,
        minute_on,
        minute_on_extra,
        replaced_player_id,
        cast(null as int64) as on_event_index,
        minute_off,
        minute_off_extra,
        cast(null as timestamp) as raw_ingested_at,
        cast(null as int64) as sheet_index,
        true as is_researched
    from researched
),

sheet_listing as (
    select
        provider_sheets.league_code,
        provider_sheets.fixture_id,
        provider_sheets.team_id,
        provider_sheets.n_starters_listed,
        provider_sheets.n_starters_without_id,
        provider_sheets.n_distinct_starters
    from provider_sheets
    left join researched_fixtures
        on
            provider_sheets.league_code = researched_fixtures.league_code
            and provider_sheets.fixture_id = researched_fixtures.fixture_id
    where researched_fixtures.fixture_id is null
    union all
    select
        league_code,
        fixture_id,
        team_id,
        countif(is_starter) as n_starters_listed,
        0 as n_starters_without_id,
        count(distinct if(is_starter, player_id, null)) as n_distinct_starters
    from researched
    group by league_code, fixture_id, team_id
),

squads as (
    select distinct
        player_id,
        team_id,
        season_year
    from {{ ref('base_apif__player_team_season') }}
),

same_day_departures as (
    select distinct
        player_id,
        team_out_id,
        transfer_date
    from {{ ref('base_apif__transfers') }}
    where team_out_id is not null
),

-- Two moves on one day: the club the player joins and does not leave again that day wins.
transfers as (
    select
        moves.player_id,
        moves.team_in_id,
        moves.transfer_date,
        departures.team_out_id is not null as is_left_same_day
    from {{ ref('base_apif__transfers') }} as moves
    left join same_day_departures as departures
        on
            moves.player_id = departures.player_id
            and moves.transfer_date = departures.transfer_date
            and moves.team_in_id = departures.team_out_id
    where moves.team_in_id is not null
),

latest_moves as (
    select
        lined.league_code,
        lined.fixture_id,
        lined.player_id,
        transfers.team_in_id
    from lined
    inner join fixture_participants
        on
            lined.league_code = fixture_participants.league_code
            and lined.fixture_id = fixture_participants.fixture_id
    inner join transfers
        on
            lined.player_id = transfers.player_id
            and fixture_participants.fixture_date >= transfers.transfer_date
    qualify rank() over (
        partition by lined.league_code, lined.fixture_id, lined.player_id
        order by transfers.transfer_date desc, transfers.is_left_same_day asc
    ) = 1
),

-- Two clubs still tied on the latest move give no club: the source does not say which one.
club_on_match_day as (
    select
        league_code,
        fixture_id,
        player_id,
        if(count(distinct team_in_id) = 1, min(team_in_id), null) as team_id
    from latest_moves
    group by league_code, fixture_id, player_id
),

placed as (
    select
        lined.league_code,
        lined.fixture_id,
        lined.team_id,
        lined.player_id,
        lined.is_researched,
        own_squad.player_id is not null as listed_at_own_team,
        other_squad.player_id is not null as listed_at_other_team,
        coalesce(club_on_match_day.team_id = lined.team_id, false) as joined_own_team,
        coalesce(
            club_on_match_day.team_id = if(
                lined.team_id = fixture_participants.home_team_id,
                fixture_participants.away_team_id,
                fixture_participants.home_team_id
            ),
            false
        ) as joined_other_team
    from lined
    inner join fixture_participants
        on
            lined.league_code = fixture_participants.league_code
            and lined.fixture_id = fixture_participants.fixture_id
    left join squads as own_squad
        on
            lined.player_id = own_squad.player_id
            and lined.team_id = own_squad.team_id
            and fixture_participants.season = own_squad.season_year
    left join squads as other_squad
        on
            lined.player_id = other_squad.player_id
            and other_squad.team_id = if(
                lined.team_id = fixture_participants.home_team_id,
                fixture_participants.away_team_id,
                fixture_participants.home_team_id
            )
            and fixture_participants.season = other_squad.season_year
    left join club_on_match_day
        on
            lined.league_code = club_on_match_day.league_code
            and lined.fixture_id = club_on_match_day.fixture_id
            and lined.player_id = club_on_match_day.player_id
),

sheet_placement as (
    select
        league_code,
        fixture_id,
        team_id,
        countif(listed_at_own_team) as n_listed_own,
        countif(listed_at_other_team) as n_listed_other,
        countif(listed_at_other_team and not listed_at_own_team) as n_listed_only_other,
        countif(joined_own_team) as n_joined_own,
        countif(joined_other_team) as n_joined_other
    from placed
    group by league_code, fixture_id, team_id
),

sheet_checks as (
    select
        sheet_listing.league_code,
        sheet_listing.fixture_id,
        sheet_listing.team_id,
        sheet_listing.team_id in (
            fixture_participants.home_team_id, fixture_participants.away_team_id
        ) as is_participant,
        sheet_listing.n_starters_listed = 11
        and sheet_listing.n_starters_without_id = 0
        and sheet_listing.n_distinct_starters = 11 as has_eleven_starters,
        case
            when coalesce(sheet_placement.n_listed_own + sheet_placement.n_listed_other, 0) > 0
                then
                    sheet_placement.n_listed_own > sheet_placement.n_listed_other
                    and sheet_placement.n_listed_only_other = 0
            else coalesce(
                sheet_placement.n_joined_own > 0 and sheet_placement.n_joined_other = 0, false
            )
        end as is_placed_at_team
    from sheet_listing
    inner join fixture_participants
        on
            sheet_listing.league_code = fixture_participants.league_code
            and sheet_listing.fixture_id = fixture_participants.fixture_id
    left join sheet_placement
        on
            sheet_listing.league_code = sheet_placement.league_code
            and sheet_listing.fixture_id = sheet_placement.fixture_id
            and sheet_listing.team_id = sheet_placement.team_id
),

stat_lines as (
    select
        league_code,
        fixture_id,
        team_id,
        player_id,
        coalesce(position_code, donated_position_code) as position_code
    from {{ ref('base_apif__fixture_player_lines') }}
),

stat_clashes as (
    select distinct
        lined.league_code,
        lined.fixture_id
    from lined
    inner join stat_lines
        on
            lined.league_code = stat_lines.league_code
            and lined.fixture_id = stat_lines.fixture_id
            and lined.player_id = stat_lines.player_id
            and lined.team_id != stat_lines.team_id
),

player_sheets as (
    select
        league_code,
        fixture_id,
        player_id
    from lined
    group by league_code, fixture_id, player_id
    having count(distinct team_id) > 1
),

on_both_sheets as (
    select distinct
        league_code,
        fixture_id
    from player_sheets
),

broken_sheet_substitutions as (
    select distinct
        came_on.league_code,
        came_on.fixture_id
    from lined as came_on
    left join lined as replaced
        on
            came_on.league_code = replaced.league_code
            and came_on.fixture_id = replaced.fixture_id
            and came_on.replaced_player_id = replaced.player_id
    where
        (came_on.is_starter and came_on.minute_on is not null)
        or (
            came_on.replaced_player_id is not null
            and (
                replaced.player_id is null
                or replaced.team_id != came_on.team_id
                or replaced.minute_off is distinct from came_on.minute_on
                or coalesce(replaced.minute_off_extra, 0) != coalesce(came_on.minute_on_extra, 0)
            )
        )
),

broken_events as (
    select distinct
        paired.league_code,
        paired.fixture_id
    from paired
    left join researched_fixtures
        on
            paired.league_code = researched_fixtures.league_code
            and paired.fixture_id = researched_fixtures.fixture_id
    left join lined as on_player
        on
            paired.league_code = on_player.league_code
            and paired.fixture_id = on_player.fixture_id
            and paired.on_player_id = on_player.player_id
    left join lined as off_player
        on
            paired.league_code = off_player.league_code
            and paired.fixture_id = off_player.fixture_id
            and paired.off_player_id = off_player.player_id
    where
        researched_fixtures.fixture_id is null
        and (
            on_player.player_id is null
            or off_player.player_id is null
            or on_player.team_id != off_player.team_id
        )
),

shared_id_sheets as (
    select distinct
        shared_ids.league_code,
        shared_ids.fixture_id,
        shared_ids.team_id
    from shared_ids
    left join researched_fixtures
        on
            shared_ids.league_code = researched_fixtures.league_code
            and shared_ids.fixture_id = researched_fixtures.fixture_id
    where researched_fixtures.fixture_id is null
),

broken_substitutions as (
    select
        league_code,
        fixture_id
    from broken_sheet_substitutions
    union distinct
    select
        league_code,
        fixture_id
    from broken_events
),

match_checks as (
    select
        sheet_checks.league_code,
        sheet_checks.fixture_id,
        array_concat(
            if(
                countif(sheet_checks.is_participant) = 2 and logical_and(sheet_checks.is_participant),
                [],
                ['two_sheets']
            ),
            if(logical_and(sheet_checks.has_eleven_starters), [], ['eleven_starters']),
            if(logical_and(sheet_checks.is_placed_at_team), [], ['squad_lists']),
            if(max(stat_clashes.fixture_id) is null, [], ['player_stats_team']),
            if(max(on_both_sheets.fixture_id) is null, [], ['player_on_both_sheets']),
            if(max(broken_substitutions.fixture_id) is null, [], ['substitutions']),
            if(max(shared_id_sheets.fixture_id) is null, [], ['two_people_one_id'])
        ) as failed_checks
    from sheet_checks
    left join stat_clashes
        on
            sheet_checks.league_code = stat_clashes.league_code
            and sheet_checks.fixture_id = stat_clashes.fixture_id
    left join on_both_sheets
        on
            sheet_checks.league_code = on_both_sheets.league_code
            and sheet_checks.fixture_id = on_both_sheets.fixture_id
    left join broken_substitutions
        on
            sheet_checks.league_code = broken_substitutions.league_code
            and sheet_checks.fixture_id = broken_substitutions.fixture_id
    left join shared_id_sheets
        on
            sheet_checks.league_code = shared_id_sheets.league_code
            and sheet_checks.fixture_id = shared_id_sheets.fixture_id
            and sheet_checks.team_id = shared_id_sheets.team_id
    group by sheet_checks.league_code, sheet_checks.fixture_id
),

-- Every row carries its own team sheet, so a substitute's slot is followed inside that sheet and the
-- sheet is read once.
sheet_rows as (
    select
        *,
        array_agg(
            struct(
                player_id as sheet_player_id,
                is_starter as sheet_is_starter,
                replaced_player_id as sheet_replaced_player_id,
                grid_position as sheet_grid_position
            )
        ) over (partition by league_code, fixture_id, team_id) as sheet
    from lined
),

-- A substitute takes the slot of the player he replaced, followed back through up to four
-- substitutions to the starter.
hop_2 as (
    select
        *,
        (
            select s.sheet_replaced_player_id
            from unnest(sheet) as s
            where not s.sheet_is_starter and s.sheet_player_id = sheet_rows.replaced_player_id
        ) as replaced_2
    from sheet_rows
),

hop_3 as (
    select
        *,
        (
            select s.sheet_replaced_player_id
            from unnest(sheet) as s
            where not s.sheet_is_starter and s.sheet_player_id = hop_2.replaced_2
        ) as replaced_3
    from hop_2
),

hop_4 as (
    select
        *,
        (
            select s.sheet_replaced_player_id
            from unnest(sheet) as s
            where not s.sheet_is_starter and s.sheet_player_id = hop_3.replaced_3
        ) as replaced_4
    from hop_3
),

-- A player's line: his own grid place as a starter, the slot he took as a substitute. Grid row 1 is
-- the keeper, so the line is the row minus one, counted into the formation's numbers (4-2-3-1 has four
-- lines).
slot_lines as (
    select
        *,
        safe_cast(split(
            if(
                is_starter,
                grid_position,
                (
                    select s.sheet_grid_position
                    from unnest(sheet) as s
                    where
                        s.sheet_is_starter
                        and s.sheet_player_id = coalesce(replaced_4, replaced_3, replaced_2, replaced_player_id)
                )
            ),
            ':'
        )[safe_offset(0)] as int64) - 1 as line,
        array(
            select safe_cast(n as int64)
            from unnest(split(team_formation, '-')) as n with offset as o
            order by o
        ) as line_sizes
    from hop_4
),

-- One midfield line is central. With two or more, the lowest is defensive when it holds one or two
-- players and the highest attacking when it holds one to three; every other midfield line is central.
-- A midfielder placed on the defence line is defensive, on the attack line attacking. A starter the
-- sheet names no position for is a midfielder when his stats line says so.
roled as (
    select
        slot_lines.*,
        case
            when
                not coalesce(
                    slot_lines.position_code = 'M'
                    or (slot_lines.sheet_names_no_position and slot_lines.is_starter and stat.position_code = 'M'),
                    false
                )
                then null
            when
                slot_lines.line is null
                or array_length(slot_lines.line_sizes) < 3
                or exists (
                    select 1 from unnest(slot_lines.line_sizes) as n
                    where n is null or n < 1
                )
                or slot_lines.line < 1
                or slot_lines.line > array_length(slot_lines.line_sizes)
                then null
            when slot_lines.line = 1 then 'DM'
            when slot_lines.line = array_length(slot_lines.line_sizes) then 'AM'
            when array_length(slot_lines.line_sizes) = 3 then 'CM'
            when slot_lines.line = 2 then if(slot_lines.line_sizes[offset(1)] <= 2, 'DM', 'CM')
            when slot_lines.line = array_length(slot_lines.line_sizes) - 1
                then if(slot_lines.line_sizes[offset(slot_lines.line - 1)] <= 3, 'AM', 'CM')
            else 'CM'
        end as midfield_role
    from slot_lines
    left join stat_lines as stat
        on
            slot_lines.league_code = stat.league_code
            and slot_lines.fixture_id = stat.fixture_id
            and slot_lines.team_id = stat.team_id
            and slot_lines.player_id = stat.player_id
),

sendings_off as (
    select
        fixture_id,
        player_id,
        min(minute_elapsed) as minute_sent_off
    from {{ ref('base_apif__fixture_events') }}
    where
        event_type = 'Card'
        and coalesce(event_detail, '') != 'Yellow Card'
        and player_id is not null
    group by fixture_id, player_id
),

match_lengths as (
    select
        fixture_id,
        match_length_minutes
    from {{ ref('base_apif__fixtures_checked') }}
)

-- A player's minutes count the regular time on a confirmed or researched sheet: from kick-off or the
-- minute he came on to the minute he went off or was sent off, else to the end of the match's
-- regular length; a minute's added time is not counted. A change in the first minute of a half (46,
-- 91, 106) is made at the break, so it counts from the minute before. A match with no substitution
-- on its sheets lacks that input, so its minutes stay blank. A player who came on in the last minute
-- played; his appearance needs a minute.
select
    lined.league_code,
    lined.fixture_id,
    lined.team_id,
    lined.player_id,
    lined.player_name,
    lined.is_starter,
    lined.shirt_number,
    lined.position_code,
    lined.grid_position,
    lined.team_formation,
    lined.midfield_role,
    lined.minute_on,
    lined.minute_on_extra,
    lined.replaced_player_id,
    lined.minute_off,
    lined.minute_off_extra,
    match_checks.failed_checks,
    lined.raw_ingested_at,
    case
        when lined.is_researched then 'researched'
        when array_length(match_checks.failed_checks) = 0 then 'confirmed'
        else 'not_available'
    end as lineup_state,
    case
        when not lined.is_researched and array_length(match_checks.failed_checks) > 0 then null
        when countif(lined.minute_on is not null) over (partition by lined.league_code, lined.fixture_id) = 0
            then null
        when lined.is_starter or lined.minute_on is not null
            then greatest(
                least(
                    coalesce(if(lined.minute_off in (46, 91, 106), lined.minute_off - 1, lined.minute_off), 999),
                    coalesce(o.minute_sent_off, 999),
                    m.match_length_minutes
                )
                - coalesce(if(lined.minute_on in (46, 91, 106), lined.minute_on - 1, lined.minute_on), 0),
                1
            )
        else 0
    end as minutes,
    -- A researched sheet has no provider order: its starters go by pitch position. Substitutes go by
    -- when they came on, the rest by shirt.
    row_number() over (
        partition by lined.league_code, lined.fixture_id, lined.team_id
        order by
            lined.is_starter desc,
            if(lined.is_starter, lined.sheet_index, null) asc nulls last,
            safe_cast(split(lined.grid_position, ':')[safe_offset(0)] as int64) asc nulls last,
            safe_cast(split(lined.grid_position, ':')[safe_offset(1)] as int64) asc nulls last,
            lined.minute_on is null asc,
            lined.minute_on asc,
            coalesce(lined.minute_on_extra, 0) asc,
            lined.on_event_index asc nulls last,
            lined.shirt_number asc nulls last,
            lined.player_id asc
    ) as lineup_order
from roled as lined
inner join match_checks
    on
        lined.league_code = match_checks.league_code
        and lined.fixture_id = match_checks.fixture_id
left join match_lengths as m
    on lined.fixture_id = m.fixture_id
left join sendings_off as o
    on lined.fixture_id = o.fixture_id and lined.player_id = o.player_id
