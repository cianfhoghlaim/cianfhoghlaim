"""England OCR (Oxford, Cambridge & RSA) GCSE & A-Level Qualifications — CocoIndex 1.4 App."""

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
    AQA_LEVELS as OCR_LEVELS,
)
from .aqa import (
    AQA_SUBJECTS as OCR_SUBJECTS,
)
from .aqa import (
    AQAChunk as OCRChunk,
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
    async def ocr_qualification_embedding_flow(
        subject: str,
        qualification_level: str,
        source_pdf: str,
        chunk_text: str,
        topic: str = "",
        ao_id: str = "",
        content_hash: str = "",
    ) -> OCRChunk:
        table_name = f"cianfhoghlaim.england.ocr.{subject}.{qualification_level}"
        target = await lancedb.mount_table_target(
            LANCE_DB,
            table_name,
            await lancedb.TableSchema.from_class(OCRChunk, primary_key=["chunk_id"]),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")
        chunk_id = f"ocr/{subject}/{qualification_level}/{content_hash[:16]}/{ao_id}"
        embedding = await coco.use_context(EMBEDDER).embed(chunk_text, prompt_name="Document")
        row = OCRChunk(
            chunk_id=chunk_id,
            board="ocr",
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
            "cianfhoghlaim.england.ocr.mathematics.gcse",
            await lancedb.TableSchema.from_class(OCRChunk, primary_key=["chunk_id"]),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")
        for idx, row in enumerate(
            read_ducklake_rows(("cianfhoghlaim.england.ocr", "cianfhoghlaim.eng_documents"))
        ):
            if str(row.get("board", "ocr")).lower() != "ocr":
                continue
            txt = str(row.get("text") or row.get("markdown_text") or "")
            if txt.strip():
                vec = await coco.use_context(EMBEDDER).embed(txt, prompt_name="Document")
                target.declare_row(
                    row=OCRChunk(
                        chunk_id=f"ocr/ducklake/{idx}",
                        board="ocr",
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

    app = coco.App(coco.AppConfig(name="england_ocr_education_embedding"), _app_main)
else:  # pragma: no cover
    app = None  # type: ignore[assignment]

    async def ocr_qualification_embedding_flow(*_args: Any, **_kwargs: Any) -> OCRChunk:
        raise RuntimeError("cocoindex is not available")


__all__ = [
    "COCOINDEX_AVAILABLE",
    "OCR_LEVELS",
    "OCR_SUBJECTS",
    "OCRChunk",
    "app",
    "ocr_qualification_embedding_flow",
    "shared_lifespan",
]
