"""orchestration/defs/1_ingestion/annotated_artefacts_sensor.py — Dagster sensor for
Apple Pencil-annotated Education PDFs written back from iPad WebDAV (`stedding/artifacts/education/annotated`).
"""
from __future__ import annotations

import json
from pathlib import Path

import dagster as dg

from meaisinfhoghlaim.document_factory.ipad_exam_bridge import (
    ANNOTATED_WRITEBACK_DIR,
    scan_annotated_education_artefacts,
)


@dg.asset(
    group_name="education_ipad_artefacts",
    description="Catalog of Apple Pencil-annotated LC/JC/A-Level/GCSE PDFs written back from iPad.",
)
def education_annotated_artefacts_catalog(context: dg.AssetExecutionContext) -> dict:
    artefacts = scan_annotated_education_artefacts(ANNOTATED_WRITEBACK_DIR)
    context.log.info("Scanned %d annotated education artefacts from %s", len(artefacts), ANNOTATED_WRITEBACK_DIR)
    return {
        "count": len(artefacts),
        "artefacts": [a.to_dict() for a in artefacts],
    }


@dg.sensor(
    asset_selection=[education_annotated_artefacts_catalog],
    minimum_interval_seconds=120,
    description="Polls stedding/artifacts/education/annotated for newly saved iPad Apple Pencil PDFs.",
)
def ipad_annotated_artefacts_sensor(context: dg.SensorEvaluationContext):
    seen: set[str] = set(json.loads(context.cursor)) if context.cursor else set()
    artefacts = scan_annotated_education_artefacts(Path(ANNOTATED_WRITEBACK_DIR))
    new_items = [a for a in artefacts if a.sha256 not in seen]
    if not new_items:
        return dg.SkipReason("No new Apple Pencil annotated PDFs found.")

    updated_seen = sorted(seen | {a.sha256 for a in new_items})
    context.update_cursor(json.dumps(updated_seen))
    yield dg.RunRequest(
        run_key=f"ipad-annotated-{new_items[0].artefact_id}-{len(new_items)}",
        tags={
            "domain": "education_annotated",
            "new_artefact_count": str(len(new_items)),
        },
    )
