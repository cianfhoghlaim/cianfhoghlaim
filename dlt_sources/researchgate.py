"""ResearchGate Profile DLT Pipeline — Croilar Streams (`dlt_sources.api_sources.researchgate`).

Supports offline replay (`USE_LOCAL_SCRAPES=true` from `stedding/ingest_queue/researchgate/`)
and live scraping via canonical `site_crawler.scrape_url` (Crawl4AI `0.9.6` primary).
"""
from __future__ import annotations

import json
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import dlt

from ..common.paths import get_repo_root
from ..common.site_crawler import scrape_url
from ..destinations import get_duckdb_destination

REPO_ROOT = get_repo_root()


def _use_local_scrapes() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "true").lower().strip() in {
        "1",
        "true",
        "yes",
        "on",
    }


@dlt.resource(
    name="researchgate_profiles",
    write_disposition="merge",
    primary_key="profile_id",
)
def researchgate_profile_resource(
    profile_url: str = "https://www.researchgate.net/profile/Cian_Mac_An_Deisigh",
    stream_id: str = "teaching",
    owner_display_name: str = "Cian Mac an Déisigh Uí Liatháin",
    use_mock: bool | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield one structured ResearchGate profile row per profile URL."""
    profile_slug = (
        profile_url.rstrip("/").split("/profile/")[-1].split("?")[0].replace("/", "_")
    )
    profile_id = f"researchgate_{stream_id}_{profile_slug}"
    offline = _use_local_scrapes() if use_mock is None else (use_mock or _use_local_scrapes())

    if offline:
        candidates = (
            REPO_ROOT / "stedding" / "ingest_queue" / "researchgate" / f"{stream_id}_{profile_slug}.json",
            REPO_ROOT
            / "stedding"
            / "dev"
            / "cianfhoghlaim"
            / "croilar-team-workflow"
            / "dummy-data"
            / "researchgate"
            / f"{stream_id}_{profile_slug}.json",
        )
        for cache_file in candidates:
            if cache_file.exists():
                data = json.loads(cache_file.read_text(encoding="utf-8"))
                data["profile_id"] = profile_id
                data["stream_id"] = stream_id
                data["owner_display_name"] = owner_display_name
                data["source_url"] = profile_url
                data["extraction_mode"] = "local_cache"
                yield data
                return

        yield {
            "profile_id": profile_id,
            "stream_id": stream_id,
            "owner_display_name": owner_display_name,
            "source_url": profile_url,
            "extraction_mode": "local_seed",
            "name": owner_display_name or profile_slug.replace("_", " ").title(),
            "headline": "University of Galway — Artificial Intelligence & Education Research",
            "institution": "University of Galway",
            "location": "Galway, Ireland",
            "about": "",
            "fields_of_study": ["Artificial Intelligence", "Mathematics Education", "Irish NLP"],
            "skills_and_expertise": [],
            "publications": [],
            "followers": 0,
            "following": 0,
            "h_index": None,
            "total_reads": 0,
            "total_citations": 0,
            "scraped_at": datetime.now(UTC).isoformat(),
        }
        return

    page = scrape_url(profile_url)
    yield {
        "profile_id": profile_id,
        "stream_id": stream_id,
        "owner_display_name": owner_display_name,
        "source_url": page.url or profile_url,
        "extraction_mode": page.backend,
        "name": page.title or owner_display_name,
        "markdown": page.markdown or "",
        "scraped_at": page.scraped_at,
    }


@dlt.source(name="researchgate_profiles")
def researchgate_profiles_source(
    profile_url: str = "https://www.researchgate.net/profile/Cian_Mac_An_Deisigh",
    stream_id: str = "teaching",
    owner_display_name: str = "Cian Mac an Déisigh Uí Liatháin",
):
    """Canonical `@dlt.source` wrapper for ResearchGate profile ingestion."""
    return researchgate_profile_resource(
        profile_url=profile_url,
        stream_id=stream_id,
        owner_display_name=owner_display_name,
    )


def run_researchgate_pipeline(
    profile_url: str = "https://www.researchgate.net/profile/Cian_Mac_An_Deisigh",
    stream_id: str = "teaching",
    owner_display_name: str = "Cian Mac an Déisigh Uí Liatháin",
    destination: str | Any | None = None,
    dataset_name: str = "researchgate_data",
    use_mock: bool | None = None,
) -> Any:
    """Run the ResearchGate profile ingestion pipeline."""
    if destination is None:
        destination = get_duckdb_destination()
    pipeline = dlt.pipeline(
        pipeline_name="researchgate_croilar",
        destination=destination,
        dataset_name=dataset_name,
        progress="log",
    )
    return pipeline.run(
        researchgate_profile_resource(
            profile_url=profile_url,
            stream_id=stream_id,
            owner_display_name=owner_display_name,
            use_mock=use_mock,
        )
    )


__all__ = [
    "REPO_ROOT",
    "researchgate_profile_resource",
    "researchgate_profiles_source",
    "run_researchgate_pipeline",
]
