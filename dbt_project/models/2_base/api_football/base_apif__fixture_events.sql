with src as (
    select
        league_code,
        fixture_id,
        event_index,
        minute_elapsed,
        minute_extra,
        team_id,
        team_name,
        {{ fixture_player_id(
            'event_row.player_id', 'event_row.fixture_id', 'event_row.team_id', 'cast(null as int64)'
        ) }} as player_id,
        player_name,
        assist_player_name,
        {{ fixture_player_id(
            'event_row.assist_player_id', 'event_row.fixture_id', 'event_row.team_id', 'cast(null as int64)'
        ) }} as assist_player_id,
        event_type,
        event_detail,
        event_comments,
        raw_ingested_at
    from {{ ref('stg_apif__fixture_events') }} as event_row
    where
        fixture_id is not null
),

-- A match's events are its latest fetch's list, so a later, shorter list drops the trailing
-- positions an older fetch still holds.
deduped as (
    select *
    from src
    qualify
        raw_ingested_at = max(raw_ingested_at) over (partition by league_code, fixture_id)
        and row_number() over (
            partition by league_code, fixture_id, event_index
            order by raw_ingested_at desc
        ) = 1
),

-- A later fetch can drop a goal's added minute. The same goal in another fetch is the same scorer,
-- detail and minute, taken in list order where one player has several such goals.
goal_occurrences as (
    select
        league_code,
        fixture_id,
        raw_ingested_at,
        event_index,
        player_id,
        event_detail,
        minute_elapsed,
        minute_extra,
        row_number() over (
            partition by league_code, fixture_id, raw_ingested_at, player_id, event_detail, minute_elapsed
            order by event_index
        ) as occurrence
    from src
    where event_type = 'Goal' and player_id is not null and minute_elapsed is not null
    qualify row_number() over (
        partition by league_code, fixture_id, raw_ingested_at, event_index
        order by event_index
    ) = 1
),

goal_added_minutes as (
    select
        league_code,
        fixture_id,
        player_id,
        event_detail,
        minute_elapsed,
        occurrence,
        array_agg(minute_extra order by raw_ingested_at desc limit 1)[offset(0)] as minute_extra
    from goal_occurrences
    where minute_extra is not null
    group by league_code, fixture_id, player_id, event_detail, minute_elapsed, occurrence
),

added_minutes_kept as (
    select deduped.* replace (coalesce(deduped.minute_extra, added.minute_extra) as minute_extra)
    from deduped
    left join goal_occurrences as occurrences
        on
            deduped.league_code = occurrences.league_code
            and deduped.fixture_id = occurrences.fixture_id
            and deduped.raw_ingested_at = occurrences.raw_ingested_at
            and deduped.event_index = occurrences.event_index
    left join goal_added_minutes as added
        on
            occurrences.league_code = added.league_code
            and occurrences.fixture_id = added.fixture_id
            and occurrences.player_id = added.player_id
            and occurrences.event_detail = added.event_detail
            and occurrences.minute_elapsed = added.minute_elapsed
            and occurrences.occurrence = added.occurrence
),

-- Each match's substitutions in every fetch, for the matches with more than one.
match_substitutions as (
    select
        league_code,
        fixture_id,
        max(raw_ingested_at) as newest_fetch,
        array_agg(if(event_type = 'subst', src, null) ignore nulls) as substitutions
    from src
    group by league_code, fixture_id
    having min(raw_ingested_at) < max(raw_ingested_at)
),

-- Each player's minutes in the newest fetch that has them.
line_minutes as (
    select
        league_code,
        fixture_id,
        array_agg(struct(player_id, minutes)) as lines,
        max(minutes) as longest_minutes
    from (
        select
            league_code,
            fixture_id,
            {{ fixture_player_id(
                'player_row.player_id', 'player_row.fixture_id', 'player_row.team_id', 'player_row.shirt_number'
            ) }} as player_id,
            minutes_played as minutes
        from {{ ref('stg_apif__fixture_players') }} as player_row
        where minutes_played is not null and player_row.player_id != 0
        qualify row_number() over (
            partition by league_code, fixture_id, player_row.player_id
            order by raw_ingested_at desc, minutes_played desc
        ) = 1
    )
    group by league_code, fixture_id
),

