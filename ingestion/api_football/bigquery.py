"""BigQuery helpers: dataset setup, partitioned raw table creation and append-only row writes."""

from __future__ import annotations

import io
import json
import os
from datetime import datetime, timezone

from google.cloud import bigquery
from google.cloud.exceptions import NotFound

from .settings import DATASET_ID, GCP_PROJECT_ID

# Per-process cache so create_table() runs once per table.
_partitioned_tables_ensured: set[str] = set()

# Typed copies of payload keys, so the skip lookups read these columns and not the payload.
# `keys_written` is TRUE on every row whose keys were copied, whatever the payload held.
KEY_COLUMNS: dict[str, list[bigquery.SchemaField]] = {
    "RAW_APIF_PLAYERS": [
        bigquery.SchemaField("keys_written", "BOOL"),
        bigquery.SchemaField(
            "team_seasons",
            "RECORD",
            mode="REPEATED",
            fields=[
                bigquery.SchemaField("team_id", "INT64"),
                bigquery.SchemaField("season", "INT64"),
                bigquery.SchemaField("player_ids", "INT64", mode="REPEATED"),
            ],
        ),
    ],
    "RAW_APIF_SQUADS": [
        bigquery.SchemaField("keys_written", "BOOL"),
        bigquery.SchemaField("season", "INT64"),
        bigquery.SchemaField("team_ids", "INT64", mode="REPEATED"),
    ],
}


