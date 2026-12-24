"""orchestration/defs/1_ingestion/instagram_case_study — Layer 1 Dagster assets,
asset check, sensor, and weekly schedule for offline-first Instagram public-profile
case-study ingestion into DuckDB.

Deliberately NOT `from __future__ import annotations` — Dagster 1.13 inspects
real annotation objects on `context` parameters during `dg.load_defs()`.

Conventions:
  - Strictly offline-first: reads local manifests only (zero login/CAPTCHA bypass).
  - Never touches `leabharlann/`; never commits `stedding/`.
  - Sensor and weekly schedule default to `STOPPED`.
"""

import hashlib
import os
from dataclasses import asdict
from pathlib import Path
from typing import Any

import dagster as dg
import dlt
import duckdb
from dagster import AssetExecutionContext, SensorEvaluationContext

from dlt_sources.instagram_profile_case_study import (
    DEFAULT_ALLOWLIST_PATH,
    instagram_profile_case_study_source,
    load_party_allowlist,
)

REPO_ROOT = Path(__file__).resolve().parents[4]
GROUP_INGEST = "1_ingestion_instagram_case_study"
DATASET_NAME = "ig_case_study"

DEFAULT_MEDIA_DIR = REPO_ROOT / "stedding" / "lakehouse" / "instagram_media"
DEFAULT_DUCKDB_PATH = REPO_ROOT / "stedding" / "lakehouse" / "instagram_case_study.duckdb"


def resolve_media_dir() -> Path:
    """Resolve the Instagram manifest root directory from env or repo default."""
    return Path(os.environ.get("OIDEACHAIS_IG_MEDIA_DIR") or DEFAULT_MEDIA_DIR)


def resolve_duckdb_path() -> Path:
    """Resolve the destination DuckDB path from env or repo default."""
    return Path(os.environ.get("OIDEACHAIS_IG_DUCKDB_PATH") or DEFAULT_DUCKDB_PATH)


def discover_manifest_paths(media_dir: Path) -> list[Path]:
    """Return sorted, deduplicated top-level `*.json` and nested `*/manifest.json` files."""
    if not media_dir.exists():
        return []
    discovered: dict[Path, Path] = {}
    for candidate in (
        *media_dir.glob("*.json"),
        *media_dir.glob("*/manifest.json"),
    ):
        if candidate.is_file():
            resolved = candidate.resolve()
            if resolved not in discovered:
                discovered[resolved] = candidate
    return sorted(discovered.values(), key=lambda p: str(p))


def compute_manifest_dir_fingerprint(media_dir: Path) -> str:
    """Compute a deterministic SHA-256 fingerprint over discovered manifest mtimes/sizes."""
    paths = discover_manifest_paths(media_dir)
    if not paths:
        return "empty"
    digest = hashlib.sha256()
    for path in paths:
        stat = path.stat()
        try:
            rel = path.relative_to(media_dir)
        except ValueError:
            rel = path
        digest.update(f"{rel}:{stat.st_mtime_ns}:{stat.st_size}\n".encode())
    return digest.hexdigest()[:16]


@dg.asset(
    group_name=GROUP_INGEST,
    description=(
        "Loads verified political-party Instagram targets from "
        "`dlt_sources/british_isles/fixtures/allowlist_parties.yaml`."
    ),
)
def instagram_party_allowlist(context: AssetExecutionContext) -> dict[str, Any]:
    targets = load_party_allowlist(DEFAULT_ALLOWLIST_PATH)
    rows = [asdict(t) for t in targets]
    by_jurisdiction: dict[str, int] = {}
    for target in targets:
        by_jurisdiction[target.jurisdiction] = by_jurisdiction.get(target.jurisdiction, 0) + 1
    context.log.info(
        "instagram_party_allowlist loaded=%s jurisdictions=%s",
        len(rows),
        by_jurisdiction,
    )
    return {
        "allowlist_path": str(DEFAULT_ALLOWLIST_PATH),
        "count": len(rows),
        "by_jurisdiction": by_jurisdiction,
        "targets": rows,
    }


@dg.asset(
    group_name=GROUP_INGEST,
    description=(
        "Discovers local Instagram profile manifests (`*.json` and `*/manifest.json`) "
        "under `OIDEACHAIS_IG_MEDIA_DIR` without making network calls."
    ),
)
def instagram_profile_manifests(context: AssetExecutionContext) -> dict[str, Any]:
    media_dir = resolve_media_dir()
    paths = discover_manifest_paths(media_dir)
    fingerprint = compute_manifest_dir_fingerprint(media_dir)
    context.log.info(
        "instagram_profile_manifests dir=%s count=%s fingerprint=%s",
        media_dir,
        len(paths),
        fingerprint,
    )
    return {
        "media_dir": str(media_dir),
        "count": len(paths),
        "fingerprint": fingerprint,
        "manifest_paths": [str(p) for p in paths],
    }


