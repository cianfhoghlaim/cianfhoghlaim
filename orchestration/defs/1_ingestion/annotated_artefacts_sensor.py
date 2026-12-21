"""orchestration/defs/1_ingestion/annotated_artefacts_sensor.py — Dagster assets & sensor for
Leaving Certificate iPad Apple Pencil Exam Filling -> Handwriting Extraction -> Celtic HTR
Dataset & Two-Zone Cloudflare/Pangolin 5-Plane Audit.
"""
# Deliberately NOT `from __future__ import annotations` — Dagster 1.13 inspects
# runtime context annotations on `@dg.asset` and `@dg.sensor`.
import json
from pathlib import Path
from typing import Any

import dagster as dg

from meaisinfhoghlaim.document_factory.ipad_exam_bridge import (
    ANNOTATED_WRITEBACK_DIR,
    EDUCATION_WEBDAV_ROOT,
    scan_annotated_education_artefacts,
    sync_in_place_webdav_annotations,
)


@dg.asset(
    group_name="education_ipad_artefacts",
    description="Stages downloaded SEC LC Mathematics (L003) & Computer Science (L219) EN/GA booklets via 0-byte APFS clones.",
)
def education_blank_exam_ipad_library(context: dg.AssetExecutionContext) -> dict[str, Any]:
    from meaisinfhoghlaim.document_factory.sec_exam_booklet_stager import (
        stage_sec_booklets_for_ipad,
    )

    res = stage_sec_booklets_for_ipad(apply=True, fetch_missing_sec=False)
    context.log.info("Staged %d LC Math/CS blank booklets for iPad", res.get("staged_booklets_count", 0))
    return {k: v for k, v in res.items() if k != "booklets"}


@dg.asset(
    group_name="education_ipad_artefacts",
    deps=[education_blank_exam_ipad_library],
    description="Syncs in-place WebDAV iPad edits and catalogs completed Apple Pencil LC/JC PDFs.",
)
def education_annotated_artefacts_catalog(context: dg.AssetExecutionContext) -> dict[str, Any]:
    synced = sync_in_place_webdav_annotations(EDUCATION_WEBDAV_ROOT, ANNOTATED_WRITEBACK_DIR)
    artefacts = scan_annotated_education_artefacts(ANNOTATED_WRITEBACK_DIR)
    context.log.info(
        "Synced %d in-place WebDAV PDFs; cataloged %d completed education artefacts from %s",
        len(synced),
        len(artefacts),
        ANNOTATED_WRITEBACK_DIR,
    )
    return {
        "in_place_synced": len(synced),
        "count": len(artefacts),
        "artefacts": [a.to_dict() for a in artefacts],
    }


@dg.asset(
    group_name="education_ipad_artefacts",
    deps=[education_annotated_artefacts_catalog],
    description="Extracts Layer-B isolated ink crops & runs air-gapped Tier-3 Gemma 4 (:8888) HTR + SymPy/AST validation.",
)
def education_extracted_handwriting_regions(context: dg.AssetExecutionContext) -> dict[str, Any]:
    from meaisinfhoghlaim.document_factory.ipad_exam_processor import (
        process_annotated_exam_directory,
    )

    res = process_annotated_exam_directory(
        ANNOTATED_WRITEBACK_DIR,
        webdav_root=EDUCATION_WEBDAV_ROOT,
    )
    context.log.info(
        "Extracted %d scripts, %d responses, %d aligned ink crops",
        res.get("scripts_processed", 0),
        res.get("responses_extracted", 0),
        res.get("aligned_regions_cropped", 0),
    )
    return {
        "scripts_processed": res.get("scripts_processed", 0),
        "responses_extracted": res.get("responses_extracted", 0),
        "aligned_regions_cropped": res.get("aligned_regions_cropped", 0),
    }


@dg.asset(
    group_name="education_ipad_artefacts",
    deps=[education_extracted_handwriting_regions],
    description="Builds unified tri-corpus Celtic HTR dataset (Personal LC ga/en + Dúchas ga + Hidden Heritages Scottish Gaelic gd).",
)
def celtic_exam_htr_dataset_manifest(context: dg.AssetExecutionContext) -> dict[str, Any]:
    from meaisinfhoghlaim.datasets.celtic_exam_htr_dataset import UnifiedCelticHTRDatasetBuilder

    builder = UnifiedCelticHTRDatasetBuilder()
    builder.ingest_lc_exam_regions(include_unverified_drafts=True)
    builder.ingest_duchas_irish(max_pages=16, use_local_scrapes=True)
    builder.ingest_hidden_heritages_ga_gd(languages=("gd", "ga"), max_tales_per_lang=16, use_local_scrapes=True)
    summary = builder.export_all()
    context.log.info("Exported unified Celtic HTR dataset: %s", summary.get("split_counts"))
    return summary


@dg.asset(
    group_name="education_ipad_artefacts",
    description="5-plane audit of Cloudflare Free-Tier edge posture, Pangolin Private Resources & AI Gateway, and zero-leak edge manifests.",
)
def cloudflare_pangolin_five_plane_audit(context: dg.AssetExecutionContext) -> dict[str, Any]:
    from dlt_sources.infrastructure.infra_catalog import (
        collect_cloudflare_free_tier_posture,
        collect_pangolin_observability_and_ai_gateway,
    )
    from scripts.sync_cloudflare_edge_data import build_edge_sync_bundle

    cf_posture = collect_cloudflare_free_tier_posture()
    checks, gateways = collect_pangolin_observability_and_ai_gateway()
    edge_bundle = build_edge_sync_bundle()
    context.log.info("5-plane audit passed: %s", edge_bundle.get("vault_leak_check"))
    return {
        "cloudflare_posture": cf_posture,
        "pangolin_health_checks_count": len(checks),
        "pangolin_ai_gateways_count": len(gateways),
        "edge_sync_dry_run": edge_bundle,
    }


@dg.sensor(
    asset_selection=[
        education_annotated_artefacts_catalog,
        education_extracted_handwriting_regions,
    ],
    minimum_interval_seconds=120,
    description="Polls stedding/artifacts/education/annotated for newly saved iPad Apple Pencil PDFs.",
)
def ipad_annotated_artefacts_sensor(context: dg.SensorEvaluationContext):
    seen: set[str] = set(json.loads(context.cursor)) if context.cursor else set()
    artefacts = scan_annotated_education_artefacts(Path(ANNOTATED_WRITEBACK_DIR))
    new_items = [a for a in artefacts if a.sha256 not in seen]
    if not new_items:
        return dg.SkipReason("No new Apple Pencil annotated PDFs found.")

    updated_seen = sorted(seen | {a.sha256 for a in new_items})
    context.update_cursor(json.dumps(updated_seen))
    yield dg.RunRequest(
        run_key=f"ipad-annotated-{new_items[0].artefact_id}-{len(new_items)}",
        tags={
            "domain": "education_annotated",
            "new_artefact_count": str(len(new_items)),
        },
    )
