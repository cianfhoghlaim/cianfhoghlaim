"""Unit tests for the ``sruth/crypteolas`` bounded vertical."""

from __future__ import annotations

import ast
import json
import pathlib

import yaml
from sruth.crypteolas.agents import adk_tools, mcp_server
from sruth.crypteolas.cocoindex_flows import protocol_intel

CRYPTEOLAS_ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_subapp_manifest_is_valid_tier3_busl() -> None:
    manifest_path = CRYPTEOLAS_ROOT / "subapp_manifest.yaml"
    data = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    assert data["api_version"] == "cianfhoghlaim/v1"
    assert data["kind"] == "subapp"
    assert data["metadata"]["name"] == "crypteolas"
    assert data["spec"]["tier"] == 3
    assert data["spec"]["licence"] == "BUSL-1.1"
    assert "web3-credentials" in data["spec"]["depends_on_tier_1"]


def test_zero_cross_sruth_imports() -> None:
    """Enforce bounded vertical isolation: no imports from sibling sruth/* verticals."""
    forbidden_siblings = {"tuatha", "cianchosaint", "ciandlithe", "ciancheiltis", "gemini_hackathon"}
    for py_file in CRYPTEOLAS_ROOT.rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    parts = alias.name.split(".")
                    if len(parts) >= 2 and parts[0] == "sruth" and parts[1] in forbidden_siblings:
                        raise AssertionError(
                            f"Cross-sruth import {alias.name!r} forbidden in {py_file}"
                        )
            elif isinstance(node, ast.ImportFrom) and node.module:
                parts = node.module.split(".")
                if len(parts) >= 2 and parts[0] == "sruth" and parts[1] in forbidden_siblings:
                    raise AssertionError(
                        f"Cross-sruth import {node.module!r} forbidden in {py_file}"
                    )


def test_protocol_intel_cocoindex_metadata_and_classifier() -> None:
    assert (
        protocol_intel.ProtocolIntelChunk.__coco_memo_type_id__
        == "crypteolas.protocol_intel.ProtocolIntelChunk.v1"
    )
    assert protocol_intel.classify_protocol_domain("specs/x402_middleware.md") == "x402_payments"
    assert protocol_intel.classify_protocol_domain("docs/erc4361_siwe.md") == "siwe_auth"
    assert (
        protocol_intel.classify_protocol_domain("contracts/AchievementToken.sol")
        == "soulbound_credentials"
    )
    assert protocol_intel.classify_protocol_domain("contracts/Vault.sol") == "smart_contracts"


def test_mcp_server_tools_execute() -> None:
    assert mcp_server.mcp.name == "crypteolas"

    hashed = mcp_server.hash_evidence(json.dumps({"quest": "q1", "score": 100}))
    assert hashed["algorithm"] == "keccak256"
    assert hashed["evidence_hash"].startswith("0x")
    assert len(hashed["evidence_hash"]) == 66

    batch = mcp_server.build_merkle_batch(
        [hashed["evidence_hash"], mcp_server.hash_evidence('{"quest":"q2"}')["evidence_hash"]],
        target_hash=hashed["evidence_hash"],
    )
    ver = mcp_server.verify_credential(
        student_address="0x" + "11" * 20,
        badge_id="badge-1",
        subject="mathematics",
        evidence_json=json.dumps({"quest": "q1", "score": 100}),
        evidence_hash=hashed["evidence_hash"],
        merkle_root=batch["merkle_root"],
        merkle_proof=batch["proof"],
    )
    assert ver["valid"] is True

    abi_info = mcp_server.inspect_contract_abi("AchievementToken")
    assert abi_info["ok"] is True
    assert "mint" in abi_info["functions"]

    challenge = mcp_server.build_x402_challenge("/api/crypteolas/x402/demo")
    assert challenge["x402Version"] == 1
    assert challenge["accepts"][0]["asset"] == "USDC"


def test_adk_tools_bundle() -> None:
    tools = adk_tools.get_crypteolas_adk_tools()
    assert len(tools) == 7
    res = adk_tools.crypteolas_hash_evidence({"subject": "gaeilge", "level": "HL"})
    assert res["evidence_hash"].startswith("0x")
    abi = adk_tools.crypteolas_inspect_abi("CredAnchor")
    assert "publish" in abi["functions"]
    risk = adk_tools.crypteolas_evaluate_protocol_risk_and_stability(
        protocol_id="lending_core_v3",
        collateral_usd=1_500_000.0,
        debt_usd=900_000.0,
        liquidation_threshold=0.82,
    )
    assert risk["is_financial_advice"] is False
    assert risk["semantic_proof"]["valid"] is True
    assert risk["peg_ode_stability"]["asymptotically_stable"] is True


def test_offline_crypteolas_analytics_aggregator() -> None:
    from dlt_sources.crypteolas.analytics_aggregator import crypteolas_unified_analytics_source

    source = crypteolas_unified_analytics_source(use_local_scrapes=True)
    assert len(source.selected_resources) == 4
    for res in source.selected_resources.values():
        rows = list(res)
        assert len(rows) >= 3


def test_marimo_notebook_has_pep723_and_valid_syntax() -> None:
    nb_path = CRYPTEOLAS_ROOT / "notebooks" / "01_crypteolas_defi_and_credentials.py"
    source = nb_path.read_text(encoding="utf-8")
    assert "# /// script" in source
    assert "cianfhoghlaim-web3-credentials" in source
    ast.parse(source, filename=str(nb_path))
