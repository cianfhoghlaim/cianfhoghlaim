"""Shared crawl & metadata stamping helper for Northern Ireland courts/OSINT DLT sources.

Every record yielded by NI public-law connectors carries:
- ``osint_ceiling_enforced: True``
- ``analyst_review_required: True``
- ``jurisdiction: "NI"``

Supports ``USE_LOCAL_SCRAPES=true`` offline fallback so connectors can run
deterministically in air-gapped environments or CI tests without live HTTP calls.
"""
from __future__ import annotations

import hashlib
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from ....common.site_crawler import crawl_site

_TRUTHY = {"1", "true", "yes", "on"}
_OFFLINE_SUFFIXES = {".html", ".htm", ".txt", ".md", ".json"}


def use_local_scrapes() -> bool:
    """Return True when ``USE_LOCAL_SCRAPES`` requests offline fallback mode."""
    return os.getenv("USE_LOCAL_SCRAPES", "").strip().lower() in _TRUTHY


def stamp_ni_record(
    record: dict[str, Any],
    *,
    source_name: str,
    entity: str,
    entity_type: str,
    source_url: str,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Attach mandatory CIANDLITHE OSINT ceiling & NI jurisdiction metadata."""
    stamped = dict(record)
    stamped.setdefault("url", source_url)
    stamped["source_name"] = source_name
    stamped["source_url"] = source_url
    stamped["jurisdiction"] = "NI"
    stamped["nation"] = "ni"
    stamped["domain"] = "law"
    stamped["entity"] = entity
    stamped["entity_type"] = entity_type
    stamped["osint_ceiling_enforced"] = True
    stamped["analyst_review_required"] = True
    if extra:
        stamped.update(extra)
    return stamped


def _iter_local_scrapes(
    *,
    source_name: str,
    base_url: str,
    host_slug: str,
    entity: str,
    entity_type: str,
    max_pages: int,
    extra: dict[str, Any] | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield stamped records from an explicitly configured local scrapes folder."""
    root_env = os.getenv("CIANDLITHE_LOCAL_SCRAPES_DIR", "").strip()
    if not root_env:
        return
    cache_dir = Path(root_env) / host_slug
    if not cache_dir.is_dir():
        return

    count = 0
    for path in sorted(cache_dir.rglob("*")):
        if count >= max_pages:
            break
        if not path.is_file() or path.suffix.lower() not in _OFFLINE_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(cache_dir).as_posix()
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        yield stamp_ni_record(
            {
                "url": f"{base_url.rstrip('/')}/{rel}",
                "title": path.stem.replace("_", " ").replace("-", " "),
                "content": text,
                "content_hash": digest,
                "offline_fallback": True,
                "local_path": rel,
            },
            source_name=source_name,
            entity=entity,
            entity_type=entity_type,
            source_url=base_url,
            extra=extra,
        )
        count += 1


def crawl_ni_source(
    *,
    source_name: str,
    base_url: str,
    host_slug: str,
    include_paths: list[str],
    entity: str,
    entity_type: str,
    max_pages: int = 200,
    max_depth: int = 3,
    extra: dict[str, Any] | None = None,
) -> Iterator[dict[str, Any]]:
    """Crawl an allowlisted NI public-law source or fall back to local scrapes."""
    if use_local_scrapes():
        yield from _iter_local_scrapes(
            source_name=source_name,
            base_url=base_url,
            host_slug=host_slug,
            entity=entity,
            entity_type=entity_type,
            max_pages=max_pages,
            extra=extra,
        )
        return

    for page in crawl_site(
        base_url=base_url,
        include_paths=include_paths,
        max_pages=max_pages,
        max_depth=max_depth,
    ):
        yield stamp_ni_record(
            page.to_dict(),
            source_name=source_name,
            entity=entity,
            entity_type=entity_type,
            source_url=base_url,
            extra=extra,
        )


__all__ = ["crawl_ni_source", "stamp_ni_record", "use_local_scrapes"]
