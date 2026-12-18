"""Iceberg write path helpers.

Per the 2026-08-07-biep-v3-hardening-v1 change.

The canonical destination factory at
dlt/common/destinations_cianfhoghlaim.py currently exposes only
DuckLake + plain DuckDB writes. This module adds the parallel
Iceberg write path (for tiering to a hot/warm/cold strategy).
"""
from __future__ import annotations

from typing import Any

import dlt
import dlt_sources


def build_iceberg_local_destination(
    namespace: str = "cianfhoghlaim",
    catalog_uri: str | None = None,
    warehouse: str = "s3://iceberg/",
) -> Any:
    """Build the canonical local/tunneled Iceberg destination via dlt."""
    import os

    from dlt_sources.common.tunnel_env import load_lakehouse_tunnel_env

    load_lakehouse_tunnel_env()
    resolved_uri = catalog_uri or os.getenv("LAKEKEEPER_URI", "http://localhost:8181")
    return dlt.destinations.iceberg(
        credentials={
            "uri": resolved_uri,
            "warehouse": warehouse,
            "namespace": namespace,
        },
    )


__all__ = ["build_iceberg_local_destination"]
