# Review — claude/367-ingest-key-columns-b71ebe — #367

diff_sha256: 1d58a7446b54326c0f8e04754bca56fb0a3f02c7a2ed56f054b91f5ff75e9ec3

rounds: 2

## data-engineer-reviewer
VERDICT: PASS
findings:
- [nit] robustness: ingestion/api_football/bigquery.py `_int_or_none` — Python `int()` accepts "1_000", surrounding whitespace and non-ASCII digits that `SAFE_CAST(... AS INT64)` returns NULL for; unreachable on real payloads, whose ids are JSON integers.
- [nit] test hermeticity: tests/test_ingest_key_columns.py::test_players_keys_of_the_real_sample_match_the_payload_lookups — it does not clear `API_FOOTBALL_SKIP_PLAYERS`; with it set in a local shell the load returns early. CI is unaffected.
- [nit] cost claim unverified: ingestion/api_football/bigquery.py `read_latest_payloads_by_league` — the docstring says `ingested_at IN UNNEST(@stamps)` prunes and the diff shows no evidence; the evidence is the dry run in the merge request (0.0296 GiB for 48 leagues against 5.144 GiB for the payload column of the whole table).
- [nit] error path: orchestrator.py — if the one-time fixtures read throws, `resolve_ingest_mode` gets None for every league for the whole loop; recorded in `ctx.errors`.
risks_checked:
- Round-1 blocking finding: fixed across its class. Both keyed writers are tested on committed real samples through the real loaders: players_cwc_sample.json through `squads.load_squad_players_batch`, squads_cwc_sample.json through `player_squads.load_player_squads_batch`. The landed key columns are compared with a reading of the stored payload at the SQL's paths, and the exact keys are asserted.
- Path drift: the path literals the tests assert are present in the payload SQL of `player_universe.py`, `squads.py` and `player_squads.py`, so a lookup that changes what it reads breaks a test.
- Fixture provenance: squads_cwc_sample.json has the shape the loader writes; the contract amendment names it.
- `_int_or_none`: no raise path remains, so the append load cannot fail on a malformed id; "²" and "--5" are covered.
- Merge-on-write, raw schema, data_contract.md, impact map, fallback gate and cost knobs unchanged since round 1.

## cto-reviewer
VERDICT: PASS
findings:
- [nit] wording: .claude/task/367-ingest-key-columns/contract.md `amendments:` — the leading "+" makes the dropped test path read as an addition; scope_paths itself is correct.
risks_checked:
- Round-1 nit undeclared-query: fixed; decisions_taken names the per-lookup COUNTIF over keys_written.
- Round-1 nit scope-drift: fixed; the stale path is out of scope_paths, the fixture path is in, and the amendment names its authority and content.
- New committed fixture: one RAW_APIF_SQUADS row of public API-Football fields; no key, token, credential or host address; no new fixture class.
- Increment: tests, one fixture and a parse-helper change; no new mechanism, dependency, protected path, run, API call or BigQuery byte.
- Prod-write boundary unchanged: nullable-additive schema via the first nightly load, no UPDATE or backfill run.

## fixes
- sample-based tests | sweep: every file under ingestion/ that names RAW_APIF_PLAYERS or RAW_APIF_SQUADS and calls `load_json_to_bq` or `load_json_payload_rows_to_bq` (loads/squads.py, loads/player_squads.py) gets a real-sample test, the squads one being test_squads_keys_of_the_real_sample_match_the_payload_lookup in the same file; five wrong-path mutations of `key_values` each fail one of them | test: tests/test_ingest_key_columns.py::test_players_keys_of_the_real_sample_match_the_payload_lookups

## escalations
(none)
