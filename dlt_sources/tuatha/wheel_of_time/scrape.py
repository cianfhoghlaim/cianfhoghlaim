"""Wheel of Time prose descriptor DLT resource (`media_text/prose/wheel_of_time/`).

Class B 0-pixel prose source (`shippable = false`): pulls Wikisource / local
cache passages via `site_crawler` (`USE_LOCAL_SCRAPES=true` supported) and
extracts typed prose descriptors via `structured_client` (`ExtractProseDescriptor`).
"""
from __future__ import annotations

import hashlib
import os
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from typing import Any

import dlt

from ...common.site_crawler import scrape_url

_V1_PASSAGES: tuple[dict[str, Any], ...] = (
    {
        "id": "eotw_ch1",
        "title": "The Eye of the World, Chapter 1",
        "wikisource_url": "https://en.wikisource.org/wiki/The_Eye_of_the_World/Chapter_1",
        "paragraph": 1,
    },
    {
        "id": "eotw_ch3_rand_channel",
        "title": "The Eye of the World, Chapter 3 (Rand's first channelling)",
        "wikisource_url": "https://en.wikisource.org/wiki/The_Eye_of_the_World/Chapter_3",
        "paragraph": 12,
    },
    {
        "id": "tgh_ch1_aes_sedai",
        "title": "The Great Hunt, Chapter 1 (the Aes Sedai arrival at Fal Dara)",
        "wikisource_url": "https://en.wikisource.org/wiki/The_Great_Hunt/Chapter_1",
        "paragraph": 1,
    },
    {
        "id": "tsr_ch1_telaranrhiod",
        "title": "The Shadow Rising, Chapter 1 (first Tel'aran'rhiod appearance)",
        "wikisource_url": "https://en.wikisource.org/wiki/The_Shadow_Rising/Chapter_1",
        "paragraph": 1,
    },
    {
        "id": "acoss_ch6_white_tower",
        "title": "A Crown of Swords, Chapter 6 (the White Tower politics)",
        "wikisource_url": "https://en.wikisource.org/wiki/A_Crown_of_Swords/Chapter_6",
        "paragraph": 1,
    },
    {
        "id": "amol_ch37_last_battle",
        "title": "A Memory of Light, Chapter 37 (the Last Battle prologue)",
        "wikisource_url": "https://en.wikisource.org/wiki/A_Memory_of_Light/Chapter_37",
        "paragraph": 1,
    },
)


def _use_local_scrapes() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "").lower().strip() in {
        "1",
        "true",
        "yes",
        "on",
    }


@dlt.resource(
    name="wheel_of_time_prose_descriptors",
    write_disposition="merge",
    primary_key=["passage_id"],
)
def wheel_of_time_passage_descriptors(
    passages: Sequence[dict[str, Any]] | None = None,
    use_structured: bool = False,
) -> Iterator[dict[str, Any]]:
    """Yield one typed prose descriptor row per Wheel of Time passage."""
    selected = tuple(passages) if passages is not None else _V1_PASSAGES
    now = datetime.now(UTC).isoformat()

    for passage in selected:
        passage_id = str(passage["id"])
        source_url = str(passage["wikisource_url"])
        page = scrape_url(source_url)
        excerpt = (page.markdown or f"Passage: {passage['title']}")[:4000]

        record: dict[str, Any] | None = None
        if use_structured and not _use_local_scrapes():
            try:
                from schemas_src import extractors as b

                extract_fn = getattr(b, "ExtractProseDescriptor", None)
                if callable(extract_fn):
                    descriptor = extract_fn(
                        text=excerpt,
                        source_url=source_url,
                        source_paragraph=int(passage["paragraph"]),
                        work="The Wheel of Time",
                        language="en",
                        evidence=excerpt[:500],
                    )
                    record = (
                        descriptor.model_dump()
                        if hasattr(descriptor, "model_dump")
                        else dict(descriptor)
                    )
            except Exception:
                record = None

        if record is None:
            record = {
                "work": "The Wheel of Time",
                "title": str(passage["title"]),
                "medium": "prose",
                "language": "en",
                "source_url": source_url,
                "paragraph": int(passage["paragraph"]),
                "excerpt_sha256": hashlib.sha256(excerpt.encode()).hexdigest(),
                "provenance": {
                    "rights_holder": "Robert Jordan Estate & Brandon Sanderson",
                    "licence": "fair-use-description",
                    "derivation_class": "non_expressive_descriptor",
                    "shippable": False,
                    "shippable_art_path": None,
                },
            }

        record["passage_id"] = passage_id
        record["source_timestamp"] = page.scraped_at or now
        record["backend"] = page.backend
        yield record


@dlt.source(name="wheel_of_time_prose")
def wheel_of_time_prose_source(
    passages: Sequence[dict[str, Any]] | None = None,
    use_structured: bool = False,
):
    """Canonical `@dlt.source` wrapper for Wheel of Time prose descriptors."""
    return wheel_of_time_passage_descriptors(passages=passages, use_structured=use_structured)


__all__ = [
    "_V1_PASSAGES",
    "wheel_of_time_passage_descriptors",
    "wheel_of_time_prose_source",
]
