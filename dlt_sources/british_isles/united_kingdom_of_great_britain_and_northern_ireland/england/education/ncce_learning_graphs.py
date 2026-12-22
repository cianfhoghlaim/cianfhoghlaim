"""England UK NCCE (Teach Computing) KS1-KS4 Learning Graphs & PRIMM Lesson Plans DLT 1.30 source."""
from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import UTC, datetime

import dlt

from cianfhoghlaim.dlt_common import REPO_ROOT, STANDARD_BI_SCHEMA_CONTRACT, read_manifest_rows


@dlt.source(name="eng_ncce_learning_graphs", schema_contract=STANDARD_BI_SCHEMA_CONTRACT)
def ncce_learning_graphs_source():
    @dlt.resource(name="ncce_learning_graphs", write_disposition="merge", primary_key=["graph_id"])
    def learning_graphs() -> Iterator[dict]:
        lg_dir = REPO_ROOT / "data/biep/learning_graphs"
        if lg_dir.exists():
            for jf in sorted(lg_dir.glob("*.json")):
                payload = json.loads(jf.read_text(encoding="utf-8"))
                yield {
                    "graph_id": jf.stem,
                    "subnation_slug": "eng",
                    "jurisdiction": "england",
                    "language": "en",
                    "authority": "uk_ncce",
                    "payload_json": json.dumps(payload),
                    "indexed_at": datetime.now(UTC).isoformat(),
                }

    @dlt.resource(name="ncce_lesson_plans", write_disposition="merge", primary_key=["file_path"])
    def lesson_plans() -> Iterator[dict]:
        for row in read_manifest_rows(subnation_slug="eng"):
            if row["authority"] == "uk_ncce" or row["subject"] == "computing":
                yield {
                    **row,
                    "indexed_at": datetime.now(UTC).isoformat(),
                }

    return learning_graphs, lesson_plans


__all__ = ["ncce_learning_graphs_source"]
