"""Aistear (Early Years) — CocoIndex 1.4 App (mounts `cianfhoghlaim.ireland.education.aistear`)."""

from __future__ import annotations

import asyncio
import os
import pathlib
from dataclasses import dataclass
from typing import Annotated, Any

import cocoindex as coco
from cocoindex.connectors import lancedb
from cocoindex.ops.text import RecursiveSplitter
from cocoindex.resources.file import FileLike, PatternFilePathMatcher
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import EMBEDDER, LANCE_DB, shared_lifespan
from cocoindex_flows._shared.ducklake_source import read_ducklake_rows
from cocoindex_flows._shared.live import COMMON_EXCLUDES, live_walk

AISTEAR_RAW_ROOT: pathlib.Path = pathlib.Path(
    os.environ.get(
        "BI_EP_AISTEAR_RAW_ROOT",
        str(pathlib.Path.cwd() / "stedding" / "site_scrape_samples" / "aistear"),
    )
)

AISTEAR_TABLE_NAME = "cianfhoghlaim.ireland.education.aistear"


@dataclass(frozen=True)
class AistearChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.ireland.education.AistearChunk/v1"

    chunk_id: str
    subject: str
    ga_term: str
    ga_definition: str
    text_en: str
    text_ga: str
    age_band: str
    pedagogy_theme: str
    source_pdf: str
    page: int
    embedding: Annotated[NDArray[Any], EMBEDDER]


_SPLITTER = RecursiveSplitter()


@coco.fn(memo=True)
async def _process_file(file: FileLike, table: lancedb.TableTarget[AistearChunk]) -> None:
    raw = await file.read()
    text = raw.decode("utf-8", errors="replace")
    chunks = _SPLITTER.split(text, chunk_size=1200, chunk_overlap=150, language="markdown")
    if not chunks:
        return
    embedder = coco.use_context(EMBEDDER)
    vecs = await asyncio.gather(*(embedder.embed(c.text, prompt_name="Document") for c in chunks))
    file_name = pathlib.Path(str(file.file_path)).name
    for idx, (chunk, vec) in enumerate(zip(chunks, vecs, strict=True)):
        table.declare_row(
            row=AistearChunk(
                chunk_id=f"{file_name}::{idx}",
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

    for idx, row in enumerate(read_ducklake_rows("cianfhoghlaim.ireland.education.aistear")):
        text_en = str(row.get("text_en") or row.get("markdown_text") or row.get("text") or "")
        if not text_en.strip():
            continue
        vec = await coco.use_context(EMBEDDER).embed(text_en, prompt_name="Document")
        table.declare_row(
            row=AistearChunk(
                chunk_id=str(row.get("chunk_id") or f"ducklake::{idx}"),
                subject="aistear",
                ga_term=str(row.get("ga_term") or ""),
                ga_definition=str(row.get("ga_definition") or ""),
                text_en=text_en,
                text_ga=str(row.get("text_ga") or ""),
                age_band=str(row.get("age_band") or ""),
                pedagogy_theme=str(row.get("pedagogy_theme") or ""),
                source_pdf=str(row.get("source_pdf") or row.get("filename") or "ducklake"),
                page=int(row.get("page", 0) or 0),
                embedding=vec,
            )
        )

    if source_dir.is_dir():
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
app = aistear_app

__all__ = [
    "AISTEAR_RAW_ROOT",
    "AISTEAR_TABLE_NAME",
    "AistearChunk",
    "aistear_app",
    "app",
    "shared_lifespan",
]
