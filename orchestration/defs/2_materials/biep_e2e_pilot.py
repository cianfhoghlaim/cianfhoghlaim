"""Canonical End-to-End BIEP Pilot Dagster Assets (L1 -> L2 -> Check -> L3).

Provides a fast, zero-egress, local-first Dagster asset chain that executes the
entire Domain 2 -> Domain 3 -> Domain 4 spine against the live local lakehouse:
1. `biep_pilot_l1_ie_ni_ingest`: Runs `ie_education_pipeline` & `ni_education_pipeline`
   smoke loads into `lake.cianfhoghlaim.{ie,ni}_{curriculum_cohorts,documents}`.
2. `biep_pilot_l2_extract_pdfs`: Extracts staged IE + NI PDFs into
   `lake.cianfhoghlaim.extracted_documents` via `LazyPDFFactory` + Gaelic fada check.
3. `biep_pilot_l2_fada_and_fidelity_check`: Real `@dg.asset_check` asserting non-empty
   extraction and Irish síneadh fada preservation.
4. `biep_pilot_l3_index_lancedb`: Chunks & embeds `lake.cianfhoghlaim.extracted_documents`
   into `data/lancedb/cianfhoghlaim_extracted_chunks` with BM25 FTS index.
"""
import dagster as dg


@dg.asset(
    name="biep_pilot_l1_ie_ni_ingest",
    group_name="1_ingestion_biep_pilot",
    compute_kind="dlt",
    description="L1 Pilot: Stage IE + NI local curriculum cohorts and PDF metadata into lake.cianfhoghlaim.",
)
def biep_pilot_l1_ie_ni_ingest(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    from dlt_sources.british_isles.education_pipelines import (
        ie_education_pipeline,
        ni_education_pipeline,
    )

    ie_res = ie_education_pipeline.run_smoke(limit=3)
    ni_res = ni_education_pipeline.run_smoke(limit=3)
    ie_load_id = str(ie_res.loads_ids[0]) if getattr(ie_res, "loads_ids", None) else ""
    ni_load_id = str(ni_res.loads_ids[0]) if getattr(ni_res, "loads_ids", None) else ""
    context.log.info(f"IE smoke load_id={ie_load_id} | NI smoke load_id={ni_load_id}")
    return dg.MaterializeResult(
        metadata={
            "ie_load_id": ie_load_id,
            "ni_load_id": ni_load_id,
            "ie_failed_jobs": bool(getattr(ie_res, "has_failed_jobs", False)),
            "ni_failed_jobs": bool(getattr(ni_res, "has_failed_jobs", False)),
            "dataset_name": "cianfhoghlaim",
            "layer": "1_ingestion",
        }
    )


@dg.asset(
    name="biep_pilot_l2_extract_pdfs",
    group_name="2_materials_biep_pilot",
    compute_kind="docling_baml",
    deps=[biep_pilot_l1_ie_ni_ingest],
    description="L2 Pilot: Extract staged IE + NI PDFs into lake.cianfhoghlaim.extracted_documents.",
)
def biep_pilot_l2_extract_pdfs(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    from meaisinfhoghlaim.document_factory.ducklake_extractor import (
        extract_documents_to_ducklake,
    )

    ie_summary = extract_documents_to_ducklake(iso_slug="ie", domain_schema="cianfhoghlaim", limit=2)
    ni_summary = extract_documents_to_ducklake(iso_slug="ni", domain_schema="cianfhoghlaim", limit=2)
    total_docs = ie_summary["extracted_count"] + ni_summary["extracted_count"]
    total_chars = ie_summary["total_chars"] + ni_summary["total_chars"]
    total_fadas = ie_summary["total_fadas"] + ni_summary["total_fadas"]
    context.log.info(
        f"Extracted {total_docs} PDFs ({total_chars} chars, {total_fadas} Gaelic fadas)"
    )
    return dg.MaterializeResult(
        metadata={
            "extracted_count": total_docs,
            "total_chars": total_chars,
            "total_fadas": total_fadas,
            "output_table": "lake.cianfhoghlaim.extracted_documents",
            "layer": "2_materials",
        }
    )


@dg.asset_check(
    asset=biep_pilot_l2_extract_pdfs,
    name="biep_pilot_l2_fada_and_fidelity_check",
    description="Verify lake.cianfhoghlaim.extracted_documents has >= 1 row, >= 500 avg chars, and preserved Gaelic fadas.",
)
def biep_pilot_l2_fada_and_fidelity_check(
    context: dg.AssetCheckExecutionContext,
) -> dg.AssetCheckResult:
    from cianfhoghlaim.dlt_common import lakehouse_connection

    with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as con:
        row = con.execute(
            """
            SELECT
                COUNT(*) AS cnt,
                COALESCE(SUM(char_count), 0) AS chars,
                COALESCE(SUM(fada_count), 0) AS fadas
            FROM lake.cianfhoghlaim.extracted_documents
            """
        ).fetchone()
    row_count, total_chars, total_fadas = int(row[0]), int(row[1]), int(row[2])
    avg_chars = (total_chars / row_count) if row_count else 0.0
    passed = row_count >= 1 and avg_chars >= 500.0 and total_fadas > 0
    return dg.AssetCheckResult(
        passed=passed,
        metadata={
            "row_count": row_count,
            "total_chars": total_chars,
            "avg_chars": round(avg_chars, 1),
            "total_fadas": total_fadas,
        },
    )


@dg.asset(
    name="biep_pilot_l3_index_lancedb",
    group_name="3_model_lifecycle_biep_pilot",
    compute_kind="lancedb",
    deps=[biep_pilot_l2_extract_pdfs],
    description="L3 Pilot: Embed lake.cianfhoghlaim.extracted_documents into data/lancedb/cianfhoghlaim_extracted_chunks with BM25 FTS.",
)
def biep_pilot_l3_index_lancedb(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    from cocoindex_flows.corpus.ducklake_extracted_indexer import (
        index_extracted_documents_to_lancedb,
    )

    stats = index_extracted_documents_to_lancedb(
        domain_schema="cianfhoghlaim",
        lance_table="cianfhoghlaim_extracted_chunks",
    )
    context.log.info(f"Indexed {stats['chunks_indexed']} chunks into {stats['lance_table']}")
    return dg.MaterializeResult(
        metadata={
            "docs_read": stats.get("docs_read", 0),
            "chunks_indexed": stats.get("chunks_indexed", 0),
            "vector_dims": stats.get("vector_dims", 0),
            "embedder_loaded": str(stats.get("embedder_loaded", "")),
            "lance_table": stats.get("lance_table", "cianfhoghlaim_extracted_chunks"),
            "layer": "3_model_lifecycle",
        }
    )
