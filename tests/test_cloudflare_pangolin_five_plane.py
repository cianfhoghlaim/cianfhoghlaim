"""Tests for Cloudflare Free-Tier IaC, Pangolin Private Ecosystem, and 5-Plane Data Infrastructure."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from dlt_sources.infrastructure.infra_catalog import (
    collect_cloudflare_free_tier_posture,
    collect_document_workflows,
    collect_pangolin_observability_and_ai_gateway,
)
from scripts.sync_cloudflare_edge_data import (
    assert_zero_leak_public_path,
    build_edge_sync_bundle,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_pangolin_master_blueprint_unifies_ipad_and_has_no_admin_role() -> None:
    bp_path = REPO_ROOT / "bonneagar" / "pangolin" / "private-resources.blueprint.yaml"
    doc = yaml.safe_load(bp_path.read_text(encoding="utf-8"))
    priv = doc["private-resources"]

    for key, expected_domain in (
        ("webdav-ipad", "files.cianfhoghlaim.ie"),
        ("stirling-pdf", "stirling.cianfhoghlaim.ie"),
        ("docuseal", "forms.cianfhoghlaim.ie"),
        ("cianfhoghlaim-app", "app.cianfhoghlaim.ie"),
        ("cianfhoghlaim-api", "api.cianfhoghlaim.ie"),
        ("unsloth", "unsloth.cianfhoghlaim.ie"),
        ("litellm", "litellm.cianfhoghlaim.ie"),
    ):
        assert key in priv, f"Missing {key} in private-resources.blueprint.yaml"
        assert priv[key]["full-domain"] == expected_domain
        assert "Admin" not in (priv[key].get("roles") or [])


def test_pangolin_health_checks_cover_ipad_and_gemma4() -> None:
    checks, gateways = collect_pangolin_observability_and_ai_gateway()
    names = {c["check_name"] for c in checks}
    assert {
        "bunchloch-webdav-ipad",
        "bunchloch-stirling-pdf",
        "bunchloch-unsloth-gemma4",
        "bunchloch-hono-api",
    }.issubset(names)
    gw_ids = {g["gateway_id"] for g in gateways}
    assert gw_ids == {"ai-private", "ai-public"}


def test_cloudflare_free_tier_posture_within_strict_limits() -> None:
    posture = collect_cloudflare_free_tier_posture()[0]
    assert posture["free_tier_compliant"] is True
    assert posture["waf_custom_rules_used"] == 5
    assert posture["waf_custom_rules_limit"] == 5
    assert posture["rate_limit_rule_configured"] is True
    assert posture["pdf_cache_rule_configured"] is True
    assert posture["cors_transform_configured"] is True
    assert posture["ai_crawl_control_enabled"] is True
    assert posture["private_surface_edge_shield"] is True
    assert posture["declarative_cloudflared_tunnel"] is True
    assert posture["edge_worker_configured"] is True
    assert posture["r2_soft_cap_gb"] <= 8.5
    assert posture["d1_soft_cap_mb"] <= 4000


def test_education_workflow_promoted_to_deployed_two_zone() -> None:
    wfs = {w["workflow_id"]: w for w in collect_document_workflows()}
    lc_wf = wfs["education_ie_lc_jc"]
    assert lc_wf["status"] == "deployed"
    assert lc_wf["llm_tier"] == "tier3_local_gemma4_8888"
    assert "https://app.cianfhoghlaim.ie/ipad-exams" in lc_wf["pangolin_urls"]
    assert "https://files.cianfhoghlaim.ie/education/ie" in lc_wf["pangolin_urls"]


def test_cloudflare_edge_sync_blocks_private_paths_and_enforces_quota(tmp_path: Path) -> None:
    for forbidden in (
        "/Users/test/stedding/artifacts/education/annotated/lc_2024_completed.pdf",
        "/Users/test/stedding/dlithe_vault/submitted/form.pdf",
        "/Users/test/stedding/chosaint_vault/secret.pdf",
        "/Users/test/stedding/identity/cv.pdf",
        "/tmp/foo.strokes.json",
    ):
        with pytest.raises(PermissionError):
            assert_zero_leak_public_path(forbidden)

    # Dry-run bundle on empty DB passes zero-leak check cleanly
    res = build_edge_sync_bundle(
        db_path=tmp_path / "missing.duckdb",
        output_dir=tmp_path / "edge_out",
    )
    assert res["ok"] is True
    assert "PASS" in res["vault_leak_check"]
    assert Path(res["d1_sql_path"]).is_file()
    assert Path(res["kv_json_path"]).is_file()
    assert Path(res["r2_manifest_path"]).is_file()
