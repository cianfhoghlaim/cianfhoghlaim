"""Government Education Circulars (DES / NCCA / SEC / DoE NI) — CocoIndex 1.4 App."""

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

DEFAULT_GOV_CIRCULARS_ROOT = pathlib.Path(
    os.getenv(
        "CIANFHOGHLAIM_GOV_CIRCULARS_ROOT",
        str(
            pathlib.Path(__file__).resolve().parents[2]
            / "downloads"
            / "british_isles"
            / "republic_of_ireland"
            / "government_circulars"
        ),
    )
)

GOV_DEPTS: tuple[str, ...] = ("DES", "NCCA", "SEC", "DOE_NI")
CIRCULARS_DUCKLAKE_TABLES: tuple[str, ...] = (
    "cianfhoghlaim_government_circulars.government_circulars",
    "cianfhoghlaim.education.ie.gov_circulars",
)


@dataclass
class GovCircularChunk:
    """One chunked + embedded paragraph from a `gov.ie` education circular."""

    __coco_memo_type_id__ = "cianfhoghlaim.curriculum.GovCircularChunk/v1"

    chunk_id: str
    circular_id: str
    dept: str
    subject_area: str
    year: int
    language: str
    title: str
    filename: str
    chunk_index: int
    text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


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
    async def process_gov_circular_payload(
        source_key: str,
        filename: str,
        title: str,
        subject_area: str,
        text: str,
        dept: str,
        year: int,
        language: str,
        target_table: lancedb.TableTarget[GovCircularChunk],
    ) -> None:
        embedder = coco.use_context(EMBEDDER)
        circular_id = f"{dept}-{year}-{filename.replace('.pdf', '')}"
        for idx, chunk in enumerate(_chunk_text(text)):
            vec = await embedder.embed(chunk, prompt_name="Document")
            target_table.declare_row(
                row=GovCircularChunk(
                    chunk_id=f"{source_key}#{idx}",
                    circular_id=circular_id,
                    dept=dept,
                    subject_area=subject_area or "GENERAL",
                    year=year,
                    language=language,
                    title=title or filename,
                    filename=filename,
                    chunk_index=idx,
                    text=chunk,
                    embedding=vec,
                )
            )

    @coco.fn(memo=True)
    async def process_gov_circular_file(
        file: FileLike,
        dept: str,
        year: int,
        language: str,
        target_table: lancedb.TableTarget[GovCircularChunk],
    ) -> None:
        path_str = str(file.file_path)
        raw_bytes = await file.read()
        text = _extract_file_text(raw_bytes, pathlib.PurePath(path_str).suffix)
        fname = pathlib.PurePath(path_str).name
        if text.strip():
            await process_gov_circular_payload(
                path_str,
                fname,
                fname,
                "GENERAL",
                text,
                dept,
                year,
                language,
                target_table,
            )

    @coco.fn
    async def government_circulars_app_main(
        sourcedir: pathlib.Path,
        dept: str,
        year: int,
        language: str,
    ) -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=f"cianfhoghlaim.government.circulars.{dept.lower()}_{year}_{language}",
            table_schema=await lancedb.TableSchema.from_class(
                GovCircularChunk,
                primary_key=["chunk_id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        for row in read_ducklake_rows(CIRCULARS_DUCKLAKE_TABLES):
            body = str(row.get("markdown_text") or row.get("summary") or row.get("text") or "")
            fname = str(row.get("filename") or row.get("circular_id") or "circular")
            if body.strip():
                await process_gov_circular_payload(
                    fname,
                    fname,
                    str(row.get("title") or fname),
                    str(row.get("subject_area") or "GENERAL"),
                    body,
                    str(row.get("dept") or dept),
                    int(row.get("year") or year),
                    str(row.get("language") or language),
                    target_table,
                )

        if sourcedir.is_dir():
            files = live_walk(
                sourcedir,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=["**/*.pdf", "**/*.md", "**/*.txt"],
                    excluded_patterns=list(COMMON_EXCLUDES),
                ),
            )
            await coco.mount_each(
                process_gov_circular_file,
                files.items(),
                dept,
                year,
                language,
                target_table,
            )

    app = coco.App(
        coco.AppConfig(name="GovernmentCircularsEmbedding"),
        government_circulars_app_main,
        sourcedir=DEFAULT_GOV_CIRCULARS_ROOT,
        dept="DES",
        year=2024,
        language="en",
    )
    GovernmentCircularsEmbedding = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    GovernmentCircularsEmbedding = None  # type: ignore[assignment]


async def query_government_circulars(
    query: str,
    dept: str = "DES",
    year: int = 2024,
    language: str = "en",
    top_k: int = 5,
) -> list[dict[str, Any]]:
    """Hybrid vector + BM25 RRF search over `cianfhoghlaim.government.circulars.*`."""
    return await async_hybrid_search_lance_table(
        f"cianfhoghlaim.government.circulars.{dept.lower()}_{year}_{language}",
        query,
        top_k=top_k,
    )


__all__ = [
    "CIRCULARS_DUCKLAKE_TABLES",
    "COCOINDEX_AVAILABLE",
    "DEFAULT_GOV_CIRCULARS_ROOT",
    "GOV_DEPTS",
    "GovCircularChunk",
    "GovernmentCircularsEmbedding",
    "app",
    "query_government_circulars",
    "shared_lifespan",
]
