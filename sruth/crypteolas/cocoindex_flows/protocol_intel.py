"""CocoIndex 1.4 Protocol Intelligence App for ``sruth/crypteolas``.

Indexes Web3 protocol specifications, EIPs, Foundry contract docs, x402 specs,
and Soulbound credential documentation into LanceDB with both vector and
full-text search (FTS) indexes.

Conforms strictly to CocoIndex 1.4 APIs:
- ``localfs.walk_dir(..., live=True, recursive=True, rescan_interval=..., debounce=..., debounce_max_wait=...)``
- ``__coco_memo_type_id__`` on memoized dataclasses
- ``lancedb.mount_table_target`` + ``declare_vector_index`` + ``declare_fts_index``
- ``coco.App(coco.AppConfig(name=...), main, ...)``
"""

from __future__ import annotations

import datetime
import os
import pathlib
from dataclasses import dataclass
from typing import Annotated, Any

import numpy as np
import structlog
from numpy.typing import NDArray

logger = structlog.get_logger(__name__)

try:
    import cocoindex as coco  # type: ignore[import-not-found]
    from cocoindex.connectors import (
        lancedb,  # type: ignore[import-not-found]
        localfs,  # type: ignore[import-not-found]
    )
    from cocoindex.ops.sentence_transformers import (  # type: ignore[import-not-found]
        SentenceTransformerEmbedder,
    )
    from cocoindex.ops.text import RecursiveSplitter  # type: ignore[import-not-found]
    from cocoindex.resources.file import (  # type: ignore[import-not-found]
        FileLike,
        PatternFilePathMatcher,
    )

    COCOINDEX_AVAILABLE = True
except ImportError as exc:
    logger.warning("crypteolas_cocoindex_unavailable", error=str(exc))
    COCOINDEX_AVAILABLE = False
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    localfs = None  # type: ignore[assignment]
    SentenceTransformerEmbedder = None  # type: ignore[assignment]
    RecursiveSplitter = None  # type: ignore[assignment]
    FileLike = None  # type: ignore[assignment]
    PatternFilePathMatcher = None  # type: ignore[assignment]

LANCEDB_URI = os.getenv("CRYPTEOLAS_LANCEDB_URI", "stedding/lancedb/crypteolas")
LANCEDB_TABLE = "crypteolas_protocol_intel"
EMBED_MODEL = os.getenv("CIANFHOGHLAIM_EMBED_MODEL", "google/embeddinggemma-2")
EMBED_DIM = int(os.getenv("CIANFHOGHLAIM_EMBED_DIM", "768"))

LIVE_DEBOUNCE = datetime.timedelta(
    milliseconds=int(os.getenv("COCOINDEX_LIVE_DEBOUNCE_MS", "250"))
)
LIVE_DEBOUNCE_MAX_WAIT = datetime.timedelta(
    seconds=float(os.getenv("COCOINDEX_LIVE_DEBOUNCE_MAX_WAIT_S", "5"))
)
RESCAN_INTERVAL = datetime.timedelta(
    seconds=int(os.getenv("COCOINDEX_RESCAN_SECS", "3600"))
)

DEFAULT_DOCS_ROOT = pathlib.Path(
    os.getenv(
        "CRYPTEOLAS_DOCS_ROOT",
        str(pathlib.Path(__file__).resolve().parents[1]),
    )
)

PROTOCOL_EXCLUDES: tuple[str, ...] = (
    "**/.git/**",
    "**/.venv/**",
    "**/node_modules/**",
    "**/__pycache__/**",
    "**/stedding/**",
    "**/dist/**",
    "**/build/**",
)


def live_walk(
    path: pathlib.Path | str,
    *,
    path_matcher: Any = None,
    live: bool = True,
    recursive: bool = True,
    rescan_interval: datetime.timedelta | None = RESCAN_INTERVAL,
    debounce: datetime.timedelta | None = LIVE_DEBOUNCE,
    debounce_max_wait: datetime.timedelta | None = LIVE_DEBOUNCE_MAX_WAIT,
) -> Any:
    """Wrap ``localfs.walk_dir`` with CocoIndex 1.4 live defaults."""
    if localfs is None:
        raise RuntimeError("cocoindex is not installed")
    resolved = pathlib.Path(path) if isinstance(path, str) else path
    return localfs.walk_dir(
        resolved,
        live=live,
        recursive=recursive,
        path_matcher=path_matcher,
        rescan_interval=rescan_interval,
        debounce=debounce,
        debounce_max_wait=debounce_max_wait,
    )