-- A later fetch can drop a substitution an earlier one held. It comes back, at a position past the
-- cards, in the two cases the cleaning_rules doc block's "Fetches" line names.
restored_substitutions as (
    select earlier.*
    from (
        select
            *,
            array(
                select s from unnest(substitutions) as s
                where s.raw_ingested_at = newest_fetch
            ) as newest_list
        from match_substitutions
    ) as matches
    cross join unnest(matches.substitutions) as earlier
    left join line_minutes as m
        on matches.league_code = m.league_code and matches.fixture_id = m.fixture_id
    where
        earlier.raw_ingested_at < matches.newest_fetch
        and if(
            array_length(matches.newest_list) = 0,
            earlier.raw_ingested_at = (select max(s.raw_ingested_at) from unnest(matches.substitutions) as s),
            exists (
                select 1 from unnest(m.lines) as l
                where l.player_id = earlier.player_id and abs(l.minutes - earlier.minute_elapsed) <= 1
            )
            and exists (
                select 1 from unnest(m.lines) as l
                where
                    l.player_id = earlier.assist_player_id
                    and abs(m.longest_minutes - earlier.minute_elapsed - l.minutes) <= 1
            )
            and not exists (
                select 1 from unnest(matches.newest_list) as n
                where
                    n.player_id = earlier.player_id
                    or n.assist_player_id = earlier.assist_player_id
                    or (n.player_id = earlier.assist_player_id and n.assist_player_id = earlier.player_id)
            )
            -- The newest list can hold the same change under other ids: a change within one minute of
            -- it whose players the earlier fetch does not name.
            and not exists (
                select 1 from unnest(matches.newest_list) as n
                where
                    abs(n.minute_elapsed - earlier.minute_elapsed) <= 1
                    and not exists (
                        select 1 from unnest(matches.substitutions) as s
                        where
                            s.raw_ingested_at = earlier.raw_ingested_at
                            and (s.player_id = n.player_id or s.assist_player_id = n.assist_player_id)
                    )
            )
        )
    qualify row_number() over (
        partition by
            matches.league_code, matches.fixture_id,
            if(array_length(matches.newest_list) = 0, earlier.event_index, earlier.player_id)
        order by earlier.raw_ingested_at desc, earlier.event_index asc
    ) = 1
),

listed as (
    select * from added_minutes_kept
    union all
    select * except (place) replace (29999 + place as event_index)
    from (
        select
            *,
            row_number() over (
                partition by league_code, fixture_id
                order by minute_elapsed, coalesce(minute_extra, 0), event_index, raw_ingested_at
            ) as place
        from restored_substitutions
    )
),

recovered as (
    select
        league_code,
        fixture_id,
        event_index,
        minute_elapsed,
        minute_extra,
        team_name,
        player_id,
        player_name,
        assist_player_name,
        assist_player_id,
        event_type,
        event_detail,
        event_comments,
        raw_ingested_at,
        -- Recover a null team_id from the same team's other events in the fixture. Some old
        -- API-Football events (mostly Cards) carry team.name but a null team.id, while the same
        -- team has a valid id on its goals/subs; within (fixture, team_name) we backfill the id so
        -- the event stays attributed and fct_fixture_event.team_sk is never null for a named event.
        -- A fixture has two distinct teams with distinct names, so name -> id is unambiguous.
        case
            when team_id is not null then team_id
            when team_name is not null
                then max(team_id) over (
                    partition by league_code, fixture_id, team_name
                )
            else team_id
        end as team_id
    from listed
),

