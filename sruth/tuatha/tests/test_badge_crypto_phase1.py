"""Unit tests for Tuatha Phase 1 badge crypto primitives (canonical CBOR, HMAC identity, Merkle)."""
from __future__ import annotations

import pytest

from tuatha.badges.anchor_merkle import MerkleAnchorService
from tuatha.badges.canonical_cbor import (
    encode_canonical_cbor,
    encode_canonical_evidence,
    evidence_sha256,
    validate_provenance_sha256,
)
from tuatha.badges.identity import IdentityConfigError, derive_student_commitment


def test_canonical_cbor_determinism_and_g7_gate() -> None:
    d1 = {"b": 2, "a": 1, "lang": "ga"}
    d2 = {"lang": "ga", "a": 1, "b": 2}
    assert encode_canonical_cbor(d1) == encode_canonical_cbor(d2)
    assert evidence_sha256(d1) == evidence_sha256(d2)

    valid_prov = "a" * 64
    ev_bytes = encode_canonical_evidence(
        student_commitment="b" * 64,
        lo_key="LC-MATHS-LO-2.4",
        mastery_bp=8500,
        provenance_sha256=valid_prov,
        language_code="ga",
        celtic_bonus_bp=15_000,
        attester_kind=1,
        attempt_version=2,
    )
    assert len(evidence_sha256(ev_bytes)) == 64

    # Gate G7 must reject empty and malformed provenance hashes
    with pytest.raises(ValueError, match="G7"):
        validate_provenance_sha256("")
    with pytest.raises(ValueError, match="G7"):
        validate_provenance_sha256("not-a-sha256")
    with pytest.raises(ValueError, match="G7"):
        validate_provenance_sha256("z" * 64)


def test_context_scoped_student_commitment_fail_closed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("TUATHA_STUDENT_HMAC_KEY", raising=False)
    with pytest.raises(IdentityConfigError):
        derive_student_commitment("student-1", context_id="school-galway-1")

    c1 = derive_student_commitment(
        "student-1", context_id="school-galway-1", secret_key=b"test-secret-key"
    )
    c2 = derive_student_commitment(
        "student-1", context_id="school-belfast-2", secret_key=b"test-secret-key"
    )
    assert c1 != c2
    assert len(c1) == 64


def test_merkle_anchor_service_sha256_proofs() -> None:
    svc = MerkleAnchorService(mode="sha256")
    leaves = [evidence_sha256({"badge": i}) for i in range(6)]
    root = svc.compute_root(leaves)
    for leaf in leaves:
        proof = svc.build_proof(leaf, leaves)
        assert svc.verify_proof(leaf, root, proof) is True
    bad = evidence_sha256({"badge": 999})
    assert svc.verify_proof(bad, root, svc.build_proof(leaves[0], leaves)) is False
