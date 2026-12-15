# Operations guide

Run and troubleshoot the API-Football → BigQuery loader. Ingestion behaviour lives in the `ingestion/api_football` package; raw tables and the completeness definition are documented in [`data_contract.md`](data_contract.md).

## Pipeline order

After a successful ingest (exit `0`), run dbt so staging and downstream layers reflect the raw snapshot just written:

```powershell
dbt build --project-dir .\dbt_project --selector staging
```

Extend with `--selector downstream` when those layers exist. Encode the same order in any scheduler so queries always track the last good load.

---

## Prerequisites

- [Application Default Credentials](https://cloud.google.com/docs/authentication/application-default-credentials) for the GCP project that owns the raw dataset. The ingest merge read-back streams via the BigQuery Storage Read API (gRPC) to avoid REST's 20 MiB per-row cap on merged payloads, so the identity running the loader needs `bigquery.readsessions.create`, included in `roles/bigquery.user` and `roles/bigquery.dataViewer`.
- `.env` at the repo root, copied from `.env.example`, with `API_FOOTBALL_API_KEY` set. Never commit `.env`.
- Activated repo `.venv` (see `README.md`) with dependencies installed: `pip install -r requirements.txt`. `python-dotenv` loads `.env` automatically at startup.

---

## Running the loader

From a PowerShell terminal at the repo root (the folder containing `ingestion/` and `requirements.txt`):

```powershell
$env:PYTHONPATH = "."
python -m ingestion.api_football.main
```

The job prints phase markers such as `[api-football] league=BL1 phase=fixtures` so long runs are not silent. One competition is processed per phase cycle; the competition code appears in each log line.

### Exit codes

| Code | Meaning |
|------|---------|
| `0` | Run finished; pipeline OK and completeness passed (or the check was skipped). |
| `1` | Pipeline error (exception or non-success HTTP path). |
| `2` | Another run holds the ingest lock (BigQuery lease still valid). Do not start a second writer without clearing or waiting. |
| `3` | Per-match coverage check failed while strict mode is on: lineups / events / statistics / fixture players / predictions do not yet cover every **finished** fixture (status `FT`/`AET`/`PEN`) in the merged fixtures list. Unplayed fixtures are ignored by this check. See Monitoring a run. |

---

## Environment variables

Values in `.env` override defaults. Uncomment lines in `.env.example` only when changing behaviour.

### Credentials and scope

#### `API_FOOTBALL_API_KEY` (required)

API-Football / API-Sports / RapidAPI key. Without it, the process exits immediately.

#### `API_FOOTBALL_BIGQUERY_DATASET` (optional)

BigQuery dataset id for `RAW_*` tables. Default `raw`. Must match the dbt `raw_schema` so staging reads the same dataset.

#### `API_FOOTBALL_INGEST_PROFILE` (optional)

Shapes defaults for scope, pacing, and caps.

- Unset or `full` / `paid` / `complete`: multi-season discovery across the configured Bundesliga window, no inter-call sleep, higher pagination caps, fanout soft cap disabled (`-1`). Intended for keys with enough daily quota for a wide pull.
- `default`, `economy`, or `free`: single inferred season (from today's date and the July rollover rule), free-tier-friendly pacing between calls, soft caps active. Intended for ~100 requests/day keys or smoke tests.

Explicit values for any individual variable override the profile defaults.

### Tuning knobs

#### `API_FOOTBALL_LEAGUE_CODES` (optional)

Comma-separated allowlist of `league_code` values to ingest (e.g. `PL,PD,BL2`). When set, only those codes run after the usual active / in-progress policy filter. Used in PR CI to bootstrap raw tables for newly onboarded leagues without re-ingesting the full registry.

#### Season discovery (registry + ingest)

The active API season year is **not** taken from a fixed registry year by default. Each run calls `/leagues` and uses the season row with `current: true`. Registry `current_season` is an optional override when that flag is missing. Registry `history_seasons` sets how many season years to load backward from the resolved current year (e.g. `2` = current + one prior for form). On the default ingest profile, at most `API_FOOTBALL_DEFAULT_PROFILE_MAX_SEASONS` years (default `3`) are loaded per run; wider backfills use `API_FOOTBALL_INGEST_PROFILE=full` or `API_FOOTBALL_ALL_SEASONS=1`.

#### `API_FOOTBALL_FIXTURES_MODE` (optional)

How `/fixtures` is queried. Default `season` (`league` + `season` only). Alternative modes: `from_to` (date range) and `next` (upcoming matches — usually paid-only).

#### `API_FOOTBALL_FIXTURE_USE_PAGE` (optional)

Whether to send `page=` on `/fixtures` in `season` mode. Default `0`. Set to `1` only if the key is known to accept paging on `/fixtures`.

#### `API_FOOTBALL_LINEUPS_MAX_FIXTURES` (optional)

Hard cap on fixtures entering the per-fixture bundle (lineups, events, statistics, fixture players, predictions) in one run. Empty default means no extra cap beyond quota math and soft caps. Set when a specific daily budget must not be exceeded.

> Fanout selection: before the per-fixture pass, the loader reads the merged payloads of the five batched raw tables and skips, per endpoint, any `fixture_id` already covered. Only fixtures that still need at least one endpoint enter the priority and budget math. The log line `[api-football] fanout_selection league={league_code} target=… already_complete=… missing_any_endpoint=…` at the start of the phase shows how much work remains this run.

#### `API_FOOTBALL_FANOUT_SOFT_CAP_FIXTURES_NO_HEADER` (optional)

Fixture cap applied when the API does not return a daily quota header. Default `6` under economy profile, `-1` (disabled) under `full`. Set to `-1` manually when the quota is trusted and no cap is wanted.

#### `API_FOOTBALL_FANOUT_PRIORITY` (optional)

Order in which fixtures enter the per-fixture bundle.

- `upcoming` (default): next few weeks first (see `API_FOOTBALL_FRESH_HORIZON_DAYS`). Best for product freshness.
- `cursor`: walk the full list from a stored offset in `RAW_APIF_{league_code}_INGEST_CURSOR`. Best for steadily advancing the archive across scheduled runs.
- `season_chrono` / `chrono`: earliest kickoff first.

#### `API_FOOTBALL_FRESH_HORIZON_DAYS` (optional)

Days ahead of UTC today that count as "fresh" for `upcoming` priority. Default `14`.

#### `API_FOOTBALL_SKIP_PLAYERS` (optional)

`1` / `true` / `yes` skips `/players` squad pulls. Use on cursor archive runs when squads are refreshed on a separate schedule.

#### `API_FOOTBALL_REQUEST_PAUSE_MS` (optional)

Milliseconds to sleep after each successful HTTP call. Unset gives free-tier-friendly pacing (6600 ms) under the economy profile and `250` under `full` (the provider's limits: [`data_contract.md`](data_contract.md) "Provider behaviour"). Set explicitly to enforce a specific rate; an explicit value always wins over the profile default.

#### `API_FOOTBALL_SKIP_INGEST_LOCK` (optional)

`1` / `true` / `yes` skips the BigQuery single-flight lock. Local debugging only; two overlapping jobs can corrupt merged payloads.

#### `API_FOOTBALL_INGEST_LEASE_MINUTES` (optional)

Lease duration for a successful lock holder. Default `180`. After a crash, another run can acquire the lock once `lease_until` has passed.

#### `API_FOOTBALL_SKIP_COMPLETENESS_CHECK` (optional)

`1` / `true` / `yes` skips the post-run fanout-vs-fixtures comparison and the `ingest_completeness_json` log line.

#### `API_FOOTBALL_FAIL_ON_INCOMPLETE` (optional)

`1` (default) makes the process exit `3` (HTTP `503` in Cloud Functions) when fanout coverage is incomplete. Set to `0` during a long multi-day backfill so partial-but-merged runs do not fail the scheduler before coverage catches up.

---

## Ingest lock

A single row in `RAW_APIF_INGEST_LOCK` (same dataset as raw loads) records `holder_run_id` and `lease_until`. The lock prevents two ingestion jobs from racing on the same raw tables: concurrent merges can read partial state and overwrite each other.

If a run reports "another ingestion holds the lease", either a legitimate job is still running, a prior run crashed before release, or the lease has not yet expired.

Wait until `lease_until` if another process is legitimate. If nothing is running and the lock is stale, clear it from the repo root with ADC authenticated to the same project:

```powershell
$env:PYTHONPATH = "."
python scripts\clear_apif_ingest_lock.py
```

`API_FOOTBALL_SKIP_INGEST_LOCK=1` disables the lock entirely. Local debugging only; never production.

---

## Monitoring a run

Three signals together tell you what happened.

1. **Fanout selection (start of per-fixture phase).** The log line `[api-football] fanout_selection league={league_code} target=… already_complete=… missing_any_endpoint=…` reports the number of in-scope fixtures, how many are already covered for all four per-match endpoints (lineups, events, statistics, players), and how many still miss at least one endpoint.

2. **Completeness check (end of run).** The loader compares **finished** fixture ids in the latest `RAW_APIF_FIXTURES_NEXT` snapshot (`status.short` in `FT`, `AET`, `PEN`) against fanout coverage for each per-match endpoint (`LINEUPS`, `FIXTURE_EVENTS`, `FIXTURE_STATISTICS`, `FIXTURE_PLAYERS`) and emits `[api-football] ingest_completeness_json={...}`. **Coverage is derived directly from `RAW_APIF_FIXTURE_DETAILS`** — the append-only fanout table that holds one row (one payload) per fetched fixture — so it can never drift out of sync with the actual data. A fixture counts as covered for statistics only when its `statistics` array is non-empty (empty stats are retried within a grace window); lineups and events count as covered once the fixture has been fetched; player stats count as covered once fetched, except while one of the fixture's later fetches is due ([`data_contract.md`](data_contract.md) "Fixture details"). There is no separate coverage tracking table. API predictions are not ingested (we build our own), so there is no predictions endpoint. Unplayed fixtures (upcoming, in-play, cancelled, postponed, abandoned) are reported separately as `fixture_unplayed_count` and do not fail the check. The field `match_level_tables_cover_all_fixtures` (legacy `all_fanout_complete`) is the overall boolean. This is one slice of "complete" — squad freshness and the other raw tables are covered by source freshness, the ingestion spread model, and running dbt after ingest (see [`data_contract.md`](data_contract.md)).

   When `match_level_tables_cover_all_fixtures` is `false` during a multi-day backfill, the process exits `3` under the default `API_FOOTBALL_FAIL_ON_INCOMPLETE=1`. Set that env var to `0` until coverage catches up, or skip the check entirely with `API_FOOTBALL_SKIP_COMPLETENESS_CHECK=1` (not recommended long-term).

3. **Warehouse alignment.** The dbt model `int_pipeline__raw_ingestion_spread` summarises `MAX(ingested_at)` across raw tables per competition in one row, including `spread_minutes`. Build it with `dbt build --project-dir .\dbt_project --select int_pipeline__raw_ingestion_spread` to check alignment after deploys.

---

## Playbooks

### A) Fresh backfill

Land a wide merged snapshot (many seasons, full fanout over time) without fighting the scheduler on exit `3`.

1. Confirm `.env`: `API_FOOTBALL_API_KEY`, dataset id if non-default, and a profile that fits the daily quota (`full` for wide pulls, `default` for ~100 requests/day keys).
2. Set `API_FOOTBALL_FAIL_ON_INCOMPLETE=0` until fanout coverage catches up. Optionally cap `API_FOOTBALL_LINEUPS_MAX_FIXTURES` per day.
3. Use `API_FOOTBALL_FANOUT_PRIORITY=cursor` (and optionally `API_FOOTBALL_SKIP_PLAYERS=1` on cursor-only days) to walk the fixture list across runs.
4. Clear a stale lock (`scripts/clear_apif_ingest_lock.py`) if exit `2` appears with no job running.
5. Run `python -m ingestion.api_football.main` as often as quota allows until `ingest_completeness_json` reports `match_level_tables_cover_all_fixtures: true` for each competition.
6. Return `API_FOOTBALL_FAIL_ON_INCOMPLETE` to `1` for normal operations.
7. Run `dbt build --project-dir .\dbt_project --selector staging` (and downstream where it applies) after ingest succeeds so staging matches raw.

Dropping or truncating raw tables in BigQuery is only required for a deliberate empty slate; day-to-day merges do not need it.

### B) Daily update

Refresh cheap league-wide tables daily and prioritise near-term matches for the expensive fanout.

1. Keep `API_FOOTBALL_FAIL_ON_INCOMPLETE=1` once backfill is complete so the scheduler alerts on regression.
2. Leave `API_FOOTBALL_FANOUT_PRIORITY=upcoming` so the next match window gets detail first.
3. Keep the ingest lock enabled so scheduled jobs never overlap.
4. Optionally run a second schedule with `FANOUT_PRIORITY=cursor` (and `SKIP_PLAYERS=1`) to keep advancing the long tail in smaller slices.

---

## Related documents

| Topic | Document |
|-------|----------|
| Raw tables, merge model, endpoint map | [`data_contract.md`](data_contract.md) |
| dbt layers and naming | `dbt_project/docs/layering.md` |
| Raw load-time spread (D1) | dbt model `int_pipeline__raw_ingestion_spread` |

---

## CI/CD guardrails

GitLab CI (`.gitlab-ci.yml`) checks merge requests and builds the images; Google Cloud Scheduler
runs production. No GitLab pipeline is scheduled, and `.github/workflows/` is a disabled snapshot.

| Job | When it runs | What it does |
|-----|--------------|--------------|
| `validate:governance` | Every merge request and push to `main` | Layer contract, registry, description and relationship checks, `dbt parse`. No GCP. |
| `validate:secrets` | Every merge request | Gitleaks secret scan. |
| `lint:python`, `test:python` | Every merge request and push to `main` | `pre-commit` on all files; `pytest`. |
| `build:site-v2`, `validate:ui` | Merge requests that change the site, the mocks or their checks | Builds the Astro site and checks the result. |
| `setup:clean-clone` | Merge requests that change the setup files | `scripts/bootstrap.py` on a clean checkout. |
| `data:wait-prod-build`, `data:build:mr` | Merge requests that change a dbt input, started by hand | `sqlfluff lint` and the billed `dbt build` of what the merge request changes: [Starting the merge request data build](#starting-the-merge-request-data-build). |
| `data:drop-merged-mr-datasets` | Push to `main` | Deletes the datasets of merged merge requests. |
| `build:nightly-image`, `deploy:nightly-image`, `build:site-image`, `deploy:site-image` | Push to `main` that changes what the image holds | Build the Cloud Run images and point `fdp-nightly` and `fdp-site` at them. |
| `data:nightly` | By hand, from a web pipeline | Fallback for `fdp-nightly`. |
| `deploy:export`, `deploy:site-v2` | By hand, from a web pipeline | Export the marts and deploy the site to Firebase. |

A pipeline started by hand on the GitLab website also runs the checks and the site build.

No merge request job calls the football API: a data build reads the raw tables of the last nightly.

### Scheduled production jobs (Cloud Run, europe-west1)

| Job | Schedule (UTC) | What it does |
|-----|----------------|--------------|
| `fdp-nightly` | 04:00 daily | Ingest of every active competition, then the full prod `dbt build` when the ingest brought new data. |
| `fdp-freshness` | Hourly, at minute 7 | Alerts when the raw data is stale. |
| `fdp-site` | None: started by hand | Export and site deploy. |

Operating, alerts, rollback and what a red night means: [`deploy/nightly/README.md`](../deploy/nightly/README.md).

### Merging

Nobody pushes to `main`, and GitLab merges only on a green pipeline. A path-filtered job that a
merge request does not need is absent from its pipeline and does not block it.

### Google Cloud credentials in CI

Jobs that reach Google Cloud exchange a GitLab OIDC token for a Google credential (Workload Identity Federation).
The project's CI/CD variables `GCP_WORKLOAD_IDENTITY_PROVIDER` and `GCP_SERVICE_ACCOUNT` name the
provider and the service account. A job that runs dbt writes its own `~/.dbt/profiles.yml`.

### Environment isolation (dbt targets)

The warehouse is split by dbt **target** so non-prod builds cannot touch production
(details in [`dbt_project/docs/layering.md`](../dbt_project/docs/layering.md#environment-isolation-prod--ci--dev)):

- **`prod`** — the 04:00 nightly (`fdp-nightly`, `deploy/nightly/`) writes the canonical **bare**
  datasets (`marts`, `core`, …) the site export reads. The only target that does; a merge to main
  builds nothing into prod, so a merged dbt change reaches prod at the next nightly.
- **`ci_mr<IID>_<SHA>`** — `data:build:mr` writes **one dataset set per merge request and target
  commit** (`ci_mr114_1a2b3c4d_marts`, … and bare `ci_mr114_1a2b3c4d`) and `--defer`s unchanged upstreams to
  prod, so a merge request validates its changes layered over prod without mutating it — and
  without reading any other branch's tables. It selects and defers against the target commit, so
  it builds what the merge request changes, with its descendants. Of the nodes main changed since
  the commit prod was built from (`scripts/stale_prod_nodes.py commit`), it also builds those the
  build or its tests read, with their descendants (`scripts/stale_prod_nodes.py reads`); the job
  log prints both lists. It fails closed when prod
  cannot be placed: after a manual GitLab `data:nightly` run, or after a re-run of
  `build:nightly-image` moved the commit tag off the digest fdp-nightly ran. Either way it passes
  again after the next fdp-nightly night that builds; for the second, re-run
  `deploy:nightly-image` first so the job runs the tagged digest. Until the first fdp-nightly
  night that builds, prod's last write came from the removed main build. So the first merge
  requests fail the same way until that night. When `dbt_project/dbt_project.yml`,
  `dbt_project/packages.yml` or a `dbt_project/macros/generate_*_name.sql` macro changed on main
  since prod's build, it stops with "dbt settings changed since prod's last build; re-run after
  the next building nightly". dbt's state comparison does not see a vars, packages or
  relation-naming change.
  ⚠ **There is no shared `ci` target**: with one, a merge request that rebuilt nothing would read
  tables another branch had built. Details and the
  full table: [`dbt_project/docs/layering.md`](../dbt_project/docs/layering.md).
  `data:drop-merged-mr-datasets` deletes a merge request's sets on the first push to main after it
  merged, and every such set created more than 14 days ago.
- **`dev`** — local `dbt build` writes **`dev_*`** datasets.

Because prod stays unprefixed, `scripts/export_*.py` (hardcoded `marts`/`core`) needs no change.

### Starting the merge request data build

A merge request that changes a dbt input stops at the manual job `data:wait-prod-build`; its
pipeline stays blocked, and the merge request cannot merge, until that job is started and
`data:build:mr` is green. Start it once, on the final commit, from the play button on the
pipeline or with:

```powershell
glab ci trigger data:wait-prod-build --pipeline-id <pipeline id>
```

A push after that starts a new blocked pipeline, which needs starting again.

Local equivalent hard-fail check:

```powershell
python .\scripts\check_layer_contract.py
```

### The CI runner (GitLab)

GitLab CI for this account runs on **one self-hosted runner, `ci-runner-01`**, and nothing else:
`shared_runners_enabled=false` on the project, so a dead box means pipelines **queue** until it
returns — they do not fail over. None of this is visible in the repo; it is GitLab and Hetzner
configuration.

- **The box.** A small Hetzner Cloud VM (its address and console are in the Hetzner account,
  not here) running GitLab Runner with the docker executor, untagged, `concurrent = 2`. Root SSH
  by key only — the dev machine's key is passphrase-protected, so `ssh -o BatchMode=yes` fails
  `publickey`; that is not a broken key. Config: `/etc/gitlab-runner/config.toml`, with
  `environment = ["GIT_STRATEGY=clone"]` on each `[[runners]]` entry, because a persistent build
  directory kept a `git worktree` registration whose path no longer existed and failed every MR
  build (the repo-side prune in `.gitlab-ci.yml` covers the same case).
- **Registered per project**, one `[[runners]]` entry each — no GitLab group. A group buys only
  automatic availability for new projects and costs a project-path change, which breaks the
  Workload Identity Federation binding pinned to `attribute.project_path/rami.al-fahham/football-data-pipeline`
  (the prod warehouse credential). To add a project: `POST /user/runners`
  (`runner_type=project_type`, `run_untagged=true`, `access_level=not_protected`), then
  `gitlab-runner register --non-interactive --token …` on the box.
- **Why it exists.** Measured over one month, 86 pipelines used 401 of the 400 free GitLab
  minutes, ~745 min/month go-forward even with the nightly on Cloud Run. Jobs on the runner cost
  no GitLab minutes — but only once the shared runners were disabled: with both fleets enabled and
  no `tags:` in `.gitlab-ci.yml`, 96 of 100 jobs landed on GitLab's fleet.
- **The runner host needs no GCP credentials.** CI authenticates with a GitLab-issued OIDC token
  exchanged at Google STS (`.gitlab-ci.yml`, `aud: https://gitlab.com`), which works from any
  host. Attaching the pipeline service account to the VM would be worse: ambient prod credentials
  for every job, bypassing the WIF attribute condition.
- **Outbound IPv6 breaks git clones.** The box prefers its IPv6 route and GitLab's edge refuses it
  for git: every job fails in ~4 s at `Getting source from Git repository` with `RPC failed; HTTP
  403` while the runner stays online and picks up jobs. `ip -6 route del default` fixes it for
  the session; it does not survive a reboot unless made persistent (`gai.conf` precedence or
  disabling IPv6). Before re-checking GitLab status, the token, the job-token allowlist, clock
  skew or the code: `curl -sS ifconfig.me` on the box — an IPv6 address is the tell.
- **The Hetzner web console's keyboard drops Shift** (`:`→`;`, `>`→`.`, `_`→`-`, `%`→`5`), so a
  redirect typed there silently becomes an argument. Console commands use only letters, digits,
  hyphens, dots, slashes and spaces; the noVNC clipboard is unreliable too. Root password via
  Rescue → reset root password.

### Simple operations playbook (lean baseline)

- **A merge request job failed:** GitLab → Build → Pipelines → the job's log. `python scripts/ci_local.py --mr` runs the same jobs locally, without the data build.
- **Marts are stale or a night is red:** [What a red night means](../deploy/nightly/README.md#what-a-red-night-means).
- **Where the CI credentials live:** GitLab → Settings → CI/CD → Variables.
