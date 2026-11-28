---
name: validate-local
description: |
  Run the CI jobs of the merge request locally, before pushing, with one command:
  `python scripts/ci_local.py --mr`. Use it before every `git push`.
  It runs each job in the image CI uses, on the merged result.

  Do NOT use it for the BigQuery data build. A data job runs `dbt parse` and
  `sqlfluff lint` only; the build runs in `data:build:mr`.
---

# validate-local

Run the CI gates locally and report pass/fail per gate. The point is to catch
failures here, in seconds, instead of after a push → CI run → red check → fix
commit round trip (the dominant source of `fix:` churn in this repo's history).

## The one command, required before every push

```bash
python scripts/ci_local.py --mr
```

It needs Docker with a Linux engine and a fetchable `gitlab` remote. It does this:

- It selects the jobs an MR pipeline runs for the files you changed, from the `rules:` and `changes:` of `.gitlab-ci.yml`.
- It runs each job's `before_script` and `script` in the job's own image, with the job's variables.
- It runs in a throwaway clone with LF endings. Your uncommitted changes count as part of the branch.
- A job that merges the target branch in CI gets the branch merged with the latest `gitlab/main`. The others get the branch.
- A job receives only the artifacts of the jobs in its `needs:`.
- A data job runs `dbt deps`, `dbt parse` and `sqlfluff lint`. The container holds no cloud credential.
- It skips the jobs that deploy or gate the shared warehouse, and names each one.

Show the closing summary, with every job `PASS`. A red job is fixed before the push.

```bash
python scripts/ci_local.py --mr --plan                  # what would run, without Docker
python scripts/ci_local.py --job validate:ui --full-scope  # one job, plus main's full scope
python scripts/ci_local.py --mr --fail-fast             # stop a job at its first failing step
```

Run `--job <name> --full-scope` for a job whose steps branch on the pipeline source, as `validate:ui`
does, before every review round on a UI change. Job output and artifacts land in `.cache/ci_local/runs/<run>/<job>/out`; the run prints the folder.

`dbt_utils` models are not linted offline: only the dbt templater resolves them, and it needs credentials.
The run says how many it left to CI.

The sections below are the manual forms of single gates, for when one script is all you need.

## When to use

- Before `git push` or `glab mr create`.
- After finishing a unit of work, to confirm it's CI-clean.
- When a hook (pre-push) or the user asks "will CI pass?".

## When NOT to use

- You only need one specific check — just run that script directly.
- You want the full warehouse build / data-quality tests — those run in
  `data:build:mr` (see Tier 3 below); a full local `dbt build` is expensive.

## The gates, one by one

### Tier 1 — fast, offline

These need no credentials and finish in seconds. They mirror `.gitlab-ci.yml`'s
`validate:governance` (layer contract, registry sync, competition-type seed, copy
gate, metric docs-block drift, task artifacts), `validate:ui` (i18n + metric
manifests) and `test:python` (unit tests).

**Six of these also run at turn end** via `stop_gate.py`'s `FAST_GATES`, named
explicitly because "the first N" drifts the moment the list is reordered.

⚠ That count is PROSE and the pinning test does not check it — it asserts set
equality over the marked block below, so this sentence went stale the moment a
sixth gate was added and nothing caught it. If you add a gate, change this number
too.

The markers below are load-bearing: `test_fast_gates_and_validate_local_agree`
extracts the names BETWEEN them and asserts SET EQUALITY with `FAST_GATES`. Do not
remove them, and do not edit the list without editing the tuple. An earlier version
of that test only checked each name appeared *somewhere* in this file — which every
one does, three times over — so it stayed green when this very line was deleted, and
green against the broken form it was written to catch (platform-reviewer, opus).

<!-- FAST_GATES:START -->
`check_layer_contract` · `check_registry_var_sync` · `check_competition_type_seed` · `check_ui_i18n_metrics` · `check_copy_gate` · `check_description_hygiene`
<!-- FAST_GATES:END -->

**`check_task_artifacts.py` is deliberately NOT one of them.** It needs a fetched
base branch (the CI job sets `GIT_DEPTH: 0` for exactly that) and it hard-fails on
a missing or stale `review.md` — so at turn end it would block every turn during the
build phase, before the review cycle has even run. It belongs here and in CI, not in
the hook.

`stop_gate.py` is the source of truth for that set;
`test_fast_gates_and_validate_local_agree` pins the two files against each other.

```bash
python scripts/check_layer_contract.py
python scripts/check_registry_var_sync.py
python scripts/check_competition_type_seed.py
python scripts/check_copy_gate.py
python scripts/check_description_hygiene.py
python scripts/sync_metric_docs_blocks.py --check
python scripts/check_task_artifacts.py
python scripts/check_ui_i18n_metrics.py
python scripts/check_page_css.py
python -m json.tool site/i18n/en.json > /dev/null
python -m json.tool site/i18n/de.json > /dev/null
python -m json.tool site/i18n/fi.json > /dev/null
python -m json.tool site/match-preview/metric_manifest.json > /dev/null
python -m json.tool site/match-preview/metric_definitions.json > /dev/null
python -m pytest tests/ -q
```

Expected: `check_layer_contract.py` prints `Layer contract checks passed.`;
`check_registry_var_sync.py` prints `OK (N competitions)`; pytest is all-green.

### Tier 1b — the measured design check (needs a browser and a built site)

`scripts/check_design_inventory.py` runs every `design-mocks/gen_*.py` and renders every page it
writes and every built page, at 280px to 1010px in headless Chromium. It measures every element
against the block standard (`docs/wireframes/block_standard.md`) and counts the gaps against
`tests/fixtures/design_inventory/baseline.json`. It needs
`pip install -r requirements-ui.txt`, once `python -m playwright install chromium`, and a
built site (`cd site_v2 && npm run build`; park any untracked export payload under
`site_v2/src/data` first, or the SEO audit refuses the build). Without the built site, run it
with `--no-built` for the mocks alone. The lint above (`check_page_css.py`) needs no browser.

```bash
python scripts/check_design_inventory.py --dist site_v2/dist
python -m pytest tests/test_design_inventory.py -q     # the RED proof runs where Chromium is
python scripts/check_chart_components.py
python scripts/check_chart_screenshots.py --dist site_v2/dist   # off Linux: colours and labels, no screenshot comparison
python -m pytest tests/test_check_chart_components.py tests/test_check_chart_screenshots.py -q
python scripts/check_component_registry.py      # --write regenerates block_standard.md's element table
node site_v2/scripts/check-font-coverage.mjs --dist site_v2/dist
python -m pytest tests/test_check_component_registry.py -q
```

### Tier 1c — the `validate:ui` job in its CI image (mandatory before every review round)

Run this before every review round on any change under these paths:

- `site_v2/` and `design-mocks/`
- `tests/fixtures/design_inventory/` and `tests/fixtures/chart_screenshots/`
- the scripts that read them

Tier 1b does not see what CI sees. The chart screenshot pins and the gap counts are Linux-only.

```bash
python scripts/ci_local.py --job validate:ui --full-scope
```

It builds the site in the `build:site-v2` image first, because `validate:ui` needs that job, and hands
only `site_v2/dist` over. Pass 1 is the merge-request scope; on a branch that changes `site_v2/src/`
or `docs/design/components.yml` that is already main's full scope, as `--mr --plan` shows with
`UI_FULL_SCOPE=1`. Pass 2 re-runs the steps that branch on
`CI_PIPELINE_SOURCE` in main's full scope: every width, en, de and fi, against `baseline.json`. Leave
`--full-scope` off to iterate, never for the run before a review round.

Failing-page screenshots and the chart pins' new images land in
`.cache/ci_local/runs/<run>/validate-ui/out/artifacts`. To renew a chart pin, copy the new images and
`manifest.json` from there into `tests/fixtures/chart_screenshots/`, inside an approved scope.

### Tier 2 — dbt parse and SQL lint, offline

`dbt parse` mirrors `validate:governance`. `ci_local.py` runs both in the data job with no credential.
It lints with the committed `.sqlfluff` and the jinja templater, and leaves the models that call
`dbt_utils` to CI. By hand, from the repository root:

```bash
cd dbt_project && dbt deps && dbt parse && cd ..
python -m sqlfluff lint dbt_project/models --templater jinja --dialect bigquery
```

### Tier 3 — full data build + DQ tests (CI-only by default)

`dbt build` materialises every model and runs all data-quality tests against
BigQuery. This is what `data:build:mr` does on the MR. Do NOT run the full build
routinely — it is slow and costs query bytes. If you specifically need to verify
data-quality on changed models locally and you are authed:

```bash
cd dbt_project && dbt build --select state:modified+ --defer --state ./ci_state
```

Otherwise rely on the `data:build:mr` job on the MR. It runs once you start the
manual `data:wait-prod-build` job on the final commit (`docs/operations_guide.md`).
Data quality is
non-negotiable (working_agreement.md §7) — never report a change as verified on
the strength of Tier 1+2 alone if it touches metric logic; let `data:build:mr`
run, or run the scoped build above.

## Reporting

After running, summarise one line per gate: `PASS` / `FAIL` (with the first
error) / `SKIPPED (no BigQuery auth)`. If any Tier 1 or Tier 2 gate fails, fix
it before pushing — that failure would have turned into a red CI check.

## Mapping to CI (so this stays in sync)

GitLab job names since the 2026-08 migration. The GitHub workflow names this table
used to carry (`ci-validate`, `ci-ui`, `python-ci`, `ci-data-build`) run nothing —
GitHub is a read-only mirror of `main` with Actions disabled — so citing them here
was a live-looking claim about a pipeline that does not run.

| Gate | `.gitlab-ci.yml` job |
|---|---|
| `check_layer_contract.py` | `validate:governance` |
| `check_registry_var_sync.py` | `validate:governance` |
| `check_competition_type_seed.py` | `validate:governance` |
| `check_copy_gate.py` | `validate:governance` |
| `check_description_hygiene.py` | `validate:governance` |
| `check_relationships_coverage.py` | `validate:governance` (and its pytest on the real tree in `test:python`) |
| `sync_metric_docs_blocks.py --check` | `validate:governance` |
| `check_task_artifacts.py` | `validate:governance` (needs `GIT_DEPTH: 0`) |
| `dbt deps` + `dbt parse` | `validate:governance` |
| `check_ui_i18n_metrics.py` + JSON validity | `validate:ui` |
| `check_page_css.py` | `validate:ui` |
| `check_design_inventory.py --dist site_v2/dist` + `pytest tests/test_design_inventory.py` (the RED proof, with Chromium) | `validate:ui` (needs `build:site-v2`, on the Playwright image) |
| `check_chart_components.py` + `pytest tests/test_check_chart_components.py` | `validate:ui` |
| `check_chart_screenshots.py --dist site_v2/dist` + `pytest tests/test_check_chart_screenshots.py` (screenshots compared on Linux only) | `validate:ui` (needs `build:site-v2`, on the Playwright image) |
| `check_component_registry.py` + `pytest tests/test_check_component_registry.py` | `validate:ui` |
| `site_v2/scripts/check-font-coverage.mjs --dist site_v2/dist` | `validate:ui` (needs `build:site-v2`) |
| every offline job of an MR pipeline, in its image: `scripts/ci_local.py --mr` | every job except the data build, the deploys and the warehouse gate |
| `pytest tests/` | `test:python` |
| gitleaks secret scan | `validate:secrets` |
| `sqlfluff lint` (offline, jinja templater) | `data:build:mr` (CI lints with the dbt templater) |
| `dbt build` + DQ tests | `data:build:mr` (MR) / `data:build:main` (main) |
| `check_yml_vs_projection.py --catalog dbt_project/target/catalog.json` | `data:build:main` only, after `dbt docs generate` (post-merge; needs the whole prod catalogue, which no MR job has) |

If a CI workflow adds or changes a gate, update this list so local validation
stays a faithful mirror.
