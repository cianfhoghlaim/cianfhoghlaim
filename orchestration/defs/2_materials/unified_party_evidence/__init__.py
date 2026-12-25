"""orchestration/defs/2_materials/unified_party_evidence — Layer 2 Dagster asset
merging public British Isles political-party evidence (official websites,
public Instagram manifests, and strictly PUBLIC Deep Research records) into
DuckDB with neutral SQL analytical views.

Deliberately NOT `from __future__ import annotations` — Dagster 1.13 inspects
real annotation objects on `context` parameters during `dg.load_defs()`.

Conventions:
  - Strictly offline-first: zero live network calls, zero login/CAPTCHA bypass.
  - Strict political neutrality: factual counts and attributed excerpts only.
  - Never touches `leabharlann/`; never commits `stedding/`.
"""

import json
import os
from pathlib import Path
from typing import Any

import dagster as dg
import dlt
import duckdb
from dagster import AssetExecutionContext

from dlt_sources.british_isles.unified_party_evidence import (
    create_party_analytics_views,
    unified_party_evidence_source,
)
from dlt_sources.instagram_profile_case_study import DEFAULT_ALLOWLIST_PATH

REPO_ROOT = Path(__file__).resolve().parents[4]
GROUP_MATERIALS = "2_materials_unified_party_evidence"
DATASET_NAME = "party_evidence"

DEFAULT_IG_MEDIA_DIR = REPO_ROOT / "stedding" / "lakehouse" / "instagram_media"
DEFAULT_IG_DUCKDB_PATH = REPO_ROOT / "stedding" / "lakehouse" / "instagram_case_study.duckdb"
DEFAULT_DEEP_RESEARCH_DUCKDB_PATH = (
    REPO_ROOT / "stedding" / "lakehouse" / "cianfhoghlaim_research.duckdb"
)
DEFAULT_PARTY_EVIDENCE_DUCKDB_PATH = (
    REPO_ROOT / "stedding" / "lakehouse" / "unified_party_evidence.duckdb"
)


def resolve_ig_media_dir() -> Path:
    """Resolve the Instagram manifest root directory from env or repo default."""
    return Path(os.environ.get("OIDEACHAIS_IG_MEDIA_DIR") or DEFAULT_IG_MEDIA_DIR)


def resolve_ig_duckdb_path() -> Path:
    """Resolve the upstream Instagram case-study DuckDB path."""
    return Path(os.environ.get("OIDEACHAIS_IG_DUCKDB_PATH") or DEFAULT_IG_DUCKDB_PATH)


def resolve_deep_research_duckdb_path() -> Path:
    """Resolve the optional Deep Research DuckDB path."""
    return Path(
        os.environ.get("OIDEACHAIS_DEEP_RESEARCH_DUCKDB_PATH")
        or DEFAULT_DEEP_RESEARCH_DUCKDB_PATH
    )


def resolve_party_evidence_duckdb_path() -> Path:
    """Resolve the destination unified party-evidence DuckDB path."""
    return Path(
        os.environ.get("OIDEACHAIS_PARTY_EVIDENCE_DUCKDB_PATH")
        or DEFAULT_PARTY_EVIDENCE_DUCKDB_PATH
    )


def _load_instagram_manifests(media_dir: Path) -> list[dict[str, Any]]:
    if not media_dir.exists():
        return []
    paths: dict[Path, Path] = {}
    for candidate in (*media_dir.glob("*.json"), *media_dir.glob("*/manifest.json")):
        if candidate.is_file():
            resolved = candidate.resolve()
            if resolved not in paths:
                paths[resolved] = candidate
    manifests: list[dict[str, Any]] = []
    for path in sorted(paths.values(), key=lambda p: str(p)):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            manifests.append(data)
    return manifests


