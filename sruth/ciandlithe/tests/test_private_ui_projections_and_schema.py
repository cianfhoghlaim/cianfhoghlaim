"""Isolated unit tests for CIANDLITHE 8-workspace private UI projections & schema APIs.

Strictly zero `stedding/` access — uses synthetic `tmp_path` DuckDB fixtures only.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import duckdb

REPO_ROOT = Path(__file__).resolve().parents[3]
BRIDGE_PATH = REPO_ROOT / "web" / "hono-api" / "src" / "routes" / "sruth" / "_sruth_bridge.py"
WORKBENCH_DIR = (
    REPO_ROOT
    / "web"
    / "apps"
    / "cianfhoghlaim-nua"
    / "src"
    / "routes"
    / "(researcher)"
    / "ciandlithe"
)

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _create_synthetic_vault_db(db_path: Path) -> None:
    from sruth.ciandlithe.case_studies.private_case_engine import _init_schema

    con = duckdb.connect(str(db_path))
    try:
        _init_schema(con)
        con.execute(
            """
            INSERT INTO ciandlithe_private.case_studies_catalog VALUES (
                'ni_test_case', 'NI Synthetic Civil Case', 'UK-NIR', 'Synthetic Body',
                'Synthetic summary for unit tests.', '["DDA 1995 (NI)"]',
                2, 1, 0, 1, 0, 'PRIVATE_VAULT', '2026-12-28T00:00:00+00:00'
            )
            """
        )
        con.execute(
            """
            INSERT INTO ciandlithe_private.case_evidence_artifacts VALUES (
                'art_001', 'ni_test_case', 'sub', 'doc.pdf', '/tmp/doc.pdf',
                'abc123', 'pdf_office_document', '.pdf', 1024, 2, '[]', '[]', '', '2026-12-28T00:00:00+00:00'
            )
            """
        )
        con.execute(
            """
            INSERT INTO ciandlithe_private.case_multimodal_spans VALUES (
                'sp_001', 'art_001', 'ni_test_case', 'abc123', 'pdf_text', 1,
                NULL, NULL, NULL, 0.0, 0.0, 1.0, 1.0, 'synthetic text NEVER LEAK',
                'pymupdf_text_layer', 1.0, FALSE, '2026-12-28T00:00:00+00:00'
            )
            """
        )
    finally:
        con.close()


def _run_bridge(*argv: str) -> dict:
    proc = subprocess.run(
        [sys.executable, str(BRIDGE_PATH), *argv],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=True,
    )
    return json.loads(proc.stdout)


def test_application_tracks_and_ni_statutory_guard() -> None:
    from sruth.ciandlithe.case_studies.litigation_reference_models import (
        generate_draft_application_plan,
        list_application_tracks,
    )

    tracks = list_application_tracks()
    assert len(tracks) >= 8
    for t in tracks:
        assert t["total_min_months"] <= t["total_typical_months"] <= t["total_max_months"]
        assert t["reference_only"] is True
        assert t["analyst_review_required"] is True
        assert t["automated_submission_allowed"] is False

    ni_plan = generate_draft_application_plan(
        "NI", "ni_high_court_kbd", case_id="ni_test_case", event_date_iso="2025-01-15"
    )
    assert ni_plan["currency"] == "GBP"
    assert ni_plan["statutory_guard"]["valid"] is True
    assert ni_plan["limitation_check"] is not None
    assert "Equality Act 2010" not in " ".join(ni_plan["key_statutes"])

    eng_plan = generate_draft_application_plan("UK-ENG", "uk_eng_civil_et")
    assert eng_plan["jurisdiction"] == "UK-ENG"
    assert eng_plan["currency"] == "GBP"


def test_civil_rewards_currency_lock_and_criminal_maxima() -> None:
    from sruth.ciandlithe.case_studies.litigation_reference_models import (
        compute_civil_reward_summary,
        get_criminal_conviction_matrix,
    )

    ni = compute_civil_reward_summary(
        "NI", ["moderate_psychiatric_anxiety_depression"], special_damages_total=5000.0, aggravated_uplift_pct=20.0
    )
    assert ni["currency"] == "GBP"
    assert ni["combined_low"] <= ni["combined_midpoint"] <= ni["combined_maximum_indicative"]
    assert ni["reference_only"] is True
    assert ni["automated_submission_allowed"] is False

    roi = compute_civil_reward_summary("ROI", ["moderate_psychiatric_anxiety_depression"])
    assert roi["currency"] == "EUR"

    crim_ni = get_criminal_conviction_matrix(jurisdiction="NI")
    assert crim_ni["count"] >= 6
    assert all(r["jurisdiction"] == "NI" for r in crim_ni["items"])
    assert all(r["reference_only"] is True for r in crim_ni["items"])


def test_bridge_portfolio_schema_and_projections(tmp_path: Path) -> None:
    db_path = tmp_path / "vault.duckdb"
    _create_synthetic_vault_db(db_path)

    portfolio = _run_bridge("ciandlithe-portfolio", "--params-json", json.dumps({"db_path": str(db_path)}))
    assert portfolio["ok"] is True
    assert portfolio["totals"]["case_count"] == 1
    assert portfolio["totals"]["total_spans"] == 1
    assert portfolio["cases"][0]["jurisdiction"] == "UK-NIR"

    schema = _run_bridge(
        "ciandlithe-schema-overview",
        "--params-json",
        json.dumps({"db_path": str(db_path), "skip_probe": True}),
    )
    assert schema["ok"] is True
    assert schema["table_count"] == 14
    assert schema["zero_row_contents_exposed"] is True
    assert "synthetic text NEVER LEAK" not in json.dumps(schema)

    proj = _run_bridge(
        "ciandlithe-case-projections",
        "--payload-json",
        json.dumps(
            {
                "case_id": "ni_test_case",
                "jurisdiction": "NI",
                "track_type": "ni_high_court_kbd",
                "special_damages_total": 2500,
            }
        ),
    )
    assert proj["ok"] is True
    assert proj["reference_only"] is True
    assert proj["automated_submission_allowed"] is False
    assert proj["application_plan"]["track_id"] == "ni_high_court_kbd"
    assert proj["civil_rewards"]["currency"] == "GBP"
    assert proj["criminal_convictions"]["count"] >= 10


def test_ui_components_present() -> None:
    for rel in [
        "workbench.tsx",
        "components/PortfolioOverviewPanel.tsx",
        "components/ApplicationStepsTimelinePanel.tsx",
        "components/ConvictionsAndRewardsPanel.tsx",
        "components/SchemaVisualizerPanel.tsx",
    ]:
        assert (WORKBENCH_DIR / rel).exists(), f"Missing UI file: {rel}"
    wb = (WORKBENCH_DIR / "workbench.tsx").read_text(encoding="utf-8")
    assert 'useState<WorkspaceTab>("portfolio")' in wb
    assert "/api/sruth/cianchosaint/overview" in wb
    assert "/api/sruth/ciandlithe/schema-overview" in wb
    assert "/api/sruth/ciandlithe/case-projections" in wb
