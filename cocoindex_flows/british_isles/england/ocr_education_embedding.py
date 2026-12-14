"""
England OCR CocoIndex v1 Embedding App (BIEP v2 canonical).

Mirrors `england_aqa_education_embedding.py` but for OCR. Conforms to the
canonical v1 R1–R4 conformance contract.

Reference: openspec/changes/2026-07-21-biep-v2-england-aqa-ocr-baml-pipeline-v1/
"""
from __future__ import annotations

import structlog

logger = structlog.get_logger(__name__)

# Local re-use of the shared lifespan + helper pattern.
try:
    from cocoindex_flows._shared._lifespan import EMBEDDER, LANCE_DB, shared_lifespan  # type: ignore  # noqa: F401
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    COCOINDEX_AVAILABLE = True
except ImportError as e:
    logger.warning("cocoindex_v1_not_available: %s", e)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]


# Re-export the canonical 9 priority subjects + 2 levels (mirroring AQA).
from .aqa_education_embedding import (  # noqa: E402
    AQA_SUBJECTS as OCR_SUBJECTS,
    AQA_LEVELS as OCR_LEVELS,
)
from .aqa_education_embedding import AQAChunk as OCRChunk  # type: ignore  # noqa: E402,F401


if COCOINDEX_AVAILABLE:
    @coco.fn
    def _app_main() -> None:
        return None

    app = coco.App(coco.AppConfig(name="england_ocr_education_embedding"), _app_main)

    @coco.fn(memo=True)
    async def ocr_qualification_embedding_flow(  # type: ignore[no-redef]
        subject: str,
        qualification_level: str,
        source_pdf: str,
        chunk_text: str,
        topic: str = "",
        ao_id: str = "",
        content_hash: str = "",
    ) -> OCRChunk:
        table_name = f"cianfhoghlaim.england.ocr.{subject}.{qualification_level}"
        target = await lancedb.mount_table_target(  # type: ignore[union-attr]
            LANCE_DB,
            table_name,
            await lancedb.TableSchema.from_class(OCRChunk, primary_key=["chunk_id"]),  # type: ignore[union-attr]
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")
        chunk_id = f"ocr/{subject}/{qualification_level}/{content_hash[:16]}/{ao_id}"
        embedder = coco.use_context(EMBEDDER)
        embedding = await embedder.embed(chunk_text)
        row = OCRChunk(  # type: ignore[call-arg]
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
else:
    app = None  # type: ignore[assignment]

    async def ocr_qualification_embedding_flow(*args, **kwargs):  # type: ignore[no-redef]
        return OCRChunk(  # type: ignore[call-arg]
            chunk_id="",
            board="",
            subject="",
            qualification_level="",
            topic="",
            assessment_objective_id="",
            text="",
            source_pdf="",
            content_hash="",
            embedding=None,  # type: ignore[arg-type]
        )


__all__: list[str] = [
    "OCR_SUBJECTS", "OCR_LEVELS", "OCRChunk",
    "ocr_qualification_embedding_flow", "app",
]
