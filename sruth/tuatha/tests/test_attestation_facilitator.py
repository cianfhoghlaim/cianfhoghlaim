"""Tests for Tuatha Phase 3 unified attestation facilitator client."""
from __future__ import annotations

import pytest

from tuatha.badges.attestation_client import (
    AttestationFacilitatorClient,
    FacilitatorError,
    FormativeAttestationRequest,
)


def _sample_req(**overrides: object) -> FormativeAttestationRequest:
    base = {
        "student_commitment": "c" * 64,
        "lo_key": "LC-GA-LO-2.1",
        "mastery_bp": 8800,
        "celtic_bonus_bp": 15_000,
        "attester_kind": 1,
        "provenance_sha256": "a" * 64,
        "language_code": "ga",
        "nonce": 0,
        "expiry": 1_766_800_900,
        "attempt_version": 1,
    }
    base.update(overrides)
    return FormativeAttestationRequest(**base)  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_facilitator_offline_settle_and_replay_block(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("CIANFHOGHLAIM_ATTESTATION_VAULT_ADDRESS", raising=False)
    client = AttestationFacilitatorClient()
    req = _sample_req()
    receipt = await client.verify_and_settle(req, now_ts=1_766_800_100)
    assert receipt.accepted is True
    assert receipt.mode == "offline_simulated"
    assert receipt.tx_hash is not None and receipt.tx_hash.startswith("0x")
    assert receipt.metadata["non_financial"] is True

    # Replay must be rejected
    with pytest.raises(FacilitatorError, match="replay"):
        await client.verify_and_settle(req, now_ts=1_766_800_100)


@pytest.mark.asyncio
async def test_facilitator_on_before_settle_hook_abort() -> None:
    client = AttestationFacilitatorClient(
        on_before_settle=lambda _req, _ev: (False, "safeguarding pause active")
    )
    receipt = await client.verify_and_settle(_sample_req(), now_ts=1_766_800_100)
    assert receipt.accepted is False
    assert receipt.mode == "aborted_by_hook"
    assert "safeguarding" in receipt.reason


def test_facilitator_rejects_expired_and_bad_g7() -> None:
    client = AttestationFacilitatorClient()
    with pytest.raises(FacilitatorError, match="expired"):
        client.verify(_sample_req(expiry=1_766_800_000), now_ts=1_766_800_100)
    with pytest.raises(ValueError, match="G7"):
        client.verify(_sample_req(provenance_sha256="bad"), now_ts=1_766_800_100)
