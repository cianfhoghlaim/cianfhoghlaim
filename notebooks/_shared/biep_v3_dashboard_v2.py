"""Clean BIEP v3 dashboard v2 builder (fixes `biiep_v3_dashboard_v2.py` typo & `@mo.cell` crash)."""

from __future__ import annotations

from typing import Any

import marimo as mo
import pandas as pd

from observability.storage_inventory_service import get_storage_and_lakehouse_map
from observability.syllabus_provenance_service import get_british_isles_subject_catalog


def build_biep_v3_dashboard(
    *,
    jurisdiction: str = "ireland_jc",
    milestone: str = "M3",
    **_: Any,
) -> Any:
    """Return a reactive `mo.ui.tabs` widget for Junior Cycle / England GCSE / A-Level dashboards."""
    smap = get_storage_and_lakehouse_map(include_live_docker=False)
    catalog = get_british_isles_subject_catalog()

    sub_code = "ie" if "ireland" in jurisdiction else ("en" if "england" in jurisdiction else "ni")
    sub_entry = next((s for s in catalog["subnations"] if s["code"] == sub_code), catalog["subnations"][0])

    qual_rows = [
        {
            "qualification": q["label"],
            "subjects": q["subject_count"],
            "hydrated_on_disk": q["hydrated_subject_count"],
            "dir_pdfs": q["dir_pdf_count"],
        }
        for q in sub_entry["qualifications"]
    ]

    return mo.ui.tabs(
        {
            f"Overview ({jurisdiction} · {milestone})": mo.vstack(
                [
                    mo.md(
                        f"## BIEP v3 Pipeline Dashboard — `{sub_entry['name']}` (`{jurisdiction}`)\n"
                        f"Authorities: **{sub_entry['authorities']}** | "
                        f"On-Disk PDFs: **{sub_entry['total_disk_pdfs']:,}** ({sub_entry['total_disk_mb']} MB)"
                    ),
                    mo.ui.table(pd.DataFrame(qual_rows), selection=None),
                ]
            ),
            "Storage & Sync Status": mo.md(
                f"- **Downloads Root**: `{smap['downloads_root']}`\n"
                f"- **Sync Gap**: `{smap['sync_gap_note']}`\n"
                f"- **Dry-Run Sync**: `{smap['sync_command']}`"
            ),
        }
    )
