"""Shared httpx client factory & local-scrape-first helper for DLT sources."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import httpx


def use_local_scrapes() -> bool:
    """Return True when USE_LOCAL_SCRAPES is enabled (cache-first ingest testing)."""
    return os.getenv("USE_LOCAL_SCRAPES", "false").lower() in {"1", "true", "yes"}


def build_http_client(
    base_url: str = "",
    *,
    timeout: float = 30.0,
    headers: dict[str, str] | None = None,
    follow_redirects: bool = True,
    **kwargs: Any,
) -> httpx.Client:
    """Construct a standardized ``httpx.Client`` with Cianfhoghlaim User-Agent."""
    merged_headers = {
        "User-Agent": "cianfhoghlaim-dlt/0.4 (+https://cianfhoghlaim.ie)",
        **(headers or {}),
    }
    return httpx.Client(
        base_url=base_url,
        timeout=timeout,
        headers=merged_headers,
        follow_redirects=follow_redirects,
        **kwargs,
    )


def local_ingest_cache_dir(repo_root: Path | None = None) -> Path:
    root = repo_root or Path(__file__).resolve().parents[5]
    return root / "stedding" / "ingest_queue"


__all__ = ["build_http_client", "local_ingest_cache_dir", "use_local_scrapes"]
