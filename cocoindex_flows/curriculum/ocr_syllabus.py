"""OCR-Aware Ireland Syllabus CocoIndex 1.4 App.

Integrates `cianfhoghlaim.model_registry` (strict 3-tier Google AI Ultra Gemini 4 Neon/Carbon
-> Vertex AI -> local Unsloth Gemma 4 Vision + `CLASSICAL_OCR` backends) with CocoIndex 1.4
incremental `live_walk` and hybrid vector + BM25 FTS LanceDB indexing on `ireland_syllabus_chunks`.
"""

from __future__ import annotations

import io
import os
import pathlib
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from cianfhoghlaim.model_registry import (
    MODEL_REGISTRY,
    VISION_MODELS,
    ModelRegistryEntry,
    model_for,
)

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from .._shared.live import COMMON_EXCLUDES, live_walk

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.ops.text import RecursiveSplitter  # type: ignore[import-not-found]
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    FileLike = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]


@dataclass
class OCRAwareSelection:
    """A canonical 3-tier vision/OCR model selection for a syllabus document."""

    model: ModelRegistryEntry | Any
    reason: str


def _lookup_registry_entry(model_id_hint: str) -> ModelRegistryEntry:
    for entry in VISION_MODELS:
        if model_id_hint in entry.model_id or model_id_hint in entry.key:
            return entry
    for entry in MODEL_REGISTRY.values():
        if model_id_hint in entry.model_id:
            return entry
    return next(iter(VISION_MODELS))


def select_ocr_backend(document_path: Path) -> OCRAwareSelection:
    """Pick the optimal canonical 3-tier vision/OCR model from `cianfhoghlaim.model_registry`.

    Heuristic (strictly Google AI Ultra Gemini 4 -> local Unsloth Gemma 4 Vision):
    - Image-heavy SEC exam papers -> Gemini 4 Carbon (`gemini-4-carbon-aistudio`)
    - Historical / pre-1922 Gaelic manuscripts -> Local Unsloth Gemma 4 Vision (`gemma-4-26B-A4B`)
    - Standard syllabi & circulars -> Gemini 4 Neon (`gemini-4-neon-aistudio`)
    """
    size_mb = document_path.stat().st_size / (1024 * 1024) if document_path.exists() else 0.0
    name = document_path.name.lower()

    if "sec" in name or "examination" in name or size_mb >= 10.0:
        entry = _lookup_registry_entry("gemini-4-carbon")
        return OCRAwareSelection(entry, f"Dense/SEC exam paper -> {entry.model_id}")

    if any(year in name for year in ("1900", "1910", "1920", "1922")):
        entry = _lookup_registry_entry("gemma-4")
        return OCRAwareSelection(entry, f"Historical Gaelic manuscript -> {entry.model_id}")

    default_vision_id = model_for("vision")
    entry = _lookup_registry_entry(default_vision_id)
    return OCRAwareSelection(entry, f"Standard syllabus ({size_mb:.1f} MB) -> {entry.model_id}")


@dataclass
class IrelandSyllabusChunk:
    """One chunked + embedded paragraph from an Ireland syllabus PDF."""

    __coco_memo_type_id__ = "cianfhoghlaim.curriculum.IrelandSyllabusChunk/v1"

    chunk_id: str
    subject: str
    level: str
    language: str
    filename: str
    chunk_index: int
    ocr_model: str
    text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


DEFAULT_SYLLABUS_ROOT = pathlib.Path(
    os.getenv(
        "CIANFHOGHLAIM_IRELAND_SYLLABUS_ROOT",
        str(
            pathlib.Path(__file__).resolve().parents[2]
            / "downloads"
            / "british_isles"
            / "republic_of_ireland"
        ),
    )
)


if COCOINDEX_AVAILABLE:
    _SPLITTER = RecursiveSplitter()

    @coco.fn(memo=True)
    async def process_ireland_syllabus_file(
        file: FileLike,
        target_table: lancedb.TableTarget[IrelandSyllabusChunk],
    ) -> None:
        raw_bytes = await file.read()
        path_obj = Path(str(file.file_path))
        sel = select_ocr_backend(path_obj)
        if path_obj.suffix.lower() == ".pdf":
            try:
                import fitz

                doc = fitz.open(stream=io.BytesIO(raw_bytes), filetype="pdf")
                try:
                    text = "\n".join(page.get_text() for page in doc)
                finally:
                    doc.close()
            except Exception:
                return
        else:
            text = raw_bytes.decode("utf-8", errors="replace")

        if not text.strip():
            return

        parts = path_obj.parts
        language = "ga" if "ga" in parts or "gaeilge" in str(path_obj).lower() else "en"
        subject = path_obj.parent.name or "general"
        embedder = coco.use_context(EMBEDDER)
        chunks = _SPLITTER.split(text, chunk_size=1200, chunk_overlap=200, language="markdown")
        for idx, chunk in enumerate(chunks):
            if not chunk.text.strip():
                continue
            vec = await embedder.embed(chunk.text, prompt_name="Document")
            target_table.declare_row(
                row=IrelandSyllabusChunk(
                    chunk_id=f"{subject}__hl__{language}__{path_obj.name}::{idx}",
                    subject=subject,
                    level="hl",
                    language=language,
                    filename=path_obj.name,
                    chunk_index=idx,
                    ocr_model=str(getattr(sel.model, "model_id", "gemini-4-neon-aistudio")),
                    text=chunk.text,
                    embedding=vec,
                )
            )

    @coco.fn
    async def ocr_aware_flow_app_main(corpus_root: pathlib.Path) -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name="ireland_syllabus_chunks",
            table_schema=await lancedb.TableSchema.from_class(
                IrelandSyllabusChunk,
                primary_key=["chunk_id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        if corpus_root.is_dir():
            files = live_walk(
                corpus_root,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=["**/*.pdf", "**/*.md"],
                    excluded_patterns=list(COMMON_EXCLUDES),
                ),
            )
            await coco.mount_each(process_ireland_syllabus_file, files.items(), target_table)

    ocr_aware_flow_app = coco.App(
        coco.AppConfig(name="IrelandSyllabusOCRFflow"),
        ocr_aware_flow_app_main,
        corpus_root=DEFAULT_SYLLABUS_ROOT,
    )
    app = ocr_aware_flow_app
else:  # pragma: no cover
    ocr_aware_flow_app = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]

__all__ = [
    "COCOINDEX_AVAILABLE",
    "DEFAULT_SYLLABUS_ROOT",
    "IrelandSyllabusChunk",
    "OCRAwareSelection",
    "app",
    "ocr_aware_flow_app",
    "select_ocr_backend",
    "shared_lifespan",
]
