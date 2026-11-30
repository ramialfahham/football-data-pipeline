# Task contract — every round declares whether it counts in team and in player totals; J1 2026's play-off matches count for players

objective: >
  A season record holds exactly the matches the competition itself counts in its official totals:
  for teams its official table, for players its official player statistics, declared per league
  and season in round_names. Every round_names row declares both answers explicitly, in two
  columns with no blanks: counts_in_team_totals and counts_in_player_totals. Table rows are
  true/true, every other row false/false, and J1 2026's Final and placement play-offs false/true:
  they count in a player's season totals and never in a team's. Today Tanimura (player 352457)
  shows 9 J1 2026 goals where the official count is 10 (his tenth is in the "13th place"
  play-off), and Léo Ceará shows 18 appearances where the official count is 20 (the two Final
  legs). After this MR they show 10 and 20. Nothing else changes in any league-season, J1 2026's
  team-season records included; the regional tables stay at 18 played. round_stage_kind keeps
  deciding titles and reached rounds only.

refs: >
  #372, fix 1 follow-up, briefed and ruled by the coordinating session, 30 Nov 2026. The rule text
  of docs/metrics_context_model.md section 4 is approved in chat, 30 Nov 2026. The official
  source: J.League counts its 2026 player totals "including the play-off round from 30 May"
  (jleague.jp/news/article/33955); Léo Ceará's official line is 20 appearances
  (jleague.jp/player/1600257), Yuya Yamagishi's 19 (jleague.jp/player/1503339), each the regional
  matches plus the two play-off legs.

scope_paths:
  - .claude/task/372-j1-player-totals/
  - dbt_project/seeds/round_names.csv
  - dbt_project/seeds/schema.yml
  - dbt_project/models/2_base/api_football/base_apif__fixture_rounds.sql
  - dbt_project/models/2_base/api_football/base.yml
  - dbt_project/models/3_core/fct_fixture.sql
  - dbt_project/models/3_core/core.yml
  - dbt_project/models/4_intermediate/shared/int_legs__team_match.sql
  - dbt_project/models/4_intermediate/shared/int_legs__player_match.sql
  - dbt_project/models/4_intermediate/shared/int_legs.yml
  - dbt_project/models/docs/shared_columns.md
  - dbt_project/tests/assert_season_totals_count_only_counting_legs.sql
  - dbt_project/tests/assert_team_goals_equal_players_goals.sql
  - docs/metrics_context_model.md

