"""dlt_sources.destinations.lancedb — Canonical LanceDB & Lance destination factory.

Configures DLT 1.28+ `lancedb` and `lance` vector destinations rooted at
`stedding/lancedb` (or `CIANFHOGHLAIM_LANCEDB_URI`) using the shared
768-d `google/embeddinggemma-2` / `BAAI/bge-m3` embedding contract.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import dlt

DEFAULT_LANCEDB_URI = "./stedding/lancedb"


def get_lancedb_destination(
    uri: str | Path | None = None,
    *,
    api_key: str | None = None,
    embedding_model_provider: str | None = None,
    embedding_model: str | None = None,
) -> Any:
    """Return a configured `dlt.destinations.lancedb` destination."""
    resolved_uri = str(
        uri
        or os.environ.get("CIANFHOGHLAIM_LANCEDB_URI")
        or os.environ.get("LANCEDB_URI")
        or DEFAULT_LANCEDB_URI
    )
    if not resolved_uri.startswith(("db://", "s3://", "gs://", "az://")):
        Path(resolved_uri).mkdir(parents=True, exist_ok=True)

    kwargs: dict[str, Any] = {}
    if api_key or os.environ.get("LANCEDB_API_KEY"):
        kwargs["credentials"] = {
            "uri": resolved_uri,
            "api_key": api_key or os.environ.get("LANCEDB_API_KEY"),
        }
    else:
        kwargs["credentials"] = {"uri": resolved_uri}

    if embedding_model_provider:
        kwargs["embedding_model_provider"] = embedding_model_provider
    if embedding_model:
        kwargs["embedding_model"] = embedding_model

    return dlt.destinations.lancedb(**kwargs)


__all__ = ["DEFAULT_LANCEDB_URI", "get_lancedb_destination"]
