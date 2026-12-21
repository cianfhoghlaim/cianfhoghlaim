"""Croilar Portfolio DLT sources (`dlt_sources.portfolio`: author FS, CV, artwork, labels)."""
from __future__ import annotations

from . import artwork, cv, labels
from .artwork import artwork_source, run_artwork_pipeline
from .cv import (
    croilar_split_credentials_source,
    cv_pdf_source,
    run_cv_pipeline,
    run_teaching_pipeline,
    teaching_pdf_source,
)
from .labels import label_source, run_labels_pipeline
from .source import fs_author_source, run_fs_author_pipeline

__all__ = [
    "artwork",
    "artwork_source",
    "croilar_split_credentials_source",
    "cv",
    "cv_pdf_source",
    "fs_author_source",
    "label_source",
    "labels",
    "run_artwork_pipeline",
    "run_cv_pipeline",
    "run_fs_author_pipeline",
    "run_labels_pipeline",
    "run_teaching_pipeline",
    "teaching_pdf_source",
]
