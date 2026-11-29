# Task contract — fix 3 of the architecture audit: watch what the fan sees

objective: >
  The hourly freshness sentinel `fdp-freshness` also checks the outputs, not only the raw inputs:
  (1) the age of every mart table, from `marts.__TABLES__` metadata; (2) the age of the live
  site, from `generated_at` in its `export-manifest.json`, with a 404 read as "not deployed yet";
  (3) a per-league age of the two raw tables the ingest writes for every active league every
  night. A finding in any of the three exits 1, so the existing alert policy fires. The runbook
  carries the exact cloud commands for the coordinator: apply the alert policies (this also
  applies `fdp-site execution failed`), add Cloud Scheduler retries to `fdp-freshness`, and
  repoint `fdp-freshness` at the merged image.

refs: >
  #372, "What exactly" item 3; findings A1, A3, A9, C6, C7, C11, D2. Fix 3 approved in chat,
  2026-11-29. Measured on 29 Nov 2026: `marts.__TABLES__` dry run 0 bytes and billed 0 bytes,
  35 mart tables, all rebuilt by the 29 Nov nightly; `marts.INFORMATION_SCHEMA.TABLES` bills
  10 MB. The last 15 nightlies ended between 05:22 and 06:07 UTC, so the longest gap between two
  mart rebuilds was 24 h 44 min. Per-league `max(ingested_at)`: RAW_APIF_FIXTURES_NEXT and
  RAW_APIF_LEAGUES were 13.4 to 13.6 h old for all 48 active leagues; the other raw tables age
  with season state (finished tournaments about 4,400 h, an off-season league 494 h), so a
  per-league rule on them would fire with no defect. The per-league query reads under 0.1 MB and
  bills the 10 MB minimum per table, 20 MB a run. The live manifest URL answers 404 today. The
  Cloud Scheduler entries `fdp-nightly` and `fdp-freshness` have no `retryCount` (zero retries).
  The nightly logs `WARN=9` on every build of the last 8 days. Per-league ingest errors are
  stored nowhere: the orchestrator joins them into one `Notes:` log line, and the completeness
  snapshot holds statistics gaps that are permanent for leagues the provider does not cover
  (FA Cup 3,818, Coupe de France 601).

scope_paths:
  - .claude/task/372-fix3-monitoring/
  - scripts/check_raw_freshness.py
  - tests/test_raw_freshness_sentinel.py
  - deploy/nightly/README.md
  - deploy/nightly/alert-policy.json
  - tests/test_alert_policy_recipe.py
  - tests/test_sentence_length_in_docs.py

approved_design:
  - none: no page output changes

depends_on:
  - none: no merge request is open; this stream needs no unmerged code

shared_files:
  - none: no design baseline or chart file changes

decisions_taken: >
  Fix 3 of #372 is approved in chat, 2026-11-29: the marts age and the live-site age in the
  existing hourly job, a per-league age where cheap, the `fdp-site` policy applied, Scheduler
  retries, no new job and no new schedule. Engineering calls inside that approval:
  the mart set is the model files under `dbt_project/models/5_marts/`, so a table the repo no
  longer builds is not checked, a mart the repo builds but prod lacks is reported stale, and an
  empty mart set exits 2;
  marts error after 26 h (longest measured rebuild gap 24 h 44 min); the live site errors after
  30 h, because `generated_at` is stamped by the export and the site goes live only after the
  build and deploy that follow it; the per-league check covers RAW_APIF_FIXTURES_NEXT and
  RAW_APIF_LEAGUES only, against each table's own `error_after` from `sources.yml`, for the
  leagues the ingest selects (`selected_competitions()` of `ingestion/api_football/registry.py`,
  with the in-progress setting `deploy/nightly/entrypoint.sh` gives the nightly), over a 7-day
  window; a league with no row in the window is stale. Every finding exits 1 and reuses the policy
  `fdp raw data is STALE or uncheckable`, whose display name stays, because the apply recipe
  matches policies by display name and a new name would leave the old policy live beside a new
  one. A manifest that answers anything but 200 or 404, or that has no readable `generated_at`,
  exits 2. Scheduler retries: 3 attempts, backoff 60 s to 300 s, on `fdp-freshness` only.
  `fdp-nightly` gets none: a retry can start a second execution, which fails on the ingest lock,
  sends a false failure email and makes `fdp-site` skip that night; a missed nightly trigger is
  caught by the marts check, whose alert text points at the manual nightly run.
  RECURRING COST declared: the per-league query bills 20 MB a run, about 14.4 GB a month (about
  0.09 USD), inside the standing BigQuery budget. The marts read and the site read cost nothing.
  NEW MECHANISM: none. The sentinel, its schedule, its exit codes and its alert policy exist.
  Left for fix 5, with the reason in the runbook: C7, per-league ingest errors, because they are
  stored nowhere a check can read and the only stored per-league counts carry permanent provider
  gaps; C11, the 9 warnings of every night, because routing a warning that fires every night
  keeps the alert open, and an open alert sends no email for the next finding.

decisions_reserved:
  - none: no fan-visible, cost-above-budget or permanent decision is open in this task; the cloud
    changes are run by the coordinator after the merge, from the runbook

done_when:
  - "`python -m pytest tests/test_raw_freshness_sentinel.py tests/test_alert_policy_recipe.py -q` passes"
  - "`python scripts/check_raw_freshness.py` run locally against prod exits 0 and prints the marts age, the site state (not deployed yet) and the per-league check"
  - "the per-league query's billed bytes, measured on that run, are at most 20 MB"
  - "`python scripts/ci_local.py --mr` is green"
  - "the runbook lists the exact gcloud commands for the policies, the retries and the repoint"

amendments:
  - "2026-11-29: + tests/test_sentence_length_in_docs.py — authority: that test's rule that the pin only moves down; content: the runbook's long-sentence pin goes from 19 to 18, because the rewritten cost paragraph removed one long sentence"
  - "2026-11-29: Scheduler retries narrowed to `fdp-freshness` — authority: coordinator ruling, 2026-11-29, under the fix 3 approval; content: no retry on `fdp-nightly`, and the alert text names the manual nightly run"
  - "2026-11-29: expected league set — authority: round-1 platform finding; content: the per-league check reads the ingest's own competition selection instead of `vars.active_competition_league_codes`"
