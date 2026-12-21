"""Códeolas Docs + Upstream Code Incremental Indexing Apps (CocoIndex 1.4).

Two CocoIndex 1.4 Apps sharing ``shared_lifespan`` (R1-R4 + R6 conformant):

1. ``CodeolasDocsIndex`` (table ``codeolas_chunks``):
   Indexes the Códeolas on-disk markdown mirror (``stedding/codeolas/mirror/``)
   — Wikipedia pages (lineage + Tuatha Celtic history), software-stack docs
   (``llms-full.txt``, release notes), and GitHub release/commit digests.
2. ``UpstreamCodeIndex`` (table ``upstream_code_chunks``):
   Indexes shallow-cloned upstream repositories (``stedding/codeolas/repos/``)
   marked ``clone: true`` in ``packages/codeolas/catalog/software_stack.yaml``.

CocoIndex 1.4 features used:
- ``live_walk`` (``localfs.walk_dir(..., live=True, debounce=, debounce_max_wait=)``)
- ``@coco.fn(memo=True)`` per-file processing + batched concurrent ``embed()``
- ``__coco_memo_type_id__`` stable memo type IDs (survive module moves/renames)
- ``RecursiveSplitter`` (Tree-sitter code-aware + markdown splitting)
- ``App.update(component_selector=...)`` targeted updates driven by ``codeolas sync``
- ``App.update(preview=True)`` dry-run preview showing additions & deletions
- ``coco.timeout(...)`` per-file deadline + ``coco.stats_group(...)`` per slice
- LanceDB ``declare_vector_index`` + ``declare_fts_index`` for hybrid RRF search
"""

from __future__ import annotations

import asyncio
import datetime
import os
import pathlib
import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Annotated, Any

import numpy as np
import structlog
import yaml
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    shared_lifespan,  # noqa: F401 — registers the canonical lifespan
)
from .._shared.live import COMMON_EXCLUDES, live_walk

logger = structlog.get_logger(__name__)

if COCOINDEX_AVAILABLE:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb  # type: ignore[import-not-found]
    from cocoindex.ops.text import (  # type: ignore[import-not-found]
        RecursiveSplitter,
        detect_code_language,
    )
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]
else:  # pragma: no cover
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    detect_code_language = None  # type: ignore[assignment]
    FileLike = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]
    IdGenerator = None  # type: ignore[assignment]

_REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
DEFAULT_MIRROR_ROOT = pathlib.Path(
    os.getenv("CODEOLAS_MIRROR_DIR", str(_REPO_ROOT / "stedding" / "codeolas" / "mirror"))
)
DEFAULT_REPOS_ROOT = pathlib.Path(
    os.getenv("CODEOLAS_REPOS_DIR", str(_REPO_ROOT / "stedding" / "codeolas" / "repos"))
)

DOCS_TABLE = "codeolas_chunks"
UPSTREAM_CODE_TABLE = "upstream_code_chunks"
_FRONT_MATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)

_UPSTREAM_CODE_INCLUDES = [
    "*.py",
    "*.rs",
    "*.ts",
    "*.tsx",
    "*.go",
    "*.md",
    "*.mdx",
    "*.baml",
    "*.toml",
]
_UPSTREAM_CODE_EXCLUDES = [
    *COMMON_EXCLUDES,
    "**/.*",
    "**/vendor/**",
    "**/testdata/**",
    "**/fixtures/**",
    "**/snapshots/**",
    "**/*.min.js",
    "**/*.lock",
]


@dataclass
class CodeolasChunk:
    """One embedded chunk of a Códeolas-mirrored doc, Wikipedia page, or release digest."""

    __coco_memo_type_id__ = "cianfhoghlaim.codeolas.CodeolasChunk/v1"

    id: int
    source_id: str
    domain: str
    kind: str
    title: str
    url: str
    licence: str
    fingerprint: str
    chunk_text: str
    chunk_start: int
    chunk_end: int
    embedding: Annotated[NDArray[np.float32], EMBEDDER] if COCOINDEX_AVAILABLE else Any  # type: ignore[valid-type]


