"""Antigravity /run-workflow script: Audit 5-Tile English-First Syllabus Provenance.

Fans out in parallel across all 6 core subjects on Gemini 4 Hydrogen (`flash_lite`)
to verify that every subject in `observability/syllabus_provenance_service.py` has:
  1. Relevant text + relevant diagram + filtered irrelevant chrome regions (Tile 1)
  2. Real Pydantic v2 structured schema paths (`schemas_src/`) (`ExtractCurriculumSyllabus` / `ExtractFIBOSyllabusDiagram`)
  3. RAGAS faithfulness >= 0.85 and deterministic validator pass (Tile 4)
  4. Zero ungrounded citations and `shippable = false` on optional game graphics (Tile 5)

Run via Antigravity:
    /run-workflow Run docs/examples/antigravity/workflows/audit_syllabus_provenance.py
"""

from __future__ import annotations

SUBJECTS = [
    "chemistry",
    "mathematics",
    "computer_science",
    "geography",
    "english",
    "gaeilge",
]

AUDIT_SCHEMA = {
    "type": "object",
    "properties": {
        "subject": {"type": "string"},
        "has_relevant_text_and_diagram": {"type": "boolean"},
        "filters_irrelevant_chrome": {"type": "boolean"},
        "all_citations_resolve": {"type": "boolean"},
        "ragas_above_gate": {"type": "boolean"},
        "shippable_false_enforced": {"type": "boolean"},
        "issues": {"type": "array", "items": {"type": "string"}},
    },
    "required": [
        "subject",
        "has_relevant_text_and_diagram",
        "filters_irrelevant_chrome",
        "all_citations_resolve",
        "ragas_above_gate",
        "shippable_false_enforced",
        "issues",
    ],
}


def main() -> None:
    def audit_subject(subject: str):
        return agent(
            role=f"Syllabus Provenance Auditor ({subject})",
            model="flash_lite",
            prompt=(
                f"Inspect `observability/syllabus_provenance_service.py` for subject `{subject}`. "
                "Verify: (1) Tile 1 has relevant_text, relevant_diagram, and irrelevant_filtered regions; "
                "(2) Tile 3 references real files in `schemas_src/`; "
                "(3) every Tile 4 item's `citation_region_ids` resolves to non-filtered Tile 1 regions "
                "and `ragas_faithfulness >= 0.85`; "
                "(4) Tile 5 enforces `shippable: False`. Return strict JSON matching AUDIT_SCHEMA."
            ),
            schema=AUDIT_SCHEMA,
        )

    results = parallel([audit_subject(s) for s in SUBJECTS])
    failing = [r for r in results if r.get("issues")]
    return {
        "audited_subjects": len(results),
        "passing": len(results) - len(failing),
        "failing": failing,
        "results": results,
    }


if __name__ == "__main__":
    main()
