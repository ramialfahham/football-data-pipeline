# Task contract — a domestic league's final makes a champion only where the league declares it; play-off rounds get their stage kind

objective: >
  A domestic league's final crowns a champion only where that league declares its final in its
  own round_names row; an undeclared final makes no title. Cups and international competitions are
  unchanged. Today the Team page shows "Winners" for the winner of a relegation, promotion or
  Conference League play-off final (BL1 2025 Paderborn, BL2 2025 Fürth, L1 2025 Nice, LP 2025 Casa
  Pia, BPL 2025 Lommel, ED 2025 Ajax); after this MR they show "Through". MLS, Liga MX, Argentina
  and J1 2026 declare their finals and keep "Winners". Every play-off round of a domestic league
  also gets a stage kind. The Eredivisie "Relegation Round" of 2022-24, one round name for a
  three-stage bracket, is a play-off filed unsplit: it builds no ties and is not a team's reached
  round. Conference League play-off finals are knockout.

refs: >
  #372, fix 1, the round-type MR (the round_names rows dropped from the season-totals MR). The
  title rule is the coordinating session's ruling of 30 Nov 2026. The playoff_unsplit kind is
  approved in chat, 29 Nov 2026. The work list is the rows of the warn test
  assert_domestic_league_rounds_have_a_stage_kind.

scope_paths:
  - .claude/task/372-round-types/
  - dbt_project/seeds/round_names.csv
  - dbt_project/seeds/schema.yml
  - dbt_project/models/2_base/api_football/base_apif__fixture_rounds.sql
  - dbt_project/models/2_base/api_football/base.yml
  - dbt_project/models/3_core/core.yml
  - dbt_project/models/4_intermediate/shared/int_round_names.sql
  - dbt_project/models/4_intermediate/shared/int_round_names.yml
  - dbt_project/models/5_marts/shared/mart_team_competitions.sql
  - dbt_project/models/5_marts/shared/shared.yml
  - dbt_project/tests/assert_cup_status_follows_the_reached_tie.sql
  - dbt_project/tests/assert_team_competitions_knocked_out_has_no_later_fixture.sql

