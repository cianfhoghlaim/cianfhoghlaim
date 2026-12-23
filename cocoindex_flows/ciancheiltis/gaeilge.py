"""Gaeilge Leaving Certificate & Literary Corpus — CocoIndex 1.4 App.

Applies Caighdeán Oifigiúil standardisation (`standardize_gaeilge_chunk`) prior to
embedding via `EMBEDDER` (`google/embeddinggemma-2`, 768-d default), preserving
`raw_text` and `caighdean_changes` for dialectal diff views.
Mounts `cianfhoghlaim.lc.gaeilge.<level>_ga` with vector + BM25 FTS indices.
"""

from __future__ import annotations

import io
import os
import pathlib
from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from .._shared.cocoindex_query_api import async_hybrid_search_lance_table
from .._shared.ducklake_source import read_ducklake_rows
from .._shared.live import COMMON_EXCLUDES, live_walk
from .caighdean import standardize_gaeilge_chunk

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    FileLike = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]

DEFAULT_GAEL_ROOT = pathlib.Path(
    os.getenv(
        "CIANFHOGHLAIM_GAEL_ROOT",
        str(
            pathlib.Path(__file__).resolve().parents[2]
            / "downloads"
            / "british_isles"
            / "republic_of_ireland"
            / "leaving_certificate"
            / "gaeilge"
        ),
    )
)

GAEILGE_LANGUAGE = "ga"
GAEILGE_DUCKLAKE_TABLES: tuple[str, ...] = (
    "cianfhoghlaim.bronze.ireland_leaving_cert.lc5_documents",
    "cianfhoghlaim.ie_documents",
)


@dataclass
class GaelChunk:
    """One chunked + Caighdeán-standardised + embedded Gaeilge paragraph."""

    __coco_memo_type_id__ = "cianfhoghlaim.languages.GaelChunk/v1"

    chunk_id: str
    subject: str
    level: str
    language: str
    filename: str
    chunk_index: int
    text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]
    raw_text: str = ""
    caighdean_changes: int = 0


def _chunk_text(text: str, chunk_size: int = 1000, overlap: int = 150) -> list[str]:
    chunks: list[str] = []
    if not text:
        return chunks
    step = max(1, chunk_size - overlap)
    for idx in range(0, len(text), step):
        piece = text[idx : idx + chunk_size]
        if piece.strip():
            chunks.append(piece)
        if idx + chunk_size >= len(text):
            break
    return chunks


def _extract_file_text(raw_bytes: bytes, suffix: str) -> str:
    if suffix.lower() == ".pdf":
        try:
            import fitz

            doc = fitz.open(stream=io.BytesIO(raw_bytes), filetype="pdf")
            try:
                return "\n".join(page.get_text() for page in doc)
            finally:
                doc.close()
        except Exception:
            return ""
    return raw_bytes.decode("utf-8", errors="replace")


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_gaeilge_text(
        source_key: str,
        filename: str,
        text: str,
        level: str,
        target_table: lancedb.TableTarget[GaelChunk],
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        for idx, chunk in enumerate(_chunk_text(text)):
            standardised, raw_chunk, changes = standardize_gaeilge_chunk(chunk)
            vec = await embedder.embed(standardised, prompt_name="Document")
            target_table.declare_row(
                row=GaelChunk(
                    chunk_id=f"{source_key}#{idx}",
                    subject="gaeilge",
                    level=level,
                    language=GAEILGE_LANGUAGE,
                    filename=filename,
                    chunk_index=idx,
                    text=standardised,
                    embedding=vec,
                    raw_text=raw_chunk,
                    caighdean_changes=changes,
                )
            )

    @coco.fn(memo=True)
    async def process_gaeilge_file(
        file: FileLike,
        level: str,
        target_table: lancedb.TableTarget[GaelChunk],
    ) -> None:
        path_str = str(file.file_path)
        raw_bytes = await file.read()
        text = _extract_file_text(raw_bytes, pathlib.PurePath(path_str).suffix)
        if text.strip():
            await process_gaeilge_text(
                path_str,
                pathlib.PurePath(path_str).name,
                text,
                level,
                target_table,
            )

    @coco.fn
    async def gaeilge_app_main(sourcedir: pathlib.Path, level: str) -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=f"cianfhoghlaim.lc.gaeilge.{level}_{GAEILGE_LANGUAGE}",
            table_schema=await lancedb.TableSchema.from_class(
                GaelChunk,
                primary_key=["chunk_id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        for row in read_ducklake_rows(GAEILGE_DUCKLAKE_TABLES):
            subj = str(row.get("subject") or "").lower()
            lang = str(row.get("language") or "").lower()
            if subj == "gaeilge" or lang == "ga":
                body = str(row.get("markdown_text") or row.get("text") or "")
                fname = str(row.get("filename") or row.get("document_id") or "ducklake_ga")
                if body.strip():
                    await process_gaeilge_text(fname, fname, body, level, target_table)

        if sourcedir.is_dir():
            files = live_walk(
                sourcedir,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=["**/*.pdf", "**/*.md", "**/*.txt"],
                    excluded_patterns=list(COMMON_EXCLUDES),
                ),
            )
            await coco.mount_each(process_gaeilge_file, files.items(), level, target_table)

    app = coco.App(
        coco.AppConfig(name="GaeilgeEmbedding"),
        gaeilge_app_main,
        sourcedir=DEFAULT_GAEL_ROOT,
        level="hl",
    )
    GaeilgeEmbedding = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    GaeilgeEmbedding = None  # type: ignore[assignment]


async def query_gaeilge(
    query: str,
    level: str = "hl",
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Hybrid vector + BM25 RRF search over `cianfhoghlaim.lc.gaeilge.<level>_ga`."""
    return await async_hybrid_search_lance_table(
        f"cianfhoghlaim.lc.gaeilge.{level}_{GAEILGE_LANGUAGE}",
        query,
        top_k=top_k,
    )


__all__ = [
    "COCOINDEX_AVAILABLE",
    "DEFAULT_GAEL_ROOT",
    "GAEILGE_DUCKLAKE_TABLES",
    "GAEILGE_LANGUAGE",
    "GaeilgeEmbedding",
    "GaelChunk",
    "app",
    "query_gaeilge",
    "shared_lifespan",
    "standardize_gaeilge_chunk",
]