if COCOINDEX_AVAILABLE:
    EMBEDDER = coco.ContextKey[Any]("crypteolas_embedder")
    LANCE_DB = coco.ContextKey[Any]("crypteolas_lancedb")

    @coco.lifespan
    async def crypteolas_lifespan(builder: coco.EnvironmentBuilder) -> Any:
        embedder = SentenceTransformerEmbedder(EMBED_MODEL)
        conn = await lancedb.connect_async(LANCEDB_URI)
        builder.provide(EMBEDDER, embedder)
        builder.provide(LANCE_DB, conn)
        yield
else:
    EMBEDDER = None
    LANCE_DB = None


@dataclass
class ProtocolIntelChunk:
    """Indexed Web3 / DeFi / Soulbound protocol documentation chunk."""

    __coco_memo_type_id__ = "crypteolas.protocol_intel.ProtocolIntelChunk.v1"

    id: str
    source_path: str
    protocol_domain: str
    chunk_text: str
    embedding: Annotated[NDArray[np.float32], EMBED_DIM]


def classify_protocol_domain(source_path: str) -> str:
    """Classify a document path into a protocol intelligence domain."""
    lower = source_path.lower()
    if "x402" in lower or "payment" in lower:
        return "x402_payments"
    if "siwe" in lower or "4361" in lower:
        return "siwe_auth"
    if "soulbound" in lower or "achievement" in lower or "credential" in lower:
        return "soulbound_credentials"
    if "foundry" in lower or lower.endswith(".sol"):
        return "smart_contracts"
    return "defi_protocol_intel"


def _make_protocol_intel_app() -> Any:
    """Build the CocoIndex 1.4 Protocol Intelligence App (or None if unavailable)."""
    if not COCOINDEX_AVAILABLE:
        return None

    splitter = RecursiveSplitter()

    @coco.fn(memo=True)
    async def process_protocol_file(file: FileLike, target_table: Any) -> int:  # type: ignore[valid-type]
        try:
            text = await file.read_text()
        except (UnicodeDecodeError, ValueError):
            return 0
        if not text.strip():
            return 0

        rel_path = file.file_path.path.as_posix()
        domain = classify_protocol_domain(rel_path)
        embedder = coco.use_context(EMBEDDER)
        chunks = splitter.split(text, chunk_size=1200, chunk_overlap=180)
        written = 0
        for idx, chunk in enumerate(chunks):
            chunk_text = getattr(chunk, "text", str(chunk)).strip()
            if not chunk_text:
                continue
            vec = await embedder.embed(chunk_text)
            row = ProtocolIntelChunk(
                id=f"{rel_path}::{idx}",
                source_path=rel_path,
                protocol_domain=domain,
                chunk_text=chunk_text,
                embedding=np.asarray(vec, dtype=np.float32),
            )
            target_table.declare_row(row=row)
            written += 1
        return written

    @coco.fn
    async def protocol_intel_main(docs_root: pathlib.Path) -> None:
        target_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE,
            table_schema=await lancedb.TableSchema.from_class(
                ProtocolIntelChunk,
                primary_key=["id"],
            ),
        )
        target_table.declare_vector_index(column="embedding")
        target_table.declare_fts_index(column="chunk_text")

        files = live_walk(
            docs_root,
            path_matcher=PatternFilePathMatcher(
                included_patterns=["*.md", "*.sol", "*.yaml", "*.yml", "*.py"],
                excluded_patterns=list(PROTOCOL_EXCLUDES),
            ),
            live=True,
            recursive=True,
            rescan_interval=RESCAN_INTERVAL,
            debounce=LIVE_DEBOUNCE,
            debounce_max_wait=LIVE_DEBOUNCE_MAX_WAIT,
        )
        with coco.stats_group("crypteolas_protocol_intel"):
            await coco.mount_each(process_protocol_file, files.items(), target_table)

    return coco.App(
        coco.AppConfig(name="CrypteolasProtocolIntel"),
        protocol_intel_main,
        docs_root=DEFAULT_DOCS_ROOT,
    )


protocol_intel_app = _make_protocol_intel_app()

__all__ = [
    "COCOINDEX_AVAILABLE",
    "DEFAULT_DOCS_ROOT",
    "EMBED_DIM",
    "EMBED_MODEL",
    "LANCEDB_TABLE",
    "LANCEDB_URI",
    "LIVE_DEBOUNCE",
    "LIVE_DEBOUNCE_MAX_WAIT",
    "PROTOCOL_EXCLUDES",
    "RESCAN_INTERVAL",
    "ProtocolIntelChunk",
    "classify_protocol_domain",
    "live_walk",
    "protocol_intel_app",
]
