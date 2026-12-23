"""England UK NCCE Learning Graphs — Grid-Aware Converter & CocoIndex 1.4 App.

Unifies `uk_ncce/learning_graphs_app.py` with `curriculum/england/`:
1. Preserves `run(raw_root, md_root)`, `RAW_ROOT`, `MD_ROOT`, `PDF_ARTEFACTS` for grid-aware
   Docling PDF -> Markdown table conversion (`row x column`).
2. Implements a full R1-R4 CocoIndex 1.4 App (`learning_graphs_app` / `app`) embedding
   converted & DuckLake NCCE learning-graph markdown via `EMBEDDER` (`google/embeddinggemma-2`, 768-d)
   into `cianfhoghlaim.england.ncce.learning_graphs_chunks` with vector + BM25 FTS indices.
"""

from __future__ import annotations

import hashlib
import logging
import os
import pathlib
import sys
from dataclasses import dataclass
from typing import Annotated, Any

from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from cocoindex_flows._shared.ducklake_source import read_ducklake_rows
from cocoindex_flows._shared.live import COMMON_EXCLUDES, live_walk

logger = logging.getLogger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.ops.text import RecursiveSplitter  # type: ignore[import-not-found]
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )
except ImportError:  # pragma: no cover
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    FileLike = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]

LANCEDB_TABLE = "cianfhoghlaim.england.ncce.learning_graphs_chunks"

RAW_ROOT: pathlib.Path = pathlib.Path(
    os.environ.get(
        "BI_EP_NCCE_RAW_ROOT",
        pathlib.Path.cwd() / "data" / "bi_ep" / "syllabi_raw" / "uk_ncce" / "curriculum",
    )
)

MD_ROOT: pathlib.Path = pathlib.Path(
    os.environ.get(
        "BI_EP_NCCE_MD_ROOT",
        pathlib.Path.cwd() / "data" / "bi_ep" / "syllabi_md" / "uk_ncce",
    )
)

PDF_ARTEFACTS: tuple[str, ...] = (
    "learning_graph_intro_to_python_programming_y8.pdf",
    "learning_graph_introduction_to_scratch_y7.pdf",
    "learning_graph_introduction_to_variables_y6.pdf",
    "pedagogy_principles.pdf",
    "computing_journey_y7_to_y11.pdf",
)


def _output_path_for(
    artefact_path: pathlib.Path,
    *,
    raw_root: pathlib.Path,
    md_root: pathlib.Path,
) -> pathlib.Path:
    relative = artefact_path.relative_to(raw_root)
    return md_root / relative.with_suffix(".md")


def _process_one_artefact(
    artefact_path: pathlib.Path,
    *,
    raw_root: pathlib.Path,
    md_root: pathlib.Path,
) -> pathlib.Path | None:
    try:
        from cocoindex_flows._shared._docling_grid_segmenter import extract_markdown_with_grid
    except ImportError as exc:
        logger.warning("ncce_learning_graphs: %s; skipping %s", exc, artefact_path)
        return None

    try:
        markdown = extract_markdown_with_grid(artefact_path)
    except Exception as exc:
        logger.warning("ncce_learning_graphs: failed to extract %s: %s", artefact_path, exc)
        return None

    output_path = _output_path_for(artefact_path, raw_root=raw_root, md_root=md_root)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(markdown, encoding="utf-8")
    return output_path


def run(
    raw_root: pathlib.Path | None = None,
    md_root: pathlib.Path | None = None,
) -> list[pathlib.Path]:
    """Convert all 5 NCCE PDF artefacts to grid-aware Markdown."""
    resolved_raw = raw_root or RAW_ROOT
    resolved_md = md_root or MD_ROOT
    written: list[pathlib.Path] = []
    for suffix in PDF_ARTEFACTS:
        artefact = resolved_raw / suffix
        if not artefact.exists():
            continue
        out = _process_one_artefact(artefact, raw_root=resolved_raw, md_root=resolved_md)
        if out is not None:
            written.append(out)
    return written


@dataclass
class NCCELearningGraphChunk:
    __coco_memo_type_id__ = "cianfhoghlaim.england.ncce.NCCELearningGraphChunk/v1"

    chunk_id: str
    artefact_name: str
    chunk_index: int
    text: str
    embedding: Annotated[NDArray[Any], EMBEDDER]


if COCOINDEX_AVAILABLE:
    _SPLITTER = RecursiveSplitter()

    @coco.fn(memo=True)
    async def process_learning_graph_markdown(
        artefact_name: str,
        markdown: str,
        target: lancedb.TableTarget[NCCELearningGraphChunk],
    ) -> None:
        chunks = _SPLITTER.split(markdown, chunk_size=1400, chunk_overlap=200, language="markdown")
        embedder = coco.use_context(EMBEDDER)
        for idx, chunk in enumerate(chunks):
            if not chunk.text.strip():
                continue
            cid = hashlib.sha256(f"{artefact_name}:{idx}:{chunk.text[:64]}".encode()).hexdigest()[
                :24
            ]
            vec = await embedder.embed(chunk.text, prompt_name="Document")
            target.declare_row(
                row=NCCELearningGraphChunk(
                    chunk_id=cid,
                    artefact_name=artefact_name,
                    chunk_index=idx,
                    text=chunk.text,
                    embedding=vec,
                )
            )

    @coco.fn(memo=True)
    async def process_learning_graph_file(
        file: FileLike,
        target: lancedb.TableTarget[NCCELearningGraphChunk],
    ) -> None:
        raw = await file.read_text()
        if raw.strip():
            await process_learning_graph_markdown(
                pathlib.PurePath(str(file.file_path)).name,
                raw,
                target,
            )

    @coco.fn
    async def app_main(md_root: pathlib.Path = MD_ROOT) -> None:
        target = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                NCCELearningGraphChunk,
                primary_key=["chunk_id"],
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")

        for row in read_ducklake_rows(
            ("cianfhoghlaim.england.ncce_learning_graphs", "ncce_learning_graphs.graphs")
        ):
            body = str(row.get("markdown_text") or row.get("text") or "")
            name = str(row.get("filename") or row.get("graph_id") or "learning_graph")
            if body.strip():
                await process_learning_graph_markdown(name, body, target)

        if md_root.is_dir():
            files = live_walk(
                md_root,
                path_matcher=PatternFilePathMatcher(
                    included_patterns=["**/*.md"],
                    excluded_patterns=list(COMMON_EXCLUDES),
                ),
            )
            await coco.mount_each(process_learning_graph_file, files.items(), target)

    learning_graphs_app = coco.App(
        coco.AppConfig(name="ncce_learning_graphs_embedding"),
        app_main,
        md_root=MD_ROOT,
    )
    app = learning_graphs_app
else:  # pragma: no cover
    learning_graphs_app = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]

__all__ = [
    "COCOINDEX_AVAILABLE",
    "LANCEDB_TABLE",
    "MD_ROOT",
    "PDF_ARTEFACTS",
    "RAW_ROOT",
    "NCCELearningGraphChunk",
    "_output_path_for",
    "app",
    "learning_graphs_app",
    "run",
    "shared_lifespan",
]


if __name__ == "__main__":  # pragma: no cover
    logging.basicConfig(level=logging.INFO)
    written_files = run()
    print(f"Wrote {len(written_files)} files", file=sys.stderr)
