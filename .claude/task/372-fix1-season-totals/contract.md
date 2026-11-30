# Task contract — season totals count only league-table rounds, every reader handled

objective: >
  A domestic league's play-off and placement matches count in no team-season or player-season
  total: games, results, points, goals, every season metric, the season record boards, streaks,
  longest runs, biggest results, the this-season and last-season page windows, the season's modal
  position and club, and the featured season a page opens on. They stay match rows: match lists,
  head-to-head and the form window show them. A finished season's shown counts equal its final
  table, or the team-season is withheld. A club none of whose matches counts in a season, or a
  player none of whose played matches counts, keeps every match, so its page, profile and index
  entry stay as today. One test fails when a season-record row, a biggest win or heaviest defeat,
  or a team-season, player-season or club-season match count holds a leg that does not count.

refs: >
  #372, fix 1 (data correctness), finding C1; restarts closed !558 as one merge request with the
  queued second fix-1 merge request (approved in chat, 30 Nov 2026). The rule is approved in chat,
  29 Nov 2026; the club keep rule applies the player keep rule of 29 Nov 2026 to clubs (approved in
  chat, 30 Nov 2026).

scope_paths:
  - .claude/task/372-fix1-season-totals/
  - dbt_project/seeds/round_names.csv
  - dbt_project/seeds/schema.yml
  - dbt_project/models/3_core/core.yml
  - dbt_project/models/docs/shared_columns.md
  - dbt_project/macros/team_seasons_off_standings.sql
  - dbt_project/macros/team_season_counts_from_legs.sql
  - dbt_project/macros/team_seasons_without_player_data.sql
  - dbt_project/macros/completed_domestic_league_seasons.sql
  - dbt_project/macros/whole_season_table_seasons.sql
  - dbt_project/models/4_intermediate/shared/int_legs__team_match.sql
  - dbt_project/models/4_intermediate/shared/int_legs__player_match.sql
  - dbt_project/models/4_intermediate/shared/int_legs.yml
  - dbt_project/models/4_intermediate/shared/int_team_season_record.sql
  - dbt_project/models/4_intermediate/shared/int_player_season_record.sql
  - dbt_project/models/4_intermediate/shared/int_season_record.yml
  - dbt_project/models/4_intermediate/shared/int_player_club_season__metrics.sql
  - dbt_project/models/4_intermediate/shared/int_player_club_season.yml
  - dbt_project/models/4_intermediate/shared/int_player_profile__contribution.sql
  - dbt_project/models/4_intermediate/shared/int_player_profile.yml
  - dbt_project/models/4_intermediate/shared/int_player_season_position__metrics.sql
  - dbt_project/models/4_intermediate/shared/int_team_profile__streaks.sql
  - dbt_project/models/4_intermediate/shared/int_team_season__longest_runs.sql
  - dbt_project/models/4_intermediate/shared/int_team_season__biggest_results.sql
  - dbt_project/models/4_intermediate/shared/int_team_season_records.yml
  - dbt_project/models/4_intermediate/shared/int_team__featured_season.sql
  - dbt_project/models/4_intermediate/shared/int_team_window__metrics.sql
  - dbt_project/models/4_intermediate/shared/int_team_profile.yml
  - dbt_project/models/4_intermediate/shared/int_player__page_profile.sql
  - dbt_project/models/4_intermediate/shared/int_player_window__metrics.sql
  - dbt_project/models/4_intermediate/shared/int_player_squad_window__metrics.sql
  - dbt_project/models/4_intermediate/shared/int_player_page.yml
  - dbt_project/models/4_intermediate/shared/int_player_season__team.sql
  - dbt_project/models/4_intermediate/shared/int_player_season__team.yml
  - dbt_project/models/4_intermediate/domestic_league/team_season/int_team_season__metrics.sql
  - dbt_project/models/4_intermediate/domestic_league/team_season/int_player_season__metrics.sql
  - dbt_project/models/4_intermediate/domestic_league/team_season/int_team_season__standings_primary.sql
  - dbt_project/models/4_intermediate/domestic_league/team_season/int_team_season.yml
  - dbt_project/models/5_marts/shared/mart_competition_season_summary.sql
  - dbt_project/models/5_marts/shared/mart_competition_research_list.sql
  - dbt_project/models/5_marts/shared/mart_player_season_record.sql
  - dbt_project/models/5_marts/shared/mart_player_profile.sql
  - dbt_project/models/5_marts/shared/mart_player_index.sql
  - dbt_project/models/5_marts/shared/shared.yml
  - docs/metrics_context_model.md
  - tests/test_team_season_withheld_wiring.py
  - dbt_project/tests/assert_season_totals_count_only_counting_legs.sql
  - dbt_project/tests/assert_team_season_equals_final_table.sql
  - dbt_project/tests/assert_team_season_table_counts_part_of_season.sql
  - dbt_project/tests/assert_domestic_league_rounds_have_a_stage_kind.sql
  - dbt_project/tests/assert_season_record_holds_table_rounds_only.sql
  - dbt_project/tests/assert_every_player_with_a_match_has_a_profile.sql
  - dbt_project/tests/assert_team_season_equals_league_table.sql
  - dbt_project/tests/assert_team_season_off_standings_answer_key.sql
  - dbt_project/tests/assert_team_season_blank_exactly_when_withheld.sql
  - dbt_project/tests/assert_team_metrics_follow_catalogue_formula.sql
  - dbt_project/tests/assert_player_metrics_follow_catalogue_formula.sql
  - dbt_project/tests/assert_competition_season_summary_is_consistent.sql
  - dbt_project/tests/assert_team_form_window_follows_the_rule.sql
  - dbt_project/tests/assert_played_midfielders_have_a_role.sql
  - dbt_project/tests/assert_player_position_follows_the_rule.sql
  - dbt_project/tests/assert_player_page_position_follows_the_rule.sql
  - dbt_project/tests/assert_player_page_choices_follow_the_rule.sql
  - dbt_project/tests/assert_player_page_blocks_follow_the_rule.sql
  - dbt_project/tests/assert_player_page_windows.sql
  - dbt_project/tests/assert_player_season_midfield_role_is_most_frequent.sql
  - dbt_project/tests/assert_player_season_midfield_role_assumed_only_without_evidence.sql
  - dbt_project/tests/assert_player_season_record_board_ranks.sql
  - dbt_project/tests/assert_player_season_record_window_follows_team_matches.sql
  - dbt_project/tests/assert_team_goals_equal_players_goals.sql
  - dbt_project/tests/assert_team_page_window_rates_inputs_covered.sql

