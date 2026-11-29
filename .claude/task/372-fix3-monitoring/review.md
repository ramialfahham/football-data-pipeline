# Review — claude/372-fix3-monitoring-0794ed — #372 fix 3

diff_sha256: 5b6fd8e7d9b51c5567ae6bd31247492cda7088fbd8e9089d5be4add8fa6d48b7

rounds: 2

## cto-reviewer
VERDICT: PASS
findings:
- [nit] documented blind spot: deploy/nightly/README.md "Retries on a failed trigger" and deploy/nightly/alert-policy.json documentation text — a failed `fdp-nightly` trigger starts no execution and is caught only by the marts check 26 h after the last build; declared in the contract, stated in the runbook, and the alert text names the manual run.
risks_checked:
- Retry narrowing: `fdp-nightly` has no `--max-retry-*` in the runbook; `fdp-freshness` keeps them on create and update; declared in decisions_taken and amendments with the coordinator ruling; both directions pinned by tests.
- League set from `selected_competitions()`: excludes statuses other than active and in_progress and every `ingest_active: false` entry; an empty selection raises and exits 2; the in-progress setting is restored and pinned against `deploy/nightly/entrypoint.sh`.
- Empty mart set exits 2; a STALE finding still wins over CANNOT CHECK; no guard weakened, no credential, no protected path.
- Contract: decisions_taken and amendments match the fix diff; the recurring-cost declaration is unchanged and correct.

## platform-reviewer
VERDICT: PASS
findings:
- [nit] unmeasured runtime cost: scripts/check_raw_freshness.py `active_league_codes` — the registry import loads the orchestrator package inside the 512 MiB `fdp-freshness` job; peak memory was not measured by the reviewer.
risks_checked:
- Round-1 blocking finding: `active_league_codes()` returns the ingest's selection with `API_FOOTBALL_INCLUDE_IN_PROGRESS=1` and restores the variable; tests fail if it goes back to the dbt var or ignores `ingest_active`.
- Image behaviour: `ingestion/` and `docs/competition_registry.yml` are in the image; a registry or import failure exits 2.
- Round-1 nits: an empty mart set exits 2; exit 1 wins over exit 2; both pinned by tests.
- Scheduler retries on `fdp-freshness` only: `grep max-retry` finds only the two `fdp-freshness` commands; both runbook tests fail if the other state returns.
- Alert text and runbook: the manual run command matches "Operating it", the anchor exists, the long-sentence pin holds, the JSON keeps its four display names.

## fixes
- expected league set | sweep: every reader of a league list in scripts/check_raw_freshness.py (`active_league_codes` and its one caller in `main`) and the test fake `_install_bigquery`, which reads the same function | test: tests/test_raw_freshness_sentinel.py::test_a_competition_the_ingest_skips_is_not_expected
- scheduler retry on fdp-nightly | sweep: `grep -n max-retry deploy/nightly/README.md` finds only the `fdp-freshness` create and update commands; the alert text names the manual nightly run | test: tests/test_raw_freshness_sentinel.py::test_the_runbook_gives_fdp_nightly_no_scheduler_retry
- empty mart set | sweep: every input set `main` reads (thresholds, mart names, active leagues) now exits 2 when empty | test: tests/test_raw_freshness_sentinel.py::test_an_empty_mart_set_cannot_be_checked

## escalations
(none)
