"""England AQA GCSE & A-Level Qualifications — CocoIndex 1.4 App."""

from __future__ import annotations

import pathlib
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

AQA_SUBJECTS: tuple[str, ...] = (
    "mathematics",
    "english_language",
    "english_literature",
    "chemistry",
    "biology",
    "physics",
    "computer_science",
    "history",
    "geography",
)
AQA_LEVELS: tuple[str, ...] = ("gcse", "a_level")


@dataclass
class AQAChunk:
    """One chunked + embedded England awarding-board qualification row."""

    __coco_memo_type_id__ = "cianfhoghlaim.england.aqa.AQAChunk/v1"

    chunk_id: str
    board: str
    subject: str
    qualification_level: str
    topic: str
    assessment_objective_id: str
    text: str
    source_pdf: str
    content_hash: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


def _table_name(subject: str, level: str) -> str:
    return f"cianfhoghlaim.england.aqa.{subject}.{level}"


def aqa_table_count() -> int:
    return len(AQA_SUBJECTS) * len(AQA_LEVELS)


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def aqa_qualification_embedding_flow(
        subject: str,
        qualification_level: str,
        source_pdf: pathlib.Path | str,
        chunk_text: str,
        topic: str = "",
        ao_id: str = "",
        content_hash: str = "",
    ) -> AQAChunk:
        table_name = _table_name(subject, qualification_level)
        target = await lancedb.mount_table_target(
            LANCE_DB,
            table_name,
            await lancedb.TableSchema.from_class(AQAChunk, primary_key=["chunk_id"]),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")

        chunk_id = f"aqa/{subject}/{qualification_level}/{content_hash[:16]}/{ao_id}"
        embedding = await coco.use_context(EMBEDDER).embed(chunk_text, prompt_name="Document")
        row = AQAChunk(
            chunk_id=chunk_id,
            board="aqa",
            subject=subject,
            qualification_level=qualification_level,
            topic=topic,
            assessment_objective_id=ao_id,
            text=chunk_text,
            source_pdf=str(source_pdf),
            content_hash=content_hash,
            embedding=embedding,
        )
        target.declare_row(row=row)
        return row

    @coco.fn
    async def _app_main() -> None:
        target = await lancedb.mount_table_target(
            LANCE_DB,
            _table_name("mathematics", "gcse"),
            await lancedb.TableSchema.from_class(AQAChunk, primary_key=["chunk_id"]),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")
        for idx, row in enumerate(
            read_ducklake_rows(("cianfhoghlaim.england.aqa", "cianfhoghlaim.eng_documents"))
        ):
            if str(row.get("board", "aqa")).lower() != "aqa":
                continue
            txt = str(row.get("text") or row.get("markdown_text") or "")
            if txt.strip():
                vec = await coco.use_context(EMBEDDER).embed(txt, prompt_name="Document")
                target.declare_row(
                    row=AQAChunk(
                        chunk_id=f"aqa/ducklake/{idx}",
                        board="aqa",
                        subject=str(row.get("subject") or "mathematics"),
                        qualification_level=str(row.get("qualification_level") or "gcse"),
                        topic=str(row.get("topic") or ""),
                        assessment_objective_id=str(row.get("assessment_objective_id") or ""),
                        text=txt,
                        source_pdf=str(row.get("source_pdf") or row.get("filename") or ""),
                        content_hash=str(row.get("content_hash") or f"h_{idx}"),
                        embedding=vec,
                    )
                )

    app = coco.App(coco.AppConfig(name="england_aqa_education_embedding"), _app_main)
else:  # pragma: no cover
    app = None  # type: ignore[assignment]

    async def aqa_qualification_embedding_flow(*_args: Any, **_kwargs: Any) -> AQAChunk:
        raise RuntimeError("cocoindex is not available")


__all__ = [
    "AQA_LEVELS",
    "AQA_SUBJECTS",
    "COCOINDEX_AVAILABLE",
    "AQAChunk",
    "app",
    "aqa_qualification_embedding_flow",
    "aqa_table_count",
    "shared_lifespan",
]