def _int_or_none(value) -> int | None:
    """Python form of SAFE_CAST(JSON_VALUE(...) AS INT64)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return None
    return None


def key_values(table_name: str, payload: dict) -> dict:
    """The key columns of one row, read from the same payload paths as the payload lookups."""
    blocks = payload.get("response") or []
    if table_name == "RAW_APIF_PLAYERS":
        team_seasons = [
            {
                "team_id": _int_or_none(block.get("team_id")),
                "season": _int_or_none(block.get("season")),
                "player_ids": [
                    pid
                    for item in (block.get("players_payload") or [])
                    if (pid := _int_or_none((item.get("player") or {}).get("id"))) is not None
                ],
            }
            for block in blocks
        ]
        return {"keys_written": True, "team_seasons": team_seasons}
    if table_name == "RAW_APIF_SQUADS":
        team_ids = [
            tid for block in blocks if (tid := _int_or_none(block.get("team_id"))) is not None
        ]
        return {
            "keys_written": True,
            "season": _int_or_none(payload.get("season")),
            "team_ids": team_ids,
        }
    return {}


def key_columns_complete(client: bigquery.Client, table_name: str) -> bool:
    """Whether every row carries its key columns, so a lookup may skip the payload.

    False while the columns are absent or any older row is unmarked: the caller then reads the
    payload, which every row carries. A partial read is no saving, since any payload read bills
    the whole payload column.
    """
    table_id = f"{GCP_PROJECT_ID}.{DATASET_ID}.{table_name}"
    try:
        names = {f.name for f in client.get_table(table_id).schema}
    except NotFound:
        return False
    if not all(f.name in names for f in KEY_COLUMNS[table_name]):
        return False
    missing = _scalar(
        client, f"SELECT COUNTIF(keys_written IS NULL) FROM `{table_id}`", []
    )
    return missing == 0


def _unified_load_config(
    table_name: str, rows: list[dict], *, append: bool
) -> bigquery.LoadJobConfig:
    """Load config for unified raw rows; adds the table's key columns to each row and the schema.

    ALLOW_FIELD_ADDITION lets the first load after the key columns were introduced add them.
    """
    schema = [
        bigquery.SchemaField("league_code", "STRING"),
        bigquery.SchemaField("payload", "JSON"),
        bigquery.SchemaField("ingested_at", "TIMESTAMP"),
    ]
    job_config = bigquery.LoadJobConfig(
        source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
        write_disposition="WRITE_APPEND" if append else "WRITE_TRUNCATE",
    )
    fields = KEY_COLUMNS.get(table_name)
    if fields and append:
        schema.extend(fields)
        for row in rows:
            row.update(key_values(table_name, row["payload"]))
        job_config.schema_update_options = [bigquery.SchemaUpdateOption.ALLOW_FIELD_ADDITION]
    job_config.schema = schema
    return job_config


def _api_football_dataset_location() -> str:
    """Must match dbt `location` in profiles.yml (default EU)."""
    return os.getenv("API_FOOTBALL_DATASET_LOCATION", "EU").strip() or "EU"


def ensure_api_football_dataset(client: bigquery.Client) -> None:
    """Create the raw dataset; raises if it exists in another region, which dbt would not follow."""
    ref = f"{GCP_PROJECT_ID}.{DATASET_ID}"
    want_loc = _api_football_dataset_location()
    try:
        existing = client.get_dataset(ref)
        got = (existing.location or "").upper()
        if got and got != want_loc.upper():
            raise RuntimeError(
                f"BigQuery dataset {ref} exists in location {existing.location!r} but "
                f"API_FOOTBALL_DATASET_LOCATION / dbt expect {want_loc!r}. "
                f"Delete dataset {DATASET_ID} in the console (or pick one region everywhere), then re-run."
            )
        return
    except NotFound:
        pass
    ds = bigquery.Dataset(ref)
    ds.location = want_loc
    client.create_dataset(ds, exists_ok=True)


def ensure_unified_raw_table(
    client: bigquery.Client,
    table_name: str,
    *,
    include_fixture_id: bool = False,
) -> None:
    """Create a unified raw table shared by all competitions, partitioned by ingest day."""
    if table_name in _partitioned_tables_ensured:
        return

    table_id = f"{GCP_PROJECT_ID}.{DATASET_ID}.{table_name}"
    schema = [
        bigquery.SchemaField("league_code", "STRING"),
        bigquery.SchemaField("payload", "JSON"),
        bigquery.SchemaField("ingested_at", "TIMESTAMP"),
    ]
    if include_fixture_id:
        schema.append(bigquery.SchemaField("fixture_id", "INT64"))

    table = bigquery.Table(table_id, schema=schema)
    table.time_partitioning = bigquery.TimePartitioning(
        type_=bigquery.TimePartitioningType.DAY,
        field="ingested_at",
    )
    table.clustering_fields = ["league_code"]
    client.create_table(table, exists_ok=True)
    _partitioned_tables_ensured.add(table_name)


def ensure_raw_table_partitioned(client: bigquery.Client, table_name: str) -> None:
    """Create a payload-only raw table partitioned by ingest day, so latest-row reads prune."""
    if table_name in _partitioned_tables_ensured:
        return

    table_id = f"{GCP_PROJECT_ID}.{DATASET_ID}.{table_name}"
    schema = [
        bigquery.SchemaField("payload", "JSON"),
        bigquery.SchemaField("ingested_at", "TIMESTAMP"),
    ]
    table = bigquery.Table(table_id, schema=schema)
    table.time_partitioning = bigquery.TimePartitioning(
        type_=bigquery.TimePartitioningType.DAY,
        field="ingested_at",
    )
    client.create_table(table, exists_ok=True)
    _partitioned_tables_ensured.add(table_name)


def load_json_to_bq(
    client: bigquery.Client,
    table_name: str,
    payload: dict,
    *,
    as_json_payload: bool = False,
    append: bool,
    league_code: str | None = None,
    ingested_at: str | None = None,
) -> None:
    """Write one row; append=False truncates the whole table, so it stays a required keyword."""
    table_id = f"{GCP_PROJECT_ID}.{DATASET_ID}.{table_name}"

    if as_json_payload:
        if append:
            if league_code is not None:
                ensure_unified_raw_table(client, table_name)
            else:
                ensure_raw_table_partitioned(client, table_name)

        ingested_at = ingested_at or datetime.now(timezone.utc).isoformat()
        if league_code is not None:
            row = {"league_code": league_code, "payload": payload, "ingested_at": ingested_at}
            job_config = _unified_load_config(table_name, [row], append=append)
        else:
            row = {"payload": payload, "ingested_at": ingested_at}
            job_config = bigquery.LoadJobConfig(
                schema=[
                    bigquery.SchemaField("payload", "JSON"),
                    bigquery.SchemaField("ingested_at", "TIMESTAMP"),
                ],
                source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
                write_disposition="WRITE_APPEND" if append else "WRITE_TRUNCATE",
            )
        line = json.dumps(row, ensure_ascii=True) + "\n"
    else:
        line = json.dumps(payload, ensure_ascii=True) + "\n"
        job_config = bigquery.LoadJobConfig(
            source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
            autodetect=True,
            write_disposition="WRITE_TRUNCATE",
        )

    job = client.load_table_from_file(
        io.BytesIO(line.encode("utf-8")), table_id, job_config=job_config
    )
    job.result()


def load_json_payload_rows_to_bq(
    client: bigquery.Client,
    table_name: str,
    payloads: list[dict],
    *,
    league_code: str,
    append: bool = True,
    ingested_at: str | None = None,
) -> int:
    """Write each payload as its own row in one atomic load, staying under the per-row limit."""
    if not payloads:
        return 0
    table_id = f"{GCP_PROJECT_ID}.{DATASET_ID}.{table_name}"
    if append:
        ensure_unified_raw_table(client, table_name)
    ingested_at = ingested_at or datetime.now(timezone.utc).isoformat()
    rows = [
        {"league_code": league_code, "payload": p, "ingested_at": ingested_at} for p in payloads
    ]
    job_config = _unified_load_config(table_name, rows, append=append)
    lines = "".join(json.dumps(row, ensure_ascii=True) + "\n" for row in rows)
    job = client.load_table_from_file(
        io.BytesIO(lines.encode("utf-8")), table_id, job_config=job_config
    )
    job.result()
    return len(payloads)


# Raw tables are append-only and never deleted from; the base layer decides which rows win.


def _scalar(
    client: bigquery.Client,
    sql: str,
    params: list[bigquery.ScalarQueryParameter],
):
    """Run a one-cell query via REST, since the Storage Read API is overhead for a single scalar."""
    rows = list(
        client.query(
            sql, job_config=bigquery.QueryJobConfig(query_parameters=params)
        ).result()
    )
    return rows[0][0] if rows else None


def read_latest_payload_json(
    client: bigquery.Client,
    table_name: str,
    league_code: str | None = None,
) -> dict | None:
    """Latest payload or None, read via the Storage Read API to pass REST's 20 MiB row cap."""
    table_id = f"{GCP_PROJECT_ID}.{DATASET_ID}.{table_name}"
    try:
        table = client.get_table(table_id)
    except NotFound:
        return None

    colnames = {f.name for f in table.schema}
    if "payload" not in colnames:
        return None

    ts_col = (
        "ingested_at" if "ingested_at" in colnames
        else "ingested_datetime" if "ingested_datetime" in colnames
        else None
    )

    # The parameter type must match the column, which may be DATETIME rather than TIMESTAMP.
    ts_type = next((f.field_type for f in table.schema if f.name == ts_col), None) if ts_col else None

    conditions: list[str] = []
    params: list[bigquery.ScalarQueryParameter] = []
    if league_code:
        conditions.append("league_code = @league_code")
        params.append(bigquery.ScalarQueryParameter("league_code", "STRING", league_code))

    def _where(extra: list[str] | None = None) -> str:
        clauses = conditions + (extra or [])
        return (" WHERE " + " AND ".join(clauses)) if clauses else ""

    if ts_col is None:
        q = f"SELECT payload FROM `{table_id}`{_where()} LIMIT 1"
    else:
        # Two queries: ORDER BY LIMIT 1 and a MAX() subquery both scan every partition, while a
        # literal predicate on the partition column prunes to one.
        latest = _scalar(
            client,
            f"SELECT MAX({ts_col}) AS ts FROM `{table_id}`{_where()}",
            params,
        )
        if latest is None:
            return None
        q = f"SELECT payload FROM `{table_id}`{_where([f'{ts_col} = @ts'])} LIMIT 1"
        params = params + [
            bigquery.ScalarQueryParameter("ts", ts_type or "TIMESTAMP", latest)
        ]

    job = client.query(q, job_config=bigquery.QueryJobConfig(query_parameters=params))
    arrow_table = job.result().to_arrow(create_bqstorage_client=True)
    if arrow_table.num_rows == 0:
        return None
    return _as_dict(arrow_table.column("payload")[0].as_py())


