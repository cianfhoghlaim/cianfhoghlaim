"""ciancheiltis.dlt_sources._cross.jurisdiction_pipeline_base — Tier-1-clean base pipeline.

Routes exclusively through Tier-1 `cianfhoghlaim.dlt_common` and local
`dlt_sources.common._http_factories` / `_duckdb_helpers` (zero non-Tier-1
`cianfhoghlaim.dlt_sources.*` imports).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any

import dlt
import httpx
import structlog

from ..common._duckdb_helpers import DEFAULT_DUCKLAKE_PATH, get_duckdb_connection
from ..common._http_factories import HttpClientFactory

try:
    from cianfhoghlaim.dlt_common import (
        BRITISH_ISLES_SUBNATIONS,
        STANDARD_BI_SCHEMA_CONTRACT,
        build_http_client,
        get_duckdb_destination,
        get_motherduck_destination,
        use_local_scrapes,
    )
except ImportError:  # pragma: no cover - standalone fallback when Tier-1 pkg absent
    BRITISH_ISLES_SUBNATIONS = {}
    STANDARD_BI_SCHEMA_CONTRACT = {
        "tables": "evolve",
        "columns": "evolve",
        "data_type": "freeze",
    }
    get_duckdb_destination = None  # type: ignore[assignment]
    get_motherduck_destination = None  # type: ignore[assignment]

    def use_local_scrapes() -> bool:
        return os.environ.get("USE_LOCAL_SCRAPES", "").strip().lower() in {"1", "true", "yes"}

    def build_http_client(*, base_url: str = "", timeout: float = 30.0) -> httpx.Client:
        return httpx.Client(base_url=base_url, timeout=timeout, follow_redirects=True)


logger = structlog.get_logger(__name__)


@dataclass
class JurisdictionPipelineBase:
    """Tier-1-backed per-jurisdiction / per-vernacular DLT pipeline base for Ciancheiltis."""

    jurisdiction: str | None = None
    country_code: str | None = None
    domain: str = "language"
    base_url: str = ""
    dataset_prefix: str = "ciancheiltis"
    schema_contract: dict[str, str] = field(
        default_factory=lambda: dict(STANDARD_BI_SCHEMA_CONTRACT)
    )

    def __post_init__(self) -> None:
        if not self.jurisdiction and not self.country_code:
            raise ValueError(
                "JurisdictionPipelineBase requires either `jurisdiction` or `country_code`."
            )
        slug = (self.jurisdiction or self.country_code or "ireland").strip().lower()
        self.jurisdiction_slug = slug
        self.subnation = (
            BRITISH_ISLES_SUBNATIONS.get(slug)
            if isinstance(BRITISH_ISLES_SUBNATIONS, dict)
            else None
        )

    @property
    def dataset_name(self) -> str:
        return f"{self.dataset_prefix}_{self.jurisdiction_slug}_{self.domain}"

    @property
    def offline_mode(self) -> bool:
        return bool(use_local_scrapes())

    def http_factory(self, base_url: str | None = None, timeout: float = 30.0) -> HttpClientFactory:
        """Create a local `HttpClientFactory` bound to `base_url`."""
        return HttpClientFactory(base_url=base_url or self.base_url, timeout=timeout)

    def http_client(self, base_url: str | None = None, timeout: float = 30.0) -> httpx.Client:
        """Build an `httpx.Client` via Tier-1 `cianfhoghlaim.dlt_common.build_http_client`."""
        target_url = base_url or self.base_url
        try:
            return build_http_client(base_url=target_url, timeout=timeout)
        except TypeError:
            return httpx.Client(base_url=target_url, timeout=timeout, follow_redirects=True)

    def duckdb_connection(
        self,
        ducklake_path: str = DEFAULT_DUCKLAKE_PATH,
        *,
        read_only: bool = False,
    ) -> Any:
        """Open a DuckLake / DuckDB connection using local `_duckdb_helpers`."""
        return get_duckdb_connection(ducklake_path=ducklake_path, read_only=read_only)

    def build_pipeline(self, destination: str | Any = "duckdb") -> dlt.Pipeline:
        """Instantiate a `dlt.pipeline` configured for this jurisdiction."""
        resolved_dest = destination
        if destination == "duckdb" and callable(get_duckdb_destination):
            try:
                resolved_dest = get_duckdb_destination()
            except Exception:
                resolved_dest = "duckdb"
        elif destination == "motherduck" and callable(get_motherduck_destination):
            try:
                resolved_dest = get_motherduck_destination()
            except Exception:
                resolved_dest = "motherduck"
        return dlt.pipeline(
            pipeline_name=f"{self.dataset_name}_pipeline",
            destination=resolved_dest,
            dataset_name=self.dataset_name,
        )


__all__ = ["JurisdictionPipelineBase"]
