"""tests.structured_output.test_extract_chain_offline — E2E integration test for the LC6 structured extraction App."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.mark.integration
def test_lc6_extraction_app_writes_to_sqlite_offline(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The LC6 extraction App writes ≥1 row to its SQLite output, offline."""
    md_root = tmp_path / "syllabi_md"
    md_root.mkdir()
    md_a = md_root / "mathematics" / "en"
    md_a.mkdir(parents=True)
    md_a.joinpath("syllabus_a.md").write_text(
        "# Mathematics: Differential Calculus\n\nLorem ipsum.\n\n## Page 1\n",
        encoding="utf-8",
    )
    md_b = md_root / "chemistry" / "en"
    md_b.mkdir(parents=True)
    md_b.joinpath("syllabus_b.md").write_text(
        "# Chemistry: Periodic Trends\n\nLorem ipsum.\n\n## Page 1\n",
        encoding="utf-8",
    )

    sqlite_path = tmp_path / "extracted_syllabi.sqlite"

    monkeypatch.setenv("BI_EP_PDF_MD_ROOT", str(md_root))
    monkeypatch.setenv("BI_EP_EXTRACTED_SYLLABI_PATH", str(sqlite_path))
    monkeypatch.setenv("STRUCTURED_TEST_MODE", "true")

    import importlib.util
    import sys

    app_path = Path(__file__).resolve().parents[2] / "cocoindex_flows" / "education" / "lc6_extraction_app.py"
    spec = importlib.util.spec_from_file_location("gh_lc6_extraction_app", app_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules["gh_lc6_extraction_app"] = mod
    spec.loader.exec_module(mod)
    run = mod.run

    stats = run(subject_slug="mathematics", language="en")
    assert stats["discovered"] == 2, f"expected 2 .md files, got {stats!r}"
    assert stats["extracted"] >= 1, f"no rows extracted; stats={stats!r}"
    assert stats["failed"] == 0

    assert sqlite_path.exists()
    import sqlite3

    con = sqlite3.connect(str(sqlite_path))
    try:
        rows = con.execute("SELECT COUNT(*) FROM extracted_syllabi").fetchone()[0]
        assert rows >= 1, f"extracted_syllabi has 0 rows; stats={stats!r}"
        cols = [d[0] for d in con.execute("SELECT * FROM extracted_syllabi LIMIT 1").description]
        expected = {
            "subnation",
            "stage",
            "subject_slug",
            "language",
            "source_pdf",
            "syllabus_json",
            "exam_paper_json",
            "marking_json",
            "concepts_json",
            "diagrams_json",
            "fetched_at",
        }
        missing = expected - set(cols)
        assert not missing, f"extracted_syllabi missing columns: {missing}; cols={cols!r}"
    finally:
        con.close()
