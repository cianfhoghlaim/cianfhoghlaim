# CIANDLITHE — `cocoindex_flows/ciandlithe/corpus/ni_public_law_flow.py`
#
# Per openspec/changes/2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-v1/
# tasks.md Task 4.3:
#   CocoIndex v1.4 flow spec/builder for the NI public-law OSINT corpus
#   (`ciandlithe_ni_public_law`, `google/embeddinggemma-2` + LanceDB hybrid
#   vector/FTS RRF).
#
# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
#
# Per LICENSE.md §3.8 + §5.2:
#   - osint_ceiling_enforced = True (always)
#   - analyst_review_required = True (always)
#   - PoI clause: non-public individuals are never named
"""NI public-law OSINT corpus CocoIndex v1.4 flow (`ciandlithe_ni_public_law`).

Indexes public NI judgments, tribunal decisions, statutes, Equality Commission
DDA 1995 guidance, and NIPSO reports into a LanceDB hybrid vector/FTS RRF table
using ``google/embeddinggemma-2`` (768-d Matryoshka, ``bfloat16``/``float32``).
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from .leabharlann_law_flow import _chunk_text

logger = logging.getLogger(__name__)

# CocoIndex is optional — degrade gracefully.
try:
    import cocoindex as _coco  # type: ignore[import-not-found]

    from ..._shared import (
        DEFAULT_EMBED_DIM,
        DEFAULT_EMBED_MODEL,
        DEFAULT_LANCE_DIR,
        EMBEDDER,  # noqa: F401
        LANCE_DB,  # noqa: F401
        shared_lifespan,  # noqa: F401
    )

    COCOINDEX_AVAILABLE = True
except ImportError:
    COCOINDEX_AVAILABLE = False
    _coco = None  # type: ignore[assignment]
    DEFAULT_EMBED_MODEL = os.environ.get("CIANDLITHE_EMBED_MODEL", "google/embeddinggemma-2")
    DEFAULT_EMBED_DIM = int(os.environ.get("CIANDLITHE_EMBED_DIM", "768"))
    DEFAULT_LANCE_DIR = os.environ.get("CIANDLITHE_LANCE_DIR", "./.lance")


TABLE_NAME = "ciandlithe_ni_public_law"
FLOW_NAME = "ni_public_law_flow"
EMBED_MODEL = DEFAULT_EMBED_MODEL
EMBED_DIM = DEFAULT_EMBED_DIM
DEFAULT_EMBED_DTYPE: Literal["bfloat16", "float32"] = "bfloat16"

NI_PUBLIC_LAW_SOURCES: tuple[str, ...] = (
    "courtsni",
    "judiciaryni",
    "bailii_ni",
    "oitfet_ni",
    "equalityni_dda",
    "nipso_ni",
)

_ALLOWED_DTYPE_VALUES = frozenset({"bfloat16", "float32"})


@dataclass(frozen=True)
class NIPublicLawFlowConfig:
    """Configuration for the NI public-law OSINT CocoIndex v1.4 flow."""

    flow_name: str = FLOW_NAME
    table_name: str = TABLE_NAME
    embed_model: str = EMBED_MODEL
    embed_dim: int = EMBED_DIM
    embed_dtype: Literal["bfloat16", "float32"] = DEFAULT_EMBED_DTYPE
    lance_dir: str = DEFAULT_LANCE_DIR
    fts_column: str = "text"
    vector_column: str = "embedding"
    hybrid_rrf: bool = True
    rrf_k: int = 60
    jurisdiction: str = "NI"
    sources: tuple[str, ...] = NI_PUBLIC_LAW_SOURCES
    osint_ceiling_enforced: bool = True
    analyst_review_required: bool = True

    def __post_init__(self) -> None:
        if self.embed_dtype not in _ALLOWED_DTYPE_VALUES:
            raise ValueError(f"Unsupported embed_dtype '{self.embed_dtype}'; expected one of {sorted(_ALLOWED_DTYPE_VALUES)}.")


@dataclass
class NIPublicLawChunk:
    """One chunk of an NI public-law OSINT document."""

    doc_id: str
    source: str
    citation: str
    title: str
    source_url: str
    decision_date: str
    chunk_index: int
    text: str
    jurisdiction: str = "NI"
    table_name: str = TABLE_NAME
    embed_model: str = EMBED_MODEL
    embed_dim: int = EMBED_DIM
    embed_dtype: str = DEFAULT_EMBED_DTYPE
    osint_ceiling_enforced: bool = True
    analyst_review_required: bool = True
    char_count: int = 0


@dataclass
class NIPublicLawFlowResult:
    """Summary output of executing the NI public-law OSINT flow."""

    flow_name: str = FLOW_NAME
    table_name: str = TABLE_NAME
    embed_model: str = EMBED_MODEL
    embed_dim: int = EMBED_DIM
    embed_dtype: str = DEFAULT_EMBED_DTYPE
    total_documents: int = 0
    total_chunks: int = 0
    total_chars: int = 0
    chunks: list[NIPublicLawChunk] = field(default_factory=list)


def build_ni_public_law_flow_spec(
    config: NIPublicLawFlowConfig | None = None,
) -> dict[str, Any]:
    """Return the canonical CocoIndex v1.4 + LanceDB hybrid RRF flow specification."""
    cfg = config or NIPublicLawFlowConfig()
    lance_uri = f"{cfg.lance_dir.rstrip('/')}/{cfg.table_name}.lance"
    return {
        "cocoindex_version": "1.4",
        "flow_name": cfg.flow_name,
        "table_name": cfg.table_name,
        "jurisdiction": cfg.jurisdiction,
        "sources": list(cfg.sources),
        "osint_ceiling_enforced": True,
        "analyst_review_required": True,
        "embedder": {
            "model": cfg.embed_model,
            "dim": cfg.embed_dim,
            "dtype": cfg.embed_dtype,
        },
        "target": {
            "backend": "lancedb",
            "uri": lance_uri,
            "table_name": cfg.table_name,
            "vector_column": cfg.vector_column,
            "fts_column": cfg.fts_column,
            "vector_index": {"type": "HNSW", "metric": "cosine"},
            "fts_index": {"enabled": True, "language": "en"},
            "hybrid_rrf": {"enabled": cfg.hybrid_rrf, "k": cfg.rrf_k},
        },
        "incremental": {
            "live": True,
            "memo": True,
        },
    }


def _load_markdown_docs_from_root(root: Path) -> list[dict[str, Any]]:
    """Read local Markdown/JSONL NI public-law corpus snapshots if present."""
    if not root.exists():
        return []
    docs: list[dict[str, Any]] = []
    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in {".md", ".txt"}):
        text = path.read_text(encoding="utf-8", errors="replace")
        if not text.strip():
            continue
        source = next((s for s in NI_PUBLIC_LAW_SOURCES if s in path.parts or s in path.name.lower()), "bailii_ni")
        docs.append(
            {
                "doc_id": path.stem,
                "source": source,
                "citation": path.stem,
                "title": path.stem.replace("_", " "),
                "source_url": str(path),
                "decision_date": "",
                "text": text,
            }
        )
    return docs


def run_ni_public_law_flow(
    documents: list[dict[str, Any]] | None = None,
    *,
    root: Path | None = None,
    config: NIPublicLawFlowConfig | None = None,
    write_to: Path | None = None,
    target_chars: int = 1000,
    overlap_chars: int = 200,
) -> NIPublicLawFlowResult:
    """Chunk NI public-law OSINT documents and optionally write JSONL output."""
    cfg = config or NIPublicLawFlowConfig()
    result = NIPublicLawFlowResult(
        flow_name=cfg.flow_name,
        table_name=cfg.table_name,
        embed_model=cfg.embed_model,
        embed_dim=cfg.embed_dim,
        embed_dtype=cfg.embed_dtype,
    )

    items = documents if documents is not None else (_load_markdown_docs_from_root(root) if root is not None else [])
    result.total_documents = len(items)

    for idx, item in enumerate(items):
        base_id = str(item.get("doc_id") or f"ni-law-{idx}")
        source = str(item.get("source") or "bailii_ni")
        citation = str(item.get("citation") or base_id)
        title = str(item.get("title") or citation)
        source_url = str(item.get("source_url") or "")
        decision_date = str(item.get("decision_date") or "")
        text = str(item.get("text") or "")

        for chunk_index, chunk_text in enumerate(
            _chunk_text(text, target_chars=target_chars, overlap_chars=overlap_chars)
        ):
            rec = NIPublicLawChunk(
                doc_id=f"{base_id}#{chunk_index}",
                source=source,
                citation=citation,
                title=title,
                source_url=source_url,
                decision_date=decision_date,
                chunk_index=chunk_index,
                text=chunk_text,
                jurisdiction=cfg.jurisdiction,
                table_name=cfg.table_name,
                embed_model=cfg.embed_model,
                embed_dim=cfg.embed_dim,
                embed_dtype=cfg.embed_dtype,
                char_count=len(chunk_text),
            )
            result.chunks.append(rec)
            result.total_chunks += 1
            result.total_chars += rec.char_count

    if write_to is not None:
        write_to.parent.mkdir(parents=True, exist_ok=True)
        with write_to.open("w", encoding="utf-8") as fh:
            for chunk in result.chunks:
                fh.write(json.dumps(asdict(chunk), ensure_ascii=False) + "\n")

    return result


# ---------------------------------------------------------------------------
# CocoIndex v1.4 module-scope App (R2 contract)
# ---------------------------------------------------------------------------
if COCOINDEX_AVAILABLE:

    @_coco.fn(memo=True)  # type: ignore[misc]
    async def ni_public_law_flow(
        documents: list[dict[str, Any]] | None = None,
        root: Path | None = None,
        config: NIPublicLawFlowConfig | None = None,
    ) -> NIPublicLawFlowResult:
        """CocoIndex v1.4 processor for the NI public-law OSINT corpus."""
        return run_ni_public_law_flow(documents=documents, root=root, config=config)

    app = _coco.App(
        _coco.AppConfig(name="NIPublicLawFlow"),
        ni_public_law_flow,
    )
else:
    app = None


__all__ = [
    "COCOINDEX_AVAILABLE",
    "DEFAULT_EMBED_DTYPE",
    "EMBED_DIM",
    "EMBED_MODEL",
    "FLOW_NAME",
    "NI_PUBLIC_LAW_SOURCES",
    "NIPublicLawChunk",
    "NIPublicLawFlowConfig",
    "NIPublicLawFlowResult",
    "TABLE_NAME",
    "app",
    "build_ni_public_law_flow_spec",
    "run_ni_public_law_flow",
]
