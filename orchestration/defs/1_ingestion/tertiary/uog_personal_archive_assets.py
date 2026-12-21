"""Layer 1 Ingestion — University of Galway personal archive (Stage 0 audit, Stage 1 collect, DuckLake sink)."""
import os
from pathlib import Path

from dagster import (
    AssetExecutionContext,
    AssetKey,
    MaterializeResult,
    MetadataValue,
    asset,
)

_DEFAULT_DESTINATION = "local"


@asset(
    key=["uog_personal_archive", "stage0_audit"],
    group_name="1_ingestion_education_ie_uog_personal_archive",
    compute_kind="sensor",
    description="Stage 0 — read-only filesystem audit of UoG personal archive PDFs.",
)
def uog_personal_archive_stage0_audit(context: AssetExecutionContext) -> MaterializeResult:
    try:
        from dlt_sources.raw_files.uog_personal_archive import _classify_file
    except ImportError as exc:
        return MaterializeResult(
            metadata={"status": "skipped_dlt_source_missing", "error": str(exc)}
        )

    root = Path(
        os.environ.get(
            "UOG_PERSONAL_ARCHIVE_ROOT",
            "/Users/cianmacandeisigh/dev/leabharlann/ollscoil_na_gaillimhe",
        )
    )
    n_files = 0
    n_kind: dict[str, int] = {}
    if root.exists():
        for path in root.rglob("*"):
            if path.is_file() and path.suffix.lower() == ".pdf":
                kind, _provenance, _module, _assign = _classify_file(path.name)
                n_files += 1
                n_kind[kind.name] = n_kind.get(kind.name, 0) + 1
    return MaterializeResult(
        metadata={
            "files_audited": n_files,
            "by_kind": MetadataValue.json(n_kind),
            "root": str(root),
        }
    )


@asset(
    key=["uog_personal_archive", "stage1_collect"],
    group_name="1_ingestion_education_ie_uog_personal_archive",
    compute_kind="scrape",
    description="Stage 1 — runs DLT filesystem source + HTR routing over audited UoG personal archive PDFs.",
    deps=[AssetKey(["uog_personal_archive", "stage0_audit"])],
)
def uog_personal_archive_stage1_collect(context: AssetExecutionContext) -> MaterializeResult:
    try:
        from dlt_sources.raw_files.uog_personal_archive import uog_personal_archive_source
    except ImportError as exc:
        return MaterializeResult(
            metadata={"status": "skipped_dlt_source_missing", "error": str(exc)}
        )
    rows = list(
        uog_personal_archive_source(destination=_DEFAULT_DESTINATION).selected_resources[
            "personal_archive_artefacts"
        ]()
    )
    n = sum(1 for r in rows if r.get("status") == "collected")
    return MaterializeResult(
        metadata={
            "rows_collected": n,
            "ducklake_table": "lake.cianfhoghlaim.personal_archive_artefacts",
        }
    )


@asset(
    key=["uog_personal_archive", "duckdb_sink"],
    group_name="1_ingestion_education_ie_uog_personal_archive",
    compute_kind="ducklake",
    description="DuckLake destination verification for UoG personal archive.",
    deps=[AssetKey(["uog_personal_archive", "embed_lance"])],
)
def uog_personal_archive_duckdb_sink(context: AssetExecutionContext) -> MaterializeResult:
    try:
        from dlt_sources.lakehouse.destinations import get_destination
    except ImportError as exc:
        return MaterializeResult(
            metadata={"status": "skipped_destination_module_missing", "error": str(exc)}
        )
    target = get_destination(_DEFAULT_DESTINATION)
    return MaterializeResult(
        metadata={
            "sink": str(target) if hasattr(target, "__str__") else "local",
            "destination_default": _DEFAULT_DESTINATION,
        }
    )


__all__ = [
    "uog_personal_archive_duckdb_sink",
    "uog_personal_archive_stage0_audit",
    "uog_personal_archive_stage1_collect",
]
