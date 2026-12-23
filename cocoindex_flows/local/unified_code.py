"""Unified and Code Embedding CocoIndex 1.4 Apps (`corpus.unified_embedding`).

Provides two R1-R4 conformant CocoIndex 1.4 Apps sharing `_shared._lifespan`:
  - `UnifiedEmbedding` (`unified_app`) -> `unified_embeddings` LanceDB table (vector + BM25 FTS)
  - `CodeEmbedding` (`code_app`) -> `code_embeddings` LanceDB table (vector + BM25 FTS)
"""

from __future__ import annotations

import asyncio
import datetime
import hashlib
import os
import pathlib
import re
from dataclasses import dataclass
from typing import Annotated, Any, ClassVar

import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from .._shared._lifespan import (
    EMBED_DIM as _SHARED_EMBED_DIM,
)
from .._shared._lifespan import (
    EMBED_MODEL as _SHARED_EMBED_MODEL,
)
from .._shared._lifespan import (
    LANCEDB_URI as _SHARED_LANCEDB_URI,
)
from .._shared.cocoindex_query_api import async_hybrid_search_lance_table
from .._shared.ducklake_source import read_ducklake_rows, resolve_stedding_dir
from .._shared.live import COMMON_EXCLUDES, live_walk

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco
    from cocoindex.connectors import lancedb
    from cocoindex.ops.text import RecursiveSplitter, detect_code_language
    from cocoindex.resources.file import FileLike, PatternFilePathMatcher
except ImportError:  # pragma: no cover
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    detect_code_language = None  # type: ignore[assignment]
    FileLike = Any  # type: ignore[assignment,misc]
    PatternFilePathMatcher = None  # type: ignore[assignment]

LANCEDB_URI = os.getenv("LANCEDB_URI", _SHARED_LANCEDB_URI)
EMBED_MODEL = (
    os.getenv("CIANFHOGHLAIM_EMBED_MODEL")
    or os.getenv("UNIFIED_EMBED_MODEL")
    or _SHARED_EMBED_MODEL
)
EMBED_DIM = int(os.getenv("CIANFHOGHLAIM_EMBED_DIM", str(_SHARED_EMBED_DIM)))
REFRESH_INTERVAL = datetime.timedelta(seconds=int(os.getenv("UNIFIED_REFRESH_SECS", "3600")))
LANCEDB_UNIFIED_TABLE = "unified_embeddings"
LANCEDB_CODE_TABLE = "code_embeddings"
TOP_K = 10

DEFAULT_DUCKDB_CONNECTION = os.getenv(
    "UNIFIED_DUCKDB_CONNECTION",
    str(resolve_stedding_dir() / "lakehouse" / "local_lake.duckdb"),
)
DEFAULT_DUCKDB_QUERY = os.getenv(
    "UNIFIED_DUCKDB_QUERY",
    """
    SELECT
        document_id AS id,
        source_url AS url,
        title,
        markdown_text AS content,
        document_type AS source_type,
        jurisdiction AS protocol,
        source_url AS file_path,
        content_sha256 AS content_hash
    FROM cianfhoghlaim.extracted_documents
    WHERE markdown_text IS NOT NULL
    """,
)

DEFAULT_CODE_ROOT = pathlib.Path(
    os.getenv(
        "UNIFIED_CODE_ROOT",
        str(pathlib.Path(__file__).resolve().parents[2]),
    )
)

MIN_BATCH_SIZE = 100
MAX_BATCH_SIZE = 512
HNSW_DROP_THRESHOLD = 50


class DocumentSourceType:
    """Source type constants."""

    PROTOCOL_DOCS = "protocol_docs"
    USER_URL = "user_url"
    GITHUB = "github"
    LOCAL = "local"


