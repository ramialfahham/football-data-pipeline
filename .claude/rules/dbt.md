---
paths:
  - "dbt_project/**"
  - "scripts/export_*.py"
---

# dbt rules

- Layers (full rules: `dbt_project/docs/layering.md`): staging = raw cleanup only, one model per
  raw table; base = dedup and first logic; core = facts and dims; intermediate = transforms that
  never read marts; marts = consumption. Logic in the wrong layer is a defect even when the SQL
  is right.
- Base models read the generic staging model (`ref('stg_apif__entity')`); `league_code` flows
  through. No per-competition `ref()`, no UNION ALL loop.
- No model declares `partition_by` or `cluster_by`. Partitioning belongs to the raw tables, set by
  the loaders (`docs/data_contract.md`). Materialisation: `layering.md` §Materialisation.
- A metric exists only as a `metric_catalogue.csv` row the CPO approved. Its catalogue formula
  drives the calculation; a window is a filter. Rules: `docs/metric_layer.md`.
- The export (`scripts/export_*.py`) selects, filters, renames and serialises. It never computes
  a metric, a window, a result, a ranking, an affiliation or a slug. A value no mart serves is a
  data gap: ship the mart first.
- A ratio's numerator and denominator cover the same matches.
- Seeds and `dbt_project.yml` are code: a changed row can change a mart with no SQL in the diff.
- A changed model rule changes every test that recomputes it in the same MR. A test reads
  competition, team and table names from a model or seed, never hard-codes them.
- Descriptions are attached to the BigQuery tables (`persist_docs`). BigQuery rejects a column
  description over 1,024 characters (relation: 16,384) and the model then fails the prod build.
  Standard: `dbt_project/docs/engineering_standards.md` §2.
- `any_value` and `approx_quantiles` are not used.
- `world_championship` keeps its name: `int_team_momentum_window.sql` branches on it, and a rename
  silently gives the World Cup a last-5 window with every test still green.
- SQLFluff from the repo root (the root `.sqlfluff` carries the macro path):
  `python -m sqlfluff lint <model> --templater jinja --dialect bigquery`. `mart_player_profile`
  reports pre-existing TMP/PRS noise: compare with `main` before believing it.
- BigQuery rejects a FROM-less WHERE.
- Lineage: `.venv/Scripts/dbt.exe ls --select <model>+ --project-dir dbt_project` from the repo root.
