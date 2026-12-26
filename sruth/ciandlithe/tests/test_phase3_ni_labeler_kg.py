"""Isolated unit tests for CIANDLITHE Phase 3 (Tasks 4.1, 4.2, 4.3).

Never reads or writes anything inside ``stedding/``. Uses ``tmp_path`` DuckDB
and offline/mocked runners only.
"""
from __future__ import annotations

import importlib
import sys
from pathlib import Path

import duckdb
import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parents[3]
CIANDLITHE_ROOT = REPO_ROOT / "sruth" / "ciandlithe"

for _p in (str(REPO_ROOT), str(CIANDLITHE_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


# ---------------------------------------------------------------------------
# Task 4.1 — NI/ROI OSINT allowlist & 6 NI public-law DLT connectors
# ---------------------------------------------------------------------------


def test_osint_allowlist_contains_ni_hosts() -> None:
    allowlist_path = (
        CIANDLITHE_ROOT
        / "dlt_sources"
        / "ciandlithe"
        / "common"
        / "osint_allowlist.yaml"
    )
    assert allowlist_path.is_file(), f"Missing {allowlist_path}"
    data = yaml.safe_load(allowlist_path.read_text(encoding="utf-8"))
    assert isinstance(data, dict)
    entries = data.get("sources") or data.get("allowlist") or data.get("entries") or []
    assert isinstance(entries, list) and len(entries) > 0

    raw_text = yaml.dump(data).lower()
    assert "employmenttribunalsni.org.uk" in raw_text
    assert "nipso.org.uk" in raw_text


@pytest.mark.parametrize(
    ("module_name", "source_attr"),
    [
        ("courtsni", "courtsni_source"),
        ("judiciaryni", "judiciaryni_source"),
        ("bailii_ni", "bailii_ni_source"),
        ("oitfet_ni", "oitfet_ni_source"),
        ("equalityni_dda", "equalityni_dda_source"),
        ("nipso_ni", "nipso_ni_source"),
    ],
)
def test_ni_court_connectors_import_and_stamp_records(
    module_name: str,
    source_attr: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("USE_LOCAL_SCRAPES", "true")
    monkeypatch.setenv("CIANDLITHE_LOCAL_SCRAPES_DIR", str(tmp_path))

    # Import via package so relative imports work cleanly.
    pkg_name = "sruth.ciandlithe.dlt_sources.ciandlithe.northern_ireland.courts"
    courts_pkg = importlib.import_module(pkg_name)
    assert source_attr in courts_pkg.__all__

    mod = importlib.import_module(f"{pkg_name}.{module_name}")
    source_fn = getattr(mod, source_attr)
    assert callable(source_fn)

    # Create a tiny local fixture HTML file matching each module's scrape path.
    fixture_dir = tmp_path / module_name
    fixture_dir.mkdir(parents=True, exist_ok=True)
    sample_html = (
        "<html><head><title>Sample NI Notice</title></head>"
        "<body><p>Sample NI decision [2025] NICA 12 under DDA 1995.</p></body></html>"
    )
    (fixture_dir / "index.html").write_text(sample_html, encoding="utf-8")

    source = source_fn()
    assert source is not None
    # Verify dlt.source exposes resources dict.
    resources = getattr(source, "resources", {})
    assert len(resources) >= 1

    # Validate stamping helper directly against the OSINT ceiling invariant.
    crawl_mod = importlib.import_module(f"{pkg_name}._crawl")
    stamped = crawl_mod.stamp_ni_record(
        {"url": "https://example.org.uk/sample", "title": "Sample"},
        source_name=module_name,
        entity=module_name,
        entity_type="guidance",
        source_url="https://example.org.uk/sample",
    )
    assert stamped["osint_ceiling_enforced"] is True
    assert stamped["analyst_review_required"] is True
    assert stamped["jurisdiction"] == "NI"


# ---------------------------------------------------------------------------
# Task 4.2 — 6 normalized litigation tables, NI statutory guard, limitations & labeler
# ---------------------------------------------------------------------------

EXPECTED_PHASE3_TABLES = (
    "case_local_llm_analyses",
    "case_entities_and_actors",
    "case_claim_elements",
    "case_disability_harm_ledger",
    "case_damages_ledger",
    "case_deadlines_and_bundles",
)


def test_six_litigation_tables_created_idempotently(tmp_path: Path) -> None:
    from sruth.ciandlithe.case_studies.private_case_engine import _init_schema

    db_path = tmp_path / "vault_test.duckdb"
    con = duckdb.connect(str(db_path))
    try:
        _init_schema(con)
        _init_schema(con)  # idempotent second call
        rows = con.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'ciandlithe_private'
            """
        ).fetchall()
        existing = {r[0] for r in rows}
        for table in EXPECTED_PHASE3_TABLES:
            assert table in existing, f"Missing ciandlithe_private.{table}"
    finally:
        con.close()


def test_ni_statutory_guard_flags_equality_act_2010() -> None:
    from sruth.ciandlithe.case_studies.vault_labeler import validate_ni_statutory_citation

    bad = validate_ni_statutory_citation("NI", ["Equality Act 2010"])
    assert bad["valid"] is False
    assert "Equality Act 2010" in bad["flagged_citations"]
    assert "Disability Discrimination Act 1995" in str(bad["recommended_replacement"])

    good = validate_ni_statutory_citation(
        "NI",
        ["Disability Discrimination Act 1995 (NI as amended)"],
    )
    assert good["valid"] is True
    assert good["flagged_citations"] == []


def test_compute_limitation_deadlines_ni_and_roi() -> None:
    from sruth.ciandlithe.case_studies.vault_labeler import compute_limitation_deadlines

    ni_pi = compute_limitation_deadlines(
        "NI",
        "2024-05-10",
        cause_type="personal_injury",
        as_of_date_iso="2025-05-10",
    )
    assert ni_pi["years_limit"] == 3.0
    assert ni_pi["limitation_expiry_iso"] == "2027-05-10"

    ni_contract = compute_limitation_deadlines(
        "NI",
        "2024-05-10",
        cause_type="contract",
        as_of_date_iso="2025-05-10",
    )
    assert ni_contract["years_limit"] == 6.0
    assert ni_contract["limitation_expiry_iso"] == "2030-05-10"

    ni_defam = compute_limitation_deadlines(
        "NI",
        "2024-05-10",
        cause_type="defamation",
        as_of_date_iso="2025-05-10",
    )
    assert ni_defam["years_limit"] == 1.0
    assert ni_defam["limitation_expiry_iso"] == "2025-05-10"

    roi_pi = compute_limitation_deadlines(
        "ROI",
        "2024-05-10",
        cause_type="personal_injury",
        as_of_date_iso="2025-05-10",
    )
    assert roi_pi["years_limit"] == 2.0
    assert roi_pi["limitation_expiry_iso"] == "2026-05-10"
    assert roi_pi["stop_clock_note"] is not None
    assert "s.50" in roi_pi["stop_clock_note"]


def test_damages_brackets_reference_only_and_review_required() -> None:
    from sruth.ciandlithe.case_studies.vault_labeler import (
        NI_GREEN_BOOK_6TH_ED_BRACKETS,
        ROI_JC_PI_GUIDELINES_BRACKETS,
    )

    assert len(NI_GREEN_BOOK_6TH_ED_BRACKETS) > 0
    assert len(ROI_JC_PI_GUIDELINES_BRACKETS) > 0
    for entry in NI_GREEN_BOOK_6TH_ED_BRACKETS.values():
        assert entry["currency"] == "GBP"
        assert entry["reference_only"] is True
        assert entry["analyst_review_required"] is True
    for entry in ROI_JC_PI_GUIDELINES_BRACKETS.values():
        assert entry["currency"] == "EUR"
        assert entry["reference_only"] is True
        assert entry["analyst_review_required"] is True


def test_label_vault_exhibits_batch_offline_mock_and_egress_guard(tmp_path: Path) -> None:
    from sruth.ciandlithe.case_studies.vault_labeler import (
        ZeroEgressViolationError,
        label_vault_exhibits_batch,
    )

    con = duckdb.connect(str(tmp_path / "labeler_test.duckdb"))
    try:
        exhibits = [
            {
                "artifact_id": "exh_001",
                "case_id": "qub_equality_act_nipso",
                "jurisdiction_scope": "NI_PRIMARY",
                "event_date_iso": "2025-01-15",
                "statutes": ["Equality Act 2010"],
                "damages_bracket_key": "moderate_psychiatric_anxiety_depression",
            }
        ]

        # Non-loopback endpoint must be rejected.
        with pytest.raises(ZeroEgressViolationError):
            label_vault_exhibits_batch(
                con,
                exhibits,
                endpoint_url="https://api.openai.com/v1",
            )

        # Offline deferred fallback when runner returns None.
        offline_summary = label_vault_exhibits_batch(
            con,
            exhibits,
            endpoint_url="http://127.0.0.1:8888/v1",
            llm_runner=lambda *args, **kwargs: None,
        )
        assert offline_summary["offline_deferred_count"] == 1
        assert offline_summary["labeled_count"] == 0
        assert offline_summary["statutory_guard_flags_count"] == 1
        assert offline_summary["results"][0]["status"] == "offline_deferred"

        # Injected mock runner producing labeled output.
        def _mock_runner(exhibit, *, endpoint_url, client_name):
            assert client_name == "UnslothVaultOnly"
            return {
                "jurisdiction_scope": "NI_PRIMARY",
                "track_isolation": "CIVIL_PART_I",
                "actors": [{"actor_role": "CLAIMANT", "entity_label": "Claimant A"}],
                "claim_elements": [
                    {
                        "jurisdiction": "NI",
                        "cause_of_action": "DDA 1995 (NI)",
                        "legal_element": "Reasonable adjustments",
                        "strength_score": 0.85,
                        "rationale": "Mocked span evidence",
                    }
                ],
                "disability_causal_links": [
                    {
                        "condition_domain": "psychiatric",
                        "pre_conduct_baseline_summary": "Stable",
                        "alleged_ceo_conduct_or_omission": "Failure to accommodate",
                        "post_conduct_exacerbation_delta": "Worsened anxiety",
                    }
                ],
                "green_book_or_jc_bracket_hint": "moderate_psychiatric_anxiety_depression",
            }

        labeled_summary = label_vault_exhibits_batch(
            con,
            [
                {
                    "artifact_id": "exh_002",
                    "case_id": "qub_equality_act_nipso",
                    "jurisdiction_scope": "NI_PRIMARY",
                    "event_date_iso": "2025-02-01",
                    "statutes": ["DDA 1995 (NI)"],
                }
            ],
            endpoint_url="http://127.0.0.1:8888/v1",
            llm_runner=_mock_runner,
        )
        assert labeled_summary["labeled_count"] == 1
        assert labeled_summary["offline_deferred_count"] == 0
        assert labeled_summary["results"][0]["status"] == "labeled"
        assert labeled_summary["results"][0]["result"]["osint_ceiling_enforced"] is True
        assert labeled_summary["results"][0]["result"]["analyst_review_required"] is True

        counts = {
            t: con.execute(f"SELECT COUNT(*) FROM ciandlithe_private.{t}").fetchone()[0]
            for t in EXPECTED_PHASE3_TABLES
        }
        assert counts["case_local_llm_analyses"] >= 2
        assert counts["case_entities_and_actors"] >= 1
        assert counts["case_claim_elements"] >= 1
        assert counts["case_disability_harm_ledger"] >= 1
        assert counts["case_damages_ledger"] >= 1
        assert counts["case_deadlines_and_bundles"] >= 1
    finally:
        con.close()


# ---------------------------------------------------------------------------
# Task 4.3 — CocoIndex v1.4 flows & Graphiti bi-temporal contradiction store
# ---------------------------------------------------------------------------


def test_cocoindex_flows_import_and_enforce_local_zero_egress() -> None:
    vault_flow = importlib.import_module(
        "sruth.ciandlithe.cocoindex_flows.ciandlithe.vault.dlithe_vault_exhibits_flow"
    )
    corpus_flow = importlib.import_module(
        "sruth.ciandlithe.cocoindex_flows.ciandlithe.corpus.ni_public_law_flow"
    )

    assert vault_flow.TABLE_NAME == "ciandlithe_private_exhibits"
    assert vault_flow.EMBED_MODEL == "google/embeddinggemma-2"
    assert corpus_flow.TABLE_NAME == "ciandlithe_ni_public_law"
    assert "courtsni" in corpus_flow.NI_PUBLIC_LAW_SOURCES
    assert "oitfet_ni" in corpus_flow.NI_PUBLIC_LAW_SOURCES

    with pytest.raises(vault_flow.ZeroEgressPathError):
        vault_flow.assert_local_only_path("s3://bucket/private/exhibit.pdf")

    with pytest.raises(vault_flow.ZeroEgressPathError):
        vault_flow.assert_loopback_endpoint("https://api.openai.com/v1")


def test_vault_graphiti_clearance_and_date_contradictions() -> None:
    vault_graphiti = importlib.import_module(
        "sruth.ciandlithe.agents.memory.vault_graphiti"
    )

    client = vault_graphiti.VaultGraphitiClient()
    assert client.clearance_zone == "PRIVATE_VAULT"
    assert client.private_vault is True

    with pytest.raises(vault_graphiti.ZeroEgressGraphError):
        vault_graphiti.VaultGraphitiClient(uri="falkor://remote.example.com:6379")

    conflicts = vault_graphiti.detect_date_contradictions(
        [
            {
                "event_id": "e1",
                "entity_name": "Institution X",
                "claim_key": "accommodation meeting",
                "event_date": "10/03/2025",
                "source_exhibit_id": "exh_a",
            },
            {
                "event_id": "e2",
                "entity_name": "institution x",
                "claim_key": "Accommodation Meeting",
                "event_date": "2025-04-16",
                "source_exhibit_id": "exh_b",
            },
        ]
    )
    assert len(conflicts) == 1
    assert conflicts[0].day_delta == 37
    assert conflicts[0].severity == "critical"