def get_content_hash(text: str) -> str:
    """Generate 16-hex content hash for deduplication."""
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def classify_content(text: str, file_ext: str | None = None) -> str:
    """Classify content as `code` or `documentation`."""
    code_extensions = {".py", ".ts", ".tsx", ".js", ".jsx", ".rs", ".go", ".sol", ".vy"}
    if file_ext and file_ext.lower() in code_extensions:
        return "code"
    code_indicators = (
        "def ",
        "class ",
        "function ",
        "const ",
        "let ",
        "var ",
        "import ",
        "from ",
        "require(",
        "export ",
        "fn ",
        "impl ",
        "struct ",
        "trait ",
        "func ",
        "type ",
        "interface ",
        "contract ",
        "pragma solidity",
    )
    if any(indicator in text[:1000] for indicator in code_indicators):
        return "code"
    return "documentation"


@dataclass
class UnifiedDocumentRow:
    """One chunk of an embedded document from DuckLake or local corpus."""

    __coco_memo_type_id__ = "cianfhoghlaim.corpus.UnifiedDocumentRow/v1"

    id: str
    document_id: str
    url: str
    title: str
    source_type: str
    protocol: str
    file_path: str
    content_type: str
    chunk_hash: str
    chunk_index: int
    text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]

    __emd5_fields__: ClassVar[tuple[str, ...]] = ("text",)


@dataclass
class CodeChunkRow:
    """One chunk of a local source-code file."""

    __coco_memo_type_id__ = "cianfhoghlaim.corpus.CodeChunkRow/v1"

    id: str
    filename: str
    language: str
    chunk_type: str
    chunk_name: str
    start_line: int
    end_line: int
    source_type: str
    text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]

    __emd5_fields__: ClassVar[tuple[str, ...]] = ("text",)


def _read_duckdb_rows(connection_string: str, query: str) -> list[dict[str, Any]]:
    """Read rows from DuckDB/DuckLake with fallback to canonical `read_ducklake_rows`."""
    cleaned_path = connection_string.removeprefix("duckdb:")
    try:
        import duckdb

        if pathlib.Path(cleaned_path).exists():
            conn = duckdb.connect(cleaned_path, read_only=True)
            try:
                rel = conn.execute(query)
                cols = [d[0] for d in rel.description] if rel.description else []
                return [dict(zip(cols, row, strict=False)) for row in rel.fetchall()]
            finally:
                conn.close()
    except Exception as exc:
        logger.debug("unified_duckdb_direct_query_fallback", error=str(exc))

    fallback_rows = read_ducklake_rows(
        (
            "cianfhoghlaim.extracted_documents",
            "cianfhoghlaim.ie_documents",
        )
    )
    normalized: list[dict[str, Any]] = []
    for idx, row in enumerate(fallback_rows):
        normalized.append(
            {
                "id": row.get("document_id") or row.get("id") or str(idx),
                "url": row.get("source_url") or row.get("url") or "",
                "title": row.get("title") or "",
                "content": row.get("markdown_text") or row.get("content_text") or row.get("text") or "",
                "source_type": row.get("document_type") or row.get("source_type") or "ducklake",
                "protocol": row.get("jurisdiction") or row.get("protocol") or "cianfhoghlaim",
                "file_path": row.get("file_path") or row.get("source_url") or "",
            }
        )
    return normalized


def _chunk_markdown(text: str, chunk_size: int, chunk_overlap: int) -> list[str]:
    """Chunk markdown using CocoIndex `RecursiveSplitter` with paragraph fallback."""
    if COCOINDEX_AVAILABLE and RecursiveSplitter is not None:
        try:
            splitter = RecursiveSplitter()
            return [
                c.text
                for c in splitter.split(
                    text,
                    chunk_size=chunk_size,
                    chunk_overlap=chunk_overlap,
                    language="markdown",
                )
            ]
        except Exception:
            pass
    paras = re.split(r"\n\s*\n", text)
    out: list[str] = []
    buf = ""
    for para in paras:
        if len(buf) + len(para) + 2 > chunk_size and buf:
            out.append(buf)
            tail = buf[-chunk_overlap:] if chunk_overlap > 0 else ""
            buf = tail + "\n\n" + para
        else:
            buf = (buf + "\n\n" + para).strip() if buf else para
    if buf:
        out.append(buf)
    return out


