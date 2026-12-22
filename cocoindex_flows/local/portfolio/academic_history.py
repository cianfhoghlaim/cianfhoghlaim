"""Academic History CocoIndex 1.4 App — embeds 7 DuckLake academic-history tables into LanceDB."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from ..._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    shared_lifespan,
)
from ..._shared.cocoindex_query_api import async_hybrid_search_lance_table
from ..._shared.ducklake_source import read_ducklake_rows

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]

LANCEDB_TABLE = "cianfhoghlaim_academic_history"

ACADEMIC_HISTORY_DUCKLAKE_TABLES: dict[str, str] = {
    "coursework": "cianfhoghlaim.education.ie.uog_math_coursework",
    "formulas": "cianfhoghlaim.education.ie.uog_formula_records",
    "theorems": "cianfhoghlaim.education.ie.uog_theorem_records",
    "stats": "cianfhoghlaim.education.ie.uog_statistical_procedure_records",
    "numerical": "cianfhoghlaim.education.ie.uog_numerical_method_records",
    "nonlinear": "cianfhoghlaim.education.ie.uog_nonlinear_system_records",
    "findings": "cianfhoghlaim_academic_history.validation_findings",
}


@dataclass
class AcademicHistoryChunk:
    """One embedded row in the `cianfhoghlaim_academic_history` LanceDB table."""

    __coco_memo_type_id__ = "cianfhoghlaim.portfolio.AcademicHistoryChunk/v1"

    id: str
    source_table: str
    source_id: str
    module_code: str
    document_kind: str
    language: str
    embedded_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


def _row_to_embedded_text(source_table: str, row: dict[str, Any]) -> str:
    if source_table == "coursework":
        return " ".join(
            filter(
                None,
                [
                    str(row.get("module_code", "")),
                    str(row.get("module_title", "")),
                    " ".join(row.get("key_topics", []) or []),
                    " ".join(row.get("topic_areas", []) or []),
                    str(row.get("document_kind", "")),
                ],
            )
        ).strip()
    if source_table == "formulas":
        return " ".join(
            filter(
                None,
                [
                    str(row.get("name_en", "")),
                    str(row.get("latex", "")),
                    " ".join(row.get("applies_to_methods", []) or []),
                    str(row.get("module_code", "")),
                ],
            )
        ).strip()
    if source_table == "theorems":
        return " ".join(
            filter(
                None,
                [
                    str(row.get("name_en", "")),
                    str(row.get("statement_en", "")),
                    str(row.get("module_code", "")),
                ],
            )
        ).strip()
    if source_table in {"stats", "numerical", "nonlinear"}:
        return " ".join(
            filter(
                None,
                [
                    str(row.get("procedure", ""))
                    or str(row.get("method", ""))
                    or str(row.get("kind", "")),
                    str(row.get("system_string", "")) or "",
                    str(row.get("module_code", "")),
                ],
            )
        ).strip()
    if source_table == "findings":
        return " ".join(
            filter(
                None,
                [
                    str(row.get("code", "")),
                    str(row.get("message", "")),
                    str(row.get("target", "")) or "",
                ],
            )
        ).strip()
    return " ".join(str(v) for v in row.values() if v is not None)[:1024]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_academic_history_chunk(
        row: dict[str, Any],
        source_table: str,
        id_gen: IdGenerator,  # type: ignore[valid-type]
        table: Any,
    ) -> None:
        embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]
        embedded_text = _row_to_embedded_text(source_table, row)
        if not embedded_text.strip():
            return
        embedding = await embedder.embed(embedded_text, prompt_name="Document")
        chunk_id = await id_gen.next_id(f"{source_table}::{embedded_text}")
        table.declare_row(
            row=AcademicHistoryChunk(
                id=str(chunk_id),
                source_table=source_table,
                source_id=str(
                    row.get("file_hash") or row.get("formula_id") or row.get("id") or chunk_id
                ),
                module_code=str(row.get("module_code", "")),
                document_kind=str(row.get("document_kind") or row.get("kind") or source_table),
                language=str(row.get("language", "en") or "en"),
                embedded_text=embedded_text,
                embedding=embedding,
            )
        )

    @coco.fn
    async def academic_history_flow_app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                AcademicHistoryChunk,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="embedded_text")

        id_gen = IdGenerator()
        for source_table, ducklake in ACADEMIC_HISTORY_DUCKLAKE_TABLES.items():
            rows = read_ducklake_rows(ducklake)
            for i in range(0, len(rows), 100):
                batch = rows[i : i + 100]
                await coco.map(
                    process_academic_history_chunk,
                    batch,
                    source_table,
                    id_gen,
                    target_table,
                )

    AcademicHistoryFlow = coco.App(
        coco.AppConfig(name="AcademicHistoryFlow"),
        academic_history_flow_app_main,
    )
    app = AcademicHistoryFlow
else:
    AcademicHistoryFlow = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]


async def search_academic_history(query: str, *, limit: int = 10) -> list[dict[str, Any]]:
    """Search `cianfhoghlaim_academic_history` via hybrid vector + BM25 RRF."""
    return await async_hybrid_search_lance_table(LANCEDB_TABLE, query, top_k=limit)


__all__ = [
    "ACADEMIC_HISTORY_DUCKLAKE_TABLES",
    "COCOINDEX_AVAILABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "LANCEDB_URI",
    "AcademicHistoryChunk",
    "AcademicHistoryFlow",
    "app",
    "search_academic_history",
    "shared_lifespan",
]
