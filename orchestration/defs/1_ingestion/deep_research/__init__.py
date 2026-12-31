"""orchestration/defs/1_ingestion/deep_research — Layer 1 Dagster assets, sensor & schedule
for Gemini Deep Research Google Drive exports -> DuckDB/DuckLake -> LanceDB v2 -> Graph edges.

Keeps legacy `orchestration/pipelines/raw_files/gemini_deep_research/defs.yaml` untouched
(scoped strictly to read-only `../leabharlann/gemini_deep_research/`).
"""

import hashlib
import os
from pathlib import Path
from typing import Any

import dagster as dg
from dagster import AssetExecutionContext, SensorEvaluationContext

from agents.meaisinfhoghlaim.memory.deep_research_graph_sync import (
    sync_deep_research_graph_and_temporal,
)
from cianfhoghlaim.dlt_common.plan_compiler import compile_plans_from_duckdb
from cocoindex_flows.local.deep_research import index_deep_research_from_duckdb
from dlt_sources.local.gemini_deep_research import (
    DEFAULT_DEEP_RESEARCH_DUCKDB,
    DEFAULT_STEDDING_DEEP_RESEARCH_PATH,
    run_deep_research_ingestion,
)
from scripts.deep_research.gdrive_sync import (
    DEFAULT_OUTPUT_DIR,
    MANIFEST_FILENAME,
    sync_gdrive_deep_research,
)
from .governance import (
    deep_research_budget_asset,
    deep_research_iac_dispatch_job,
    deep_research_quality_check,
    deep_research_recursive_prompts,
    deep_research_trigger_sensor,
)
from .ni_politics_provenance_assets import (
    check_ni_100pct_claim_to_pdf_provenance,
    check_ni_multi_party_fairness_balance,
    check_ni_zero_private_vault_leak,
    ni_deep_research_allowlist_bronze,
    ni_deep_research_provenance_gold,
)

GROUP_INGEST = "1_ingestion_deep_research"
GROUP_INDEX = "3_model_lifecycle_deep_research"


@dg.asset(
    group_name=GROUP_INGEST,
    description=(
        "Incrementally exports Gemini Deep Research Google Docs from Drive into "
        "`stedding/deep_research/gdrive_exports/` (zero-egress local vault)."
    ),
)
def gdrive_deep_research_exports(context: AssetExecutionContext) -> dict[str, Any]:
    allow_offline = os.getenv("DEEP_RESEARCH_ALLOW_OFFLINE", "true").lower() == "true"
    only_dr = os.getenv("DEEP_RESEARCH_FILTER_HEURISTIC", "true").lower() == "true"
    res = sync_gdrive_deep_research(
        output_dir=DEFAULT_OUTPUT_DIR,
        only_deep_research=only_dr,
        export_format="md",
    )
    payload = res.to_dict()
    context.log.info(
        "gdrive_deep_research_exports: transport=%s scanned=%s exported=%s skipped=%s failed=%s",
        res.transport,
        res.scanned_count,
        res.exported_count,
        res.skipped_unchanged,
        res.failed_count,
    )
    if res.failed_count > 0 and not allow_offline:
        raise RuntimeError(f"Google Drive deep research sync failed: {res.errors}")
    return payload


@dg.asset(
    group_name=GROUP_INGEST,
    deps=[gdrive_deep_research_exports],
    description=(
        "Ingests `.md`/`.docx`/`.pdf` exports from `stedding/deep_research/` (with "
        "`.gdrive_manifest.json` backfill for `.docx` fallbacks) into 4 DuckDB/DuckLake tables."
    ),
)
def deep_research_lakehouse(context: AssetExecutionContext) -> dict[str, Any]:
    res = run_deep_research_ingestion(
        base_path=DEFAULT_STEDDING_DEEP_RESEARCH_PATH,
        duckdb_path=DEFAULT_DEEP_RESEARCH_DUCKDB,
    )
    context.log.info("deep_research_lakehouse counts=%s", res["counts"])
    return res


@dg.asset(
    group_name=GROUP_INDEX,
    deps=[deep_research_lakehouse],
    description=(
        "Upserts unified `DeepResearchChunk/v2` records into LanceDB `deep_research_chunks` "
        "(BM25 FTS + optional EmbeddingGemma-2 vectors via `DEEP_RESEARCH_EMBED=true`)."
    ),
)
def deep_research_chunks(context: AssetExecutionContext) -> dict[str, Any]:
    use_embeddings = os.getenv("DEEP_RESEARCH_EMBED", "false").lower() == "true"
    res = index_deep_research_from_duckdb(
        duckdb_path=DEFAULT_DEEP_RESEARCH_DUCKDB,
        use_embeddings=use_embeddings,
        write_mode="upsert",
    )
    context.log.info("deep_research_chunks indexed=%s mode=%s", res["chunks_indexed"], res.get("write_mode"))
    return res