impact_map: >
  THE RULE. A team or player with no counting leg in a league-season keeps all its legs of that
  league-season. int_legs__team_match carries counts_in_season: false only for a domestic league
  match whose round_stage_kind is not table. It also carries counts_in_team_season:
  counts_in_season, or true for every leg of a team-season with no leg that counts_in_season.
  int_legs__player_match carries both from its team leg, and counts_in_player_season:
  counts_in_team_season, or true for every leg of a player-season with no leg that
  counts_in_team_season and that the player played (minutes above 0 or unknown). A team-side total reads
  counts_in_team_season, a player-side total counts_in_player_season. The table comparisons (the
  withhold macro, the final-table test, the league-table tests) read counts_in_season, so a club
  kept by the fallback is not compared with a table it is not in.
  writers: round_names (seed) gains rows 150-151, which mark the split-season table rounds of APD,
  BPL and KL1 as table; base_apif__fixture_rounds applies it unchanged. The two leg models gain
  the columns above; no row leaves either.
  downstream: `.venv/Scripts/dbt.exe ls --resource-type model --select int_legs__team_match+
  int_legs__player_match+ --project-dir dbt_project` (71, sorted): int_legs__player_match
  int_legs__team_from_players int_legs__team_match int_player__national_team_minutes
  int_player__page_profile int_player_club_season__metrics
  int_player_competition_benchmark_metrics_long int_player_competition_benchmarks
  int_player_match__metrics int_player_momentum__metrics int_player_page__window_seasons
  int_player_profile__contribution int_player_season__metrics int_player_season__team
  int_player_season_position__metrics int_player_season_record int_player_squad_window__metrics
  int_player_window__metrics int_standings__official_rank int_team__current_national_competitions
  int_team__featured_season int_team_competition_benchmark_metrics_long
  int_team_competition_benchmarks int_team_competition_phase__metrics int_team_momentum__metrics
  int_team_momentum_window int_team_profile__streaks int_team_season__biggest_results
  int_team_season__deserved_vs_actual int_team_season__longest_runs int_team_season__metrics
  int_team_season__metrics_cumulative int_team_season__standings_primary
  int_team_season__table_by_time int_team_season__table_legs int_team_season__table_state
  int_team_season_record int_team_window__metrics mart_competition_fixtures mart_competition_index
  mart_competition_research_list mart_competition_season_summary mart_fixture_standing_context
  mart_head_to_head mart_home_rotation mart_leaderboards mart_match_days mart_matchday_insights
  mart_next_matchday mart_player_career mart_player_competition_benchmarks
  mart_player_fixture_stats mart_player_index mart_player_momentum mart_player_profile
  mart_player_season_record mart_player_squad_benchmarks mart_player_window_metrics mart_standings
  mart_team_competition_benchmarks mart_team_competitions mart_team_fixtures mart_team_index
  mart_team_leaderboards mart_team_momentum_window mart_team_page_window_metrics mart_team_profile
  mart_team_season mart_team_season_insights mart_team_season_record mart_team_window_metrics.
  READER TABLE, models. Changes, team side (counts_in_team_season): int_team_season_record
  (the season's matches, so int_team_season__metrics_cumulative, __metrics, mart_team_season,
  mart_team_profile and every mart on them follow); int_team_season__metrics (matchdays; the
  withhold comparison takes only team-seasons with a leg that counts_in_season);
  int_team_profile__streaks; int_team_season__longest_runs; int_team_season__biggest_results;
  int_team__featured_season (latest match of the season); int_team_window__metrics (this and
  last season); int_team_season__standings_primary (the latest round names the table section);
  mart_player_season_record (team matches); macro team_seasons_without_player_data. Changes,
  player side (counts_in_player_season): int_player_season__metrics, int_player_club_season__metrics,
  int_player_season_position__metrics, int_player_season_record, int_player_profile__contribution
  (its team legs counts_in_team_season), int_player__page_profile (featured season and its
  position; current_club_team_sk stays the latest club match), int_player_window__metrics,
  int_player_squad_window__metrics (team matches counts_in_team_season),
  int_player_season__team (the season's club from counting legs; is_current_team stays the season
  of the latest match), mart_player_profile (modal position read from int_legs__player_match
  instead of every fixture), mart_player_index (club_minutes_this_season). Changes, league side
  (counts_in_season): mart_competition_season_summary; mart_competition_research_list (header
  text; its rows follow the withhold). Unchanged, follow the models above with no own count:
  int_team_season__metrics_cumulative, int_team_season__deserved_vs_actual,
  int_team_competition_benchmark_metrics_long, int_team_competition_benchmarks,
  int_player_competition_benchmark_metrics_long, int_player_competition_benchmarks,
  mart_team_season, mart_team_profile, mart_team_season_insights, mart_team_season_record,
  mart_team_leaderboards, mart_team_window_metrics, mart_team_page_window_metrics,
  mart_team_competition_benchmarks, mart_player_career, mart_player_window_metrics,
  mart_player_competition_benchmarks, mart_player_squad_benchmarks, mart_leaderboards (season
  boards from int_player_season__metrics, match leaders per match), mart_matchday_insights,
  int_player_page__window_seasons (picks windows from the featured season; its earned national
  legs are never domestic league). Unchanged, presence follows the fallback: mart_team_index
  (shown_teams is mart_team_profile), mart_player_index (rows follow mart_player_profile; current
  club from the latest club match). Unchanged, per match or last N by rule (form window keeps
  every match): int_legs__team_from_players, int_player_match__metrics, mart_player_fixture_stats,
  mart_team_fixtures, mart_competition_fixtures, mart_head_to_head, mart_match_days,
  mart_next_matchday, mart_competition_index, int_team_momentum_window,
  int_team_momentum__metrics, int_player_momentum__metrics, mart_player_momentum,
  mart_team_momentum_window. Unchanged, national team only: int_player__national_team_minutes,
  int_team__current_national_competitions. Unchanged, own table filter: int_team_season__table_legs
  (table rounds only), __table_state, __table_by_time (its playoff_wins tie-break reads play-off
  legs by design), int_standings__official_rank, mart_standings, mart_fixture_standing_context,
  int_team_competition_phase__metrics (international table rounds). Unchanged, league activity
  and not a team or player total: mart_home_rotation (finished home matches decide whether a
  league is in season; a play-off is the league playing). Unchanged code, seed effect:
  mart_team_competitions (reached_round_stage_kind becomes table on the rows-150/151 rounds).
  READER TABLE, macros: team_season_counts_from_legs and team_seasons_off_standings change
  (counts_in_season); whole_season_table_seasons and completed_domestic_league_seasons are new;
  team_seasons_without_player_data changes (counts_in_team_season).
  READER TABLE, tests that recompute a season total, pick or window: change in step with their
  model: the two catalogue-formula tests (season, record, contribution, position and window rows;
  momentum, match and phase rows unchanged), assert_competition_season_summary_is_consistent,
  assert_team_form_window_follows_the_rule (season legs), assert_player_position_follows_the_rule,
  assert_player_page_position_follows_the_rule, assert_player_page_choices_follow_the_rule
  (featured pick only), assert_player_page_blocks_follow_the_rule (window minutes),
  assert_player_page_windows (the Appearances card against the played counting matches of the
  window's match list),
  assert_player_season_midfield_role_is_most_frequent, assert_player_season_record_board_ranks,
  assert_team_goals_equal_players_goals (team-season goals),
  assert_team_page_window_rates_inputs_covered (club window branch),
  assert_team_season_off_standings_answer_key, assert_team_season_equals_league_table,
  assert_team_season_blank_exactly_when_withheld, assert_played_midfielders_have_a_role,
  assert_player_season_midfield_role_assumed_only_without_evidence,
  assert_player_season_record_window_follows_team_matches. New: assert_team_season_equals_final_table
  (error), assert_team_season_table_counts_part_of_season (warn),
  assert_domestic_league_rounds_have_a_stage_kind (warn),
  assert_every_player_with_a_match_has_a_profile,
  assert_season_totals_count_only_counting_legs (error: the team-season games count and the
  player-season and club-season appearances equal the count of counting legs; no season-record
  row, biggest win or heaviest defeat is a leg that does not count). Streaks, longest runs, the
  featured season, the standings section and the page windows filter their legs in the model; no
  test recomputes them, and the pre-review comparison against prod measured them.
  assert_team_goals_equal_players_goals leaves out a player-season kept whole.
  Unchanged: assert_team_season_games_not_short_of_standings,
  assert_mart_team_leaderboards_one_leader_per_league, assert_team_table_equals_published_tables
  (follow the macros); assert_season_rates_inputs_covered (follows int_team_season_record);
  assert_season_record_within_one_competition (an upper bound that holds); the per-match, last-N,
  national, international-phase and presence tests (assert_one_featured_season_per_entity,
  assert_team_index_covers_every_team_page, assert_player_index_covers_every_player_page,
  assert_player_has_page, the mart_player_index current-club relationship) follow the models.
  READER TABLE, scripts: every scripts/export_*.py read of the marts above passes the mart's
  values through and computes no season total, match count or presence (grep of scripts/ and
  tests/); tests/test_team_season_withheld_wiring.py pins the macro's SQL text and changes with it.
  generate_metric_sql.py writes select lists only; the leg filter stays in each model's window.
  measured_before (prod against the branch's changed models simulated in dev_scratch over !558's
  ci build ci_mr558_78cd1c2c, 30 Nov): 14 clubs (17 team-seasons) have no leg that counts in a
  season and keep all their legs. 220 player-seasons whose only counting legs are 0-minute bench
  legs keep all their legs (411 legs): counting a bench leg as a counting leg had dropped a
  played play-off (player 379311, Cruz Azul, LMX 2026, 12 minutes) from every played-only total,
  so int_legs__player_match's keep window reads only legs the player played. Presence equals prod: mart_team_index 3,395,
  mart_player_index 19,828, mart_team_profile and mart_team_season 14,303 keys,
  mart_player_profile 273,019 keys, no player whose current club lacks a team page.
  int_knockout_ties (14,216) and mart_home_rotation equal prod. mart_player_season_record equals
  prod (148,618 rows). mart_player_career loses one row: player 92497's only leg for club 2278 in
  LMX 2025 is a play-off, and 2278 is not his current club. Every prod season-record and career
  row of a player-season with no counting leg is on the branch (0 missing).
  layer_rules: check_layer_contract.py; no new model, no partition_by, no per-competition code;
  the seed rows are general round-text patterns.
  deploy_order: models and one seed; the first nightly after the merge rebuilds them.
  data:build:mr builds the branch's models into its own datasets.
  blast_radius: team-season and player-season values change wherever a domestic season held a
  non-table match (13 leagues): totals, rates, season boards, benchmarks, streaks, longest runs,
  biggest results, the season summary, page windows, the season's position and club. Team and
  player presence (mart_team_profile and mart_player_profile team and player sets,
  mart_team_index, mart_player_index) equals prod. int_knockout_ties equals prod.
  mart_team_competitions equals prod except reached_round_stage_kind NULL to table on the
  rows-150/151 rounds, and the 8 APD 2026 Clausura quarter-finalists, whose section now comes
  from their latest counting round, show the Clausura table (group, rank, points).
  mart_team_index moves on 20 APD clubs, not only those 8: standing_group_name, league_position
  and club_order follow the 8 moved clubs, and team_order_in_country, the order within the
  country, follows their table positions for every APD club. Measured before review against
  prod; the MR head lists the numbers.

approved_design:
  - none: no page output changes in site_v2 or the export; mart values change as listed above

depends_on:
  - none: no open merge request; !560 (Pro League halving rows) is merged

shared_files:
  - none: no design baseline changes

decisions_taken: >
  Domestic season totals count only league-table rounds, and a finished season's counts equal its
  final table or are withheld (approved in chat, 29 Nov 2026). A team or player with no counting
  leg in a league-season keeps all its legs of that league-season (approved in chat, 29 and
  30 Nov 2026); for a player, a counting leg is one he played (minutes above 0 or unknown), so a
  bench seat in a league match keeps nothing out (ruled by the coordinating session, 30 Nov 2026).
  A kept team-season's legs count for its players. For a player kept whole, appearances and
  minutes hold his play-off legs while team_matches, the board's minutes floor, holds the team's
  counting legs only. The featured club on a player page stays the latest leg of the featured
  season, like is_current_team. mart_home_rotation stays as
  it is; int_team_season__standings_primary picks the section from counting rounds (ruled by the
  coordinating session, 30 Nov 2026). A round's stage kind comes
  from round_names. A finished domestic league season is one whose every fixture is finished or
  cancelled. A table counts the whole season when one of its rows counts at least as many games as
  the fewest any team of the season played; only there are games_ahead and not_in_table withheld.
  A team-season split over two tables is compared with the sum of its rows. A table that counts a
  league-round shoot-out as won by one goal agrees in that form too. is_current_team stays the
  season of the latest match (ruled by the coordinating session, 29 Nov 2026). The work is one
  merge request over the 400-line guide (approved in chat, 30 Nov 2026). The sentence in
  docs/metrics_context_model.md restates the approved rule (working agreement §10, last line).
  NEW MECHANISM: none. RECURRING COST: two more test queries a night over the leg models and
  fct_standings (about 0.1 GiB).

decisions_reserved:
  - none: questions go to the coordinating session, and its rulings on this reader table land before review.

done_when:
  - dbt parse passes; python -m pytest tests/ -q is green; python scripts/ci_local.py --mr is green.
  - Before review, the branch's simulated marts compared with prod show only the changes above.
  - The merge request pipeline's data:build:mr is green, its tests included.
  - Read from the MR's build: team and player presence equal prod; int_knockout_ties equals prod;
    mart_team_competitions equals prod except reached_round_stage_kind; VfB Stuttgart BL1 2022
    34 / 33 points; FC Twente ED 2022 34 / 64; BPL 2024 Antwerp and Charleroi and BPL 2025 Gent
    and Genk shown; BPL 2023 Genk and Gent and VL 2022 AC Oulu and Inter Turku withheld.

amendments:
  - 2026-11-30: + dbt_project/tests/assert_player_page_windows.sql — authority: review round 3 approved in chat, 30 Nov 2026; content: the MR build (pipeline 3132011791) failed two tests the pre-review work missed. The reader sweep missed assert_player_page_windows, which compared the club tab's Appearances card with every played row of the window's match list, play-offs included (1,349 players); it now counts played rows whose leg counts_in_player_season. The prod comparison did not cover int_player_profile__contribution's join of player legs to counts_in_team_season team legs, which dropped the play-off legs of a player kept whole (50 catalogue-formula rows); the join now reads every team leg, and team_seasons_without_player_data keeps the counting filter.