impact_map: >
  THE RULE. mart_team_competitions gives cup_status winners for a won final of one tie outside a
  qualifying competition, and for a domestic league only when the final's round_names row is the
  league's own (league_code filled). base_apif__fixture_rounds and int_round_names gain
  is_named_by_competition, true when the row that names the round is the competition's or its
  season's own. int_round_names carried no trace of which row matched, hence the column.
  writers: round_names (seed) gains rows 152-166. General rows name the play-off rounds of the
  domestic leagues: APD phase knockouts and the phase final, relegation rounds and deciders,
  relegation-round quarter- and semi-finals, Conference League play-offs including their final
  (knockout), MLS Cup rounds except the best-of-three Round 1, Liga MX play-ins and
  reclassification, and placement matches ("5th place"). ED row 160 gives the ED "Relegation
  Round" the kind playoff_unsplit. The declarations, kind final: MLS "Final" and "MLS Cup - Final";
  LMX and APD "Final" and "Apertura/Clausura - Final"; APD 2025 "1st Phase - Final" (the 2025
  Apertura); J1 2026 "Final" (the one season J1 was decided by a final). Each declaration carries
  the label the general row gives the same text today, so no label changes. Simulated on prod's
  round texts, every kind change lands in a domestic league; no cup, international or table round
  changes kind.
  downstream: `.venv/Scripts/dbt.exe ls --select round_names+ --resource-type model --project-dir
  dbt_project` lists 84 models. Of those, int_round_names+ and int_knockout_ties+ are:
  int_knockout_ties int_round_names int_standings__official_rank
  int_team_competition_benchmark_metrics_long int_team_competition_benchmarks
  int_team_competition_phase__metrics int_team_season__deserved_vs_actual
  int_team_season__standings_primary int_team_season__table_by_time int_team_season__table_legs
  int_team_season__table_state mart_competition_fixtures mart_competition_index
  mart_competition_research_list mart_fixture_standing_context mart_match_days
  mart_matchday_insights mart_next_matchday mart_player_index mart_standings
  mart_team_competition_benchmarks mart_team_competitions mart_team_index mart_team_profile
  mart_team_season mart_team_season_insights. mart_team_competitions+ is mart_team_index and
  mart_player_index.
  READER TABLE (every reader of round_stage_kind, int_round_names, base_apif__fixture_rounds and
  int_knockout_ties, from the lineage above and a grep of models, macros, tests, scripts and
  site_v2). Changes: base_apif__fixture_rounds and int_round_names (new column);
  int_knockout_ties (builds ties for the newly kinded knockout, final and placement rounds);
  mart_team_competitions (the title rule; the reached round leaves out playoff_unsplit as it
  leaves out placement, unless the unsplit play-off is the only round the team played, so a club
  in the league only for its play-off keeps its row, its reached stage kind NULL as on prod); tests assert_cup_status_follows_the_reached_tie and
  assert_team_competitions_knocked_out_has_no_later_fixture (mirror the reached-round rule; the
  first accepts winners or through for a won tie, so the title rule needs no change there).
  Unchanged, because they compare the kind only with table and no round gains or loses table:
  fct_fixture (is_table_shootout; it passes round_stage_kind on), int_legs__team_match
  (counts_in_season and its two derivatives, so every season total), int_team_season__table_by_time
  (:126, :239), int_team_season__table_legs, int_team_season__table_state,
  int_team_competition_phase__metrics, int_team_competition_benchmark_metrics_long,
  mart_team_competition_benchmarks, mart_team_index :450/:483, tests
  assert_competition_season_summary_is_consistent,
  assert_team_benchmark_international_pool_is_the_league_phase,
  assert_team_benchmark_round_stage_kind_follows_the_phase, assert_team_metrics_follow_catalogue_formula,
  assert_team_page_window_rates_inputs_covered. Unchanged, because they read final and winners
  only for the top continental club cups, where nothing changes: mart_team_index :126 and :148,
  :411-413, tests assert_team_index_cup_rounds_scored, assert_team_index_one_winner_per_cup_season,
  assert_team_index_stage_answer_key. Unchanged, label only: mart_competition_fixtures,
  mart_next_matchday, assert_every_round_text_resolves (no label changes). Unchanged, hold:
  assert_team_competitions_one_winner, team_competitions_winners_only_in_a_final,
  team_competitions_cup_status_only_in_a_round_of_ties, the accepted_values on
  reached_round_stage_kind (the mart shows playoff_unsplit as NULL), assert_team_index_covers_every_team_page
  (the play-off-only clubs keep their row), assert_knockout_tie_has_one_winner
  and the int_knockout_ties grain (simulated: 0 failures on the new ties; the only ties of more than
  two legs are the MLS best-of-three series, left without a kind). Unchanged, null check:
  assert_domestic_league_rounds_have_a_stage_kind (warn; after this MR it lists only MLS 2023-24
  "MLS Cup - Round 1"). Unchanged, pass-through: scripts/export_site_data.py and site_v2
  TeamCompetitions.astro (read reached_round_stage_kind and cup_status).
  WHO GAINS / WHO LOSES, mart_team_competitions, measured against prod (a SQL simulation of the
  seed match and the mart on prod's fixtures; its "before" side equals prod on every domestic row,
  0 mismatches over 2,925 rows; re-measured with the mart run on the merge request's build tables,
  the same rows):
    | change | rows | who |
    | loses Winners, shows Through | 6 | BL1 2025 Paderborn, BL2 2025 Fürth, BPL 2025 Lommel, ED 2025 Ajax, L1 2025 Nice, LP 2025 Casa Pia |
    | gains Winners | 3 | MLS 2022 Los Angeles FC, 2023 Columbus Crew, 2024 LA Galaxy: the MLS Cup finals, which had no kind on prod |
    | status none -> Knocked out | 85 | BL1, BL2, BPL, ED, KL1, L1, LMX, LP, MLS, SA, VL play-off losers |
    | status none -> Through | 36 | BL1, BL2, BPL, ED, KL1, L1, LP, SA, VL play-off winners |
    | kind none -> knockout, status stays none (two-legged ties level on goals, decided by away goals) | 4 | BL1 2019 Bremen, Heidenheim; L1 2020 Nantes, Toulouse |
    | reached round moves from a placement match to the last table matchday (standing shown) | 16 | J1 2026 |
  The 18 ED 2022-24 rows of clubs whose only matches in the league-season are the unsplit play-off
  are unchanged: same reached round, stage kind NULL, status none.
  Every winners row of MLS, Liga MX, Argentina and J1 on prod is unchanged. No team-season gains
  or loses a match in any season total; no table round changes kind.
  layer_rules: a seed, a column passed from base to intermediate, one case and one filter in a
  mart, two mirror tests; check_layer_contract applies unchanged.
  deploy_order: none needed; the seed and the models build together in the 04:00 nightly.
  blast_radius: mart_team_competitions, 150 rows as above; int_knockout_ties gains the ties of the
  newly kinded rounds (264 team rows simulated, none lost); mart_team_index and mart_player_index
  unchanged.

depends_on:
  - none: no open merge request

shared_files:
  - none: no design baseline changes

decisions_taken: >
  The title rule as ruled by the coordinating session, 30 Nov 2026: the declaration is a
  league-specific round_names row of kind final, no new seed or registry column. J1's declaration
  is scoped to 2026 and APD's "1st Phase - Final" to 2025, the seasons whose format the final
  decided. The playoff_unsplit kind and its ED row, approved in chat, 29 Nov 2026. MLS "Round 1"
  (a best-of-three series in 2023-24) gets no kind: ties are decided over aggregate goals, which
  names the wrong winner of a series (Vancouver 2024); reported to the coordinating session. No
  new check (the freeze of 30 Nov 2026).

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - dbt parse passes; sqlfluff on the changed models and tests is clean;
    python scripts/ci_local.py --mr is green.
  - Before review, the simulated mart compared with prod shows only the table above.
  - The merge request pipeline's data:build:mr is green, its tests included.
  - Read from the MR's build: mart_team_competitions differs from prod only in the rows above
    (plus the main-branch table kinds of APD, BPL and KL1 that prod's last nightly predates); the
    six 2025 play-off winners show through; int_knockout_ties gains only ties of the newly kinded
    rounds.

amendments: (none)