def _make_unified_app() -> Any:
    """Construct the `UnifiedEmbedding` CocoIndex 1.4 App."""
    if not COCOINDEX_AVAILABLE or coco is None:
        return None

    @coco.fn(memo=True)
    async def process_unified_doc(
        raw: dict[str, Any],
        chunk_size: int,
        chunk_overlap: int,
        target_table: lancedb.TableTarget[UnifiedDocumentRow],
    ) -> None:
        text = str(raw.get("content", "") or "")
        if not text.strip():
            return
        file_path = str(raw.get("file_path", "") or "")
        file_ext = pathlib.Path(file_path).suffix if file_path else None
        content_type = classify_content(text, file_ext)
        chunks = [c for c in _chunk_markdown(text, chunk_size, chunk_overlap) if c.strip()]
        if not chunks:
            return
        embedder = coco.use_context(EMBEDDER)
        vecs = await asyncio.gather(
            *(embedder.embed(chunk_text, prompt_name="Document") for chunk_text in chunks)
        )
        doc_id = str(raw.get("id", "?"))
        for idx, (chunk_text, vec) in enumerate(zip(chunks, vecs, strict=True)):
            chunk_hash = get_content_hash(chunk_text)
            row_id = f"unified:{doc_id}:{idx}:{chunk_hash}"
            target_table.declare_row(
                row=UnifiedDocumentRow(
                    id=row_id,
                    document_id=doc_id,
                    url=str(raw.get("url", "") or ""),
                    title=str(raw.get("title", "") or ""),
                    source_type=str(raw.get("source_type", "") or ""),
                    protocol=str(raw.get("protocol", "") or ""),
                    file_path=file_path,
                    content_type=content_type,
                    chunk_hash=chunk_hash,
                    chunk_index=idx,
                    text=chunk_text,
                    embedding=vec,
                ),
            )

    @coco.fn
    async def unified_app_main(
        connection_string: str,
        query: str,
        chunk_size: int = 800,
        chunk_overlap: int = 150,
    ) -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_UNIFIED_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                UnifiedDocumentRow, primary_key=["id"]
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        raw_rows = await asyncio.to_thread(_read_duckdb_rows, connection_string, query)
        for raw in raw_rows:
            await process_unified_doc(raw, chunk_size, chunk_overlap, target_table)

    return coco.App(
        coco.AppConfig(name="UnifiedEmbedding"),
        unified_app_main,
        connection_string=DEFAULT_DUCKDB_CONNECTION,
        query=DEFAULT_DUCKDB_QUERY,
    )


def _make_code_app() -> Any:
    """Construct the `CodeEmbedding` CocoIndex 1.4 App."""
    if not COCOINDEX_AVAILABLE or coco is None:
        return None

    @coco.fn(memo=True)
    async def process_code_file(
        file: FileLike,
        table: lancedb.TableTarget[CodeChunkRow],
    ) -> None:
        text = await file.read_text()
        if not text or not text.strip():
            return
        file_path = str(file.file_path)
        lang = detect_code_language(file_path)
        if lang is None:
            return
        chunks = RecursiveSplitter().split(
            text, chunk_size=1000, chunk_overlap=200, language=lang
        )
        if not chunks:
            return
        embedder = coco.use_context(EMBEDDER)
        chunk_texts = [c.text if hasattr(c, "text") else str(c) for c in chunks]
        vecs = await asyncio.gather(
            *(embedder.embed(t, prompt_name="Document") for t in chunk_texts)
        )
        for idx, (chunk, chunk_text, vec) in enumerate(
            zip(chunks, chunk_texts, vecs, strict=True)
        ):
            table.declare_row(
                row=CodeChunkRow(
                    id=f"code:{file_path}:{idx}",
                    filename=file_path,
                    language=lang,
                    chunk_type="block",
                    chunk_name="",
                    start_line=getattr(chunk, "start", idx),
                    end_line=getattr(chunk, "end", idx + 1),
                    source_type="local",
                    text=chunk_text,
                    embedding=vec,
                ),
            )

    @coco.fn
    async def code_app_main(code_root: pathlib.Path) -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_CODE_TABLE,
            table_schema=await lancedb.TableSchema.from_class(CodeChunkRow, primary_key=["id"]),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")
        if not code_root.exists():
            return
        files = live_walk(
            code_root,
            path_matcher=PatternFilePathMatcher(
                included_patterns=[
                    "**/*.py",
                    "**/*.ts",
                    "**/*.tsx",
                    "**/*.js",
                    "**/*.jsx",
                    "**/*.rs",
                    "**/*.go",
                    "**/*.sol",
                ],
                excluded_patterns=list(COMMON_EXCLUDES),
            ),
            rescan_interval=REFRESH_INTERVAL,
        )
        await coco.mount_each(process_code_file, files.items(), target_table)

    return coco.App(
        coco.AppConfig(name="CodeEmbedding"),
        code_app_main,
        code_root=DEFAULT_CODE_ROOT,
    )