def read_latest_payloads_by_league(
    client: bigquery.Client,
    table_name: str,
    league_codes,
) -> dict[str, dict]:
    """Each league's latest payload from two queries for all leagues, not two per league.

    The timestamps go in as a literal parameter, so the payload read prunes to their partitions.
    A league with no row is absent from the result.
    """
    table_id = f"{GCP_PROJECT_ID}.{DATASET_ID}.{table_name}"
    codes = sorted(set(league_codes))
    if not codes:
        return {}
    try:
        client.get_table(table_id)
    except NotFound:
        return {}
    codes_param = bigquery.ArrayQueryParameter("league_codes", "STRING", codes)
    stamps = {
        row.league_code: row.ts
        for row in client.query(
            f"SELECT league_code, MAX(ingested_at) AS ts FROM `{table_id}` "
            "WHERE league_code IN UNNEST(@league_codes) GROUP BY league_code",
            job_config=bigquery.QueryJobConfig(query_parameters=[codes_param]),
        ).result()
        if row.ts is not None
    }
    if not stamps:
        return {}
    stamps_param = bigquery.ArrayQueryParameter(
        "stamps", "TIMESTAMP", sorted(set(stamps.values()))
    )
    job = client.query(
        f"SELECT league_code, ingested_at, payload FROM `{table_id}` "
        "WHERE league_code IN UNNEST(@league_codes) AND ingested_at IN UNNEST(@stamps)",
        job_config=bigquery.QueryJobConfig(query_parameters=[codes_param, stamps_param]),
    )
    arrow_table = job.result().to_arrow(create_bqstorage_client=True)
    out: dict[str, dict] = {}
    for league_code, ingested_at, pl in zip(
        arrow_table.column("league_code").to_pylist(),
        arrow_table.column("ingested_at").to_pylist(),
        arrow_table.column("payload").to_pylist(),
    ):
        # A timestamp in the list can belong to another league's latest row.
        if league_code in out or stamps.get(league_code) != ingested_at:
            continue
        payload = _as_dict(pl)
        if payload is not None:
            out[league_code] = payload
    return out


def _as_dict(pl) -> dict | None:
    """A JSON column value as a dict; the Storage Read API returns it as text."""
    if pl is None:
        return None
    if isinstance(pl, dict):
        return pl
    if isinstance(pl, (bytes, bytearray)):
        pl = pl.decode("utf-8")
    if isinstance(pl, str):
        return json.loads(pl)
    return dict(pl)
