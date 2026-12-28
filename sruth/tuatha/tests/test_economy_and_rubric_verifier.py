"""Tests for Tuatha formative-assessment economy stability, rubric proofs & anti-collusion."""

from __future__ import annotations

from sruth.tuatha.tuatha.badges.economy_and_rubric_verifier import (
    audit_peer_endorsement_collusion,
    evaluate_formative_economy_stability,
    verify_rubric_backed_credential_leaf,
)


def test_tuatha_formative_economy_is_asymptotically_stable() -> None:
    res = evaluate_formative_economy_stability(vernacular_multiplier=1.5)
    assert res["asymptotically_stable"] is True
    assert res["vernacular_multiplier"] == 1.5


def test_tuatha_rubric_semantic_proof_and_sybil_detection() -> None:
    ok = verify_rubric_backed_credential_leaf(
        assignment_id="lc-maths-01",
        rubric_payload={"criteria": ["proof_rigour", "notation"]},
        assessed_result={
            "assignment_id": "lc-maths-01",
            "mastery_score": 0.92,
            "evidence_summary": "Complete derivation verified.",
        },
    )
    assert ok["rubric_valid"] is True
    assert ok["achievement_leaf_hash"] is not None
    assert ok["achievement_leaf_hash"].startswith("0x")
    assert ok["non_economic_formative_only"] is True

    bad = verify_rubric_backed_credential_leaf(
        assignment_id="lc-maths-01",
        rubric_payload={"criteria": ["proof_rigour"]},
        assessed_result={"assignment_id": "lc-maths-01", "mastery_score": 0.3, "evidence_summary": "Incomplete"},
    )
    assert bad["rubric_valid"] is False
    assert bad["achievement_leaf_hash"] is None

    clique = audit_peer_endorsement_collusion(
        5, [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3), (3, 4)]
    )
    assert clique["sybil_risk_detected"] is True