@dg.asset(
    group_name=GROUP_MATERIALS,
    deps=[dg.AssetKey("instagram_case_study_duckdb")],
    description=(
        "Merges allowlisted party websites, local Instagram manifests, and strictly "
        "PUBLIC Deep Research records into `OIDEACHAIS_PARTY_EVIDENCE_DUCKDB_PATH` "
        "and refreshes neutral DuckDB views (`v_party_subnation_coverage`, "
        "`v_party_topic_distribution`)."
    ),
)
def unified_party_evidence_duckdb(context: AssetExecutionContext) -> dict[str, Any]:
    media_dir = resolve_ig_media_dir()
    dr_duckdb = resolve_deep_research_duckdb_path()
    out_duckdb = resolve_party_evidence_duckdb_path()

    manifests = _load_instagram_manifests(media_dir)
    out_duckdb.parent.mkdir(parents=True, exist_ok=True)
    pipelines_dir = out_duckdb.parent / ".dlt_unified_party_evidence"
    pipelines_dir.mkdir(parents=True, exist_ok=True)

    source = unified_party_evidence_source(
        allowlist_path=DEFAULT_ALLOWLIST_PATH,
        instagram_manifests=manifests,
        deep_research_duckdb=dr_duckdb if dr_duckdb.is_file() else None,
    )
    pipeline = dlt.pipeline(
        pipeline_name="unified_party_evidence",
        destination=dlt.destinations.duckdb(str(out_duckdb)),
        dataset_name=DATASET_NAME,
        pipelines_dir=str(pipelines_dir),
    )
    load_info = pipeline.run(source)

    conn = duckdb.connect(str(out_duckdb))
    try:
        coverage_view, topic_view = create_party_analytics_views(
            conn,
            dataset_schema=DATASET_NAME,
        )
        registry_count = int(
            conn.execute(f"SELECT COUNT(*) FROM {DATASET_NAME}.party_registry").fetchone()[0]
        )
        evidence_count = int(
            conn.execute(f"SELECT COUNT(*) FROM {DATASET_NAME}.party_evidence_items").fetchone()[0]
        )
    finally:
        conn.close()

    context.log.info(
        "unified_party_evidence_duckdb db=%s manifests=%s registry=%s evidence=%s views=(%s,%s)",
        out_duckdb,
        len(manifests),
        registry_count,
        evidence_count,
        coverage_view,
        topic_view,
    )
    return {
        "duckdb_path": str(out_duckdb),
        "dataset_name": DATASET_NAME,
        "ig_duckdb_path": str(resolve_ig_duckdb_path()),
        "instagram_manifests_loaded": len(manifests),
        "deep_research_duckdb_used": str(dr_duckdb) if dr_duckdb.is_file() else None,
        "counts": {
            "party_registry": registry_count,
            "party_evidence_items": evidence_count,
        },
        "views": [coverage_view, topic_view],
        "load_id": str(load_info.loads_ids[-1]) if load_info.loads_ids else None,
    }


@dg.asset_check(
    asset="unified_party_evidence_duckdb",
    description=(
        "Verifies `party_evidence_items` contains strictly PUBLIC clearance rows "
        "with non-empty `source_url` and `attribution_note`."
    ),
)
def unified_party_evidence_clearance_check() -> dg.AssetCheckResult:
    out_duckdb = resolve_party_evidence_duckdb_path()
    if not out_duckdb.is_file():
        return dg.AssetCheckResult(
            passed=True,
            severity=dg.AssetCheckSeverity.WARN,
            description=f"Unified party evidence DuckDB not yet created at {out_duckdb}",
            metadata={"exists": False},
        )

    conn = duckdb.connect(str(out_duckdb), read_only=True)
    try:
        table_row = conn.execute(
            """
            SELECT COUNT(*)
            FROM information_schema.tables
            WHERE table_schema = ? AND table_name = 'party_evidence_items'
            """,
            [DATASET_NAME],
        ).fetchone()
        if not table_row or int(table_row[0]) == 0:
            return dg.AssetCheckResult(
                passed=True,
                severity=dg.AssetCheckSeverity.WARN,
                description=f"Table {DATASET_NAME}.party_evidence_items not yet materialized",
                metadata={"exists": True, "table_present": False},
            )

        total_rows = int(
            conn.execute(f"SELECT COUNT(*) FROM {DATASET_NAME}.party_evidence_items").fetchone()[0]
        )
        invalid_rows = int(
            conn.execute(
                f"""
                SELECT COUNT(*)
                FROM {DATASET_NAME}.party_evidence_items
                WHERE UPPER(TRIM(COALESCE(clearance_scope, ''))) <> 'PUBLIC'
                   OR source_url IS NULL
                   OR TRIM(source_url) = ''
                   OR attribution_note IS NULL
                   OR TRIM(attribution_note) = ''
                """
            ).fetchone()[0]
        )
    finally:
        conn.close()

    passed = invalid_rows == 0
    return dg.AssetCheckResult(
        passed=passed,
        severity=dg.AssetCheckSeverity.ERROR if not passed else dg.AssetCheckSeverity.WARN,
        description=(
            f"Checked {total_rows} party_evidence_items row(s); "
            f"{invalid_rows} failed PUBLIC/attribution check."
        ),
        metadata={
            "total_rows": total_rows,
            "invalid_rows": invalid_rows,
            "duckdb_path": str(out_duckdb),
        },
    )


unified_party_evidence_job = dg.define_asset_job(
    name="unified_party_evidence_job",
    selection=[unified_party_evidence_duckdb],
    description="Merge public British Isles party evidence and refresh DuckDB analytical views.",
)


__all__ = [
    "DATASET_NAME",
    "DEFAULT_DEEP_RESEARCH_DUCKDB_PATH",
    "DEFAULT_IG_DUCKDB_PATH",
    "DEFAULT_IG_MEDIA_DIR",
    "DEFAULT_PARTY_EVIDENCE_DUCKDB_PATH",
    "unified_party_evidence_clearance_check",
    "unified_party_evidence_duckdb",
    "unified_party_evidence_job",
]
