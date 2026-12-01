---
paths:
  - "ingestion/**"
  - "docs/competition_registry.yml"
  - "dbt_project/seeds/competition_registry.csv"
---

# Ingestion and registry rules

- The registry `docs/competition_registry.yml` is the only hand-written list of competitions.
  `python scripts/sync_dbt_vars.py` writes `dbt_project/dbt_project.yml` and
  `dbt_project/seeds/competition_registry.csv` from it; commit both.
- The registry is ingest configuration, never site logic.
- Every competition sets `ingest_active` explicitly before any code is written.
- `history_seasons` is a per-competition CPO decision. Never raise it without the CPO's yes in
  the same conversation; there is no global default.
- The pipeline runs once a day at 04:00 UTC. No extra run without approval.
- A new endpoint follows the `onboard-endpoint` skill; a new league the `onboard-competition` skill.
  Neither enables a recurring pull without the CPO's cost approval.
- `RAW_APIF_INGEST_LOCK` and `RAW_APIF_INGEST_COMPLETENESS_SNAPSHOT` are operational tables, not
  entity data. A raw table written but not declared in
  `dbt_project/models/1_staging/api_football/sources.yml` is modelled nowhere.
- Operations (env vars, ingest lock, backfill): `docs/operations_guide.md`.
