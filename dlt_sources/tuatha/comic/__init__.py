"""media_comics — DLT sources & DuckLake schemas for Comic Scholarship & Tuatha Media-Intel."""
from __future__ import annotations

from .schemas import (
    COMIC_CANONICAL_TABLE_NAMES,
    COMIC_PRIMARY_KEYS,
    COMIC_TABLE_SCHEMAS,
    AcquisitionStatus,
    ComicCaptureRow,
    ComicCreatorStyleRow,
    ComicSeriesCatalogRow,
    ComicTuathaDescriptorRow,
    assert_comic_row_description_only,
)

__all__ = [
    "COMIC_CANONICAL_TABLE_NAMES",
    "COMIC_PRIMARY_KEYS",
    "COMIC_TABLE_SCHEMAS",
    "AcquisitionStatus",
    "ComicCaptureRow",
    "ComicCreatorStyleRow",
    "ComicSeriesCatalogRow",
    "ComicTuathaDescriptorRow",
    "assert_comic_row_description_only",
]