@dg.asset(
    group_name=GROUP_INDEX,
    deps=[deep_research_chunks],
    description=(
        "Materializes `deep_research_graph_edges` SQL triples, optional Graphiti/Cognee push "
        "(opt-in via env flags), and reconciled `openspec_draft/` plan bundles."
    ),
)
def deep_research_graph_edges(context: AssetExecutionContext) -> dict[str, Any]:
    push_graphiti = os.getenv("DEEP_RESEARCH_PUSH_GRAPHITI", "false").lower() == "true"
    push_cognee = os.getenv("DEEP_RESEARCH_PUSH_COGNEE", "false").lower() == "true"
    graph_res = sync_deep_research_graph_and_temporal(
        duckdb_path=DEFAULT_DEEP_RESEARCH_DUCKDB,
        push_live_graphiti=push_graphiti,
        push_live_cognee=push_cognee,
    )
    compiled = compile_plans_from_duckdb(duckdb_path=DEFAULT_DEEP_RESEARCH_DUCKDB)
    context.log.info(
        "deep_research_graph_edges edges=%s graphiti=%s plans=%s",
        graph_res["edges_written"],
        graph_res["graphiti_status"],
        len(compiled),
    )
    return {"graph": graph_res, "compiled_count": len(compiled)}


deep_research_sync_job = dg.define_asset_job(
    name="deep_research_sync_job",
    selection=[
        gdrive_deep_research_exports,
        deep_research_lakehouse,
        deep_research_chunks,
        deep_research_graph_edges,
    ],
    description="Full Google Drive -> DuckDB/DuckLake -> LanceDB v2 -> Graph & Plan Compiler run.",
)


def _compute_manifest_fingerprint(manifest_path: Path) -> str:
    if not manifest_path.is_file():
        return "missing"
    stat = manifest_path.stat()
    raw = f"{stat.st_mtime_ns}:{stat.st_size}".encode()
    return hashlib.sha256(raw).hexdigest()[:16]


@dg.sensor(
    asset_selection=[
        deep_research_lakehouse,
        deep_research_chunks,
        deep_research_graph_edges,
    ],
    minimum_interval_seconds=300,
    default_status=dg.DefaultSensorStatus.STOPPED,
    description=(
        "Watches `stedding/deep_research/gdrive_exports/.gdrive_manifest.json` mtime/size "
        "and triggers DuckDB -> LanceDB v2 -> Graph/Plan refresh on new exports."
    ),
)
def deep_research_manifest_sensor(context: SensorEvaluationContext) -> Any:
    manifest_path = DEFAULT_OUTPUT_DIR / MANIFEST_FILENAME
    fingerprint = _compute_manifest_fingerprint(manifest_path)
    if fingerprint == "missing":
        return dg.SkipReason(f"Manifest not found at {manifest_path}")

    prev = context.cursor or ""
    if fingerprint == prev:
        return dg.SkipReason("No change detected in .gdrive_manifest.json")

    context.update_cursor(fingerprint)
    return dg.RunRequest(
        run_key=f"deep_research_manifest_{fingerprint}",
        tags={
            "manifest_fingerprint": fingerprint,
            "manifest_path": str(manifest_path),
        },
    )


deep_research_daily_sync_schedule = dg.ScheduleDefinition(
    name="deep_research_daily_sync_schedule",
    job=deep_research_sync_job,
    cron_schedule="15 6 * * *",
    execution_timezone="Europe/Dublin",
    default_status=dg.DefaultScheduleStatus.STOPPED,
    description="Daily 06:15 Europe/Dublin Google Drive Deep Research sync -> lakehouse -> plans.",
)


__all__ = [
    "check_ni_100pct_claim_to_pdf_provenance",
    "check_ni_multi_party_fairness_balance",
    "check_ni_zero_private_vault_leak",
    "deep_research_budget_asset",
    "deep_research_chunks",
    "deep_research_daily_sync_schedule",
    "deep_research_graph_edges",
    "deep_research_iac_dispatch_job",
    "deep_research_lakehouse",
    "deep_research_manifest_sensor",
    "deep_research_quality_check",
    "deep_research_recursive_prompts",
    "deep_research_sync_job",
    "deep_research_trigger_sensor",
    "gdrive_deep_research_exports",
    "ni_deep_research_allowlist_bronze",
    "ni_deep_research_provenance_gold",
]
