"""Dagster asset wrapper for the E2E Deep Research DuckLake medallion build.

Reads the gitignored manifests under ``stedding/deep_research_e2e_ducklake/manifests/``
and materializes the ``bronze/silver/gold/graph/audit`` medallion tables via
``notebooks._shared.deep_research_lakehouse``.

Deliberately NOT ``from __future__ import annotations`` — Dagster 1.13 inspects
real annotation objects on ``context`` parameters during ``dg.load_defs()``.
"""

from pathlib import Path
from typing import Any

import dagster as dg
from dagster import AssetExecutionContext

from notebooks._shared.deep_research_lakehouse import (
    DEFAULT_GDRIVE_MANIFEST_PATH,
    DEFAULT_LEABHARLANN_MANIFEST_PATH,
    build_medallion_tables,
    connect_research_lakehouse,
    load_gdrive_manifest,
    load_leabharlann_manifest,
)

GROUP_E2E_DUCKLAKE = "1_ingestion_deep_research"
_DEFAULT_E2E_LAKE_DB = (
    Path(__file__).resolve().parents[4].parent
    / "stedding"
    / "deep_research_e2e_ducklake"
    / "deep_research_medallion.duckdb"
)


@dg.asset(
    group_name=GROUP_E2E_DUCKLAKE,
    description=(
        "Materializes the E2E Deep Research DuckLake medallion tables "
        "(bronze/silver/gold/graph/audit) from gitignored stedding/ manifests. "
        "Enforces fail-closed Zone A (PUBLIC) vs Zone B (PRIVATE_VAULT) separation."
    ),
)
def deep_research_e2e_ducklake_medallion(context: AssetExecutionContext) -> dict[str, Any]:
    leabharlann_docs = load_leabharlann_manifest(DEFAULT_LEABHARLANN_MANIFEST_PATH)
    gdrive_docs = load_gdrive_manifest(DEFAULT_GDRIVE_MANIFEST_PATH)

    lh = connect_research_lakehouse(db_path=_DEFAULT_E2E_LAKE_DB, use_ducklake=True)
    try:
        summary = build_medallion_tables(
            lh.con,
            leabharlann_docs,
            gdrive_docs,
            mode=lh.mode,
            label="dagster_e2e_ducklake_medallion",
        )
    finally:
        lh.close()

    checks = summary.get("quality_checks", [])
    passed_checks = sum(1 for c in checks if c.get("status") == "PASS")
    context.log.info(
        "deep_research_e2e_ducklake_medallion mode=%s bronze=%d public=%d private=%d checks=%d/%d",
        summary["mode"],
        summary["bronze_count"],
        summary["public_count"],
        summary["private_vault_count"],
        passed_checks,
        len(checks),
    )
    return {
        "mode": summary["mode"],
        "snapshot_id": summary["snapshot_id"],
        "ducklake_snapshot_id": summary["ducklake_snapshot_id"],
        "bronze_count": summary["bronze_count"],
        "silver_count": summary["silver_count"],
        "public_count": summary["public_count"],
        "private_vault_count": summary["private_vault_count"],
        "dedup_rate_pct": summary["dedup_rate_pct"],
        "checks_passed": passed_checks,
        "checks_total": len(checks),
    }


__all__ = ["deep_research_e2e_ducklake_medallion"]
