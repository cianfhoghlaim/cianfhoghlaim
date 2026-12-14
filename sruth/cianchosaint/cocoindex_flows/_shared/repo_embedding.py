# CIANCHOSAINT wholesale-copy of cianfhoghlaim/cianfhoghlaim @ main branch.
#
# Original: cianfhoghlaim/cianfhoghlaim (per the openspec/changes/cianchosaint-repo-bootstrap-v2/specs/cianchosaint-bootstrap-v2/spec.md).
# Migrated to cianchosaint: 2026-08-23
# Licence: BUSL-1.1 (per LICENSE.md)
#
# Part of the cianchosaint CocoIndex embedding layer. The env var
# names have been renamed CIANFHOGHLAIM_* -> CIANCHOSAINT_* per the
# cianchosaint-repo-bootstrap-v2 spec, Requirement: CocoIndex env var
# rename + R1-R4 conformance.

"""
Repository Embedding Flow for Códeolas.

CocoIndex flow that indexes the cianfhoghlaim repository:
1. Discovers source files
2. Chunks using TreeSitter (syntax-aware)
3. Embeds chunks using BGE-M3
4. Stores in LanceDB with FTS + vector indexes

Critical constraints from CLAUDE.md:
- DuckDB: SINGLE-THREADED ONLY
- Embeddings: BATCH MINIMUM 100
- HNSW Index: DROP before bulk >50 rows
"""

from __future__ import annotations

import asyncio
import logging
import os
from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Annotated, Any

from numpy.typing import NDArray

logger = logging.getLogger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import lancedb as coco_lancedb  # type: ignore[import-not-found]
    from cocoindex.connectors import localfs  # type: ignore[import-not-found]
    from cocoindex.ops.sentence_transformers import (  # type: ignore[import-not-found]
        SentenceTransformerEmbedder,
    )
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )
    from cocoindex.resources.id import IdGenerator  # type: ignore[import-not-found]

    COCOINDEX_AVAILABLE = True
except ImportError:  # pragma: no cover
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    coco_lancedb = None  # type: ignore[assignment]
    localfs = None  # type: ignore[assignment]
    SentenceTransformerEmbedder = None  # type: ignore[assignment,misc]
    FileLike = Any  # type: ignore[assignment,misc]
    PatternFilePathMatcher = None  # type: ignore[assignment,misc]
    IdGenerator = None  # type: ignore[assignment,misc]

# Default paths
DEFAULT_REPO_PATH = os.getenv(
    "CODEOLAS_REPO_PATH",
    str(Path(__file__).parent.parent.parent.parent.parent),  # cianfhoghlaim root
)
DEFAULT_LANCEDB_URI = os.getenv("LANCEDB_URI", "./storage/data/lancedb")

# Canonical embedder env knob: CIANCHOSAINT_EMBED_MODEL (per the
# centralized-model-registry openspec change). The previous hardcoded
# "BAAI/bge-m3" string was replaced with the env-driven default.
EMBED_MODEL = os.getenv("CIANCHOSAINT_EMBED_MODEL", "BAAI/bge-m3")

# File patterns to index
INCLUDE_PATTERNS = [
    "**/*.py",
    "**/*.ts",
    "**/*.tsx",
    "**/*.js",
    "**/*.jsx",
    "**/*.rs",
    "**/*.go",
    "**/*.md",
    "**/*.yaml",
    "**/*.yml",
    "**/*.toml",
    "**/*.json",
    "**/*.sql",
    "**/*.sh",
]

# Patterns to exclude
EXCLUDE_PATTERNS = [
    "**/node_modules/**",
    "**/.git/**",
    "**/dist/**",
    "**/build/**",
    "**/__pycache__/**",
    "**/.venv/**",
    "**/venv/**",
    "**/*.pyc",
    "**/target/**",
    "**/.next/**",
]

