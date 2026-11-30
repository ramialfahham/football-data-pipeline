# Task contract — the reference-fact test: real football facts against what the marts serve

objective: >
  Every test so far checks the warehouse against our own rules, none against reality. A seed of
  real football facts, each with its source (champions and cup winners, first and last in the
  final table with the champion's points, top scorers and their goals, and whole team-season
  records), and one generic dbt test that fails the build when a mart the site reads shows a
  different value or no value. Values come from the truth audit of 30 Nov 2026, which checked 466
  facts against Wikipedia, plus the season articles for three points deductions outside its
  sample. Also fixes a stale fact the test exposes: the 2025 Africa Cup of Nations final, whose
  on-pitch result (Senegal 1-0 after extra time) the Court of Arbitration for Sport reinstated on
  24 Nov 2026.

refs: >
  #372 (architecture audit). The reference-fact test was approved in chat, 30 Nov 2026, as the
  approved exception to the freeze on new process machinery: it checks facts, not process.

scope_paths:
  - .claude/task/372-reference-facts/
  - dbt_project/seeds/reference_facts.csv
  - dbt_project/tests/assert_marts_match_reference_facts.sql
  - dbt_project/seeds/schema.yml
  - dbt_project/seeds/fixture_result_corrections.csv
  - dbt_project/seeds/team_index_answer_key.csv
  - dbt_project/models/2_base/api_football/base_apif__fixtures_next.sql
  - dbt_project/models/4_intermediate/shared/int_pipeline__corrections_no_longer_needed.sql
  - dbt_project/tests/assert_result_corrections_applied.sql

impact_map: >
  writers: base_apif__fixtures_next is the only model that applies fixture_result_corrections.
  The new optional column status_short of that seed sets the match status where it differs from
  the provider's; one row uses it (fixture 1508003). The new seed reference_facts and the new test
  write nothing.
  downstream: `dbt ls --select base_apif__fixtures_next+ --resource-type model` lists 108 models,
  35 of them marts. Only fixture 1508003 changes, from status AWD 0-3 (Morocco) to AET 1-0
  (Senegal, home side 13). Measured in prod base_apif__fixtures_next: provider status WO, provider
  score 0-3, 20 provider events with one goal. As a played match it now counts in the AFCON 2025
  totals of both teams and their players, and Senegal carries cup_status winners in
  mart_team_competitions and championship_stage 7 in mart_team_index; Morocco carries the final.
  team_index_answer_key's AFCON 2025 row moves to Morocco 6 (final) and gains Senegal 7 (final
  won). The test reads mart_standings, mart_team_competitions, mart_team_profile and
  mart_leaderboards and writes nothing.
  layer_rules: a seed column read in base; no new model; no partition_by or cluster_by.
  deploy_order: none needed. The status column is optional and read only by this MR's code; prod
  changes at the first nightly after the merge.
  blast_radius: one fixture's status, score and winner and the AFCON 2025 values computed from it.
  Every other row of every model is unchanged.

reader_sweep: >
  fixture_result_corrections, `grep -rn fixture_result_corrections` over dbt_project/, scripts/,
  tests/, docs/ and .gitlab-ci.yml: base_apif__fixtures_next (applies it, changed here),
  int_pipeline__corrections_no_longer_needed (says when a row is no longer needed, changed here: a
  row that sets a status stays needed until the provider carries that status),
  assert_result_corrections_applied (checks each row is applied and valid, changed here: the
  status is checked as applied, and is allowed only on a row that is no award, as FT, AET or PEN),
  base_apif__fixtures_checked, mart_competition_research_list and
  assert_extra_time_goals_counted_in_score (name the seed in text only, unchanged), seeds/schema.yml
  (column docs and types, changed here), scripts/check_research_fix_mr.py and its two pytest files
  (a research-fix MR may not change the header; this MR is no research-fix MR, and their fixtures
  are their own). The status column reaches status_short and status_long of base and
  fct_fixture; status_long has no reader outside dbt.
  team_index_answer_key: read only by assert_team_index_stage_answer_key, unchanged here.
  Points deductions (standings_points_adjustments): read by int_team_season__table_state,
  int_team_season__metrics through team_seasons_off_standings, and seven tests. The team-profile
  points are the catalogue metric points_won, the points won on the pitch, by definition; the
  table points (mart_standings, mart_team_competitions) apply the deductions.

approved_design:
  - none: no page output changes

depends_on:
  - none: no code of an open merge request is used. The test is green only after the title-rule
    merge request of the round-types session and a nightly that includes !562; this MR merges
    after both.

shared_files:
  - none: no design baseline, pin or font-coverage file changes

decisions_taken: >
  The reference-fact test (approved in chat, 30 Nov 2026) is one seed and one test. A fact is
  one row: league_code, season, fact, table_name (the table the fact is about, as the provider
  names it), subject_id (a team or player id), expected_value, source, working. Fact kinds and
  where each is checked: title, cup_status winners in mart_team_competitions, and no other team of
  a league-season in the seed carries it; table_first and table_last, the team's place at the top
  or bottom of the named table in mart_standings; played, wins, draws, losses, goals_for,
  goals_against and points, the team's row of the named table in mart_standings and in
  mart_team_competitions, and in mart_team_profile where the team stands in that table only
  (there, points are checked as points won on the pitch, 3 per win and 1 per draw from the same
  seeded wins and draws, the catalogue definition of the profile's points); top_scorer, rank 1 of
  the season goals board in mart_leaderboards, and no other player of a seeded league-season holds
  it; goals, the player's goals on that board. A missing served row fails like a wrong value.
  Every expected value is the real one: the audit's verified values, the three scorer totals it
  found wrong set to the official figure. Left out: Liga MX 2024-25 and 2025-26 and Argentina
  2025 tables and scorers (a season of two tournaments matches no official table), the facts the
  audit found absent (the Liga MX and Argentina Apertura titles, MLS Cup 2024, the 2025 UEFA
  Nations League final, the K League 1 2025 and Veikkausliiga 2025 and 2026 scorer boards).
  The team-index answer key stays separate: its values are on the Teams page's own round scale,
  and its window check reads no key and stays either way.
  Fixture 1508003 takes the CAS award by a new optional status_short column in
  fixture_result_corrections, because the provider files the match as a walkover and no existing
  column can say it was played to the end after extra time.
  Threshold declarations: no new mechanism class (a seed and a singular test, the kinds every
  answer key uses). Recurring cost: the test reads four marts on every data build; its dry run is
  recorded in review.md before review, under 1 GB per run.
  The team-profile points are checked as points won on the pitch (3 per win, 1 per draw from the
  seeded wins and draws), the official points after deductions against mart_standings and
  mart_team_competitions; no mart changes (route A, coordinator ruling, 30 Nov 2026).

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - The test, compiled and run read-only against prod, fails only on the facts the open fixes
    cover (the six domestic play-off "Winners", the play-off totals of !562, the AFCON final) and
    on nothing else.
  - The same test with one expected value changed returns that row.
  - python scripts/ci_local.py --mr is green.
  - The MR pipeline is green, data:build:mr included, or waits only on the title-rule MR and a
    nightly that includes !562.

amendments: (none)
