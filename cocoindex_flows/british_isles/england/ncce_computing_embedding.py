"""
England NCCE Computing CocoIndex v1 Embedding App.

Embeds National Centre for Computing Education (NCCE) lesson plans,
learning graphs, and PRIMM pedagogy activities into LanceDB using BAAI/bge-m3.

Follows the canonical v1 pattern (R1–R4 conformance contract):
- R1 — Re-export shared lifespan from _lifespan
- R2 — Canonical LANCE_DB + EMBEDDER
- R3 — Module-level app instance
- R4 — @coco.fn + mount_table_target

LanceDB table: cianfhoghlaim.england.ncce.computing.pedagogy_chunks
"""
from __future__ import annotations

import os
import pathlib
from dataclasses import dataclass
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco
    from cocoindex.connectors import lancedb, localfs
    from cocoindex.ops.text import RecursiveSplitter
    from cocoindex.resources.file import FileLike, PatternFilePathMatcher
    from cocoindex.resources.id import IdGenerator

    COCOINDEX_AVAILABLE = True
except ImportError as e:
    logger.warning("cocoindex_v1_not_available: %s", e)
    COCOINDEX_AVAILABLE = False
    coco = None
    lancedb = None

if COCOINDEX_AVAILABLE:
    from cocoindex_flows._shared._lifespan import (
        EMBEDDER,
        LANCE_DB,
        shared_lifespan,
    )
else:
    EMBEDDER = None
    LANCE_DB = None
    shared_lifespan = None


@dataclass
class NCCEComputingChunk:
    chunk_id: str
    year_level: str
    unit_name: str
    pedagogy_framework: str  # e.g. "PRIMM", "LearningGraph", "TeacherGuide"
    text: str
    embedding: Annotated[NDArray, EMBEDDER]
    source_path: str
    extracted_at: str = "2026-11-13T00:00:00Z"


_splitter = RecursiveSplitter() if COCOINDEX_AVAILABLE else None


if COCOINDEX_AVAILABLE:
    @coco.fn(memo=True)
    async def process_ncce_file(file: FileLike, table: lancedb.TableTarget) -> None:
        text = await file.read_text()
        chunks = _splitter.split(text, chunk_size=1500, chunk_overlap=300, language="markdown")
        id_gen = IdGenerator()
        path_str = str(file.file_path)

        pedagogy = "PRIMM" if "primm" in path_str.lower() else ("LearningGraph" if "learning_graph" in path_str.lower() else "TeacherGuide")
        year = "ks3"
        for y in ["ks2", "ks3", "ks4", "y7", "y8", "y9", "y10", "y11"]:
            if y in path_str.lower():
                year = y
                break

        for chunk in chunks:
            vec = await coco.use_context(EMBEDDER).embed(chunk.text)
            table.declare_row(
                row=NCCEComputingChunk(
                    chunk_id=await id_gen.next_id(chunk.text),
                    year_level=year,
                    unit_name="Computing Schemes of Work",
                    pedagogy_framework=pedagogy,
                    text=chunk.text,
                    embedding=vec,
                    source_path=path_str,
                )
            )

    @coco.fn
    async def app_main() -> None:
        table_name = "cianfhoghlaim.england.ncce.computing.pedagogy_chunks"
        source_dir = pathlib.Path(
            "/Users/cianmacandeisigh/dev/united_kingdom_of_great_britain_and_northern_ireland/cianfhoghlaim/downloads/british_isles/united_kingdom_of_great_britain_and_northern_ireland/england/lesson_plans/computing"
        )
        if not source_dir.exists():
            source_dir = pathlib.Path("downloads/british_isles/england/lesson_plans/computing")

        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=table_name,
            table_schema=await lancedb.TableSchema.from_class(
                NCCEComputingChunk, primary_key=["chunk_id"]
            ),
        )
        target_table.declare_vector_index(column="embedding")
        try:
            target_table.declare_full_text_search_index(column="text")
        except Exception:
            pass

        if source_dir.exists():
            files = localfs.walk_dir(
                source_dir,
                recursive=True,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=["**/*.md", "**/*.txt", "**/*.pdf", "**/*.docx"]
                ),
                live=True,
            )
            await coco.mount_each(process_ncce_file, files.items(), target_table)

    app = coco.App(coco.AppConfig(name="england_ncce_computing_embedding"), app_main)
else:
    app = None

__all__ = ["app", "shared_lifespan", "NCCEComputingChunk"]
