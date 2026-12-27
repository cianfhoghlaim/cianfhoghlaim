"""Unit tests for Cianchosaint Pillar A sovereign cryptographic custody primitives."""

from __future__ import annotations

import pytest
from cryptography.hazmat.primitives.asymmetric import ec, ed25519

from sruth.cianchosaint.meaisinfhoghlaim.crypto_custody import (
    MAX_BATCH_SIZE,
    MAX_VERSIONS_PER_RECORD,
    AttestationError,
    CustodyAttestation,
    CustodyLedger,
    build_merkle_batch_root,
    build_merkle_proof,
    compute_custody_sha256,
    decode_bounded_cbor,
    derive_context_commitment,
    encode_canonical_cbor,
    sign_attestation_ed25519,
    sign_attestation_p256,
    verify_attestation,
    verify_merkle_inclusion,
)


def test_canonical_cbor_key_order_determinism() -> None:
    d1 = {"b": 2, "a": 1, "nested": {"z": True, "m": "ga"}}
    d2 = {"nested": {"m": "ga", "z": True}, "a": 1, "b": 2}
    assert encode_canonical_cbor(d1) == encode_canonical_cbor(d2)
    assert compute_custody_sha256(d1) == compute_custody_sha256(d2)
    assert decode_bounded_cbor(encode_canonical_cbor(d1)) == d1


def test_bounded_cbor_rejects_malformed_and_deep() -> None:
    with pytest.raises(ValueError):
        decode_bounded_cbor(b"")
    with pytest.raises(ValueError):
        decode_bounded_cbor(b"\x82\x01")  # truncated array
    with pytest.raises(ValueError):
        decode_bounded_cbor(encode_canonical_cbor({"a": 1}) + b"\x00")  # trailing byte
    # Non-canonical uint8 (value 5 encoded with 0x18 0x05)
    with pytest.raises(ValueError):
        decode_bounded_cbor(b"\x18\x05")
    # Exceed max_depth
    deep: object = 1
    for _ in range(5):
        deep = [deep]
    encoded = encode_canonical_cbor(deep)
    with pytest.raises(ValueError):
        decode_bounded_cbor(encoded, max_depth=2)


def test_merkle_batch_proof_and_size_cap() -> None:
    leaves = [compute_custody_sha256({"i": i}) for i in range(5)]
    root = build_merkle_batch_root(leaves)
    for leaf in leaves:
        proof = build_merkle_proof(leaf, leaves)
        assert verify_merkle_inclusion(leaf, root, proof) is True
    bad_leaf = compute_custody_sha256({"i": 999})
    assert verify_merkle_inclusion(bad_leaf, root, build_merkle_proof(leaves[0], leaves)) is False
    with pytest.raises(ValueError):
        build_merkle_batch_root(leaves * 12)  # > MAX_BATCH_SIZE=50
    assert MAX_BATCH_SIZE == 50


def test_context_scoped_hmac_commitment_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CIANCHOSAINT_CUSTODY_HMAC_KEY", raising=False)
    with pytest.raises(AttestationError):
        derive_context_commitment("case-1", agency_context="psni")

    c_psni = derive_context_commitment(
        "case-1", agency_context="psni", secret_key=b"test-secret-key-32-bytes-minimum"
    )
    c_ga = derive_context_commitment(
        "case-1", agency_context="ga", secret_key=b"test-secret-key-32-bytes-minimum"
    )
    assert c_psni != c_ga
    assert len(c_psni) == 64


def test_ed25519_and_p256_attestation_replay_and_expiry() -> None:
    ledger = CustodyLedger()
    payload_v1 = {"dossier": "d1", "stage": 0, "jurisdiction": "ie"}
    sha_v1 = compute_custody_sha256(payload_v1)
    allow_sha = compute_custody_sha256({"allowlist": 1})

    ed_key = ed25519.Ed25519PrivateKey.generate()
    att_v1 = CustodyAttestation(
        dossier_id="d1",
        jurisdiction="ie",
        clearance_scope="internal",
        custody_sha256=sha_v1,
        source_allowlist_sha256=allow_sha,
        version=1,
        previous_version_sha256=CustodyLedger.ZERO_HASH,
        signer_org="garda_gnccb",
        nonce=ledger.next_nonce("garda_gnccb"),
        issued_at=1_766_800_000,
        expires_at=1_766_800_900,
        alg="ed25519",
        pqc_alg_hint="ml-dsa-65",
    )
    signed_v1 = sign_attestation_ed25519(att_v1, ed_key)
    rec_v1 = ledger.append_version(
        "d1", payload_v1, actor="analyst@garda.ie", attestation=signed_v1, now_ts=1_766_800_100
    )
    assert rec_v1.version == 1
    assert rec_v1.custody_sha256 == sha_v1

    # Replay must fail
    with pytest.raises(AttestationError):
        verify_attestation(signed_v1, now_ts=1_766_800_100, used_signature_digests={signed_v1.signature_digest()})

    # Expiry must fail
    with pytest.raises(AttestationError):
        verify_attestation(signed_v1, now_ts=1_766_801_000)

    # Chain v2 using ECDSA P-256
    ec_key = ec.generate_private_key(ec.SECP256R1())
    payload_v2 = {"dossier": "d1", "stage": 1, "jurisdiction": "ni"}
    sha_v2 = compute_custody_sha256(payload_v2)
    att_v2 = CustodyAttestation(
        dossier_id="d1",
        jurisdiction="ni",
        clearance_scope="internal",
        custody_sha256=sha_v2,
        source_allowlist_sha256=allow_sha,
        version=2,
        previous_version_sha256=sha_v1,
        signer_org="psni_octf",
        nonce=ledger.next_nonce("psni_octf"),
        issued_at=1_766_800_200,
        expires_at=1_766_801_100,
        alg="ecdsa-p256",
    )
    signed_v2 = sign_attestation_p256(att_v2, ec_key)
    rec_v2 = ledger.append_version(
        "d1", payload_v2, actor="analyst@psni.police.uk", attestation=signed_v2, now_ts=1_766_800_300
    )
    assert rec_v2.version == 2
    assert rec_v2.previous_version_sha256 == sha_v1

    page, total = ledger.get_history_paginated("d1", offset=0, limit=10)
    assert total == 2
    assert [r.version for r in page] == [1, 2]
    assert MAX_VERSIONS_PER_RECORD == 50
