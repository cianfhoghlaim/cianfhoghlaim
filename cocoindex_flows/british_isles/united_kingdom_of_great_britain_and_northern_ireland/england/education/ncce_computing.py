"""England NCCE Computing Pedagogy — CocoIndex 1.4 App."""

from __future__ import annotations

import os
import pathlib
from dataclasses import dataclass
from datetime import UTC, datetime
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
from cocoindex_flows._shared.live import COMMON_EXCLUDES, live_walk

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.ops.text import RecursiveSplitter  # type: ignore[import-not-found]
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]
except ImportError as exc:  # pragma: no cover
    logger.warning("cocoindex_v1_not_available: %s", exc)
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    FileLike = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]

LANCEDB_TABLE = "cianfhoghlaim.england.ncce.computing.pedagogy_chunks"


@dataclass
class NCCEComputingChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.england.ncce.NCCEComputingChunk/v1"

    chunk_id: str
    year_level: str
    unit_name: str
    pedagogy_framework: str
    text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]
    source_path: str
    extracted_at: str


if COCOINDEX_AVAILABLE:
    _SPLITTER = RecursiveSplitter()

    @coco.fn(memo=True)
    async def _process_ncce_text(path_str: str, text: str, table: lancedb.TableTarget[Any]) -> None:
        chunks = _SPLITTER.split(text, chunk_size=1500, chunk_overlap=300, language="markdown")
        if not chunks:
            return
        id_gen = IdGenerator()
        lowered = path_str.lower()
        pedagogy = (
            "PRIMM"
            if "primm" in lowered
            else ("LearningGraph" if "learning_graph" in lowered else "TeacherGuide")
        )
        year = "ks3"
        for cand in ("ks2", "ks3", "ks4", "y7", "y8", "y9", "y10", "y11"):
            if cand in lowered:
                year = cand
                break
        embedder = coco.use_context(EMBEDDER)
        now_iso = datetime.now(UTC).isoformat()
        for chunk in chunks:
            if not chunk.text.strip():
                continue
            vec = await embedder.embed(chunk.text, prompt_name="Document")
            table.declare_row(
                row=NCCEComputingChunk(
                    chunk_id=str(await id_gen.next_id(f"{path_str}:{chunk.text[:64]}")),
                    year_level=year,
                    unit_name="Computing Schemes of Work",
                    pedagogy_framework=pedagogy,
                    text=chunk.text,
                    embedding=vec,
                    source_path=path_str,
                    extracted_at=now_iso,
                )
            )

    @coco.fn(memo=True)
    async def process_ncce_file(file: FileLike, table: lancedb.TableTarget[Any]) -> None:
        text = await file.read_text()
        if text.strip():
            await _process_ncce_text(str(file.file_path), text, table)

    @coco.fn
    async def app_main() -> None:
        source_dir = pathlib.Path(
            os.environ.get(
                "NCCE_COMPUTING_SOURCE_DIR",
                "downloads/british_isles/england/lesson_plans/computing",
            )
        )
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                NCCEComputingChunk,
                primary_key=["chunk_id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        for row in read_ducklake_rows(("cianfhoghlaim.england.ncce", "cianfhoghlaim.eng_documents")):
            body = str(row.get("markdown_text") or row.get("text") or "")
            src = str(row.get("source_url") or row.get("filename") or "ncce_ducklake")
            if body.strip() and "ncce" in src.lower():
                await _process_ncce_text(src, body, target_table)

        if source_dir.is_dir():
            files = live_walk(
                source_dir,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=["**/*.md", "**/*.txt", "**/*.json"],
                    excluded_patterns=list(COMMON_EXCLUDES),
                ),
            )
            await coco.mount_each(process_ncce_file, files.items(), target_table)

    app = coco.App(coco.AppConfig(name="england_ncce_computing_embedding"), app_main)
else:  # pragma: no cover
    app = None  # type: ignore[assignment]

__all__ = [
    "COCOINDEX_AVAILABLE",
    "LANCEDB_TABLE",
    "NCCEComputingChunk",
    "app",
    "shared_lifespan",
]
