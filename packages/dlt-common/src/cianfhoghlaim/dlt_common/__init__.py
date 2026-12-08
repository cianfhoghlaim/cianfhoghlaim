"""Canonical dlt 1.30+ DuckLake, Parquet manifest reader, and schema-contract substrate."""
from __future__ import annotations

from pathlib import Path
from typing import Any

STANDARD_BI_SCHEMA_CONTRACT: dict[str, str] = {
    'tables': 'evolve',
    'columns': 'evolve',
    'data_type': 'freeze',
}

REPO_ROOT = Path(__file__).resolve().parents[5]
UNIFIED_MANIFEST_PARQUET = REPO_ROOT / 'stedding' / 'ingest_queue' / 'unified_manifest.parquet'

def read_manifest_rows(
    subnation_slug: str | None = None,
    education_phase: str | None = None,
    language: str | None = None,
) -> list[dict[str, Any]]:
    if not UNIFIED_MANIFEST_PARQUET.exists():
        return []
    import polars as pl
    lf = pl.scan_parquet(UNIFIED_MANIFEST_PARQUET)
    if subnation_slug:
        lf = lf.filter(pl.col('subnation_slug') == subnation_slug)
    if education_phase:
        lf = lf.filter(pl.col('education_phase') == education_phase)
    if language:
        lf = lf.filter(pl.col('language') == language)
    return lf.collect().to_dicts()

__all__ = ['REPO_ROOT', 'STANDARD_BI_SCHEMA_CONTRACT', 'UNIFIED_MANIFEST_PARQUET', 'read_manifest_rows']