@dg.asset(
    group_name=GROUP_INGEST,
    deps=[instagram_party_allowlist, instagram_profile_manifests],
    description=(
        "Runs `instagram_profile_case_study_source` with idempotent DLT merge writes "
        "into `OIDEACHAIS_IG_DUCKDB_PATH` (default `stedding/lakehouse/instagram_case_study.duckdb`)."
    ),
)
def instagram_case_study_duckdb(context: AssetExecutionContext) -> dict[str, Any]:
    media_dir = resolve_media_dir()
    duckdb_path = resolve_duckdb_path()
    manifest_paths = discover_manifest_paths(media_dir)

    duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    pipelines_dir = duckdb_path.parent / ".dlt_instagram_case_study"
    pipelines_dir.mkdir(parents=True, exist_ok=True)

    source = instagram_profile_case_study_source(
        manifests=manifest_paths,
        allowlist_path=DEFAULT_ALLOWLIST_PATH,
    )
    pipeline = dlt.pipeline(
        pipeline_name="instagram_case_study",
        destination=dlt.destinations.duckdb(str(duckdb_path)),
        dataset_name=DATASET_NAME,
        pipelines_dir=str(pipelines_dir),
    )
    load_info = pipeline.run(source)

    counts: dict[str, int] = {}
    with pipeline.sql_client() as client:
        for table in ("profiles", "posts", "media_items", "ingestion_runs", "discourse_records"):
            try:
                counts[table] = int(client.execute_sql(f"SELECT COUNT(*) FROM {table}")[0][0])
            except Exception:
                counts[table] = 0

    context.log.info(
        "instagram_case_study_duckdb db=%s manifests=%s counts=%s",
        duckdb_path,
        len(manifest_paths),
        counts,
    )
    return {
        "duckdb_path": str(duckdb_path),
        "dataset_name": DATASET_NAME,
        "manifests_loaded": len(manifest_paths),
        "counts": counts,
        "load_id": str(load_info.loads_ids[-1]) if load_info.loads_ids else None,
    }


@dg.asset_check(
    asset="instagram_case_study_duckdb",
    description=(
        "Verifies every row in `discourse_records` has non-empty `attribution_note` "
        "and `source_url`."
    ),
)
def instagram_discourse_attribution_check() -> dg.AssetCheckResult:
    duckdb_path = resolve_duckdb_path()
    if not duckdb_path.is_file():
        return dg.AssetCheckResult(
            passed=True,
            severity=dg.AssetCheckSeverity.WARN,
            description=f"Instagram case-study DuckDB not yet created at {duckdb_path}",
            metadata={"exists": False},
        )

    con = duckdb.connect(str(duckdb_path), read_only=True)
    try:
        table_row = con.execute(
            """
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_schema = ? AND table_name = 'discourse_records'
            """,
            [DATASET_NAME],
        ).fetchone()
        if not table_row or int(table_row[0]) == 0:
            return dg.AssetCheckResult(
                passed=True,
                severity=dg.AssetCheckSeverity.WARN,
                description=f"Table {DATASET_NAME}.discourse_records not yet materialized",
                metadata={"exists": True, "table_present": False},
            )

        total_rows = int(
            con.execute(f"SELECT COUNT(*) FROM {DATASET_NAME}.discourse_records").fetchone()[0]
        )
        invalid_rows = int(
            con.execute(
                f"""
                SELECT COUNT(*)
                FROM {DATASET_NAME}.discourse_records
                WHERE attribution_note IS NULL
                   OR TRIM(attribution_note) = ''
                   OR source_url IS NULL
                   OR TRIM(source_url) = ''
                """
            ).fetchone()[0]
        )
    finally:
        con.close()

    passed = invalid_rows == 0
    return dg.AssetCheckResult(
        passed=passed,
        severity=dg.AssetCheckSeverity.ERROR if not passed else dg.AssetCheckSeverity.WARN,
        description=(
            f"Checked {total_rows} discourse_records row(s); {invalid_rows} missing attribution_note or source_url."
        ),
        metadata={
            "total_rows": total_rows,
            "invalid_rows": invalid_rows,
            "duckdb_path": str(duckdb_path),
        },
    )


instagram_case_study_job = dg.define_asset_job(
    name="instagram_case_study_job",
    selection=[
        instagram_party_allowlist,
        instagram_profile_manifests,
        instagram_case_study_duckdb,
    ],
    description="Offline-first Instagram case-study allowlist, manifest discovery, and DuckDB merge load.",
)


@dg.sensor(
    job=instagram_case_study_job,
    minimum_interval_seconds=300,
    default_status=dg.DefaultSensorStatus.STOPPED,
    description=(
        "Watches `*.json` and `*/manifest.json` under `OIDEACHAIS_IG_MEDIA_DIR` and "
        "triggers `instagram_case_study_job` on new or changed mtime/size fingerprints."
    ),
)
def instagram_manifest_sensor(context: SensorEvaluationContext) -> Any:
    media_dir = resolve_media_dir()
    fingerprint = compute_manifest_dir_fingerprint(media_dir)
    if fingerprint == "empty":
        return dg.SkipReason(f"No Instagram manifests found in {media_dir}")

    prev = context.cursor or ""
    if fingerprint == prev:
        return dg.SkipReason("No change detected in Instagram manifests")

    context.update_cursor(fingerprint)
    return dg.RunRequest(
        run_key=f"instagram_manifest_{fingerprint}",
        tags={
            "manifest_fingerprint": fingerprint,
            "media_dir": str(media_dir),
        },
    )


instagram_case_study_weekly_schedule = dg.ScheduleDefinition(
    name="instagram_case_study_weekly_schedule",
    job=instagram_case_study_job,
    cron_schedule="0 6 * * 1",
    execution_timezone="Europe/Dublin",
    default_status=dg.DefaultScheduleStatus.STOPPED,
    description="Weekly Monday 06:00 Europe/Dublin Instagram case-study refresh (paused by default).",
)


__all__ = [
    "DATASET_NAME",
    "DEFAULT_DUCKDB_PATH",
    "DEFAULT_MEDIA_DIR",
    "compute_manifest_dir_fingerprint",
    "discover_manifest_paths",
    "instagram_case_study_duckdb",
    "instagram_case_study_job",
    "instagram_case_study_weekly_schedule",
    "instagram_discourse_attribution_check",
    "instagram_manifest_sensor",
    "instagram_party_allowlist",
    "instagram_profile_manifests",
]
