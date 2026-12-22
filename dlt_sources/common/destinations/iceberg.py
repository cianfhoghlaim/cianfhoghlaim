"""dlt_sources.destinations.iceberg — delegates to cianfhoghlaim.dlt_common."""
from __future__ import annotations

import os

from cianfhoghlaim.dlt_common.destinations import get_iceberg_destination

DEFAULT_LAKEKEEPER_CATALOG: str = os.getenv(
    "CIANFHOGHLAIM_LAKEKEEPER_URI",
    "http://lakekeeper:8181/catalog",
)

__all__ = ["DEFAULT_LAKEKEEPER_CATALOG", "get_iceberg_destination"]