@dataclass
class UpstreamCodeChunk:
    """One embedded chunk of a shallow-cloned upstream repository."""

    __coco_memo_type_id__ = "cianfhoghlaim.codeolas.UpstreamCodeChunk/v1"

    id: int
    repo_id: str
    path: str
    language: str
    filename: str
    chunk_text: str
    chunk_start: int
    chunk_end: int
    embedding: Annotated[NDArray[np.float32], EMBEDDER] if COCOINDEX_AVAILABLE else Any  # type: ignore[valid-type]


def parse_mirror_markdown(raw: str) -> tuple[dict[str, str], str]:
    """Split YAML front-matter and body from a Códeolas mirror file."""
    m = _FRONT_MATTER.match(raw)
    if not m:
        return {}, raw
    meta = yaml.safe_load(m.group(1)) or {}
    return {str(k): str(v) for k, v in meta.items()}, raw[m.end() :]


_splitter = RecursiveSplitter() if COCOINDEX_AVAILABLE else None  # type: ignore[misc]


if COCOINDEX_AVAILABLE:

    @coco.fn(memo=True)
    async def process_doc(
        file: FileLike,  # type: ignore[valid-type]
        table: lancedb.TableTarget,  # type: ignore[valid-type]
    ) -> int:
        """Chunk + batch-embed one Códeolas mirror markdown file."""
        raw = await file.read_text()
        meta, body = parse_mirror_markdown(raw)
        if not body.strip():
            return 0
        chunks = _splitter.split(  # type: ignore[union-attr]
            body, chunk_size=1200, chunk_overlap=150, language="markdown"
        )
        if not chunks:
            return 0
        embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]
        with coco.timeout(datetime.timedelta(seconds=60)):
            embeddings = await asyncio.gather(*(embedder.embed(c.text) for c in chunks))
        id_gen = IdGenerator()
        rel = file.file_path.path
        source_id = meta.get("source_id") or rel.stem
        domain = meta.get("domain") or (rel.parts[0] if len(rel.parts) > 1 else "unknown")
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            table.declare_row(
                row=CodeolasChunk(
                    id=await id_gen.next_id(f"{source_id}:{chunk.start.char_offset}:{chunk.text[:80]}"),
                    source_id=source_id,
                    domain=domain,
                    kind=meta.get("kind", ""),
                    title=meta.get("title", source_id),
                    url=meta.get("url", ""),
                    licence=meta.get("licence", ""),
                    fingerprint=meta.get("fingerprint", ""),
                    chunk_text=chunk.text,
                    chunk_start=chunk.start.char_offset,
                    chunk_end=chunk.end.char_offset,
                    embedding=embedding,
                )
            )
        return len(chunks)

    @coco.fn
    async def codeolas_docs_app_main(mirror_root: pathlib.Path) -> None:
        mirror_root.mkdir(parents=True, exist_ok=True)
        table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=DOCS_TABLE,
            table_schema=await lancedb.TableSchema.from_class(CodeolasChunk, primary_key=["id"]),
        )
        table.declare_vector_index(column="embedding")
        table.declare_fts_index(column="chunk_text")

        files = live_walk(
            mirror_root,
            path_matcher=PatternFilePathMatcher(
                included_patterns=["**/*.md"],
                excluded_patterns=list(COMMON_EXCLUDES),
            ),
            live=True,
        )
        with coco.stats_group("codeolas_docs"):
            await coco.mount_each(process_doc, files.items(), table)

    @coco.fn(memo=True)
    async def process_upstream_code_file(
        file: FileLike,  # type: ignore[valid-type]
        table: lancedb.TableTarget,  # type: ignore[valid-type]
        repos_root: pathlib.Path,
    ) -> int:
        """Chunk + batch-embed one file from a shallow-cloned upstream repository."""
        try:
            text = await file.read_text()
        except (UnicodeDecodeError, ValueError):
            return 0
        if not text.strip():
            return 0
        raw_path = file.file_path.path
        try:
            rel = raw_path.relative_to(repos_root)
        except ValueError:
            rel = raw_path
        repo_id = rel.parts[0] if len(rel.parts) > 1 else "unknown"
        language = detect_code_language(filename=rel.name)
        if language is None and rel.suffix in {".md", ".mdx", ".markdown"}:
            language = "markdown"
        chunks = _splitter.split(  # type: ignore[union-attr]
            text, chunk_size=1000, chunk_overlap=150, language=language
        )
        if not chunks:
            return 0
        embedder = coco.use_context(EMBEDDER)  # type: ignore[arg-type]
        with coco.timeout(datetime.timedelta(seconds=60)):
            embeddings = await asyncio.gather(*(embedder.embed(c.text) for c in chunks))
        id_gen = IdGenerator()
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            table.declare_row(
                row=UpstreamCodeChunk(
                    id=await id_gen.next_id(f"{rel.as_posix()}:{chunk.start.char_offset}:{chunk.text[:80]}"),
                    repo_id=repo_id,
                    path=rel.as_posix(),
                    language=language or "unknown",
                    filename=rel.name,
                    chunk_text=chunk.text,
                    chunk_start=chunk.start.char_offset,
                    chunk_end=chunk.end.char_offset,
                    embedding=embedding,
                )
            )
        return len(chunks)

    @coco.fn
    async def upstream_code_app_main(repos_root: pathlib.Path) -> None:
        repos_root.mkdir(parents=True, exist_ok=True)
        table = await lancedb.mount_table_target(
            LANCE_DB,  # type: ignore[arg-type]
            table_name=UPSTREAM_CODE_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                UpstreamCodeChunk, primary_key=["id"]
            ),
        )
        table.declare_vector_index(column="embedding")
        table.declare_fts_index(column="chunk_text")

        files = live_walk(
            repos_root,
            path_matcher=PatternFilePathMatcher(
                included_patterns=_UPSTREAM_CODE_INCLUDES,
                excluded_patterns=_UPSTREAM_CODE_EXCLUDES,
            ),
            live=True,
        )
        with coco.stats_group("upstream_code"):
            await coco.mount_each(process_upstream_code_file, files.items(), table, repos_root)

    def make_codeolas_docs_app(mirror_root: pathlib.Path | None = None) -> Any:
        return coco.App(
            coco.AppConfig(name="CodeolasDocsIndex"),
            codeolas_docs_app_main,
            mirror_root=mirror_root or DEFAULT_MIRROR_ROOT,
        )

    def make_upstream_code_app(repos_root: pathlib.Path | None = None) -> Any:
        return coco.App(
            coco.AppConfig(name="UpstreamCodeIndex"),
            upstream_code_app_main,
            repos_root=repos_root or DEFAULT_REPOS_ROOT,
        )

    def selector_paths(
        rel_paths: Iterable[str | pathlib.Path],
        *,
        processor: str = "process_doc",
    ) -> list[Any]:
        """Build CocoIndex 1.3+ ``StablePath`` selectors for ``App.update(component_selector=...)``."""
        out = []
        for p in rel_paths:
            key = pathlib.PurePosixPath(p).as_posix() if not isinstance(p, str) else p
            out.append(coco.ROOT_PATH / coco.Symbol(processor) / key)
        return out

    codeolas_docs_app = make_codeolas_docs_app()
    upstream_code_app = make_upstream_code_app()
else:  # pragma: no cover
    codeolas_docs_app = None
    upstream_code_app = None
    make_codeolas_docs_app = None  # type: ignore[assignment]
    make_upstream_code_app = None  # type: ignore[assignment]
    selector_paths = None  # type: ignore[assignment]


__all__ = [
    "COCOINDEX_AVAILABLE",
    "DEFAULT_MIRROR_ROOT",
    "DEFAULT_REPOS_ROOT",
    "DOCS_TABLE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_URI",
    "UPSTREAM_CODE_TABLE",
    "CodeolasChunk",
    "UpstreamCodeChunk",
    "codeolas_docs_app",
    "make_codeolas_docs_app",
    "make_upstream_code_app",
    "parse_mirror_markdown",
    "selector_paths",
    "upstream_code_app",
]