-- Fixture participants (home/away team ids), used to evaluate the reattribute_if_cohabiting
-- override condition below. base_apif__fixtures_next grain is one row per fixture_id. Only
-- fixtures whose two participants are BOTH known are kept, so the IN / NOT IN participant checks
-- in the reattribute join never hit the NOT IN (value, NULL) -> UNKNOWN trap (a fixture with a
-- missing participant id is a separate defect; the override conservatively does not fire there).
fixture_participants as (
    select
        fixture_id,
        season,
        cast(home_team_id as int64) as home_team_id,
        cast(away_team_id as int64) as away_team_id
    from {{ ref('base_apif__fixtures_next') }}
    where
        home_team_id is not null
        and away_team_id is not null
),

-- Hand-curated corrections for known provider team-id defects, from
-- seeds/fixture_team_id_overrides.csv. `alias` = unconditional duplicate-id replacement (one
-- club under two provider ids); `reattribute_if_cohabiting` = replace only when the correct id is
-- a fixture participant and the wrong id is not (a mis-attribution between two DISTINCT clubs, so
-- a club's own legitimate events are never touched); `reattribute_in_fixture` = replace inside
-- the one fixture named, where two clubs share the id, and it outranks the other two.
overrides as (
    select
        cast(wrong_team_api_id as int64) as wrong_team_api_id,
        cast(correct_team_api_id as int64) as correct_team_api_id,
        mode,
        cast(fixture_id as int64) as fixture_id
    from {{ ref('fixture_team_id_overrides') }}
),

attributed as (
    select
        recovered.league_code,
        recovered.fixture_id,
        recovered.event_index,
        recovered.minute_elapsed,
        recovered.minute_extra,
        recovered.team_name,
        recovered.player_id,
        recovered.player_name,
        recovered.assist_player_name,
        recovered.assist_player_id,
        recovered.event_type,
        recovered.event_detail,
        recovered.event_comments,
        recovered.raw_ingested_at,
        recovered.event_type = 'Goal' and recovered.event_detail = 'Own Goal' as is_own_goal,
        coalesce(
            fixture_override.correct_team_api_id,
            alias_override.correct_team_api_id,
            reattribute_override.correct_team_api_id,
            recovered.team_id
        ) as team_id
    from recovered
    left join overrides as fixture_override
        on
            recovered.team_id = fixture_override.wrong_team_api_id
            and recovered.fixture_id = fixture_override.fixture_id
            and fixture_override.mode = 'reattribute_in_fixture'
    left join overrides as alias_override
        on
            recovered.team_id = alias_override.wrong_team_api_id
            and alias_override.mode = 'alias'
    left join fixture_participants
        on recovered.fixture_id = fixture_participants.fixture_id
    left join overrides as reattribute_override
        on
            recovered.team_id = reattribute_override.wrong_team_api_id
            and reattribute_override.mode = 'reattribute_if_cohabiting'
            and reattribute_override.correct_team_api_id in (
                fixture_participants.home_team_id, fixture_participants.away_team_id
            )
            and reattribute_override.wrong_team_api_id not in (
                fixture_participants.home_team_id, fixture_participants.away_team_id
            )
),

-- The player's team, the cleaning_rules doc block's rule, decided here once: base_apif__fixture_players
-- reads this model, so this is the one place both feeds can be seen. Each player's row team is
-- corrected exactly as base_apif__fixture_players corrects it.
player_rows as (
    select distinct
        player_row.fixture_id,
        {{ fixture_player_id(
            'player_row.player_id', 'player_row.fixture_id', 'player_row.team_id', 'player_row.shirt_number'
        ) }} as player_id,
        coalesce(
            fixture_override.correct_team_api_id,
            alias_override.correct_team_api_id,
            reattribute_override.correct_team_api_id,
            player_row.team_id
        ) as team_id
    from {{ ref('stg_apif__fixture_players') }} as player_row
    left join overrides as fixture_override
        on
            player_row.team_id = fixture_override.wrong_team_api_id
            and player_row.fixture_id = fixture_override.fixture_id
            and fixture_override.mode = 'reattribute_in_fixture'
    left join overrides as alias_override
        on
            player_row.team_id = alias_override.wrong_team_api_id
            and alias_override.mode = 'alias'
    left join fixture_participants
        on player_row.fixture_id = fixture_participants.fixture_id
    left join overrides as reattribute_override
        on
            player_row.team_id = reattribute_override.wrong_team_api_id
            and reattribute_override.mode = 'reattribute_if_cohabiting'
            and reattribute_override.correct_team_api_id in (
                fixture_participants.home_team_id, fixture_participants.away_team_id
            )
            and reattribute_override.wrong_team_api_id not in (
                fixture_participants.home_team_id, fixture_participants.away_team_id
            )
    where
        player_row.fixture_id is not null
        and player_row.team_id is not null
        and player_row.player_id is not null
        and player_row.player_id != 0
),

row_teams as (
    select
        fixture_id,
        player_id,
        {{ one_value('team_id') }} as team_id
    from player_rows
    group by fixture_id, player_id
    having count(*) = 1
),

event_teams as (
    select
        fixture_id,
        player_id,
        array_agg(distinct team_id) as team_ids
    from attributed
    where
        player_id is not null
        and team_id is not null
        and not is_own_goal
    group by fixture_id, player_id
),

disputes as (
    select
        row_teams.fixture_id,
        row_teams.player_id,
        fixture_participants.season,
        row_teams.team_id as row_team_id,
        if(
            row_teams.team_id = fixture_participants.home_team_id,
            fixture_participants.away_team_id,
            fixture_participants.home_team_id
        ) as other_team_id
    from row_teams
    inner join event_teams
        on
            row_teams.fixture_id = event_teams.fixture_id
            and row_teams.player_id = event_teams.player_id
    inner join fixture_participants
        on row_teams.fixture_id = fixture_participants.fixture_id
    where
        row_teams.team_id in (fixture_participants.home_team_id, fixture_participants.away_team_id)
        and if(
            row_teams.team_id = fixture_participants.home_team_id,
            fixture_participants.away_team_id,
            fixture_participants.home_team_id
        ) in unnest(event_teams.team_ids)
),

squad_listing as (
    select
        disputes.fixture_id,
        disputes.player_id,
        coalesce(logical_or(squad.team_id = disputes.row_team_id), false) as lists_row_team,
        coalesce(logical_or(squad.team_id = disputes.other_team_id), false) as lists_other_team
    from disputes
    left join {{ ref('base_apif__player_team_season') }} as squad
        on
            disputes.player_id = squad.player_id
            and disputes.season = squad.season_year
    group by disputes.fixture_id, disputes.player_id
),

other_matches as (
    select
        disputes.fixture_id,
        disputes.player_id,
        countif(player_rows.team_id = disputes.row_team_id) as at_row_team,
        countif(player_rows.team_id = disputes.other_team_id) as at_other_team
    from disputes
    left join player_rows
        on
            disputes.player_id = player_rows.player_id
            and disputes.fixture_id != player_rows.fixture_id
    group by disputes.fixture_id, disputes.player_id
),

decisions as (
    select
        disputes.fixture_id,
        disputes.player_id,
        case
            when squad_listing.lists_row_team and not squad_listing.lists_other_team
                then disputes.row_team_id
            when squad_listing.lists_other_team and not squad_listing.lists_row_team
                then disputes.other_team_id
            when other_matches.at_row_team > other_matches.at_other_team then disputes.row_team_id
            when other_matches.at_other_team > other_matches.at_row_team then disputes.other_team_id
        end as resolved_player_team_id
    from disputes
    inner join squad_listing
        on
            disputes.fixture_id = squad_listing.fixture_id
            and disputes.player_id = squad_listing.player_id
    inner join other_matches
        on
            disputes.fixture_id = other_matches.fixture_id
            and disputes.player_id = other_matches.player_id
),

-- A researched line-up names each of its players' team; it outranks the decision above.
researched_teams as (
    select distinct
        fixture_id,
        player_id,
        team_id
    from {{ ref('fixture_lineup_corrections') }}
),

player_teams as (
    select
        coalesce(researched_teams.fixture_id, decisions.fixture_id) as fixture_id,
        coalesce(researched_teams.player_id, decisions.player_id) as player_id,
        coalesce(researched_teams.team_id, decisions.resolved_player_team_id) as resolved_player_team_id
    from decisions
    full outer join researched_teams
        on
            decisions.fixture_id = researched_teams.fixture_id
            and decisions.player_id = researched_teams.player_id
),

team_names as (
    select
        fixture_id,
        team_id,
        max(team_name) as team_name
    from attributed
    group by fixture_id, team_id
),

resolved as (
    select
        attributed.league_code,
        attributed.fixture_id,
        attributed.event_index,
        attributed.minute_elapsed,
        attributed.minute_extra,
        attributed.player_id,
        attributed.player_name,
        attributed.assist_player_name,
        attributed.assist_player_id,
        attributed.event_type,
        attributed.event_detail,
        attributed.event_comments,
        attributed.raw_ingested_at,
        attributed.is_own_goal,
        player_teams.resolved_player_team_id,
        coalesce(player_teams.resolved_player_team_id, attributed.team_id) as team_id,
        if(
            player_teams.resolved_player_team_id != attributed.team_id,
            team_names.team_name,
            attributed.team_name
        ) as team_name
    from attributed
    left join player_teams
        on
            attributed.fixture_id = player_teams.fixture_id
            and attributed.player_id = player_teams.player_id
            and not attributed.is_own_goal
    left join team_names
        on
            attributed.fixture_id = team_names.fixture_id
            and player_teams.resolved_player_team_id = team_names.team_id
),

-- Every goal of a match whose provider goal events are wrong, from seeds/fixture_goal_corrections.csv,
-- at a position past the provider's list.
goal_corrections as (
    select
        f.league_code,
        c.fixture_id,
        10000 + c.goal_order as event_index,
        c.minute_elapsed,
        c.minute_extra,
        c.player_id,
        c.player_name,
        c.assist_player_name,
        c.assist_player_id,
        'Goal' as event_type,
        c.event_detail,
        cast(null as string) as event_comments,
        f.raw_ingested_at,
        c.event_detail = 'Own Goal' as is_own_goal,
        cast(null as int64) as resolved_player_team_id,
        c.team_id,
        cast(null as string) as team_name,
        c.source as goal_correction_source,
        cast(null as string) as card_correction_source
    from {{ ref('fixture_goal_corrections') }} as c
    inner join {{ ref('base_apif__fixtures_next') }} as f
        on c.fixture_id = f.fixture_id
    where c.goal_order > 0
),

-- Every card of a match from seeds/fixture_card_corrections.csv, at a position past the goals.
card_corrections as (
    select
        f.league_code,
        c.fixture_id,
        20000 + c.card_order as event_index,
        c.minute_elapsed,
        c.minute_extra,
        c.player_id,
        c.player_name,
        cast(null as string) as assist_player_name,
        cast(null as int64) as assist_player_id,
        'Card' as event_type,
        c.event_detail,
        cast(null as string) as event_comments,
        f.raw_ingested_at,
        false as is_own_goal,
        cast(null as int64) as resolved_player_team_id,
        c.team_id,
        cast(null as string) as team_name,
        cast(null as string) as goal_correction_source,
        c.source as card_correction_source
    from {{ ref('fixture_card_corrections') }} as c
    inner join {{ ref('base_apif__fixtures_next') }} as f
        on c.fixture_id = f.fixture_id
    where c.card_order > 0
),

-- A match with a row at goal_order 0 had no goal.
corrected_matches as (
    select distinct fixture_id
    from {{ ref('fixture_goal_corrections') }}
),

card_corrected_matches as (
    select distinct fixture_id
    from {{ ref('fixture_card_corrections') }}
),

all_events as (
    select
        r.*,
        cast(null as string) as goal_correction_source,
        cast(null as string) as card_correction_source
    from resolved as r
    left join card_corrected_matches as m
        on r.fixture_id = m.fixture_id
    where m.fixture_id is null or r.event_type is distinct from 'Card'
    union all
    select * from goal_corrections
    union all
    select * from card_corrections
),

-- A shoot-out the provider sends without a label: no kick carries one, and the penalties scored from
-- minute 120 on are the shoot-out's score on both sides.
late_penalties as (
    select
        e.*,
        f.shootout_home,
        f.shootout_away,
        e.team_id = cast(f.home_team_id as int64) as is_home_event,
        coalesce(
            e.event_type = 'Goal'
            and (e.event_comments is not distinct from 'Penalty Shootout' or coalesce(e.minute_elapsed < 0, false)),
            false
        ) as is_labelled_kick,
        coalesce(
            f.is_shootout and e.event_type = 'Goal' and e.event_detail in ('Penalty', 'Missed Penalty')
            and e.minute_elapsed >= 120 and e.goal_correction_source is null,
            false
        ) as is_late_penalty
    from all_events as e
    left join {{ ref('base_apif__fixtures_next') }} as f
        on e.fixture_id = f.fixture_id
),

-- A shoot-out kick is no goal: the provider labels most, files some at a negative minute, and sends
-- some shoot-outs without a label.
shootout_kicks as (
    select
        * except (shootout_home, shootout_away, is_home_event, is_labelled_kick, is_late_penalty),
        is_labelled_kick or coalesce(
            is_late_penalty
            and not logical_or(is_labelled_kick) over per_match
            and countif(is_late_penalty and event_detail = 'Penalty' and is_home_event) over per_match = shootout_home
            and countif(is_late_penalty and event_detail = 'Penalty' and not is_home_event) over per_match
            = shootout_away,
            false
        ) as is_shootout_kick
    from late_penalties
    window per_match as (partition by league_code, fixture_id)
),

goal_events as (
    select
        k.*,
        coalesce(k.event_type = 'Goal' and k.event_detail in ('Normal Goal', 'Penalty', 'Own Goal'), false)
        and not k.is_shootout_kick as is_goal_event,
        coalesce(k.player_id, 0) = 0 and k.player_name is null as is_nameless,
        m.fixture_id is not null and k.goal_correction_source is null as is_replaced
    from shootout_kicks as k
    left join corrected_matches as m
        on k.fixture_id = m.fixture_id
),

-- The score a match's goal events must add up to: the one on the pitch where a played or
-- abandoned match was awarded afterwards.
fixture_scores as (
    select
        fixture_id,
        cast(home_team_id as int64) as home_team_id,
        cast(away_team_id as int64) as away_team_id,
        if(award_kind in ('played', 'abandoned'), on_pitch_home, goals_home) as score_home,
        if(award_kind in ('played', 'abandoned'), on_pitch_away, goals_away) as score_away
    from {{ ref('base_apif__fixtures_next') }}
),

-- A goal event with neither scorer id nor scorer name is a goal that did not count where the match
-- adds up without such events and not with them; elsewhere such events are goals whose scorer the
-- provider did not record.
nameless_left_out as (
    select g.fixture_id
    from goal_events as g
    inner join fixture_scores as s
        on g.fixture_id = s.fixture_id
    where not g.is_replaced
    group by g.fixture_id, s.score_home, s.score_away
    having
        not (
            countif(g.is_goal_event and g.team_id = s.home_team_id) = s.score_home
            and countif(g.is_goal_event and g.team_id = s.away_team_id) = s.score_away
        )
        and countif(g.is_goal_event and not g.is_nameless and g.team_id = s.home_team_id) = s.score_home
        and countif(g.is_goal_event and not g.is_nameless and g.team_id = s.away_team_id) = s.score_away
),

research_card_keys as (
    select
        fixture_id,
        player_id,
        event_detail,
        minute_elapsed,
        coalesce(minute_extra, 0) as minute_extra,
        count(*) as cards
    from {{ ref('fixture_card_corrections') }}
    where card_order > 0
    group by fixture_id, player_id, event_detail, minute_elapsed, coalesce(minute_extra, 0)
),

-- The provider's own cards of a researched match, before the seed replaces them.
provider_card_keys as (
    select
        r.fixture_id,
        r.player_id,
        r.event_detail,
        r.minute_elapsed,
        coalesce(r.minute_extra, 0) as minute_extra,
        count(*) as cards
    from resolved as r
    inner join card_corrected_matches as m
        on r.fixture_id = m.fixture_id
    where r.event_type = 'Card' and coalesce(r.event_comments, '') != 'Not on pitch'
    group by r.fixture_id, r.player_id, r.event_detail, r.minute_elapsed, coalesce(r.minute_extra, 0)
),

card_key_pairs as (
    select
        coalesce(s.fixture_id, p.fixture_id) as fixture_id,
        coalesce(s.cards = p.cards, false) as agrees
    from research_card_keys as s
    full outer join provider_card_keys as p
        on
            s.fixture_id = p.fixture_id
            and s.player_id = p.player_id
            and s.event_detail = p.event_detail
            and s.minute_elapsed = p.minute_elapsed
            and s.minute_extra = p.minute_extra
),

provider_full_events as (
    select r.fixture_id
    from resolved as r
    inner join card_corrected_matches as m
        on r.fixture_id = m.fixture_id
    where r.event_type in ('subst', 'Card')
    group by r.fixture_id
),

card_research_agreement as (
    select
        m.fixture_id,
        pf.fixture_id is not null and coalesce(logical_and(k.agrees), true) as provider_cards_match_research
    from card_corrected_matches as m
    left join provider_full_events as pf
        on m.fixture_id = pf.fixture_id
    left join card_key_pairs as k
        on m.fixture_id = k.fixture_id
    group by m.fixture_id, pf.fixture_id
)

select
    g.league_code,
    g.fixture_id,
    g.event_index,
    g.minute_elapsed,
    g.minute_extra,
    g.player_id,
    g.assist_player_id,
    g.event_type,
    g.event_detail,
    g.event_comments,
    g.raw_ingested_at,
    g.resolved_player_team_id,
    g.team_id,
    g.team_name,
    g.goal_correction_source,
    g.card_correction_source,
    g.is_shootout_kick,
    g.is_own_goal,
    {{ repair_garbled_text('g.player_name') }} as player_name,
    {{ repair_garbled_text('g.assist_player_name') }} as assist_player_name,
    g.is_goal_event and g.goal_correction_source is null as is_provider_goal,
    g.is_goal_event and not g.is_replaced and not (g.is_nameless and n.fixture_id is not null) as is_goal,
    coalesce(g.event_type = 'Goal' and g.event_detail = 'Missed Penalty', false) and not g.is_shootout_kick
        as is_missed_penalty,
    -- The events prove a zero only where they cover more than the goals: a match with at least one
    -- substitution or card, which every played match has.
    coalesce(logical_or(g.event_type in ('subst', 'Card')) over (partition by g.league_code, g.fixture_id), false)
        as has_full_events,
    c.provider_cards_match_research
from goal_events as g
left join nameless_left_out as n
    on g.fixture_id = n.fixture_id
left join card_research_agreement as c
    on g.fixture_id = c.fixture_id
