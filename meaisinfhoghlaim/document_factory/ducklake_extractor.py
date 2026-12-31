"""Canonical Domain 2 -> Domain 3 DuckLake PDF & Pydantic v2 Extraction Bridge.

Reads staged document rows from `lake.<domain_schema>.<iso>_documents` (or any
explicit PDF paths), converts PDFs to structured Markdown via `LazyPDFFactory`
(with automatic converter fallback across `docling`, `marker`, `pymupdf4llm`),
optionally executes a typed `structured_client` extraction function with `ExtractionCollector`
telemetry + host-aware `build_structured_client_registry()`, computes Gaelic síneadh fada
preservation counts, and persists results into `lake.<domain_schema>.extracted_documents`.

Consumed directly by:
- **Domain 4 (`cocoindex_flows`)**: embeds `extracted_documents.markdown_text` into LanceDB
- **Domain 5 (`orchestration/components/layer2_materials.py`)**: powers real Dagster L2
  materializations and `@asset_check` quality gates (`row_count`, `irish_fada`, `structured_fidelity`)
"""
from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import logging
from contextlib import suppress
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from cianfhoghlaim.dlt_common import lakehouse_connection
from cianfhoghlaim.structured_output import (
    EXTRACTORS,
    ExtractionCollector,
    StructuredClientRegistry,
)
from observability.run_lineage import RunLineageRecorder

from .base import DocumentSource
from .pdf_factory import LazyPDFFactory

logger = logging.getLogger(__name__)

_GAELIC_FADA_CHARS = frozenset("áéíóúÁÉÍÓÚ")


def count_gaelic_fadas(text: str) -> int:
    """Count Irish/Gaelic síneadh fada vowels preserved in extracted text."""
    return sum(1 for ch in text if ch in _GAELIC_FADA_CHARS)


def _invoke_structured_function(
    structured_function: str | None,
    markdown_text: str,
    *,
    source_path: str | Path | None = None,
    subject: str | None = None,
) -> tuple[str, str, dict[str, Any]]:
    """Invoke a named Pydantic v2 function with `Collector` + `ClientRegistry`, degrading cleanly if keys are offline."""
    if not structured_function:
        return ("skipped", "{}", {})
    fn_name = structured_function.removeprefix("b.").strip()
    try:
        from schemas_src import extractors as _  # noqa: F401 — ensure registration

        fn = EXTRACTORS.get(fn_name)
        if fn is None:
            return (f"missing_fn:{fn_name}", "{}", {})

        collector = ExtractionCollector(name=f"ducklake_{fn_name}")
        client_registry = StructuredClientRegistry(source_path=str(source_path) if source_path else None)
        structured_opts: dict[str, Any] = {
            "collector": collector,
            "client_registry": client_registry,
        }

        sig = inspect.signature(fn)
        kwargs: dict[str, Any] = {}
        for idx, (param_name, param) in enumerate(sig.parameters.items()):
            if idx == 0 or any(
                tok in param_name.lower()
                for tok in ("text", "content", "markdown", "input", "doc", "raw")
            ):
                kwargs[param_name] = markdown_text[:12000]
            elif "subject" in param_name.lower() and subject and param.default is inspect.Parameter.empty:
                kwargs[param_name] = subject

        result = fn(structured_options=structured_opts, **kwargs)
        payload = (
            result.model_dump_json()
            if hasattr(result, "model_dump_json")
            else json.dumps(result, default=str)
        )
        usage_meta: dict[str, Any] = {}
        last_log = getattr(collector, "last", None)
        if last_log is not None and getattr(last_log, "usage", None) is not None:
            usage_meta = {
                "input_tokens": getattr(last_log.usage, "input_tokens", None),
                "output_tokens": getattr(last_log.usage, "output_tokens", None),
            }
        return ("ok", payload, usage_meta)
    except Exception as exc:
        logger.info("Pydantic v2 call %s degraded to markdown-only (%s)", fn_name, str(exc)[:140])
        return (f"degraded:{type(exc).__name__}", "{}", {})


