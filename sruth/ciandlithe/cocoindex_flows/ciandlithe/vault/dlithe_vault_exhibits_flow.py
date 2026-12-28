# CIANDLITHE — `cocoindex_flows/ciandlithe/vault/dlithe_vault_exhibits_flow.py`
#
# Per openspec/changes/2026-12-26-ciandlithe-ni-roi-lakehouse-fullstack-v1/
# tasks.md Task 4.3:
#   CocoIndex v1.4 flow spec/builder for private vault exhibits using
#   `google/embeddinggemma-2` (bfloat16/float32) + local-only LanceDB hybrid
#   vector/FTS RRF table (`ciandlithe_private_exhibits`).
#
# Licence: BUSL-1.1 v2 CIANDLITHE edition (per LICENSE.md)
#
# ZERO-EGRESS INVARIANT:
#   - Strictly enforces loopback/local paths only.
#   - Rejects remote cloud URI schemes (s3://, gs://, az://, md://, http(s)://
#     to non-loopback hosts, motherduck://, db://).
#   - Safe to import even when cocoindex / lancedb / GPU deps are unavailable.
"""Private vault exhibits CocoIndex v1.4 flow (`ciandlithe_private_exhibits`).

Builds and validates the zero-egress CocoIndex v1.4 + LanceDB hybrid
vector/FTS RRF pipeline over private vault exhibits using
``google/embeddinggemma-2`` (768-d Matryoshka, ``bfloat16``/``float32``).
"""

from __future__ import annotations

import json
import logging
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

