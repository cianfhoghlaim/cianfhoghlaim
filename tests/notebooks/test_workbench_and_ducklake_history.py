"""Tests for the Single-Screen Tuatha Workbench, DuckLake 1.1 Provenance Helpers & Overhauled Notebooks."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

from notebooks._shared.db import connect_md, ducklake_snapshots, table_provenance_history
from notebooks._shared.schema import _lance_introspect, list_pipelines
from notebooks._shared.subject_notebook_engine import (
    grade_chamber_attempt,
    load_anam_media_descriptors,
    load_official_documents_for_subject,
    load_subject_practical_items,
    render_pdf_page_preview_html,
    render_workbench_diagram_svg,
)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def test_connect_md_attaches_local_official_corpus_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("MOTHERDUCK_ENABLED", "false")
    conn = connect_md()
    docs = load_official_documents_for_subject("chemistry", conn)
    assert len(docs) >= 1
    assert docs[0].get("sha256")


def test_lance_introspect_typo_fixed_and_list_pipelines_present() -> None:
    rows = _lance_introspect()
    assert rows
    assert all("cianhoghlaim" not in r["schema_name"] for r in rows)
    pipelines = list_pipelines()
    assert len(pipelines) > 10


@pytest.mark.parametrize("subject", ["chemistry", "mathematics", "computer_science"])
def test_workbench_renders_bilingual_svg_and_pdf_preview(subject: str) -> None:
    items = load_subject_practical_items(subject, "IE")
    anam = load_anam_media_descriptors()
    assert len(items) >= 1
    assert len(anam) >= 4
    assert all(r.get("shippable") is False for r in anam)

    pdf_html = render_pdf_page_preview_html(items[0])
    assert "SHA-256" in pdf_html

    svg_en = render_workbench_diagram_svg(items[0], anam[0], use_vernacular=False)
    svg_ga = render_workbench_diagram_svg(items[0], anam[0], use_vernacular=True)
    assert "<svg" in svg_en and len(svg_en) > 800
    assert "VERNACULAR" in svg_ga


def test_celtic_vernacular_multiplier_and_provenance_g7_gate() -> None:
    chem = load_subject_practical_items("chemistry", "IE")[0]
    res_en = grade_chamber_attempt(chem, "white tile meniscus air bubble", "IE", use_vernacular=False)
    res_ga = grade_chamber_attempt(chem, "white tile meniscus air bubble", "IE", use_vernacular=True)
    assert res_ga["celtic_multiplier"] == 1.5
    assert res_ga["earned_anam"] > res_en["earned_anam"]
    assert res_ga["evidence_ladder"]["rung1_sha256"]

    broken = dict(chem)
    broken["source_pdf_sha256"] = ""
    with pytest.raises(ValueError, match="Evidence Ladder G7"):
        grade_chamber_attempt(broken, "answer", "IE", use_vernacular=True)


def test_ducklake_history_and_workbench_cli_json() -> None:
    conn = connect_md()
    _ = ducklake_snapshots(conn)
    _ = table_provenance_history(conn, "stem_chemistry_experiments")

    proc = subprocess.run(
        [
            sys.executable,
            str(REPO_ROOT / "notebooks" / "42_tuatha_syllabus_to_game_workbench.py"),
            "--subject",
            "chemistry",
            "--jurisdiction",
            "IE",
            "--output",
            "json",
        ],
        capture_output=True,
        text=True,
        timeout=30,
        cwd=str(REPO_ROOT),
    )
    assert proc.returncode == 0, proc.stderr
    assert '"official_doc_count"' in proc.stdout
    assert '"svg_diagram_bytes"' in proc.stdout
