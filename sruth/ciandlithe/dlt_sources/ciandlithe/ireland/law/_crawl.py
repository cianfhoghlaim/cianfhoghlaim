"""Shared crawl adapter for Ireland law DLT sources.

Routes legacy ``_crawl_source`` invocations through the canonical
``dlt_sources.common.site_crawler.crawl_site`` primitive using relative
imports so both ``dlt_sources.*`` and ``sruth.ciandlithe.dlt_sources.*``
package roots resolve cleanly.
"""
from __future__ import annotations

from collections.abc import Iterator
from typing import Any

from ....common.site_crawler import crawl_site


def _crawl_source(*args: Any, **kwargs: Any) -> Iterator[dict[str, Any]]:
    """Delegate legacy ``_crawl_source`` calls to ``crawl_site``."""
    if args and isinstance(args[0], str) and args[0] == kwargs.get("source_name"):
        args = args[1:]
    kwargs.pop("source_name", None)
    for page in crawl_site(*args, **kwargs):
        yield page.to_dict()


__all__ = ["_crawl_source"]
