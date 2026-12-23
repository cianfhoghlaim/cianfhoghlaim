"""Ireland NCCA Junior Cycle (18 Subjects x 3 Years x 2 Languages) — CocoIndex 1.4 App."""

from __future__ import annotations

import pathlib
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows._shared.ducklake_source import read_ducklake_rows

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]

JC_SUBJECTS: tuple[str, ...] = (
    "english",
    "gaeilge",
    "mathematics",
    "irish_history",
    "geography",
    "science",
    "business_studies",
    "french",
    "german",
    "spanish",
    "italian",
    "home_economics",
    "music",
    "art",
    "technology",
    "engineering",
    "graphics",
    "wood_technology",
)

JC_YEARS: tuple[str, ...] = ("year_1", "year_2", "year_3")
JC_LANGUAGES: tuple[str, ...] = ("en", "ga")


@dataclass
class JuniorCycleChunk:
    """One chunked + embedded Junior Cycle row (per subject / year / language)."""

    __coco_memo_type_id__ = "cianfhoghlaim.subjects.JuniorCycleChunk/v1"

    chunk_id: str
    subject: str
    year: int
    language: str
    topic: str
    strand: str
    learning_outcome_id: str
    learning_outcome_text: str
    source_pdf: str
    content_hash: str
    chunk_text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


JCChunk = JuniorCycleChunk


def _table_name(subject: str, year: str, language: str) -> str:
    return f"cianfhoghlaim.jc.{subject}.{year}_{language}"


def table_count() -> int:
    """Total LanceDB tables produced (108 = 18 x 3 x 2)."""
    return len(JC_SUBJECTS) * len(JC_YEARS) * len(JC_LANGUAGES)


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def _embed_jc_row(
        subject: str,
        year: int,
        language: str,
        source_pdf: str,
        chunk_text: str,
        topic: str,
        strand: str,
        lo_id: str,
        lo_text: str,
        content_hash: str,
        target: Any,
    ) -> JCChunk:
        chunk_id = f"{subject}/year_{year}/{language}/{content_hash[:16]}/{lo_id}"
        embedding = await coco.use_context(EMBEDDER).embed(chunk_text, prompt_name="Document")
        row = JCChunk(
            chunk_id=chunk_id,
            subject=subject,
            year=year,
            language=language,
            topic=topic,
            strand=strand,
            learning_outcome_id=lo_id,
            learning_outcome_text=lo_text,
            source_pdf=source_pdf,
            content_hash=content_hash,
            chunk_text=chunk_text,
            embedding=embedding,
        )
        target.declare_row(row=row)
        return row

    @coco.fn
    async def jc_subject_embedding_flow(
        subject: str,
        year: int,
        language: str,
        source_pdf: pathlib.Path,
        chunk_text: str,
        topic: str = "",
        strand: str = "",
        lo_id: str = "",
        lo_text: str = "",
        content_hash: str = "",
    ) -> AsyncIterator[JCChunk]:
        table_name = _table_name(subject, f"year_{year}", language)
        target = await lancedb.mount_table_target(
            LANCE_DB,
            table_name,
            await lancedb.TableSchema.from_class(JCChunk, primary_key=["chunk_id"]),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="chunk_text")
        row = await _embed_jc_row(
            subject,
            year,
            language,
            str(source_pdf),
            chunk_text,
            topic,
            strand,
            lo_id,
            lo_text,
            content_hash,
            target,
        )
        yield row

    @coco.fn
    async def _app_main() -> None:
        target = await lancedb.mount_table_target(
            LANCE_DB,
            _table_name("mathematics", "year_3", "en"),
            await lancedb.TableSchema.from_class(JCChunk, primary_key=["chunk_id"]),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="chunk_text")
        for idx, row in enumerate(
            read_ducklake_rows(("cianfhoghlaim.education.ireland.junior_cycle", "cianfhoghlaim.ie_documents"))
        ):
            text = str(row.get("chunk_text") or row.get("markdown_text") or row.get("text") or "")
            if text.strip():
                await _embed_jc_row(
                    str(row.get("subject") or "mathematics"),
                    int(row.get("year", 3) or 3),
                    str(row.get("language") or "en"),
                    str(row.get("source_pdf") or row.get("filename") or "ducklake"),
                    text,
                    str(row.get("topic") or ""),
                    str(row.get("strand") or ""),
                    str(row.get("learning_outcome_id") or f"lo_{idx}"),
                    str(row.get("learning_outcome_text") or ""),
                    str(row.get("content_hash") or f"hash_{idx}"),
                    target,
                )

    app = coco.App(coco.AppConfig(name="junior_cycle_embedding"), _app_main)
    ie_junior_cycle_embedding = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    ie_junior_cycle_embedding = None  # type: ignore[assignment]

    async def jc_subject_embedding_flow(*_args: Any, **_kwargs: Any) -> AsyncIterator[JCChunk]:
        if False:
            yield None  # type: ignore[misc]


__all__ = [
    "COCOINDEX_AVAILABLE",
    "JC_LANGUAGES",
    "JC_SUBJECTS",
    "JC_YEARS",
    "JCChunk",
    "JuniorCycleChunk",
    "app",
    "ie_junior_cycle_embedding",
    "jc_subject_embedding_flow",
    "shared_lifespan",
    "table_count",
]
