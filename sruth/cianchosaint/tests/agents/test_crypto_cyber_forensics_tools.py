"""Unit tests for Cianchosaint Pillar B crypto-forensics tools, workspace ACL, and DLT."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

# Ensure sruth/cianchosaint's internal `agents/` package layout resolves cleanly
_SRUTH_ROOT = Path(__file__).resolve().parents[2]
if str(_SRUTH_ROOT) not in sys.path:
    sys.path.insert(0, str(_SRUTH_ROOT))

from agents.cianchosaint.security import ClearanceScope, ClearanceViolationError
from agents.cianchosaint.tools.collaboration_workspace import CollaborationWorkspaceManager
from agents.cianchosaint.tools.crypto_cyber_forensics import (
    audit_smart_contract_patterns,
    build_cyberchef_crypto_recipe,
    evaluate_defi_liquidation_fragility,
    export_gaffer_crypto_cluster_elements,
    lookup_tri_jurisdiction_crypto_statutes,
)
from dlt_sources.cianchosaint.crypto_forensics.tri_jurisdiction_crypto_osint import (
    assert_url_allowlisted,
    crypto_regulatory_notices,
)


def test_tri_jurisdiction_statutory_lookup() -> None:
    res = lookup_tri_jurisdiction_crypto_statutes(
        scenario="cross-border VASP pooling", jurisdictions=("ie", "en", "ni")
    )
    assert res["osint_ceiling_enforced"] is True
    assert res["analyst_review_required"] is True
    assert set(res["jurisdictions"].keys()) == {"ie", "en", "ni"}
    assert any("MiCA" in s for s in res["jurisdictions"]["ie"]["vasp_regulation"])
    assert any("ECCTA" in s for s in res["jurisdictions"]["en"]["seizure_and_device_powers"])
    assert any("Palace Barracks" in b for b in res["jurisdictions"]["ni"]["lead_bodies"])


def test_defi_liquidation_fragility_math() -> None:
    res = evaluate_defi_liquidation_fragility(
        collateral_value=750_000.0,
        liquidation_threshold=0.896,
        total_debt=600_000.0,
        leverage_multiple=9.0,
    )
    assert res["health_factor"] == pytest.approx(1.12, abs=1e-3)
    assert res["risk_band"] == "CRITICAL"
    assert res["collateral_drop_to_liquidation_pct"] == pytest.approx(10.71, abs=0.05)


def test_smart_contract_auditor_flags_cianchosaint_classes_and_enforces_clearance() -> None:
    vuln_solidity = """
    contract Demo {
        uint256 privateKey = 0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80;
        function setBlob(bytes32 k, bytes calldata cborData) external {}
        function setSignedBlob(bytes32 h, bytes memory sig) external { ecrecover(h, 27, 0, 0); }
        function splitSignature(bytes memory sig) internal pure { assembly { mload(sig) } }
        function getAllKeys() external view returns (bytes32[] memory) {}
    }
    """
    # PUBLIC scope must be refused fail-closed
    with pytest.raises(ClearanceViolationError):
        audit_smart_contract_patterns(
            vuln_solidity,
            contract_name="Demo",
            clearance_scope=ClearanceScope.PUBLIC,
            hitl_confirmed=True,
        )

    res = audit_smart_contract_patterns(
        vuln_solidity,
        contract_name="Demo",
        clearance_scope=ClearanceScope.INTERNAL,
        hitl_confirmed=True,
    )
    classes = {f["vuln_class"] for f in res["findings"]}
    assert "MISSING_ACCESS_CONTROL" in classes
    assert "SIGNATURE_REPLAY" in classes
    assert "ASSEMBLY_ECRECOVER_MALLEABILITY" in classes
    assert "UNBOUNDED_LOOP_DOS" in classes
    assert "HARDCODED_KEY_OR_SEED" in classes
    assert "UNVALIDATED_CBOR_OR_ABI" in classes


def test_cyberchef_and_gaffer_exports_internal_hitl() -> None:
    recipe = build_cyberchef_crypto_recipe(
        "cbor_inspect",
        payload_preview="a1616101",
        clearance_scope=ClearanceScope.INTERNAL,
        hitl_confirmed=True,
    )
    assert recipe["execution_mode"] == "offline_airgapped_zero_cloud_egress"
    assert recipe["recipe"][1]["op"] == "CBOR Decode"

    gaffer = export_gaffer_crypto_cluster_elements(
        cluster_id="c-001",
        vasp_name="example-vasp",
        jurisdiction="cross_border_cta",
        custody_sha256="b" * 64,
        wallet_commitments=("c" * 64,),
        clearance_scope=ClearanceScope.INTERNAL,
        hitl_confirmed=True,
    )
    assert gaffer["schema"] == "gaffer-v2-elements"
    assert gaffer["element_count"] == 4
    assert gaffer["bailo_data_card_ref"]["osintCeilingEnforced"] is True


def test_workspace_canaccess_acl_and_stroom_chain() -> None:
    mgr = CollaborationWorkspaceManager()
    ws = mgr.create_workspace("ws-cork-2026", "Cork Summit Exchange", "a@garda.ie")
    mgr.add_dossier(
        ws.workspace_id,
        dossier_id="dos-1",
        cohort="crypto_cyber_forensics",
        source="https://www.centralbank.ie/",
        added_by="a@garda.ie",
        custody_sha256="d" * 64,
        jurisdiction="ie",
    )
    now = datetime.now(UTC)
    mgr.grant_dossier_access(
        ws.workspace_id,
        dossier_id="dos-1",
        target_org="psni",
        statutory_basis="March 2026 Cork UK-IE Summit MoU",
        granted_by="supt@garda.ie",
        expires_at=(now + timedelta(hours=2)).isoformat(),
    )
    assert mgr.verify_dossier_access(ws.workspace_id, "dos-1", "psni", now_dt=now).dossier_id == "dos-1"
    with pytest.raises(PermissionError):
        mgr.verify_dossier_access(ws.workspace_id, "dos-1", "psni", now_dt=now + timedelta(hours=3))

    assert mgr.revoke_dossier_access(ws.workspace_id, "dos-1", "psni", "supt@garda.ie") == 1
    with pytest.raises(PermissionError):
        mgr.verify_dossier_access(ws.workspace_id, "dos-1", "psni", now_dt=now)

    # Verify hash-chained Stroom JSONL export
    lines = mgr.export_stroom_audit_jsonl(ws.workspace_id).splitlines()
    assert len(lines) == 4
    parsed = [json.loads(line) for line in lines]
    assert parsed[0]["EventDetail"]["PrevEntrySha256"] == "0" * 64
    for i in range(1, len(parsed)):
        assert parsed[i]["EventDetail"]["PrevEntrySha256"] == parsed[i - 1]["EventDetail"]["EntrySha256"]


def test_dlt_crypto_osint_allowlist_enforcement() -> None:
    rows = list(crypto_regulatory_notices(use_local_scrapes=True))
    assert len(rows) == 5
    assert {r["jurisdiction"] for r in rows} == {"ie", "en", "ni"}
    with pytest.raises(PermissionError):
        assert_url_allowlisted("https://unallowlisted-foreign-site.example/")
