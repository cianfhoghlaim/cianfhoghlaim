#!/usr/bin/env python3
"""Ingest `schemas_src/**/*.py` into the `structured_schemas` Cognee cluster.

Usage:
  uv run --with cognee python scripts/cognee_ingest_structured_schemas.py
"""
from __future__ import annotations

import asyncio
import logging
import sys
from pathlib import Path

import cognee

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("cognee_ingest_structured_schemas")


async def main_async() -> int:
    schemas_dir = Path("schemas_src")
    if not schemas_dir.is_dir():
        logger.error("%s not found", schemas_dir)
        return 1

    schema_files = sorted(schemas_dir.rglob("*.py"))
    total = len(schema_files)
    logger.info("Ingesting %d schema modules -> dataset 'structured_schemas'", total)
    ingested = 0
    for i, py_path in enumerate(schema_files, 1):
        try:
            content = py_path.read_text(encoding="utf-8")
            if len(content) < 10:
                continue
        except Exception as exc:
            logger.warning("  SKIP %s: %s", py_path.name, exc)
            continue
        try:
            await cognee.add(content, dataset_name="structured_schemas")
            ingested += 1
        except Exception as exc:
            logger.warning("  COGNIFY-FAIL %s: %s", py_path.name, exc)
            continue
        if i % 25 == 0 or i == total:
            logger.info("  progress: %d/%d", i, total)
    logger.info("Ingestion complete: %d/%d schema files", ingested, total)
    return 0 if ingested > 0 else 1


def main() -> int:
    return asyncio.run(main_async())


if __name__ == "__main__":
    sys.exit(main())
