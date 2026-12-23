"""England Edexcel (Pearson) GCSE & A-Level Qualifications — CocoIndex 1.4 App."""

from __future__ import annotations

from typing import Any

import structlog

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows._shared.ducklake_source import read_ducklake_rows

from .aqa import (
    AQA_LEVELS as EDEXCEL_LEVELS,
)
from .aqa import (
    AQA_SUBJECTS as EDEXCEL_SUBJECTS,
)
from .aqa import (
    AQAChunk as EdexcelChunk,
)

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]

if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def edexcel_qualification_embedding_flow(
        subject: str,
        qualification_level: str,
        source_pdf: str,
        chunk_text: str,
        topic: str = "",
        ao_id: str = "",
        content_hash: str = "",
    ) -> EdexcelChunk:
        table_name = f"cianfhoghlaim.england.edexcel.{subject}.{qualification_level}"
        target = await lancedb.mount_table_target(
            LANCE_DB,
            table_name,
            await lancedb.TableSchema.from_class(EdexcelChunk, primary_key=["chunk_id"]),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")
        chunk_id = f"edexcel/{subject}/{qualification_level}/{content_hash[:16]}/{ao_id}"
        embedding = await coco.use_context(EMBEDDER).embed(chunk_text, prompt_name="Document")
        row = EdexcelChunk(
            chunk_id=chunk_id,
            board="edexcel",
            subject=subject,
            qualification_level=qualification_level,
            topic=topic,
            assessment_objective_id=ao_id,
            text=chunk_text,
            source_pdf=source_pdf,
            content_hash=content_hash,
            embedding=embedding,
        )
        target.declare_row(row=row)
        return row

    @coco.fn
    async def _app_main() -> None:
        target = await lancedb.mount_table_target(
            LANCE_DB,
            "cianfhoghlaim.england.edexcel.mathematics.gcse",
            await lancedb.TableSchema.from_class(EdexcelChunk, primary_key=["chunk_id"]),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")
        for idx, row in enumerate(
            read_ducklake_rows(("cianfhoghlaim.england.edexcel", "cianfhoghlaim.eng_documents"))
        ):
            if str(row.get("board", "edexcel")).lower() != "edexcel":
                continue
            txt = str(row.get("text") or row.get("markdown_text") or "")
            if txt.strip():
                vec = await coco.use_context(EMBEDDER).embed(txt, prompt_name="Document")
                target.declare_row(
                    row=EdexcelChunk(
                        chunk_id=f"edexcel/ducklake/{idx}",
                        board="edexcel",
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

    app = coco.App(coco.AppConfig(name="england_edexcel_education_embedding"), _app_main)
else:  # pragma: no cover
    app = None  # type: ignore[assignment]

    async def edexcel_qualification_embedding_flow(*_args: Any, **_kwargs: Any) -> EdexcelChunk:
        raise RuntimeError("cocoindex is not available")


__all__ = [
    "COCOINDEX_AVAILABLE",
    "EDEXCEL_LEVELS",
    "EDEXCEL_SUBJECTS",
    "EdexcelChunk",
    "app",
    "edexcel_qualification_embedding_flow",
    "shared_lifespan",
]
