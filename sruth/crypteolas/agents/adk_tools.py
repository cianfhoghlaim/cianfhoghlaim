"""Google ADK-compatible tools for ``sruth/crypteolas``.

All functions are pure Python callables with explicit type annotations and
docstrings so they can be registered directly on a Google ADK ``Agent(tools=...)``
without importing any sibling ``sruth/*`` vertical.
"""

from __future__ import annotations

from collections.abc import Callable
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
    verify_semantic_coordination,
)


def crypteolas_evaluate_protocol_risk_and_stability(
    protocol_id: str,
    collateral_usd: float,
    debt_usd: float,
    liquidation_threshold: float,
    base_apy_pct: float = 4.2,
    funding_carry_apy_pct: float = 1.8,
    emission_reward_apy_pct: float = 0.5,
    leverage_multiple: float = 1.0,
) -> dict[str, Any]:
    """Evaluate protocol Health Factor, yield attribution, bootstrap CI & ODE peg stability."""
    from ..analytics.financial_decision_and_risk import evaluate_protocol_risk_and_stability

    return evaluate_protocol_risk_and_stability(
        protocol_id=protocol_id,
        collateral_usd=collateral_usd,
        debt_usd=debt_usd,
        liquidation_threshold=liquidation_threshold,
        base_apy_pct=base_apy_pct,
        funding_carry_apy_pct=funding_carry_apy_pct,
        emission_reward_apy_pct=emission_reward_apy_pct,
        leverage_multiple=leverage_multiple,
    )


def crypteolas_interpolate_liquidity_curve_pchip(
    notional_knots: list[float],
    slippage_bps_knots: list[float],
    query_notionals: list[float],
) -> dict[str, Any]:
    """Interpolate monotone Fritsch-Carlson PCHIP slippage across trade notionals."""
    from ..analytics.financial_decision_and_risk import interpolate_liquidity_slippage_pchip

    return interpolate_liquidity_slippage_pchip(notional_knots, slippage_bps_knots, query_notionals)


def crypteolas_verify_semantic_coordination(
    declaration_id: str,
    source_payload: dict[str, Any],
    transformed_payload: dict[str, Any],
    required_fields: list[str] | None = None,
) -> dict[str, Any]:
    """Verify 3-primitive semantic coordination invariants across a transformation."""
    decl = ContentDeclaration.from_payload(declaration_id, source_payload)
    constraint = BoundaryConstraint(
        constraint_id=f"{declaration_id}:constraint",
        required_fields=required_fields or [],
    )
    return verify_semantic_coordination(decl, transformed_payload, constraint).model_dump()


def crypteolas_hash_evidence(
    evidence: dict[str, Any],
    algorithm: Literal["keccak256", "sha256"] = "keccak256",
) -> dict[str, str]:
    """Compute a deterministic 32-byte ``evidence_hash`` for a credential payload.

    Args:
        evidence: JSON-serializable evidence dictionary.
        algorithm: Hashing algorithm (``"keccak256"`` or ``"sha256"``).

    Returns:
        Dictionary with ``algorithm`` and ``evidence_hash`` (``0x``-prefixed).
    """
    return {
        "algorithm": algorithm,
        "evidence_hash": compute_evidence_hash(evidence, algorithm=algorithm),
    }


def crypteolas_verify_credential(
    student_address: str,
    badge_id: str,
    subject: str,
    evidence: dict[str, Any],
    evidence_hash: str,
    merkle_root: str | None = None,
    merkle_proof: list[str] | None = None,
    revoked_hashes: list[str] | None = None,
    algorithm: Literal["keccak256", "sha256"] = "keccak256",
) -> dict[str, Any]:
    """Verify a Soulbound educational credential off-chain.

    Args:
        student_address: Student's 0x-prefixed 20-byte EVM address.
        badge_id: Unique badge identifier.
        subject: Academic subject slug (e.g. ``"mathematics"``).
        evidence: Raw evidence payload used to derive ``evidence_hash``.
        evidence_hash: Expected 32-byte hex hash.
        merkle_root: Optional daily ``CredAnchor`` Merkle root.
        merkle_proof: Optional sorted-pair Merkle proof for ``evidence_hash``.
        revoked_hashes: Optional list of revoked ``evidence_hash`` values.
        algorithm: Hashing algorithm (``"keccak256"`` or ``"sha256"``).

    Returns:
        Serialized ``CredentialVerificationResult`` dictionary.
    """
    credential = SoulboundCredential(
        student_address=student_address,
        badge_id=badge_id,
        subject=subject,
        evidence=evidence,
        evidence_hash=evidence_hash,
        merkle_root=merkle_root,
        merkle_proof=merkle_proof or [],
    )
    return verify_soulbound_credential(
        credential,
        revoked_hashes=revoked_hashes or [],
        algorithm=algorithm,
    ).model_dump()


def crypteolas_build_anchor_batch(
    evidence_hashes: list[str],
    target_hash: str | None = None,
    algorithm: Literal["keccak256", "sha256"] = "keccak256",
) -> dict[str, Any]:
    """Compute a daily ``CredAnchor`` Merkle root and optional inclusion proof.

    Args:
        evidence_hashes: List of 32-byte hex evidence hashes.
        target_hash: Optional hash in ``evidence_hashes`` to build a proof for.
        algorithm: Hashing algorithm (``"keccak256"`` or ``"sha256"``).

    Returns:
        Dictionary with ``merkle_root``, ``leaf_count``, and ``proof``.
    """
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


def crypteolas_inspect_abi(
    contract_name: Literal["AchievementToken", "CredAnchor", "RevocationList"],
) -> dict[str, Any]:
    """Return function and event signatures for a canonical Soulbound contract.

    Args:
        contract_name: One of ``"AchievementToken"``, ``"CredAnchor"``, ``"RevocationList"``.

    Returns:
        Summary dictionary of functions and events.
    """
    abi_lookup = {
        "AchievementToken": ACHIEVEMENT_TOKEN_ABI,
        "CredAnchor": CRED_ANCHOR_ABI,
        "RevocationList": REVOCATION_LIST_ABI,
    }
    abi = abi_lookup[contract_name]
    return {
        "contract": contract_name,
        "functions": [e["name"] for e in abi if e.get("type") == "function"],
        "events": [e["name"] for e in abi if e.get("type") == "event"],
    }


def get_crypteolas_adk_tools() -> list[Callable[..., Any]]:
    """Return the canonical list of Crypteolas tools for Google ADK registration."""
    return [
        crypteolas_hash_evidence,
        crypteolas_verify_credential,
        crypteolas_build_anchor_batch,
        crypteolas_inspect_abi,
        crypteolas_evaluate_protocol_risk_and_stability,
        crypteolas_interpolate_liquidity_curve_pchip,
        crypteolas_verify_semantic_coordination,
    ]


__all__ = [
    "crypteolas_build_anchor_batch",
    "crypteolas_evaluate_protocol_risk_and_stability",
    "crypteolas_hash_evidence",
    "crypteolas_inspect_abi",
    "crypteolas_interpolate_liquidity_curve_pchip",
    "crypteolas_verify_credential",
    "crypteolas_verify_semantic_coordination",
    "get_crypteolas_adk_tools",
]
