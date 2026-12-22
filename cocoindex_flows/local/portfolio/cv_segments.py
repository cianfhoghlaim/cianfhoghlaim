"""CV and Teaching Text Segments Flow — CocoIndex 1.4 App."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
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
    coco,
    coco_lancedb,
    shared_lifespan,
)
from ..._shared.cocoindex_query_api import hybrid_search_lance_table
from ..._shared.ducklake_source import read_ducklake_rows

logger = structlog.get_logger(__name__)

DUCKDB_PATH = os.environ.get("DUCKDB_PATH", "")
LANCEDB_TABLE = "croilar_cv"
SEARCH_INDEX_PATH = os.environ.get("SEARCH_INDEX_PATH", "./stedding/lakehouse/cv_search_index.json")


def detect_language(text: str) -> str:
    """Detect whether text is primarily English ('en') or Irish ('ga')."""
    ga_markers = ("agus", "bhí", "tá", "chun", "sna", "leis", "ar an", "don")
    text_lower = text.lower()
    ga_count = sum(1 for marker in ga_markers if marker in text_lower)
    return "ga" if ga_count >= 3 else "en"


def _split_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    if not text:
        return []
    step = max(1, chunk_size - overlap)
    return [text[i : i + chunk_size] for i in range(0, len(text), step)]


def _read_cv_rows() -> list[dict[str, Any]]:
    db_path = DUCKDB_PATH if DUCKDB_PATH else None
    rows = read_ducklake_rows(
        ("cv_data.cv_raw", "cianfhoghlaim.portfolio.cv_raw"),
        db_path=db_path,
        where_sql="extracted_text IS NOT NULL AND extracted_text != ''",
    )
    return [
        {
            "filepath": str(r.get("filepath", "")),
            "category": str(r.get("category", "")),
            "filename": str(r.get("filename", "")),
            "extracted_text": str(r.get("extracted_text", "")),
        }
        for r in rows
    ]


@dataclass
class CVSegmentRow:
    """One embedded CV text segment."""

    __coco_memo_type_id__ = "cianfhoghlaim.portfolio.CVSegmentRow/v1"

    id: str
    filepath: str
    category: str
    filename: str
    segment_text: str
    lang: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_cv_record(row: dict[str, Any], table: Any) -> int:
        text = str(row.get("extracted_text", ""))
        if not text:
            return 0
        lang = detect_language(text)
        filepath = str(row.get("filepath", ""))
        category = str(row.get("category", ""))
        filename = str(row.get("filename", ""))
        embedder = coco.use_context(EMBEDDER)
        segments = _split_text(text)
        for idx, segment in enumerate(segments):
            seg_id = hashlib.sha256(f"{filepath}:{idx}:{segment[:64]}".encode()).hexdigest()
            vector = await embedder.embed(segment, prompt_name="Document")
            table.declare_row(
                row=CVSegmentRow(
                    id=seg_id,
                    filepath=filepath,
                    category=category,
                    filename=filename,
                    segment_text=segment,
                    lang=lang,
                    embedding=vector,
                )
            )
        return len(segments)

    @coco.fn
    async def app_main() -> None:
        target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE,
            table_schema=await coco_lancedb.TableSchema.from_class(
                CVSegmentRow,
                primary_key=["id"],
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="segment_text")
        for row in _read_cv_rows():
            await process_cv_record(row, target)

    app = coco.App(
        coco.AppConfig(name="CVEmbedding"),
        app_main,
    )
    cv_embedding_app = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    cv_embedding_app = None  # type: ignore[assignment]


async def search_cv(
    query: str,
    lang: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Search the CV text index via canonical hybrid vector + BM25 RRF search."""
    where = f"lang = '{lang}'" if lang else None
    hits = [
        r
        for r in hybrid_search_lance_table(LANCEDB_TABLE, query, top_k=limit, where=where)
        if "error" not in r
    ]
    results = [
        {
            "filepath": r.get("filepath", ""),
            "category": r.get("category", ""),
            "segment_text": r.get("segment_text", r.get("text", "")),
            "lang": r.get("lang", "en"),
            "score": float(r.get("score", 0.0)),
        }
        for r in hits
    ]
    index_path = Path(SEARCH_INDEX_PATH)
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(
        json.dumps(
            {
                "query": query,
                "lang_filter": lang,
                "result_count": len(results),
                "results": results,
            },
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )
    return results


CVChunk = CVSegmentRow
CVSegmentChunk = CVSegmentRow

__all__ = [
    "COCOINDEX_AVAILABLE",
    "DUCKDB_PATH",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "LANCEDB_URI",
    "SEARCH_INDEX_PATH",
    "CVChunk",
    "CVSegmentChunk",
    "CVSegmentRow",
    "app",
    "cv_embedding_app",
    "detect_language",
    "search_cv",
    "shared_lifespan",
]
