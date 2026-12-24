"""Garage S3 PDF-arrival sensor — BIEP v3 P1 hardening.

Polls the canonical cianfhoghlaim Garage S3 bucket for new PDF
arrivals in the per-jurisdiction per-stage per-subject prefixes.
"""
from __future__ import annotations

import os

import json
import logging
from typing import Any

from dagster import (
    RunRequest,
    SensorEvaluationContext,
    SkipReason,
    define_asset_job,
    sensor,
)

logger = logging.getLogger(__name__)


_raw_bucket = (os.getenv("GARAGE_BUCKET") or "s3://garage/cianfhoghlaim").rstrip("/")
GARAGE_BUCKET_URL = _raw_bucket if _raw_bucket.startswith("s3://") else f"s3://{_raw_bucket}"

# Per the 2026-08-08-lakehouse-extensive-hydration-v1 change: this sensor
# declared `job_name="garage_pdf_arrival_job"` with no matching job defined
# anywhere in the repo — any RunRequest it emitted would have failed
# Dagster's job-resolution at launch. Wire it to the real asset that
# re-ingests the filesystem sources (including the Garage-backed
# `pdf_download_source`) into DuckLake, now that
# `filesystem_documents_ingested` actually reaches DuckLake/Garage
# (previously hardcoded to `destination="duckdb"`, an ephemeral local
# file — see `orchestration/defs/2_materials/filesystem_pipelines/
# generic_filesystem_assets.py`).
#
# Note: 8 other sensors in this package (`ncca_registry_sensor`,
# `sqa_registry_sensor`, etc.) have the identical dangling-`job_name`
# pattern — out of scope here, flagged as a separate follow-up.
garage_pdf_arrival_job = define_asset_job(
    name="garage_pdf_arrival_job",
    selection=["filesystem_documents_ingested"],
)

# The 8 BIEP v3 jurisdiction prefixes (one per jurisdiction + stage)
BIEP_V3_PREFIXES = [
    "ireland/lc", "ireland/jc", "ireland/jc_short_course", "ireland/jc_cba",
    "england/gcse", "england/a_level",
    "scotland/national_5", "scotland/higher", "scotland/adv_higher",
    "wales/gcse", "wales/a_level",
    "northern_ireland/gcse", "northern_ireland/a_level",
    "jersey/gcse", "jersey/a_level", "jersey/ib", "jersey/french_bac",
    "guernsey/gcse", "guernsey/a_level", "guernsey/btec", "guernsey/ib",
    "isle_of_man/gcse", "isle_of_man/a_level", "isle_of_man/btec", "isle_of_man/ib",
]


@sensor(
    job_name="garage_pdf_arrival_job",
    description="Poll Garage S3 for new PDF arrivals in the BIEP v3 prefixes.",
    minimum_interval_seconds=300,
)
def garage_pdf_arrival_sensor(context: SensorEvaluationContext) -> Any:
    cursor_data: dict[str, Any] = {}
    if context.cursor:
        try:
            cursor_data = json.loads(context.cursor)
        except Exception:
            cursor_data = {}
    seen_etags: dict[str, str] = cursor_data.get("etags", {})

    try:
        import boto3  # type: ignore[import-not-found]
        s3 = boto3.client("s3")
    except ImportError:
        return SkipReason("boto3 not installed")

    new_runs = []
    for prefix in BIEP_V3_PREFIXES:
        try:
            resp = s3.list_objects_v2(
                Bucket="garage",
                Prefix=f"cianfhoghlaim/{prefix}/",
            )
        except Exception as e:
            logger.warning(f"garage_pdf_arrival: list failed for {prefix}: {e}")
            continue

        for obj in resp.get("Contents", []):
            key = obj["Key"]
            etag = obj["ETag"]
            if seen_etags.get(key) != etag:
                seen_etags[key] = etag
                new_runs.append(RunRequest(
                    run_key=f"pdf_{key}_{etag}",
                    tags={
                        "s3_key": key,
                        "etag": etag,
                        "prefix": prefix,
                    },
                ))

    context.update_cursor(json.dumps({"etags": seen_etags}))
    if new_runs:
        return new_runs
    return SkipReason("No new PDF arrivals in Garage S3 since last poll.")
