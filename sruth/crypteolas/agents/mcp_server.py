"""MCP 2.x server for ``sruth/crypteolas``.

Exposes deterministic evidence hashing, off-chain Soulbound credential
verification, ABI inspection, and x402 payment-challenge builders over
``mcp.server.mcpserver.MCPServer``.
"""

from __future__ import annotations

import json
from typing import Any, Literal

from cianfhoghlaim.web3_credentials import (
    ACHIEVEMENT_TOKEN_ABI,
    CRED_ANCHOR_ABI,
    REVOCATION_LIST_ABI,
    SoulboundCredential,
    build_merkle_proof,
    compute_evidence_hash,
    compute_merkle_root,
    verify_soulbound_credential,
)
from cianfhoghlaim.web3_credentials import (
    BoundaryConstraint,
    ContentDeclaration,
    evaluate_peg_collateral_dynamics,
    pchip_monotone_interp,
    verify_semantic_coordination,
)
from mcp.server.mcpserver import MCPServer

mcp = MCPServer(
    name="crypteolas",
    instructions=(
        "Crypteolas Web3 protocol intelligence, Soulbound educational credential "
        "verification (AchievementToken, CredAnchor, RevocationList), and x402 "
        "HTTP 402 payment-challenge tooling."
    ),
)

_ABI_MAP: dict[str, tuple[dict[str, Any], ...]] = {
    "AchievementToken": ACHIEVEMENT_TOKEN_ABI,
    "CredAnchor": CRED_ANCHOR_ABI,
    "RevocationList": REVOCATION_LIST_ABI,
}


@mcp.tool()
def hash_evidence(
    payload_json: str,
    algorithm: Literal["keccak256", "sha256"] = "keccak256",
) -> dict[str, str]:
    """Compute a deterministic 32-byte evidence hash from a JSON string or raw text."""
    try:
        parsed = json.loads(payload_json)
    except json.JSONDecodeError:
        parsed = payload_json
    digest = compute_evidence_hash(parsed, algorithm=algorithm)
    return {"algorithm": algorithm, "evidence_hash": digest}


@mcp.tool()
def verify_credential(
    student_address: str,
    badge_id: str,
    subject: str,
    evidence_json: str,
    evidence_hash: str,
    merkle_root: str | None = None,
    merkle_proof: list[str] | None = None,
    revoked_hashes: list[str] | None = None,
    algorithm: Literal["keccak256", "sha256"] = "keccak256",
) -> dict[str, Any]:
    """Verify a Soulbound educational credential off-chain against hash, Merkle root, and revocations."""
    evidence = json.loads(evidence_json)
    cred = SoulboundCredential(
        student_address=student_address,
        badge_id=badge_id,
        subject=subject,
        evidence=evidence,
        evidence_hash=evidence_hash,
        merkle_root=merkle_root,
        merkle_proof=merkle_proof or [],
    )
    result = verify_soulbound_credential(
        cred,
        revoked_hashes=revoked_hashes or [],
        algorithm=algorithm,
    )
    return result.model_dump()


@mcp.tool()
def build_merkle_batch(
    evidence_hashes: list[str],
    target_hash: str | None = None,
    algorithm: Literal["keccak256", "sha256"] = "keccak256",
) -> dict[str, Any]:
    """Compute an OpenZeppelin-compatible sorted Merkle root and optional inclusion proof."""
    root = compute_merkle_root(evidence_hashes, algorithm=algorithm)
    proof = (
        build_merkle_proof(evidence_hashes, target_hash, algorithm=algorithm)
        if target_hash
        else []
    )
    return {
        "algorithm": algorithm,
        "leaf_count": len(evidence_hashes),
        "merkle_root": root,
        "proof": proof,
    }


@mcp.tool()
def inspect_contract_abi(contract_name: str) -> dict[str, Any]:
    """Inspect canonical ABI functions and events for AchievementToken, CredAnchor, or RevocationList."""
    abi = _ABI_MAP.get(contract_name)
    if abi is None:
        return {
            "ok": False,
            "error": f"Unknown contract {contract_name!r}. Valid: {sorted(_ABI_MAP)}",
        }
    functions = [e["name"] for e in abi if e.get("type") == "function"]
    events = [e["name"] for e in abi if e.get("type") == "event"]
    return {
        "ok": True,
        "contract": contract_name,
        "functions": functions,
        "events": events,
        "abi_entries": len(abi),
    }


@mcp.tool()
def build_x402_challenge(
    resource: str,
    amount_usdc: str = "0.01",
    network: str = "base-sepolia",
    pay_to: str = "0x000000000000000000000000000000000000dEaD",
) -> dict[str, Any]:
    """Construct a structured Coinbase x402 HTTP 402 Payment Required challenge payload."""
    return {
        "x402Version": 1,
        "accepts": [
            {
                "scheme": "exact",
                "network": network,
                "maxAmountRequired": amount_usdc,
                "resource": resource,
                "payTo": pay_to,
                "asset": "USDC",
                "maxTimeoutSeconds": 300,
            }
        ],
    }


@mcp.tool()
def evaluate_peg_stability_and_slippage(
    notional_knots: list[float],
    slippage_bps_knots: list[float],
    query_notionals: list[float],
) -> dict[str, Any]:
    """Compute monotone PCHIP liquidity slippage and 2D ODE peg-collateral equilibrium stability."""
    vals = pchip_monotone_interp(notional_knots, slippage_bps_knots, query_notionals)
    return {
        "slippage_bps": [round(v, 4) for v in vals],
        "peg_ode_stability": evaluate_peg_collateral_dynamics(),
        "is_financial_advice": False,
    }


@mcp.tool()
def verify_semantic_proof(
    declaration_id: str,
    source_json: str,
    transformed_json: str,
    required_fields: list[str] | None = None,
) -> dict[str, Any]:
    """Verify a 3-primitive SemanticVerificationProof over source and transformed JSON payloads."""
    decl = ContentDeclaration.from_payload(declaration_id, json.loads(source_json))
    constraint = BoundaryConstraint(
        constraint_id=f"{declaration_id}:constraint",
        required_fields=required_fields or [],
    )
    return verify_semantic_coordination(decl, json.loads(transformed_json), constraint).model_dump()


def main() -> None:
    """Run the Crypteolas MCP server over stdio."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
