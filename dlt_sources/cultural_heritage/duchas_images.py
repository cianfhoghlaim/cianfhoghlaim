"""
Culture IE source: `duchas_images_source` (`duchas_images.py`).

Canonical DLT `@dlt.source` companion module for Dúchas manuscript images,
TEI-XML line transcriptions, Meitheal Dúchas crowdsourced corrections, and
HTR training samples (imported by `meaisinfhoghlaim.datasets.irish_htr_dataset`).
"""

from __future__ import annotations

from collections.abc import Iterator

import dlt
from dlt.sources import DltResource

try:
    from dlt.sources.incremental import Incremental
except ImportError:
    pass

from .duchas_corpus import duchas_images_source as _duchas_corpus_images_source


@dlt.source(name="duchas_images")
def duchas_images_source(
    collection: str = "cbes",
    max_pages: int = 100,
    per_page: int = 50,
    county: str | None = None,
    transcribed_only: bool = True,
    download_images: bool = False,
    image_size: str = "1024,",
    include_corrections: bool = True,
    use_local_scrapes: bool | None = None,
    last_updated: Incremental[str] = dlt.sources.incremental(
        cursor_path="updated_at",
        initial_value="2020-01-01",
    ),
) -> Iterator[DltResource]:
    """DLT source for Dúchas manuscript images, transcriptions, and Meitheal corrections."""
    delegated = _duchas_corpus_images_source(
        collection=collection,
        max_pages=max_pages,
        per_page=per_page,
        county=county,
        transcribed_only=transcribed_only,
        download_images=download_images,
        image_size=image_size,
        include_corrections=include_corrections,
        use_local_scrapes=use_local_scrapes,
        last_updated=last_updated,
    )
    yield from delegated.resources.values()


__all__ = ["duchas_images_source"]