impact_map: >
  THE RULE. round_names gains two boolean columns, both declared on every row (not_null test):
  counts_in_team_totals, true where the competition counts the round's matches in its official
  table, and counts_in_player_totals, true where it counts them in its official player
  statistics. base_apif__fixture_rounds takes both from the one row that names the round (the row
  that gives the label and the kind); fct_fixture passes them on, false for a round no row names.
  int_legs__team_match: counts_in_season reads counts_in_team_totals where it read
  round_stage_kind = 'table', for a domestic league match; a match of a cup or tournament still
  counts whatever its round, as today, because the general knockout and final rows name cup
  rounds and league rounds alike. counts_in_team_season keeps its fallback (a team-season with no
  counting match keeps all its matches). int_legs__player_match: counts_in_player_season is
  counts_in_team_season, or a match outside a domestic league or with counts_in_player_totals,
  or, as today, every match of a player-season with no played counting match. Keeping the
  counts_in_team_season term keeps the fix-1 ruling that a club in a league only for its play-off
  keeps its season, for its players too; since no row is true/false, the term adds nothing beyond
  it.
  writers: round_names.csv gains both columns on all 124 rows: the rows of stage kind table are
  true/true, every other row false/false, except J1 2026's row 166 (the Final, kind final) and two
  new rows, 167 "^3rd place$" with the label general row 70 gives it today (roundThirdPlace,
  Third-place play-off) and 168 "^\d+(st|nd|rd|th) place$" with no label as general row 159 today,
  both kind placement, which are false/true. No stage kind and no label changes.
  ZERO-DIFF BY CONSTRUCTION: for every row except 166-168, counts_in_team_totals equals
  (stage_kind = 'table') and counts_in_player_totals equals it too, so counts_in_season and every
  team number are the same as today for every league-season, and counts_in_player_season changes
  only on the legs of J1 2026's Final and placement rounds.
  downstream: `.venv/Scripts/dbt.exe ls --project-dir dbt_project --select round_names+` lists 985
  nodes, 77 models: every reader of fct_fixture. Readers of the new columns: fct_fixture
  (pass-through), int_legs__team_match and int_legs__player_match only. fct_fixture's other
  readers gain two columns; none lists its columns positionally.
  READER SWEEP (grep of models, macros, every test under dbt_project/tests and tests/, scripts).
  round_names: read by base_apif__fixture_rounds only; scripts/check_copy_gate.py reads the CSV by
  column name (csv.DictReader); tests/test_governance_hooks.py and
  tests/test_research_fix_merge_hook.py name the file only. counts_in_season and
  counts_in_team_season, readers that follow them unchanged: int_legs__player_match,
  int_team_season_record, the team-season and team-window models and marts, tests
  assert_season_totals_count_only_counting_legs, assert_competition_season_summary_is_consistent,
  assert_team_metrics_follow_catalogue_formula. counts_in_player_season, readers that follow it:
  int_player_season__metrics, int_player_club_season__metrics, int_player_profile__contribution,
  int_player_season_position__metrics, int_player_season_record, int_player_season__team,
  int_player_squad_window__metrics, int_player_window__metrics, int_player__page_profile,
  mart_player_index, mart_player_profile, tests assert_season_totals_count_only_counting_legs
  (its header restates the rule), assert_player_metrics_follow_catalogue_formula,
  assert_played_midfielders_have_a_role, assert_player_page_blocks_follow_the_rule,
  assert_player_page_choices_follow_the_rule, and assert_team_goals_equal_players_goals, which
  compares a team-season's goals with its players' goals at the club: it now takes off the goals
  of the legs that count for the player but not for the team, so both sides hold the same
  matches. UNCHANGED, BECAUSE: the squad floor (int_player_squad_window__metrics,
  mart_player_season_record, int_player_season_record) and the no-player-data coverage rule
  (macros/team_seasons_without_player_data) keep reading the team's counting matches, because
  they describe the club season, not player totals. round_stage_kind readers (title, reached round,
  ties, table models): untouched; no kind changes.
  WHO GAINS / WHO LOSES: prod's nightly predates !562 and !564, so prod's legs carry no counting
  columns; the diff is the old and the new expressions over the same build. Measured before
  review on a build of main's content (ci_mr565): 740 player legs change, all J1 2026; 354 J1
  2026 player-seasons change, 0 elsewhere; +57 goals; Tanimura 9 -> 10; 0 team legs change.
  Re-measured on the merge request's build.
  layer_rules: two seed columns, a pass-through in base and core, the counting expressions in two
  intermediate models; check_layer_contract applies unchanged. No competition named in SQL.
  deploy_order: none needed; the seed and the models build together in the 04:00 nightly.
  blast_radius: J1 2026 player-season totals and the player pages, leaderboards and benchmarks
  built on them; fct_fixture gains two columns; no team number changes.

depends_on:
  - none: !564 is merged (main 04922521)

shared_files:
  - none: no design baseline changes

decisions_taken: >
  Two declared columns on every round_names row, no default from the stage kind, ruled by the
  coordinating session, 30 Nov 2026. The cup term (a match outside a domestic league counts
  whatever its round) stays: the general knockout and final rows serve cups and leagues alike, so
  a row cannot declare a cup round's counting. The rule text of docs/metrics_context_model.md
  section 4, approved in chat, 30 Nov 2026, replaces the sentence that limited a domestic league's
  season record to its table rounds; the column docs and the test header say the same with no
  league named. The J1 2026 Final is in this MR (coordinator ruling, 30 Nov 2026). The reference
  fact for a Final scorer waits for MR 565 (the reference seed is not on main). The not_null test
  on the two columns is the one check this ruling adds; no test ties counts_in_team_totals to the
  stage kind (no new checks during the freeze; the phase-dimension MR replaces both), ruled by the
  coordinating session, 30 Nov 2026.

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - dbt parse passes; sqlfluff on the changed models and tests is clean;
    python scripts/ci_local.py --mr is green.
  - Before review: every round_names row except 166-168 has counts_in_team_totals =
    counts_in_player_totals = (stage_kind = 'table'); the measurement above holds.
  - The merge request pipeline is green, data:build:mr and its tests included; read from the MR's
    build: 0 team legs and 0 player legs outside J1 2026 change, Tanimura 10 goals, Léo Ceará 20
    appearances.

amendments:
  - 2026-11-30: + dbt_project/tests/assert_team_goals_equal_players_goals.sql — authority: ruled by
    the coordinating session, 30 Nov 2026, on review round 1's blocking finding; content: the test
    compared a team-season's goals with players' goals that now include J1 2026's play-off legs, so
    it takes those legs' goals off the player side and compares the same matches.
