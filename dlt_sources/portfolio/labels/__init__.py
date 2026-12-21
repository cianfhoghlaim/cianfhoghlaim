"""Portfolio Record Labels DLT subpackage (`dlt_sources.portfolio.labels`)."""
from __future__ import annotations

from .labels_base import (
    LABEL_URLS,
    LabelName,
    LabelProfile,
    LabelRelease,
    get_label_url,
    normalize_artwork_url,
)
from .labels_scraper import (
    LabelScraper,
    label_source,
    run_labels_pipeline,
    scrape_all_labels,
    scrape_label,
)

__all__ = [
    "LABEL_URLS",
    "LabelName",
    "LabelProfile",
    "LabelRelease",
    "LabelScraper",
    "get_label_url",
    "label_source",
    "normalize_artwork_url",
    "run_labels_pipeline",
    "scrape_all_labels",
    "scrape_label",
]
