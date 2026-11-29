# Task contract — one not-null test per model

objective: >
  Cut the nightly's BigQuery test spend with no loss of coverage. Every column `not_null` test
  (1,044 today, one query each, most billed at BigQuery's 10 MiB minimum) becomes an entry in one
  `not_null_columns` test per model or seed (191), which checks all of them in one scan and returns
  one row per column that has NULLs, with the count.

refs: >
  #367, the BigQuery cost work. Measured in the prod nightly: the 1,044 not_null tests bill
  11.9 GiB a night; the expected saving is about 9 GiB a night.

scope_paths:
  - .claude/task/367-not-null-per-model/
  - dbt_project/tests/generic/not_null_columns.sql
  - dbt_project/models/1_staging/api_football/stg_apif__generic.yml
  - dbt_project/models/2_base/api_football/base.yml
  - dbt_project/models/3_core/core.yml
  - dbt_project/models/4_intermediate/domestic_league/team_season/int_team_season.yml
  - dbt_project/models/4_intermediate/shared/int_competition_benchmarks.yml
  - dbt_project/models/4_intermediate/shared/int_competition_season__player_stat_corrections.yml
  - dbt_project/models/4_intermediate/shared/int_knockout_ties.yml
  - dbt_project/models/4_intermediate/shared/int_legs.yml
  - dbt_project/models/4_intermediate/shared/int_momentum.yml
  - dbt_project/models/4_intermediate/shared/int_momentum_window.yml
  - dbt_project/models/4_intermediate/shared/int_pipeline__corrections_no_longer_needed.yml
  - dbt_project/models/4_intermediate/shared/int_player_club_season.yml
  - dbt_project/models/4_intermediate/shared/int_player_match.yml
  - dbt_project/models/4_intermediate/shared/int_player_page.yml
  - dbt_project/models/4_intermediate/shared/int_player_profile.yml
  - dbt_project/models/4_intermediate/shared/int_player_season__team.yml
  - dbt_project/models/4_intermediate/shared/int_player_season_position.yml
  - dbt_project/models/4_intermediate/shared/int_round_names.yml
  - dbt_project/models/4_intermediate/shared/int_season_record.yml
  - dbt_project/models/4_intermediate/shared/int_standings__official_rank.yml
  - dbt_project/models/4_intermediate/shared/int_standings__section_kinds.yml
  - dbt_project/models/4_intermediate/shared/int_team_index__round_values.yml
  - dbt_project/models/4_intermediate/shared/int_team_profile.yml
  - dbt_project/models/4_intermediate/shared/int_team_season_records.yml
  - dbt_project/models/4_intermediate/shared/team/int_team_market_value.yml
  - dbt_project/models/5_marts/domestic_league/domestic_league.yml
  - dbt_project/models/5_marts/shared/shared.yml
  - dbt_project/seeds/schema.yml
  - dbt_project/docs/engineering_standards.md
  - tests/test_not_null_columns.py
  - tests/test_staging_key_tests_moved.py
  - tests/test_team_season_withheld_wiring.py
  - tests/test_lineup_ties_wiring.py

impact_map: >
  writers: none changed. No model, seed, macro or source SQL changes; the 28 YAML files change
  only their test declarations. `dbt parse` on main and on this branch: 151 models, 40 seeds and
  12 sources on both; tests 2,211 on main (1,044 not_null) and 1,358 here (191 not_null_columns).
  downstream: none. Tests write no table (no not_null test stores failures today, and the new test
  does not either), so no mart, export or page reads anything this changes.
  coverage: the parsed manifests of main and this branch give the same 1,044
  (model, column, where) triples; the other 1,167 tests have identical nodes and configs. The
  comparison is in acceptance_evidence.md.
  behaviour: severity stays error on all 191 (all 1,044 are error today); store_failures stays off.
  A column with a `where` today keeps it inside its own count (`countif(col is null and (where))`),
  which counts the same rows as dbt's filtered subquery, a NULL condition included. A failure now
  reports the number of columns with NULLs, not the number of NULL rows; the test's rows name each
  column and its NULL count. No one-off not_null test stays: none carries a config that merging
  would change.
  layer_rules: check_layer_contract.py reads model SQL and folders only; no rule applies to tests.
  deploy_order: nothing deployed changes; the first nightly after the merge runs the new tests.
  blast_radius: none in data. Test count and the nightly's test bytes go down.

approved_design:
  - none: no page output changes

depends_on:
  - none: no merge request this needs is open

shared_files:
  - none: no design baseline changes

decisions_taken: >
  The CPO approved replacing the one-column not_null tests with one generic test per model with the
  same coverage (approved in chat, 29 Nov 2026; issue #367).
  NEW MECHANISM, declared: the generic test `not_null_columns` (dbt_project/tests/generic/), under
  the same approval. Form: declared once per model under its `tests:`, named
  `not_null_columns_<model>`, with the columns listed by name; a column checked only on some rows
  is a `name` and `where` pair. Listed, not derived: dbt 1.7 keeps no column-level test in the
  graph, so deriving would need a second marker on every column; a list is read by dbt itself and
  checked by tests/test_not_null_columns.py against the model's columns.
  RECURRING COST, declared: lower. The nightly's 1,044 not_null queries become 191; the MR head
  gives the measured bytes before and after.
  Size: the YAML test declarations are tests, so the 400-line cap does not count them
  (working_agreement §10 Unclear cases, classified by the coordinating session, 29 Nov 2026).

decisions_reserved:
  - none: questions go to the coordinating session.

done_when:
  - The manifest comparison of main and this branch gives 1,044 equal triples and 1,167 identical
    other tests.
  - python -m pytest tests/ -q is green.
  - python scripts/ci_local.py --mr is green.
  - The merge request pipeline's data:build:mr is green.

amendments: >
  + tests/test_lineup_ties_wiring.py, under the task's own approval (approved in chat,
  29 Nov 2026): it pins that stg_apif__lineups has no model-level test, and that model's
  not_null_columns test now sits there.
