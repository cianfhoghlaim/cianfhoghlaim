"""
Aistear (Early Years) CocoIndex embedding flow.

Per the 2026-09-01-cianfhoghlaim-nua-ireland-lc-completion-v1
change (Step 2 of the cianfhoghlaim-nua v6 era plan). Consumes
the ~70 Aistear PDFs from stedding/site_scrape_samples/aistear/
and writes embeddings to LanceDB.
"""

from __future__ import annotations

import asyncio
import os
import pathlib
from dataclasses import dataclass
from typing import Annotated

import cocoindex as coco
from cocoindex.connectors import lancedb
from cocoindex.ops.text import RecursiveSplitter
from cocoindex.resources.file import FileLike, PatternFilePathMatcher
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import EMBEDDER, LANCE_DB, shared_lifespan  # noqa: F401
from cocoindex_flows._shared.live import COMMON_EXCLUDES, live_walk

# Source directory (the Aistear PDFs from the stedding scrape)
AISTEAR_RAW_ROOT: pathlib.Path = pathlib.Path(
    os.environ.get(
        "BI_EP_AISTEAR_RAW_ROOT",
        str(pathlib.Path.cwd() / "stedding" / "site_scrape_samples" / "aistear"),
    )
)

AISTEAR_TABLE_NAME = "cianhfhoghlaim.ireland.education.aistear"


@dataclass(frozen=True)
class AistearChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.ireland.education.AistearChunk/v1"

    chunk_id: str
    subject: str
    ga_term: str
    ga_definition: str
    text_en: str
    text_ga: str
    age_band: str  # "infant" / "toddler" / "preschool"
    pedagogy_theme: str  # "wellbeing" / "identity_belonging" / "communicating" / "exploring_thinking"
    source_pdf: str
    page: int
    embedding: Annotated[NDArray, EMBEDDER]


_SPLITTER = RecursiveSplitter()


@coco.fn(memo=True)
async def _process_file(file: FileLike, table: lancedb.TableTarget[AistearChunk]) -> None:
    raw = await file.read()
    text = raw.decode("utf-8", errors="replace")
    chunks = _SPLITTER.split(text, chunk_size=1200, chunk_overlap=150, language="markdown")
    if not chunks:
        return
    embedder = coco.use_context(EMBEDDER)
    vecs = await asyncio.gather(*(embedder.embed(c.text) for c in chunks))
    file_name = pathlib.Path(str(file.file_path)).name
    for i, (chunk, vec) in enumerate(zip(chunks, vecs, strict=True)):
        table.declare_row(
            row=AistearChunk(
                chunk_id=f"{file_name}::{i}",
                subject="aistear",
                ga_term="",
                ga_definition="",
                text_en=chunk.text,
                text_ga="",
                age_band="",
                pedagogy_theme="",
                source_pdf=file_name,
                page=0,
                embedding=vec,
            )
        )


@coco.fn
async def _aistear_main(source_dir: pathlib.Path) -> None:
    table = await lancedb.mount_table_target(
        LANCE_DB,
        AISTEAR_TABLE_NAME,
        await lancedb.TableSchema.from_class(AistearChunk, primary_key=["chunk_id"]),
    )
    table.declare_vector_index(column="embedding")
    table.declare_fts_index(column="text_en")

    files = live_walk(
        source_dir,
        path_matcher=PatternFilePathMatcher(
            included_patterns=["**/*.pdf", "**/*.txt", "**/*.md"],
            excluded_patterns=list(COMMON_EXCLUDES),
        ),
    )
    await coco.mount_each(_process_file, files.items(), table)


aistear_app = coco.App(
    coco.AppConfig(name="ireland_aistear_embedding"),
    _aistear_main,
    source_dir=AISTEAR_RAW_ROOT,
)


__all__ = ["aistear_app", "AistearChunk", "AISTEAR_RAW_ROOT"]
