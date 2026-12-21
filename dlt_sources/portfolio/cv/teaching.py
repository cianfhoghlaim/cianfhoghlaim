"""Teaching Placement DLT Pipeline (`dlt_sources.portfolio.cv.teaching`).

Filesystem-source pipeline that reads teaching PDFs from the
author teaching directory for downstream BAML extraction.
"""
from __future__ import annotations

from typing import Any

import dlt

from ...common.paths import get_author_dir
from ...destinations import get_duckdb_destination
from .cv import cv_pdf_text_resource

AUTHOR_DIR = get_author_dir()
REPO_ROOT = AUTHOR_DIR.parent


@dlt.source(name="teaching_pdf")
def teaching_pdf_source(base_dir: str | None = None) -> list[Any]:
    """DLT source for teaching placement PDFs."""
    teaching_dir = base_dir or str(AUTHOR_DIR / "teaching")
    return [cv_pdf_text_resource(base_dir=teaching_dir)]


def run_teaching_pipeline(
    destination: str | Any | None = None,
    dataset_name: str = "teaching_data",
) -> Any:
    """Run the teaching PDF ingestion pipeline."""
    if destination is None:
        destination = get_duckdb_destination()

    pipeline = dlt.pipeline(
        pipeline_name="teaching_croilar",
        destination=destination,
        dataset_name=dataset_name,
        progress="log",
    )

    teaching_dir = AUTHOR_DIR / "teaching"
    if not teaching_dir.exists():
        raise FileNotFoundError(f"Teaching directory not found: {teaching_dir}")

    return pipeline.run(teaching_pdf_source(base_dir=str(teaching_dir)))


__all__ = ["AUTHOR_DIR", "REPO_ROOT", "run_teaching_pipeline", "teaching_pdf_source"]
