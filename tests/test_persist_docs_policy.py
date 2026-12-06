"""Pins the invariants that make `persist_docs` safe, because breaking them produces no red.

Values come from parsed YAML, never raw file text, and assert properties rather than nesting.
"""

from __future__ import annotations

import pathlib

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
DBT_PROJECT = ROOT / "dbt_project" / "dbt_project.yml"
CI_FILE = ROOT / ".gitlab-ci.yml"
ENTRYPOINT = ROOT / "deploy" / "nightly" / "entrypoint.sh"
MODELS_DIR = ROOT / "dbt_project" / "models"

WANT = {"relation": True, "columns": True}


def _dbt_project() -> dict:
    return yaml.safe_load(DBT_PROJECT.read_text(encoding="utf-8"))


def _ci() -> dict:
    return yaml.safe_load(CI_FILE.read_text(encoding="utf-8"))


def _walk(node):
    """Yield every mapping nested anywhere under `node`, including `node` itself."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for item in node:
            yield from _walk(item)


# --------------------------------------------------------------------------------------------
# dbt_project.yml
# --------------------------------------------------------------------------------------------

def test_persist_docs_is_enabled_for_models():
    project = _dbt_project()
    block = project["models"]["football_data_pipeline"]
    assert block.get("+persist_docs") == WANT, (
        "models.football_data_pipeline must set +persist_docs {relation: true, columns: true}; "
        f"found {block.get('+persist_docs')!r}. Without it every description stops reaching "
        "BigQuery and the field goes back to having no reader."
    )


def test_persist_docs_is_enabled_for_seeds():
    project = _dbt_project()
    assert "seeds" in project, (
        "dbt_project.yml has no `seeds:` block. It exists to carry +persist_docs — seeds held 38% "
        "of the contaminated text the description audit measured."
    )
    block = project["seeds"]["football_data_pipeline"]
    assert block.get("+persist_docs") == WANT, (
        "seeds.football_data_pipeline must set +persist_docs {relation: true, columns: true}; "
        f"found {block.get('+persist_docs')!r}."
    )


def test_the_seeds_block_never_sets_a_schema():
    """Seeds ride `target.schema` via `generate_schema_name`, so a `+schema` would relocate them."""
    project = _dbt_project()
    offenders = [
        key
        for mapping in _walk(project["seeds"])
        for key in mapping
        if key in ("+schema", "schema")
    ]
    assert offenders == [], (
        f"the seeds: block sets {offenders} — it must carry +persist_docs and nothing else. "
        "Seeds ride target.schema; setting a schema here silently relocates every seed."
    )


def test_no_model_overrides_persist_docs_per_model():
    """The layer/project decides; a per-model override lets one model drift off the policy."""
    offenders = [
        path.relative_to(ROOT).as_posix()
        for path in sorted(MODELS_DIR.rglob("*.sql"))
        if "persist_docs" in path.read_text(encoding="utf-8")
    ]
    assert offenders == [], f"models setting persist_docs themselves: {offenders}"


def test_no_layer_turns_persist_docs_off():
    """Enabled at the top is worth nothing if a layer below disables it."""
    project = _dbt_project()
    disabled = [
        mapping["+persist_docs"]
        for mapping in _walk(project["models"]["football_data_pipeline"])
        if "+persist_docs" in mapping and mapping["+persist_docs"] != WANT
    ]
    assert disabled == [], (
        f"a nested block overrides +persist_docs with {disabled!r}. It must stay "
        "{relation: true, columns: true} everywhere it appears."
    )


# --------------------------------------------------------------------------------------------
# .gitlab-ci.yml
# --------------------------------------------------------------------------------------------

def _jobs_running(command_fragment: str) -> list[str]:
    ci = _ci()
    hits = []
    for name, job in ci.items():
        if not isinstance(job, dict) or "script" not in job:
            continue
        script = job["script"]
        lines = script if isinstance(script, list) else [script]
        if any(command_fragment in str(line) for line in lines):
            hits.append(name)
    return sorted(hits)


def test_the_catalogue_is_written_by_the_merge_request_build_and_the_nightly():
    """The merge request build catalogues what it built; the nightly catalogues prod after its build."""
    jobs = _jobs_running("dbt docs generate")
    assert jobs == ["data:build:mr", "data:nightly"], (
        f"`dbt docs generate` runs in {jobs}; it must run in data:build:mr and data:nightly only."
    )
    assert "dbt docs generate --no-compile --target prod" in ENTRYPOINT.read_text(encoding="utf-8"), (
        "fdp-nightly (deploy/nightly/entrypoint.sh) must catalogue prod after its build."
    )


def test_the_catalogue_step_may_not_fail_silently():
    job = _ci()["data:build:mr"]
    assert not job.get("allow_failure", False), (
        "data:build:mr must not set allow_failure: a silently skipped check is green but did nothing."
    )


def test_the_catalog_is_published():
    """`catalog.json` alone shows a column that exists in BigQuery but in no .yml."""
    paths = _ci()["data:build:mr"].get("artifacts", {}).get("paths", [])
    assert "dbt_project/target/catalog-prod/catalog.json" in paths, (
        f"data:build:mr must publish prod's catalog.json; artifacts.paths = {paths}."
    )


def _check_after_docs(lines: list[str], where: str) -> str:
    docs = max(i for i, ln in enumerate(lines) if "dbt docs generate" in ln)
    check = next(i for i, ln in enumerate(lines) if "check_yml_vs_projection.py" in ln)
    assert check > docs, f"in {where} the projection check must come AFTER dbt docs generate writes the catalogue"
    return " ".join(lines[check].split())


def test_the_projection_check_runs_after_the_docs_lines_in_both_places():
    """The merge request build judges its own selection; the nightly judges every model against prod."""
    assert _jobs_running("check_yml_vs_projection.py") == ["data:build:mr", "data:nightly"], (
        "check_yml_vs_projection.py must run in data:build:mr and data:nightly only."
    )
    mr = _check_after_docs([str(ln) for ln in _ci()["data:build:mr"]["script"]], "data:build:mr")
    assert mr == (
        'cd "$CI_PROJECT_DIR" && python scripts/check_yml_vs_projection.py'
        " --catalog dbt_project/target/catalog-prod/catalog.json"
        " --selected /tmp/mr-selected-models.txt"
        " --selected-catalog dbt_project/target/catalog-mr/catalog.json"
        " --behind /tmp/prod-behind.txt"
    ), f"data:build:mr must judge its selection from its own catalogue, prod's for presence only; found: {mr}"
    full = "python scripts/check_yml_vs_projection.py --catalog dbt_project/target/catalog.json"
    nightly_job = "\n".join(str(ln) for ln in _ci()["data:nightly"]["script"]).splitlines()
    assert _check_after_docs(nightly_job, "data:nightly") == full
    entrypoint = ENTRYPOINT.read_text(encoding="utf-8").splitlines()
    assert _check_after_docs(entrypoint, "deploy/nightly/entrypoint.sh") == full


def test_the_pins_are_not_vacuous():
    """An empty parse would make every assertion above pass for the wrong reason."""
    project = _dbt_project()
    ci = _ci()
    assert project.get("name") == "football_data_pipeline"
    assert "models" in project and "seeds" in project
    jobs = [k for k, v in ci.items() if isinstance(v, dict) and "script" in v]
    assert len(jobs) >= 10, f"only parsed {len(jobs)} CI jobs — the parse is broken"
    assert len(list(MODELS_DIR.rglob("*.sql"))) >= 50, "model tree looks empty — the walk is broken"
