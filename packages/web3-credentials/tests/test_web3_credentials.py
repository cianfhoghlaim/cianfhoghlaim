"""Unit tests for ``cianfhoghlaim-web3-credentials``."""

from __future__ import annotations

import pathlib

import pytest

from cianfhoghlaim.web3_credentials import (
    ACHIEVEMENT_TOKEN_ABI,
    CRED_ANCHOR_ABI,
    REVOCATION_LIST_ABI,
    SoulboundCredential,
    build_merkle_proof,
    compute_evidence_hash,
    compute_merkle_root,
    keccak256_hex,
    run_foundry_tests,
    verify_merkle_proof,
    verify_soulbound_credential,
)


def test_keccak256_known_ethereum_vectors() -> None:
    # Standard Ethereum Keccak-256 vectors (distinct from NIST SHA3-256).
    assert (
        keccak256_hex(b"")
        == "0xc5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"
    )
    assert (
        keccak256_hex("hello")
        == "0x1c8aff950685c2ed4bc3174f3472287b56d9517b9c948127319a09a7a36deac8"
    )


def test_compute_evidence_hash_deterministic_across_key_order() -> None:
    a = {"badge": "lc-maths-hl", "student": "0x1111", "score": 98}
    b = {"score": 98, "badge": "lc-maths-hl", "student": "0x1111"}
    assert compute_evidence_hash(a, algorithm="keccak256") == compute_evidence_hash(
        b, algorithm="keccak256"
    )
    assert compute_evidence_hash(a, algorithm="sha256") == compute_evidence_hash(
        b, algorithm="sha256"
    )
    assert compute_evidence_hash(a, algorithm="keccak256") != compute_evidence_hash(
        a, algorithm="sha256"
    )


def test_merkle_root_and_proof_roundtrip() -> None:
    leaves = [
        compute_evidence_hash({"id": i, "subject": "mathematics"}) for i in range(5)
    ]
    root = compute_merkle_root(leaves)
    for leaf in leaves:
        proof = build_merkle_proof(leaves, leaf)
        assert verify_merkle_proof(leaf, proof, root) is True

    tampered = compute_evidence_hash({"id": 999, "subject": "mathematics"})
    assert verify_merkle_proof(tampered, build_merkle_proof(leaves, leaves[0]), root) is False


def test_verify_soulbound_credential_happy_and_revoked_paths() -> None:
    evidence = {"quest": "trig-identities", "grade": "H1", "year": 2026}
    ev_hash = compute_evidence_hash(evidence)
    other_hash = compute_evidence_hash({"quest": "calculus", "grade": "H1", "year": 2026})
    leaves = [ev_hash, other_hash]
    root = compute_merkle_root(leaves)
    proof = build_merkle_proof(leaves, ev_hash)

    cred = SoulboundCredential(
        student_address="0x" + "ab" * 20,
        badge_id="badge-001",
        subject="mathematics",
        evidence=evidence,
        evidence_hash=ev_hash,
        batch_id="2026-12-14",
        merkle_root=root,
        merkle_proof=proof,
    )

    ok_res = verify_soulbound_credential(cred)
    assert ok_res.valid is True
    assert ok_res.evidence_hash_matches is True
    assert ok_res.merkle_proof_valid is True
    assert ok_res.is_revoked is False
    assert ok_res.soulbound_enforced is True

    revoked_res = verify_soulbound_credential(cred, revoked_hashes=[ev_hash])
    assert revoked_res.valid is False
    assert revoked_res.is_revoked is True

    transferable_cred = cred.model_copy(update={"transferable": True})
    sb_res = verify_soulbound_credential(transferable_cred)
    assert sb_res.valid is False
    assert sb_res.soulbound_enforced is False


def test_abi_constants_cover_required_functions() -> None:
    achv_names = {entry.get("name") for entry in ACHIEVEMENT_TOKEN_ABI}
    assert {
        "mint",
        "transfer",
        "transferFrom",
        "approve",
        "allowance",
        "balanceOf",
        "mintedForEvidence",
        "AchievementMinted",
    }.issubset(achv_names)

    anchor_names = {entry.get("name") for entry in CRED_ANCHOR_ABI}
    assert {"publish", "getAnchor", "rotateOwner", "AnchorPublished"}.issubset(anchor_names)

    rev_names = {entry.get("name") for entry in REVOCATION_LIST_ABI}
    assert {
        "revoke",
        "isRevoked",
        "computeRootFromSortedLeaves",
        "Revoked",
    }.issubset(rev_names)


def test_foundry_runner_dry_run_and_missing_dir(tmp_path: pathlib.Path) -> None:
    res = run_foundry_tests(tmp_path, match_contract="AchievementTokenTest", dry_run=True)
    assert res.passed is True
    assert "--match-contract" in res.command
    assert "AchievementTokenTest" in res.command

    missing = run_foundry_tests(tmp_path / "does-not-exist")
    assert missing.passed is False
    assert missing.return_code == 2


def test_compute_evidence_hash_rejects_bad_type() -> None:
    with pytest.raises(TypeError):
        compute_evidence_hash(12345)  # type: ignore[arg-type]
