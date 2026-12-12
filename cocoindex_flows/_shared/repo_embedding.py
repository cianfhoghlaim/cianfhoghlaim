"""Repository Embedding Flow for Códeolas — CocoIndex v1 App.

Indexes repository source files into LanceDB (``codeolas_code_chunks``) using
CocoIndex v1 ``RecursiveSplitter``, the shared ``EMBEDDER``
(``google/embeddinggemma-2``), and hybrid vector + FTS indices.
"""

from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from cocoindex_flows._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBED_DIM,
    EMBED_MODEL,
    EMBEDDER,
    LANCE_DB,
    LANCEDB_URI,
    coco,
    coco_lancedb,
    shared_lifespan,
)
from cocoindex_flows._shared.languages import detect_language

logger = structlog.get_logger(__name__)

DEFAULT_REPO_PATH = os.getenv(
    "CODEOLAS_REPO_PATH",
    str(Path(__file__).resolve().parents[2]),
)
DEFAULT_LANCEDB_URI = os.getenv("LANCEDB_URI", LANCEDB_URI)
TABLE_NAME = "codeolas_code_chunks"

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


@dataclass
class CodeChunkRow:
    """One syntax-aware code chunk embedded for semantic search."""

    id: str
    file_path: str
    language: str
    chunk_type: str
    name: str
    start_line: int
    end_line: int
    text: str
    parent_name: str
    embedding: Annotated[NDArray, EMBEDDER]


def _chunk_code_text(
    content: str,
    file_path: str,
    max_chunk_size: int = 1200,
    overlap: int = 150,
) -> list[dict[str, Any]]:
    """Split source code into line-tracked chunks."""
    language = detect_language(file_path) or "text"
    if not content:
        return []
    lines = content.splitlines(keepends=True)
    chunks: list[dict[str, Any]] = []
    start_idx = 0
    while start_idx < len(lines):
        buf: list[str] = []
        chars = 0
        end_idx = start_idx
        while end_idx < len(lines) and (chars + len(lines[end_idx]) <= max_chunk_size or not buf):
            buf.append(lines[end_idx])
            chars += len(lines[end_idx])
            end_idx += 1
        text = "".join(buf)
        chunks.append(
            {
                "text": text,
                "chunk_type": "block",
                "name": Path(file_path).stem,
                "start_line": start_idx + 1,
                "end_line": end_idx,
                "parent_name": str(Path(file_path).parent.name),
                "language": language,
            }
        )
        if end_idx >= len(lines):
            break
        back = max(1, overlap // 60)
        start_idx = max(start_idx + 1, end_idx - back)
    return chunks


if COCOINDEX_AVAILABLE:
    from cocoindex.connectors import localfs
    from cocoindex.resources.file import FileLike, PatternFilePathMatcher

    @coco.fn(memo=True)
    async def process_repo_file(file: FileLike, table: Any) -> int:
        content = await file.read_text()
        file_path = str(file.file_path.path)
        chunks = _chunk_code_text(content, file_path)
        if not chunks:
            return 0
        embedder = coco.use_context(EMBEDDER)
        for idx, chunk in enumerate(chunks):
            chunk_id = hashlib.sha256(f"{file_path}:{idx}:{chunk['start_line']}".encode()).hexdigest()
            vector = await embedder.embed(chunk["text"], prompt_name="Document")
            table.declare_row(
                row=CodeChunkRow(
                    id=chunk_id,
                    file_path=file_path,
                    language=chunk["language"],
                    chunk_type=chunk["chunk_type"],
                    name=chunk["name"],
                    start_line=chunk["start_line"],
                    end_line=chunk["end_line"],
                    text=chunk["text"],
                    parent_name=chunk["parent_name"],
                    embedding=vector,
                )
            )
        return len(chunks)

    @coco.fn
    async def app_main(repo_path: Path = Path(DEFAULT_REPO_PATH)) -> None:
        target = await coco_lancedb.mount_table_target(
            LANCE_DB,
            table_name=TABLE_NAME,
            table_schema=await coco_lancedb.TableSchema.from_class(
                CodeChunkRow, primary_key=["id"]
            ),
        )
        target.declare_vector_index(column="embedding")
        target.declare_fts_index(column="text")
        files = localfs.walk_dir(
            repo_path,
            recursive=True,
            path_matcher=PatternFilePathMatcher(
                included_patterns=INCLUDE_PATTERNS,
                excluded_patterns=EXCLUDE_PATTERNS,
            ),
        )
        await coco.mount_each(process_repo_file, files.items(), target)

    app = coco.App(
        coco.AppConfig(name="RepoEmbedding"),
        app_main,
        repo_path=Path(DEFAULT_REPO_PATH),
    )
    repo_embedding_app = app
else:  # pragma: no cover
    app = None  # type: ignore[assignment]
    repo_embedding_app = None  # type: ignore[assignment]


def create_repo_embedding_flow() -> Any:
    """Return the canonical CocoIndex v1 repository embedding App."""
    return app


async def search_code(
    query: str,
    language: str | None = None,
    chunk_type: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Search indexed repository code chunks using semantic similarity."""
    import lancedb

    db = lancedb.connect(DEFAULT_LANCEDB_URI)
    try:
        table = db.open_table(TABLE_NAME)
    except Exception:
        return []

    if EMBED_MODEL == "google/embeddinggemma-2":
        from .embedder import EmbedderConfig, EmbeddingGemma2Embedder

        query_embedding = EmbeddingGemma2Embedder(
            EmbedderConfig(model_id=EMBED_MODEL, dims=EMBED_DIM)
        ).embed(query, role="query")
    else:
        from sentence_transformers import SentenceTransformer

        query_embedding = SentenceTransformer(EMBED_MODEL).encode(query).tolist()

    search = table.search(query_embedding).limit(limit)
    filters = []
    if language:
        filters.append(f"language = '{language}'")
    if chunk_type:
        filters.append(f"chunk_type = '{chunk_type}'")
    if filters:
        search = search.where(" AND ".join(filters))
    return search.to_pandas().to_dict("records")


__all__ = [
    "COCOINDEX_AVAILABLE",
    "DEFAULT_LANCEDB_URI",
    "DEFAULT_REPO_PATH",
    "EMBED_DIM",
    "EMBED_MODEL",
    "EXCLUDE_PATTERNS",
    "INCLUDE_PATTERNS",
    "TABLE_NAME",
    "CodeChunkRow",
    "app",
    "create_repo_embedding_flow",
    "repo_embedding_app",
    "search_code",
    "shared_lifespan",
]