unified_app = _make_unified_app()
code_app = _make_code_app()
app = unified_app


async def unified_search(
    query: str,
    source_types: list[str] | None = None,
    protocol: str | None = None,
    limit: int = TOP_K,
    similarity_threshold: float = 0.0,
) -> list[dict[str, Any]]:
    """Hybrid RRF vector + BM25 search across `unified_embeddings`."""
    conditions: list[str] = []
    if source_types:
        types_str = ", ".join(f"'{t}'" for t in source_types)
        conditions.append(f"source_type IN ({types_str})")
    if protocol:
        conditions.append(f"protocol = '{protocol}'")
    where = " AND ".join(conditions) if conditions else None
    rows = await async_hybrid_search_lance_table(
        LANCEDB_UNIFIED_TABLE,
        query,
        limit=limit,
        text_column="text",
        where=where,
    )
    return [r for r in rows if float(r.get("_score", 1.0)) >= similarity_threshold]


async def code_search(
    query: str,
    language: str | None = None,
    chunk_type: str | None = None,
    limit: int = TOP_K,
) -> list[dict[str, Any]]:
    """Hybrid RRF vector + BM25 search across `code_embeddings`."""
    conditions: list[str] = []
    if language:
        conditions.append(f"language = '{language}'")
    if chunk_type:
        conditions.append(f"chunk_type = '{chunk_type}'")
    where = " AND ".join(conditions) if conditions else None
    return await async_hybrid_search_lance_table(
        LANCEDB_CODE_TABLE,
        query,
        limit=limit,
        text_column="text",
        where=where,
    )


async def batch_embed_texts(
    texts: list[str],
    model: str = EMBED_MODEL,
    batch_size: int = MIN_BATCH_SIZE,
) -> list[list[float]]:
    """Embed texts in batches via canonical `EmbeddingGemma2Embedder`."""
    from .._shared.embedder import EmbedderConfig, EmbeddingGemma2Embedder

    embedder = EmbeddingGemma2Embedder(EmbedderConfig(model_id=model))
    out: list[list[float]] = []
    for idx in range(0, len(texts), batch_size):
        batch = texts[idx : idx + batch_size]
        out.extend(await asyncio.to_thread(embedder.embed_batch, batch))
    return out


__all__ = [
    "COCOINDEX_AVAILABLE",
    "DEFAULT_CODE_ROOT",
    "DEFAULT_DUCKDB_CONNECTION",
    "DEFAULT_DUCKDB_QUERY",
    "EMBED_DIM",
    "EMBED_MODEL",
    "HNSW_DROP_THRESHOLD",
    "LANCEDB_CODE_TABLE",
    "LANCEDB_UNIFIED_TABLE",
    "LANCEDB_URI",
    "MAX_BATCH_SIZE",
    "MIN_BATCH_SIZE",
    "REFRESH_INTERVAL",
    "TOP_K",
    "CodeChunkRow",
    "DocumentSourceType",
    "UnifiedDocumentRow",
    "_chunk_markdown",
    "_read_duckdb_rows",
    "app",
    "batch_embed_texts",
    "classify_content",
    "code_app",
    "code_search",
    "get_content_hash",
    "shared_lifespan",
    "unified_app",
    "unified_search",
]
