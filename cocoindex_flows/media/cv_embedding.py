"""CV and Teaching Text Embedding Flow — CocoIndex v1 App.

Reads extracted CV text from DuckDB, splits into segments, embeds via the
shared ``EMBEDDER`` (``google/embeddinggemma-2``), and writes to LanceDB
(``croilar_cv``) with hybrid vector + FTS indices.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import (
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

logger = structlog.get_logger(__name__)

DUCKDB_PATH = os.environ.get("DUCKDB_PATH", "./croilar.duckdb")
LANCEDB_TABLE = "croilar_cv"
SEARCH_INDEX_PATH = os.environ.get("SEARCH_INDEX_PATH", "./croilar/cv/search_index.json")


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
    try:
        import duckdb  # type: ignore[import-not-found]
    except ImportError:
        return []
    if not os.path.exists(DUCKDB_PATH):
        return []
    try:
        con = duckdb.connect(DUCKDB_PATH, read_only=True)
        rows = con.execute(
            """
            SELECT filepath, category, filename, extracted_text
            FROM cv_data.cv_raw
            WHERE extracted_text IS NOT NULL AND extracted_text != ''
            """
        ).fetchall()
        return [
            {
                "filepath": r[0],
                "category": r[1],
                "filename": r[2],
                "extracted_text": r[3],
            }
            for r in rows
        ]
    except Exception as exc:
        logger.warning("cv_duckdb_read_failed", error=str(exc))
        return []


@dataclass
class CVSegmentRow:
    """One embedded CV text segment."""

    id: str
    filepath: str
    category: str
    filename: str
    segment_text: str
    lang: str
    embedding: Annotated[NDArray, EMBEDDER]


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
                CVSegmentRow, primary_key=["id"]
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
    """Search the CV text index by natural language query."""
    import lancedb

    db = await lancedb.connect_async(os.environ.get("LANCEDB_URI", LANCEDB_URI))
    table = await db.open_table(LANCEDB_TABLE)

    if EMBED_MODEL == "google/embeddinggemma-2":
        from cocoindex_flows._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

        query_embedding = EmbeddingGemma2Embedder(
            EmbedderConfig(model_id=EMBED_MODEL, dims=EMBED_DIM)
        ).embed(query, role="query")
    else:
        from sentence_transformers import SentenceTransformer

        query_embedding = SentenceTransformer(EMBED_MODEL).encode(
            query, normalize_embeddings=True
        ).tolist()

    search = await table.search(query_embedding, vector_column_name="embedding")
    if lang:
        search = search.where(f"lang = '{lang}'")
    search_results = await search.limit(limit).to_list()

    results = [
        {
            "filepath": r["filepath"],
            "category": r["category"],
            "segment_text": r["segment_text"],
            "lang": r.get("lang", "en"),
            "score": 1.0 - r.get("_distance", 0.0),
        }
        for r in search_results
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


__all__ = [
    "COCOINDEX_AVAILABLE",
    "DUCKDB_PATH",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "SEARCH_INDEX_PATH",
    "CVSegmentRow",
    "app",
    "cv_embedding_app",
    "detect_language",
    "search_cv",
    "shared_lifespan",
]
