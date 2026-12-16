"""Registry-driven Dagster asset factory for all British Isles English-medium subjects.

Replaces hardcoded 6-subject boilerplate with a unified factory covering:
  - Tier 1 Priority: ROI (Leaving Cert + Junior Cycle + DoE Circulars),
    NI (CCEA GCSE + A-Level + DENI Circulars), England (GCSE + A-Level + NCCE + DfE Policies)
  - Tier 2 Transfer: Scotland (SQA N5/Higher/Adv Higher), Wales (WJEC GCSE/A-Level),
    Isle of Man (DESC GCSE/A-Level equivalency)

Reads from `../stedding/downloads/british_isles/` via `scripts/sync_british_isles_corpus_to_lakehouse.py`
and records provenance lineage via `observability/run_lineage.py`.
"""

from __future__ import annotations

from typing import Any

import dagster as dg

from observability.storage_inventory_service import SUBNATION_META, scan_subnation_disk


def build_british_isles_corpus_assets() -> list[dg.AssetsDefinition]:
    """Generate one materialisable corpus-sync asset per British Isles sub-nation."""
    assets: list[dg.AssetsDefinition] = []

    for meta in SUBNATION_META:
        code = meta["code"]
        dir_name = meta["dir_name"]
        tier = meta["tier"]

        def _make_asset(
            sub_code: str = code,
            sub_dir: str = dir_name,
            sub_tier: str = tier,
            sub_name: str = meta["name"],
        ) -> dg.AssetsDefinition:
            @dg.asset(
                key=dg.AssetKey(["british_isles", sub_code, "corpus_manifest"]),
                group_name="british_isles_education",
                description=(
                    f"Scans local disk PDFs for {sub_name} ({sub_tier}) under "
                    f"stedding/downloads/british_isles/{sub_dir}/ and updates the DuckDB corpus manifest."
                ),
                tags={"subnation": sub_code, "tier": sub_tier, "stage": "stage_1_english_first"},
            )
            def _subnation_corpus_manifest(
                context,
            ) -> dg.MaterializeResult:
                disk = scan_subnation_disk(sub_dir)
                context.log.info(
                    f"[{sub_code}] Found {disk['pdf_count']} PDFs ({disk['size_mb']} MB) in {disk['path']}"
                )
                return dg.MaterializeResult(
                    metadata={
                        "subnation": sub_code,
                        "tier": sub_tier,
                        "pdf_count": int(disk["pdf_count"]),
                        "total_files": int(disk["total_files"]),
                        "size_mb": float(disk["size_mb"]),
                        "qualification_dirs": dict(disk["qualification_dirs"]),
                        "subject_pdf_counts": dict(disk["subject_pdf_counts"]),
                    }
                )

            return _subnation_corpus_manifest

        assets.append(_make_asset())

    return assets


BRITISH_ISLES_CORPUS_ASSETS: list[dg.AssetsDefinition] = build_british_isles_corpus_assets()


def list_factory_asset_keys() -> list[dict[str, Any]]:
    """Lightweight helper for tests and control-panel introspection."""
    return [
        {
            "key": "/".join(a.key.path),
            "subnation": meta["code"],
            "tier": meta["tier"],
        }
        for a, meta in zip(BRITISH_ISLES_CORPUS_ASSETS, SUBNATION_META, strict=True)
    ]
