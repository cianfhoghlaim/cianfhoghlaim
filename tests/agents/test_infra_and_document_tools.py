"""Unit tests for Lakehouse Infra Catalog, ADK Document Tools, Zero-Egress Guard,
Education iPad Bridge, and Courts Service One-Button Form Pilot.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from agents.adk.tools.infra_and_document_tools import (
    LOCAL_GEMMA4_ENDPOINT,
    ZeroEgressViolationError,
    enforce_zero_egress_llm_route,
    ingest_annotated_artefact,
    launch_fillable_form,
    query_infra_catalog,
)
from dlt_sources.infrastructure.infra_catalog import (
    collect_document_workflows,
    collect_infra_stacks,
    collect_reconciliation_drift,
)
from meaisinfhoghlaim.document_factory.ipad_exam_bridge import (
    publish_exam_pdf_to_ipad,
    scan_annotated_education_artefacts,
)
from sruth.ciandlithe.dlt_sources.court_forms_source import list_court_form_templates


def test_infra_catalog_discovers_comic_and_document_stacks() -> None:
    stacks = collect_infra_stacks(include_live_docker=False)
    names = {s["stack_name"] for s in stacks}
    for expected in ("mylar3", "codex", "komga", "paperless-ngx", "stirling-pdf", "docuseal", "webdav-ipad"):
        assert expected in names, f"Expected stack {expected!r} in infra catalog"

    by_name = {s["stack_name"]: s for s in stacks}
    assert by_name["docuseal"]["gold_standard_score"] == 6
    assert by_name["webdav-ipad"]["gold_standard_score"] == 6
    assert by_name["docuseal"]["pangolin_domain"] == "forms.cianfhoghlaim.ie"
    assert by_name["webdav-ipad"]["pangolin_domain"] == "files.cianfhoghlaim.ie"


def test_document_workflows_cover_all_domains() -> None:
    workflows = collect_document_workflows()
    domains = {w["domain"] for w in workflows}
    assert {"media_comics", "education", "legal_courts", "policing_defence"} <= domains


def test_zero_egress_guard_blocks_cloud_llms_for_vault_artefacts() -> None:
    with pytest.raises(ZeroEgressViolationError):
        enforce_zero_egress_llm_route(
            "/Users/cianmacandeisigh/dev/stedding/dlithe_vault/submitted/dv_order.pdf",
            privacy_tier="zero_egress_vault",
            requested_endpoint="https://generativelanguage.googleapis.com/v1beta",
        )

    # Even if privacy_tier were accidentally marked team_education, vault path STILL blocks cloud egress
    with pytest.raises(ZeroEgressViolationError):
        enforce_zero_egress_llm_route(
            "/Users/cianmacandeisigh/dev/stedding/chosaint_vault/policy_note.pdf",
            privacy_tier="team_education",
            requested_endpoint="https://api.openai.com/v1",
        )

    assert (
        enforce_zero_egress_llm_route(
            "/Users/cianmacandeisigh/dev/stedding/dlithe_vault/submitted/dv_order.pdf",
            privacy_tier="zero_egress_vault",
        )
        == LOCAL_GEMMA4_ENDPOINT
    )


def test_launch_fillable_form_enforces_local_vault_for_courts() -> None:
    res = launch_fillable_form("ie_courts_domestic_violence_safety_order", domain="legal_courts")
    assert res["status"] == "ready"
    assert res["privacy_tier"] == "zero_egress_vault"
    assert res["llm_route"] == LOCAL_GEMMA4_ENDPOINT
    assert "dlithe_vault/submitted/ie_courts_domestic_violence_safety_order" in res["writeback_dir"]
    assert res["ipad_form_url"].endswith("/d/ie_courts_domestic_violence_safety_order")


def test_education_ipad_bridge_roundtrip(tmp_path: Path) -> None:
    src_pdf = tmp_path / "lc_maths_2025_p1.pdf"
    src_pdf.write_bytes(b"%PDF-1.4 sample leaving cert maths paper")

    webdav_root = tmp_path / "webdav_education"
    paperless_inbox = tmp_path / "paperless_consume"
    artefact = publish_exam_pdf_to_ipad(
        src_pdf,
        jurisdiction="ie",
        exam="leaving_cert",
        subject="mathematics",
        year=2025,
        also_send_to_paperless=True,
        webdav_root=webdav_root,
        paperless_consume=paperless_inbox,
    )
    assert Path(artefact.local_path).is_file()
    assert (paperless_inbox / "ie_leaving_cert_mathematics_2025_lc_maths_2025_p1.pdf").is_file()

    # Simulate Apple Pencil annotated writeback
    annotated_dir = tmp_path / "annotated" / "ie" / "leaving_cert" / "mathematics"
    annotated_dir.mkdir(parents=True)
    annotated_pdf = annotated_dir / "lc_maths_2025_p1_annotated.pdf"
    annotated_pdf.write_bytes(b"%PDF-1.4 annotated with apple pencil")

    found = scan_annotated_education_artefacts(tmp_path / "annotated")
    assert len(found) == 1
    assert found[0].subject == "mathematics"

    ingested = ingest_annotated_artefact(str(annotated_pdf), domain="education_annotated")
    assert ingested["status"] == "queued_for_lakehouse"
    assert ingested["artefact_id"] == found[0].artefact_id


def test_court_forms_catalog_and_adk_query() -> None:
    forms = list_court_form_templates()
    slugs = {f["slug"] for f in forms}
    assert "ie_courts_domestic_violence_safety_order" in slugs
    assert all(f["privacy_tier"] == "zero_egress_vault" for f in forms)

    result = query_infra_catalog(search="docuseal", include_live_docker=False)
    assert result["stacks_count"] >= 1


def test_four_plane_reconciliation_drift_detector() -> None:
    fake_stacks = [
        {
            "stack_name": "docuseal",
            "enabled_in_deployment_choice": True,
            "running_locally": False,
            "has_komodo_toml": True,
            "pangolin_domain": "forms.cianfhoghlaim.ie",
        },
        {
            "stack_name": "codex",
            "enabled_in_deployment_choice": True,
            "running_locally": True,
            "has_komodo_toml": True,
            "pangolin_domain": "codex.cianfhoghlaim.ie",
        },
    ]
    fake_sites = [{"name": "macbook", "nice_id": "abc", "online": True}]
    fake_resources = [{"nice_id": "codex", "full_domain": "codex.cianfhoghlaim.ie"}]

    drift = collect_reconciliation_drift(
        stacks=fake_stacks,
        pangolin_sites=fake_sites,
        pangolin_resources=fake_resources,
        include_live_docker=True,
        include_live_pangolin=True,
    )
    assert len(drift) == 1
    assert drift[0]["stack_name"] == "docuseal"
    assert "not_running" in drift[0]["drift_kinds"]
    assert "missing_pangolin_route" in drift[0]["drift_kinds"]