if COCOINDEX_AVAILABLE:
    LANCE_DB = coco.ContextKey[coco_lancedb.LanceAsyncConnection](
        "cianchosaint.codeolas.lance_db"
    )
    EMBEDDER = coco.ContextKey[SentenceTransformerEmbedder](
        "cianchosaint.codeolas.embedder",
        detect_change=True,
    )

    @coco.lifespan
    async def _repo_embedding_lifespan(
        builder: coco.EnvironmentBuilder,
    ) -> AsyncIterator[None]:
        conn = await coco_lancedb.connect_async(DEFAULT_LANCEDB_URI)
        builder.provide(LANCE_DB, conn)
        builder.provide(EMBEDDER, SentenceTransformerEmbedder(EMBED_MODEL))
        yield

    @dataclass
    class CodeChunkRow:
        __coco_memo_type_id__ = "cianchosaint.codeolas.CodeChunkRow/v1"
        id: int
        file_path: str
        language: str
        chunk_type: str
        name: str
        start_line: int
        end_line: int
        text: str
        parent_name: str | None
        embedding: Annotated[NDArray[Any], EMBEDDER]

    @coco.fn(memo=True)
    async def _process_code_file(
        file: FileLike,
        table: coco_lancedb.TableTarget,
    ) -> None:
        text = await file.read_text()
        file_path = str(file.file_path)
        chunks = _treesitter_chunk_transform(content=text, file_path=file_path)
        if not chunks:
            return
        embedder = coco.use_context(EMBEDDER)
        vecs = await asyncio.gather(*(embedder.embed(c["text"]) for c in chunks))
        id_gen = IdGenerator()
        for chunk, vec in zip(chunks, vecs, strict=True):
            table.declare_row(
                row=CodeChunkRow(
                    id=await id_gen.next_id(
                        f"{file_path}:{chunk['start_line']}:{chunk['end_line']}"
                    ),
                    file_path=file_path,
                    language=str(chunk["language"]),
                    chunk_type=str(chunk["chunk_type"]),
                    name=str(chunk["name"]),
                    start_line=int(chunk["start_line"]),
                    end_line=int(chunk["end_line"]),
                    text=str(chunk["text"]),
                    parent_name=chunk.get("parent_name"),
                    embedding=vec,
                )
            )

    @coco.fn
    async def _repo_embedding_main(repo_path: Path) -> None:
        table = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name="codeolas_code_chunks",
            table_schema=await coco_lancedb.TableSchema.from_class(
                CodeChunkRow, primary_key=["id"]
            ),
        )
        table.declare_vector_index(column="embedding", metric="cosine")
        table.declare_fts_index(column="text")
        files = localfs.walk_dir(
            repo_path,
            recursive=True,
            path_matcher=PatternFilePathMatcher(
                included_patterns=INCLUDE_PATTERNS,
                excluded_patterns=EXCLUDE_PATTERNS,
            ),
            rescan_interval=timedelta(hours=1),
            live=True,
        )
        await coco.mount_each(_process_code_file, files.items(), table)


def create_repo_embedding_flow(repo_path: str | Path = DEFAULT_REPO_PATH) -> Any:
    """Create the repository embedding CocoIndex 1.4 App."""
    if not COCOINDEX_AVAILABLE:
        msg = "cocoindex is not installed. Run: pip install cocoindex"
        raise ImportError(msg)
    return coco.App(
        coco.AppConfig(name="RepoEmbedding"),
        _repo_embedding_main,
        repo_path=Path(repo_path),
    )


repo_embedding_app: Any = create_repo_embedding_flow() if COCOINDEX_AVAILABLE else None


# CocoIndex v1 plain helper (migrated from v0 op.function)
def _treesitter_chunk_transform(
    content: str,
    file_path: str,
    max_chunk_size: int = 1200,
) -> list[dict[str, Any]]:
    """
    Transform file content into chunks using TreeSitter.

    Args:
        content: File content
        file_path: Path to file (for language detection)
        max_chunk_size: Maximum chunk size in characters

    Returns:
        List of chunk dictionaries
    """
    from .transforms.treesitter_chunking import chunk_code_file

    chunks = chunk_code_file(
        content=content,
        file_path=file_path,
        max_chunk_size=max_chunk_size,
    )

    return [
        {
            "text": chunk.text,
            "chunk_type": chunk.chunk_type.value,
            "name": chunk.name,
            "start_line": chunk.start_line,
            "end_line": chunk.end_line,
            "parent_name": chunk.parent_name,
            "language": chunk.language,
        }
        for chunk in chunks
    ]


# Query handler for semantic search
async def search_code(
    query: str,
    language: str | None = None,
    chunk_type: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """
    Search code using semantic similarity.

    Args:
        query: Search query text
        language: Filter by programming language
        chunk_type: Filter by chunk type (function, class, etc.)
        limit: Maximum results to return

    Returns:
        List of matching code chunks with scores
    """
    try:
        import lancedb
        from sentence_transformers import SentenceTransformer
    except ImportError as exc:
        msg = (
            "Required packages not installed. Run: "
            "pip install lancedb sentence-transformers"
        )
        raise ImportError(msg) from exc

    # Connect to LanceDB
    db = lancedb.connect(DEFAULT_LANCEDB_URI)

    try:
        table = db.open_table("codeolas_code_chunks")
    except Exception:
        return []

    # Generate query embedding (canonical env knob CIANCHOSAINT_EMBED_MODEL
    # is honoured; previous hardcoded "BAAI/bge-m3" was replaced).
    model = SentenceTransformer(EMBED_MODEL)
    query_embedding = model.encode(query).tolist()

    # Build search
    search = table.search(query_embedding).limit(limit)

    # Apply filters
    filters = []
    if language:
        filters.append(f"language = '{language}'")
    if chunk_type:
        filters.append(f"chunk_type = '{chunk_type}'")

    if filters:
        search = search.where(" AND ".join(filters))

    # Execute and return results
    results = search.to_pandas()
    return results.to_dict("records")


# Convenience function to run the flow
def run_indexing() -> None:
    """Run the repository indexing flow."""
    if not COCOINDEX_AVAILABLE:
        msg = "cocoindex is not installed. Run: pip install cocoindex"
        raise ImportError(msg)

    app = create_repo_embedding_flow()
    coco.start()
    try:
        app.update()
    finally:
        coco.stop()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_indexing()