# CocoIndex is optional — degrade gracefully for CI / offline environments.
try:
    import cocoindex as _coco  # type: ignore[import-not-found]

    from ..._shared import (
        DEFAULT_EMBED_DIM,
        DEFAULT_EMBED_MODEL,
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


TABLE_NAME = "ciandlithe_private_exhibits"
FLOW_NAME = "dlithe_vault_exhibits_flow"
EMBED_MODEL = DEFAULT_EMBED_MODEL
EMBED_DIM = DEFAULT_EMBED_DIM
DEFAULT_EMBED_DTYPE: Literal["bfloat16", "float32"] = "bfloat16"
DEFAULT_LOOPBACK_ENDPOINT = "http://127.0.0.1:8888/v1"
DEFAULT_VAULT_LANCE_DIR = os.environ.get(
    "CIANDLITHE_VAULT_LANCE_DIR",
    "./.lance/private_vault",
)

_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1"})
_ALLOWED_DTYPE_VALUES = frozenset({"bfloat16", "float32"})
_REMOTE_PATH_SCHEMES = frozenset(
    {"s3", "s3a", "gs", "gcs", "az", "abfs", "abfss", "http", "https", "md", "motherduck", "db", "ftp", "ftps"}
)


class ZeroEgressPathError(ValueError):
    """Raised when a private vault flow references a non-local path or remote endpoint."""


def assert_local_only_path(path_or_uri: str | Path) -> str:
    """Validate that a storage/LanceDB path is strictly local filesystem only.

    Rejects remote cloud schemes (``s3://``, ``gs://``, ``https://``, ``md://``,
    etc.) and returns the normalized string path.
    """
    raw = str(path_or_uri).strip()
    if not raw:
        raise ZeroEgressPathError("Private vault path must not be empty.")
    parsed = urlparse(raw)
    if parsed.scheme and parsed.scheme.lower() not in {"file"}:
        if parsed.scheme.lower() in _REMOTE_PATH_SCHEMES or parsed.netloc:
            raise ZeroEgressPathError(
                f"Zero-egress violation: remote path scheme '{parsed.scheme}://' is forbidden for {TABLE_NAME}."
            )
    if parsed.scheme.lower() == "file":
        if parsed.netloc and parsed.netloc.lower() not in _LOOPBACK_HOSTS:
            raise ZeroEgressPathError(
                f"Zero-egress violation: non-local file host '{parsed.netloc}' is forbidden."
            )
        return parsed.path
    return raw


def assert_loopback_endpoint(url: str) -> str:
    """Validate that an inference/embedding endpoint is strictly loopback-bound."""
    raw = url.strip()
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if parsed.scheme.lower() not in {"http", "https"} or host not in _LOOPBACK_HOSTS:
        raise ZeroEgressPathError(
            f"Zero-egress violation: endpoint '{raw}' must target loopback ({sorted(_LOOPBACK_HOSTS)})."
        )
    return raw


@dataclass(frozen=True)
class VaultFlowConfig:
    """Configuration for the zero-egress private vault CocoIndex v1.4 flow."""

    flow_name: str = FLOW_NAME
    table_name: str = TABLE_NAME
    embed_model: str = EMBED_MODEL
    embed_dim: int = EMBED_DIM
    embed_dtype: Literal["bfloat16", "float32"] = DEFAULT_EMBED_DTYPE
    lance_dir: str = DEFAULT_VAULT_LANCE_DIR
    loopback_endpoint: str = DEFAULT_LOOPBACK_ENDPOINT
    fts_column: str = "text"
    vector_column: str = "embedding"
    hybrid_rrf: bool = True
    rrf_k: int = 60
    clearance_zone: str = "PRIVATE_VAULT"
    zero_egress_enforced: bool = True

    def __post_init__(self) -> None:
        if self.embed_dtype not in _ALLOWED_DTYPE_VALUES:
            raise ValueError(f"Unsupported embed_dtype '{self.embed_dtype}'; expected one of {sorted(_ALLOWED_DTYPE_VALUES)}.")
        if self.clearance_zone.upper() != "PRIVATE_VAULT":
            raise ZeroEgressPathError("Private vault flow must remain in clearance_zone='PRIVATE_VAULT'.")
        assert_local_only_path(self.lance_dir)
        assert_loopback_endpoint(self.loopback_endpoint)


@dataclass
class VaultExhibitChunk:
    """One chunk of a private vault exhibit prepared for hybrid vector/FTS RRF indexing."""

    doc_id: str
    exhibit_id: str
    custody_sha256: str
    source_path: str
    page: int
    chunk_index: int
    text: str
    modality: str = "document"
    track_tag: str = "CIVIL_PART_I"
    table_name: str = TABLE_NAME
    embed_model: str = EMBED_MODEL
    embed_dim: int = EMBED_DIM
    embed_dtype: str = DEFAULT_EMBED_DTYPE
    clearance_zone: str = "PRIVATE_VAULT"
    zero_egress_enforced: bool = True
    char_count: int = 0


@dataclass
class VaultFlowResult:
    """Summary output of executing the private vault exhibits flow."""

    flow_name: str = FLOW_NAME
    table_name: str = TABLE_NAME
    embed_model: str = EMBED_MODEL
    embed_dim: int = EMBED_DIM
    embed_dtype: str = DEFAULT_EMBED_DTYPE
    lance_dir: str = DEFAULT_VAULT_LANCE_DIR
    total_exhibits: int = 0
    total_chunks: int = 0
    total_chars: int = 0
    zero_egress_enforced: bool = True
    chunks: list[VaultExhibitChunk] = field(default_factory=list)


def chunk_exhibit_text(
    text: str,
    target_chars: int = 1000,
    overlap_chars: int = 200,
) -> list[str]:
    """Plain-text chunker splitting on paragraphs then sentences with overlap."""
    if not text or not text.strip():
        return []
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for para in paragraphs:
        if len(current) + len(para) + 2 <= target_chars:
            current = f"{current}\n\n{para}".strip() if current else para
        else:
            if current:
                chunks.append(current)
            if len(para) > target_chars:
                sentences = [s.strip() for s in para.split(". ") if s.strip()]
                s_buf = ""
                for sentence in sentences:
                    if len(s_buf) + len(sentence) + 2 <= target_chars:
                        s_buf = f"{s_buf}. {sentence}".strip() if s_buf else sentence
                    else:
                        if s_buf:
                            chunks.append(s_buf)
                        s_buf = sentence
                current = s_buf
            else:
                current = para
    if current:
        chunks.append(current)
    if overlap_chars > 0 and len(chunks) > 1:
        overlapped: list[str] = [chunks[0]]
        for i in range(1, len(chunks)):
            tail = overlapped[-1][-overlap_chars:]
            overlapped.append(f"{tail}\n\n{chunks[i]}")
        chunks = overlapped
    return chunks


def build_vault_exhibits_flow_spec(
    config: VaultFlowConfig | None = None,
) -> dict[str, Any]:
    """Return the canonical CocoIndex v1.4 + LanceDB hybrid RRF flow specification."""
    cfg = config or VaultFlowConfig()
    lance_uri = f"{assert_local_only_path(cfg.lance_dir).rstrip('/')}/{cfg.table_name}.lance"
    return {
        "cocoindex_version": "1.4",
        "flow_name": cfg.flow_name,
        "table_name": cfg.table_name,
        "clearance_zone": cfg.clearance_zone,
        "zero_egress_enforced": True,
        "loopback_endpoint": cfg.loopback_endpoint,
        "embedder": {
            "model": cfg.embed_model,
            "dim": cfg.embed_dim,
            "dtype": cfg.embed_dtype,
            "local_only": True,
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


def hybrid_search_config(
    query: str,
    *,
    limit: int = 20,
    rrf_k: int = 60,
    table_name: str = TABLE_NAME,
) -> dict[str, Any]:
    """Build a deterministic LanceDB hybrid vector + FTS RRF query descriptor."""
    return {
        "table_name": table_name,
        "query": query,
        "mode": "hybrid_rrf",
        "vector_column": "embedding",
        "fts_column": "text",
        "rrf_k": rrf_k,
        "limit": limit,
        "local_only": True,
    }


def mount_private_exhibits_table(
    db: Any,
    config: VaultFlowConfig | None = None,
) -> dict[str, Any]:
    """Attach/describe the local LanceDB table target with vector + FTS indexes.

    Safe when ``cocoindex`` or ``lancedb`` is not installed; callers receive the
    declared mount spec along with ``mounted=False``.
    """
    cfg = config or VaultFlowConfig()
    spec = build_vault_exhibits_flow_spec(cfg)
    if not COCOINDEX_AVAILABLE or db is None:
        return {"mounted": False, "reason": "runtime_unavailable", "spec": spec}
    try:
        from cocoindex.connectors import lancedb as coco_lancedb  # type: ignore[import-not-found]

        target = coco_lancedb.mount_table_target(db, table_name=cfg.table_name)
        if hasattr(target, "declare_vector_index"):
            target.declare_vector_index(column=cfg.vector_column)
        if hasattr(target, "declare_fts_index"):
            target.declare_fts_index(column=cfg.fts_column)
        return {"mounted": True, "target": target, "spec": spec}
    except Exception as exc:  # noqa: BLE001
        logger.warning("vault_exhibits_mount_failed: %s", exc)
        return {"mounted": False, "reason": str(exc), "spec": spec}


def run_vault_exhibits_flow(
    records: list[dict[str, Any]] | None = None,
    *,
    config: VaultFlowConfig | None = None,
    write_to: Path | None = None,
    target_chars: int = 1000,
    overlap_chars: int = 200,
) -> VaultFlowResult:
    """Chunk private vault exhibit records and optionally write local JSONL output."""
    cfg = config or VaultFlowConfig()
    result = VaultFlowResult(
        flow_name=cfg.flow_name,
        table_name=cfg.table_name,
        embed_model=cfg.embed_model,
        embed_dim=cfg.embed_dim,
        embed_dtype=cfg.embed_dtype,
        lance_dir=cfg.lance_dir,
    )
    items = records or []
    result.total_exhibits = len(items)

    for idx, item in enumerate(items):
        exhibit_id = str(item.get("exhibit_id") or f"exhibit-{idx}")
        custody_sha256 = str(item.get("custody_sha256") or "")
        source_path = assert_local_only_path(str(item.get("source_path") or exhibit_id))
        page = int(item.get("page") or 0)
        modality = str(item.get("modality") or "document")
        track_tag = str(item.get("track_tag") or "CIVIL_PART_I")
        text = str(item.get("text") or "")

        for chunk_index, chunk_text in enumerate(
            chunk_exhibit_text(text, target_chars=target_chars, overlap_chars=overlap_chars)
        ):
            rec = VaultExhibitChunk(
                doc_id=f"{exhibit_id}#p{page}#c{chunk_index}",
                exhibit_id=exhibit_id,
                custody_sha256=custody_sha256,
                source_path=source_path,
                page=page,
                chunk_index=chunk_index,
                text=chunk_text,
                modality=modality,
                track_tag=track_tag,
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
        safe_out = Path(assert_local_only_path(write_to))
        safe_out.parent.mkdir(parents=True, exist_ok=True)
        with safe_out.open("w", encoding="utf-8") as fh:
            for chunk in result.chunks:
                fh.write(json.dumps(asdict(chunk), ensure_ascii=False) + "\n")

    return result


# ---------------------------------------------------------------------------
# CocoIndex v1.4 module-scope App (R2 contract)
# ---------------------------------------------------------------------------
if COCOINDEX_AVAILABLE:

    @_coco.fn(memo=True)  # type: ignore[misc]
    async def dlithe_vault_exhibits_flow(
        records: list[dict[str, Any]] | None = None,
        config: VaultFlowConfig | None = None,
    ) -> VaultFlowResult:
        """CocoIndex v1.4 processor for zero-egress private vault exhibits."""
        return run_vault_exhibits_flow(records=records, config=config)

    app = _coco.App(
        _coco.AppConfig(name="DlitheVaultExhibitsFlow"),
        dlithe_vault_exhibits_flow,
    )
else:
    app = None


EMAILS_TABLE_NAME = "ciandlithe_private_emails"


def build_vault_emails_flow_spec(
    config: VaultFlowConfig | None = None,
) -> dict[str, Any]:
    """Return the local-only CocoIndex v1.4 + LanceDB hybrid RRF spec for private vault emails."""
    base = config or VaultFlowConfig()
    email_cfg = VaultFlowConfig(
        flow_name="dlithe_vault_emails_flow",
        table_name=EMAILS_TABLE_NAME,
        embed_model=base.embed_model,
        embed_dim=base.embed_dim,
        embed_dtype=base.embed_dtype,
        lance_dir=base.lance_dir,
        loopback_endpoint=base.loopback_endpoint,
        fts_column="body_text",
        vector_column=base.vector_column,
        hybrid_rrf=True,
        rrf_k=base.rrf_k,
        clearance_zone="PRIVATE_VAULT",
        zero_egress_enforced=True,
    )
    return build_vault_exhibits_flow_spec(email_cfg)


__all__ = [
    "COCOINDEX_AVAILABLE",
    "DEFAULT_EMBED_DTYPE",
    "DEFAULT_LOOPBACK_ENDPOINT",
    "DEFAULT_VAULT_LANCE_DIR",
    "EMAILS_TABLE_NAME",
    "EMBED_DIM",
    "EMBED_MODEL",
    "FLOW_NAME",
    "TABLE_NAME",
    "VaultExhibitChunk",
    "VaultFlowConfig",
    "VaultFlowResult",
    "ZeroEgressPathError",
    "app",
    "assert_local_only_path",
    "assert_loopback_endpoint",
    "build_vault_emails_flow_spec",
    "build_vault_exhibits_flow_spec",
    "chunk_exhibit_text",
    "hybrid_search_config",
    "mount_private_exhibits_table",
    "run_vault_exhibits_flow",
]