async def extract_documents_to_ducklake_async(
    *,
    iso_slug: str = "ie",
    domain_schema: str = "cianfhoghlaim",
    output_table: str = "extracted_documents",
    document_source: DocumentSource = DocumentSource.NCCA,
    converter_name: str | None = "pymupdf4llm",
    structured_function: str | None = None,
    subject: str | None = None,
    limit: int = 5,
    lineage_db_path: Path | str | None = None,
) -> dict[str, Any]:
    """Read staged `<iso_slug>_documents` from DuckLake, extract Markdown (+ optional Pydantic v2), and upsert into DuckLake."""
    source_table = f"{iso_slug}_documents"
    with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=True) as con:
        staged_rows = con.execute(
            f"""
            SELECT document_id, jurisdiction, iso_slug, filename, file_ext, local_path, s3_uri
            FROM lake.{domain_schema}.{source_table}
            WHERE file_ext IN ('pdf', 'md', 'json')
            LIMIT ?
            """,
            [limit],
        ).fetchall()

    factory = LazyPDFFactory()
    recorder = RunLineageRecorder(
        db_path=Path(lineage_db_path) if lineage_db_path is not None else None
    )
    extracted_rows: list[dict[str, Any]] = []

    for doc_id, jurisdiction, slug, filename, file_ext, local_path, s3_uri in staged_rows:
        path = Path(local_path)
        if not path.exists():
            continue
        source_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
        if file_ext == "pdf":
            res = await factory.extract(
                path,
                converter_name=converter_name,
                document_source=document_source,
            )
            if not res.success or not (res.content_text or "").strip():
                # Retry automatic multi-converter fallback if explicit converter failed
                res = await factory.extract(path, converter_name=None, document_source=document_source)
            md_text = res.content_text or ""
            used_conv = res.extractor_used or converter_name or "unknown"
            duration_ms = float(res.extraction_duration_ms or 0.0)
        else:
            md_text = path.read_text(encoding="utf-8", errors="ignore")
            used_conv = "raw_text"
            duration_ms = 0.0

        if not md_text.strip():
            continue

        structured_status, structured_json, usage_meta = _invoke_structured_function(
            structured_function,
            md_text,
            source_path=path,
            subject=subject,
        )
        extracted_rows.append(
            {
                "document_id": str(doc_id),
                "jurisdiction": str(jurisdiction),
                "iso_slug": str(slug),
                "subject": subject or "",
                "filename": str(filename),
                "local_path": str(local_path),
                "s3_uri": str(s3_uri),
                "converter_used": used_conv,
                "extraction_duration_ms": round(duration_ms, 2),
                "char_count": len(md_text),
                "fada_count": count_gaelic_fadas(md_text),
                "markdown_text": md_text,
                "structured_function": structured_function or "",
                "structured_status": structured_status,
                "structured_json": structured_json,
                "token_usage_json": json.dumps(usage_meta),
                "extracted_at": datetime.now(UTC).isoformat(),
            }
        )
        with suppress(Exception):
            recorder.record_file_processing(
                pipeline_stage="ducklake_extractor",
                source_path=str(path),
                source_sha256=source_sha256,
                status="degraded" if structured_status.startswith("degraded:") else "completed",
                jurisdiction=str(jurisdiction),
                subject_slug=subject or None,
                converter_or_structured_fn=structured_function or used_conv,
                duration_ms=round(duration_ms, 2),
                input_tokens=int(usage_meta.get("input_tokens") or 0),
                output_tokens=int(usage_meta.get("output_tokens") or 0),
                output_table=f"lake.{domain_schema}.{output_table}",
                rows_emitted=1,
            )

    if extracted_rows:
        import pandas as pd

        with lakehouse_connection(attach_lance=False, attach_lake=True, read_only=False) as con:
            con.execute(f"CREATE SCHEMA IF NOT EXISTS lake.{domain_schema};")
            con.execute(
                f"""
                CREATE TABLE IF NOT EXISTS lake.{domain_schema}.{output_table} (
                    document_id VARCHAR,
                    jurisdiction VARCHAR,
                    iso_slug VARCHAR,
                    subject VARCHAR,
                    filename VARCHAR,
                    local_path VARCHAR,
                    s3_uri VARCHAR,
                    converter_used VARCHAR,
                    extraction_duration_ms DOUBLE,
                    char_count BIGINT,
                    fada_count BIGINT,
                    markdown_text VARCHAR,
                    structured_function VARCHAR,
                    structured_status VARCHAR,
                    structured_json VARCHAR,
                    token_usage_json VARCHAR,
                    extracted_at VARCHAR
                );
                """
            )
            doc_ids = [r["document_id"] for r in extracted_rows]
            placeholders = ", ".join(["?"] * len(doc_ids))
            con.execute(
                f"DELETE FROM lake.{domain_schema}.{output_table} WHERE document_id IN ({placeholders});",
                doc_ids,
            )
            df = pd.DataFrame(extracted_rows)
            con.register("extracted_df", df)
            con.execute(f"INSERT INTO lake.{domain_schema}.{output_table} SELECT * FROM extracted_df;")

    return {
        "staged_found": len(staged_rows),
        "extracted_count": len(extracted_rows),
        "total_chars": sum(r["char_count"] for r in extracted_rows),
        "total_fadas": sum(r["fada_count"] for r in extracted_rows),
        "output_table": f"lake.{domain_schema}.{output_table}",
        "structured_statuses": [r["structured_status"] for r in extracted_rows],
    }


def extract_documents_to_ducklake(**kwargs: Any) -> dict[str, Any]:
    """Synchronous wrapper for `extract_documents_to_ducklake_async` (used by Dagster L2 assets)."""
    return asyncio.run(extract_documents_to_ducklake_async(**kwargs))


__all__ = [
    "count_gaelic_fadas",
    "extract_documents_to_ducklake",
    "extract_documents_to_ducklake_async",
]
