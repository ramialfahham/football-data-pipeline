# Task contract — ingest: typed key columns and one latest-payload read per table

objective: >
  Cut what the nightly ingest reads from BigQuery. (1) The loaders of RAW_APIF_PLAYERS and
  RAW_APIF_SQUADS write the keys the skip lookups need as typed columns, and the four lookups read
  those columns instead of the JSON payload once every row carries them. (2) The per-league
  latest-payload reads of RAW_APIF_FIXTURES_NEXT and RAW_APIF_LEAGUES become one read per table
  per pass, split by league in Python.

refs: >
  #367, BigQuery cost. Measured on the 28 and 29 Nov 2026 nightlies from the job list
  (fdp-nightly ingest phase, 04:01-05:29 UTC): 406 ingest queries a night, 20.2 and 20.4 GiB.
  The four payload key lookups bill 15.9 GiB; the 384 per-league latest-payload queries 3.3 GiB.

scope_paths:
  - .claude/task/367-ingest-key-columns/
  - ingestion/api_football/bigquery.py
  - ingestion/api_football/completeness.py
  - ingestion/api_football/ingest_plan.py
  - ingestion/api_football/orchestrator.py
  - ingestion/api_football/loads/context.py
  - ingestion/api_football/loads/fixtures.py
  - ingestion/api_football/loads/squads.py
  - ingestion/api_football/loads/player_squads.py
  - ingestion/api_football/loads/player_universe.py
  - docs/data_contract.md
  - tests/test_ingest_key_columns.py
  - tests/test_ingestion_read_hoisting.py
  - tests/fixtures/apif/squads_cwc_sample.json
  - tests/test_fixtures_cache_skip.py
  - tests/test_fixtures_snapshot_completeness.py
  - tests/test_per_team_completeness.py
  - tests/test_player_squads_catchup.py
  - tests/test_squad_players_rows.py

impact_map: >
  writers: RAW_APIF_PLAYERS is written by ingestion/api_football/loads/squads.py
  (load_json_payload_rows_to_bq) and by the one-time scripts/diagnostics/reshape_players_to_team_season.py,
  which has already run and is not changed. RAW_APIF_SQUADS is written only by
  ingestion/api_football/loads/player_squads.py (load_json_to_bq). Both loads gain the key columns
  with schema_update_options ALLOW_FIELD_ADDITION, so the first nightly after the merge adds the
  nullable columns itself. RAW_APIF_FIXTURES_NEXT and RAW_APIF_LEAGUES: writers unchanged, only
  their readers change.
  downstream: `.venv/Scripts/dbt.exe ls --project-dir dbt_project --select
  "source:api_football.raw_apif_players+1" "source:api_football.raw_apif_squads+1" --resource-type model`
  → football_data_pipeline.1_staging.api_football.stg_apif__players,
  football_data_pipeline.1_staging.api_football.stg_apif__squads. stg_apif__players selects named
  columns from the source; stg_apif__squads has `select *` only in its src CTE and its next CTE
  selects named columns, so neither output schema changes. dbt_project/tests/assert_squads_read_per_team.sql
  reads named payload paths. No dbt model, test or mart changes.
  layer_rules: none apply; no dbt file changes (check_layer_contract.py unaffected).
  deploy_order: safe in either order. Before the columns exist, or while any row lacks them, each
  lookup runs its current payload query, so results and cost equal today's. A backfill of old rows
  is a prod write and goes to the coordinator; until it runs, part (1) saves nothing and part (2)
  saves its full amount. No ingest run between merge and backfill reads wrong keys.
  blast_radius: none for data. The lookups decide which provider calls the nightly skips; the
  typed path returns the same key sets as the payload path, pinned by tests on the loader's key
  derivation. The batched reads return the same per-league payload as the per-league reads.

approved_design:
  - none: no page output changes

depends_on:
  - none: the only open merge request, !555, changes dbt tests and no ingestion file

shared_files:
  - none: no design baseline or chart file changes

decisions_taken: >
  Typed key columns at landing: the mechanism is approved in chat, 2026-11-29. It covers the
  columns keys_written and team_seasons (one team_id, season and player_ids entry per response
  block) on RAW_APIF_PLAYERS and keys_written, season and team_ids on RAW_APIF_SQUADS, the
  ALLOW_FIELD_ADDITION load option that adds them, and the per-lookup check that reads the payload
  while any row has no keys_written. Every loaded row is marked, whatever its payload holds, so the
  check does not depend on every payload having keys. NEW MECHANISM declared: typed key columns on
  raw tables, under that approval. No other new mechanism.
  One read per table per pass for the latest per-league payloads: an engineering call under the
  same #367 cost work. RECURRING COST: lower only; no new job, no schedule change. The one new
  query is the per-lookup check, a COUNTIF over the keys_written column (4-5 a night, the 10 MB
  minimum each).
  The completeness query's TRANSFERS and COACHES blocks (0.23 GiB a night) and the coverage and
  crest reads keep reading the payload; they are not key lookups.
  docs/data_contract.md gets the new columns in its column table, described in plain sentences.

decisions_reserved:
  - >
    The backfill of the key columns for rows written before the change (ALTER TABLE ADD COLUMN and
    one UPDATE per table) is a prod write. The exact statements and their dry-run bytes go to the
    coordinator; this task does not run them.

done_when:
  - full pytest passes
  - python scripts/ci_local.py --mr passes
  - dry runs of the batched reads and of the backfill statements recorded in the merge request
  - the merge request pipeline is green

amendments:
  - 2026-11-29: + tests/fixtures/apif/squads_cwc_sample.json, tests/test_latest_payload_read.py
    dropped (no edit needs it), the recurring-cost line names the per-lookup check query —
    authority: review round 1 findings (data-engineer-reviewer: the key derivation must be tested
    on real payload samples; cto-reviewer: the two wording nits), within the coordinator's brief of
    2026-11-29; content: one RAW_APIF_SQUADS row of CWC 2025 read from prod (three teams, two
    players each), no hand edit of any value.
