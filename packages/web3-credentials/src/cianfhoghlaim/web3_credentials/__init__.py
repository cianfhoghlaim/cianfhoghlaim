"""Shared Tier-1 Web3 soulbound credential primitives for Cianfhoghlaim."""

from __future__ import annotations

from cianfhoghlaim.web3_credentials.foundry_runner import (
    FoundryTestResult,
    find_forge_binary,
    run_foundry_tests,
)
from cianfhoghlaim.web3_credentials.soulbound import (
    ACHIEVEMENT_TOKEN_ABI,
    CRED_ANCHOR_ABI,
    REVOCATION_LIST_ABI,
    SOULBOUND_REVERT_REASON,
    CredentialVerificationResult,
    HashAlgorithm,
    SoulboundCredential,
    build_merkle_proof,
    compute_evidence_hash,
    compute_merkle_root,
    keccak256_bytes,
    keccak256_hex,
    verify_merkle_proof,
    verify_soulbound_credential,
)

__all__ = [
    "ACHIEVEMENT_TOKEN_ABI",
    "CRED_ANCHOR_ABI",
    "REVOCATION_LIST_ABI",
    "SOULBOUND_REVERT_REASON",
    "CredentialVerificationResult",
    "FoundryTestResult",
    "HashAlgorithm",
    "SoulboundCredential",
    "build_merkle_proof",
    "compute_evidence_hash",
    "compute_merkle_root",
    "find_forge_binary",
    "keccak256_bytes",
    "keccak256_hex",
    "run_foundry_tests",
    "verify_merkle_proof",
    "verify_soulbound_credential",
]
