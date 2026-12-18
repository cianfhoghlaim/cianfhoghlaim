"""Canonical CocoIndex 1.3.1 + LanceDB 0.42.1 Hybrid Vector/BM25 Factory for British Isles Education.

Builds live incremental CocoIndex 1.3+ apps across all 8 British Isles subnations (`ie`, `eng`, `ni`, `sct`,
`wls`, `im`, `je`, `gg`), Primary & Secondary phases, and ISO languages (`en`, `ga`, `gd`, `sco`, `uls`,
`cy`, `gv`, `nrf`). Uses shared `LANCE_DB` and `EMBEDDER` (`google/embeddinggemma-2` 768-d Matryoshka) lifespan context keys and
declares dual vector + full-text BM25 indices for Reciprocal Rank Fusion (RRF) retrieval.
"""
from __future__ import annotations

import pathlib
from dataclasses import dataclass
from typing import Annotated

import cocoindex as coco
from cocoindex.connectors import lancedb, localfs
from cocoindex.ops.text import RecursiveSplitter
from cocoindex.resources.file import FileLike, PatternFilePathMatcher
from cocoindex.resources.id import IdGenerator
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import EMBEDDER, LANCE_DB, shared_lifespan

_SPLITTER = RecursiveSplitter()


@dataclass(frozen=True)
class BIEducationFlowSpec:
    app_name: str
    subnation_dir: str
    subnation_slug: str
    phase: str
    language: str
    description: str
    subdir_filter: str | None = None


@dataclass
class BIEducationChunk:
    chunk_id: str
    subnation_slug: str
    education_phase: str
    language: str
    source_path: str
    text: str
    embedding: Annotated[NDArray, EMBEDDER]


def _resolve_bi_downloads_root() -> pathlib.Path:
    import os

    env_root = os.getenv("BIEP_DOWNLOADS_ROOT")
    if env_root:
        return pathlib.Path(env_root)
    repo_root = pathlib.Path(__file__).resolve().parents[2]
    stedding_bi = repo_root.parent / "stedding" / "downloads" / "british_isles"
    return stedding_bi if stedding_bi.exists() else (repo_root / "downloads" / "british_isles")


def build_bi_education_app(spec: BIEducationFlowSpec) -> coco.App:
    table_name = f"cianfhoghlaim.{spec.subnation_slug}.education.{spec.phase}_{spec.language}_chunks"
    corpus_dir = _resolve_bi_downloads_root() / spec.subnation_dir
    if spec.subdir_filter and (corpus_dir / spec.subdir_filter).exists():
        corpus_dir = corpus_dir / spec.subdir_filter

    @coco.fn(memo=True)
    async def _process_file(file: FileLike, table: lancedb.TableTarget) -> None:
        text = await file.read_text()
        chunks = _SPLITTER.split(text, chunk_size=1800, chunk_overlap=300, language="markdown")
        id_gen = IdGenerator()
        embedder = coco.use_context(EMBEDDER)
        for chunk in chunks:
            vec = await embedder.embed(chunk.text)
            table.declare_row(
                row=BIEducationChunk(
                    chunk_id=await id_gen.next_id(f"{spec.app_name}:{file.file_path}:{chunk.text[:64]}"),
                    subnation_slug=spec.subnation_slug,
                    education_phase=spec.phase,
                    language=spec.language,
                    source_path=str(file.file_path),
                    text=chunk.text,
                    embedding=vec,
                )
            )

    _process_file.__name__ = f"process_{spec.app_name}_file"

    @coco.fn
    async def _app_main() -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=table_name,
            table_schema=await lancedb.TableSchema.from_class(
                BIEducationChunk,
                primary_key=["chunk_id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="text")

        files = localfs.walk_dir(
            corpus_dir,
            recursive=True,
            path_matcher=PatternFilePathMatcher(
                included_patterns=["**/*.md", "**/*.txt", "**/*.json"],
            ),
            live=True,
        )
        await coco.mount_each(_process_file, files.items(), target_table)

    _app_main.__name__ = f"{spec.app_name}_main"

    return coco.App(
        coco.AppConfig(name=spec.app_name),
        _app_main,
    )


__all__ = ["BIEducationChunk", "BIEducationFlowSpec", "build_bi_education_app", "shared_lifespan"]
