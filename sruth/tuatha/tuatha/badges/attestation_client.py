"""tuatha.badges.attestation_client — Unified gas-sponsoring facilitator bridge.

Combines:
  - x402 `go/facilitator` lifecycle: `verify` -> `on_before_settle` hook -> `settle`
  - Havona `HavonaPersistor.setSignedBlob` EIP-712 gasless delegated submission
  - Tuatha invariants: strict 64-hex Gate G7, non-financial, zero student gas/wallets

When `CIANFHOGHLAIM_ATTESTATION_VAULT_ADDRESS` is unset (dev/offline/test mode),
returns deterministic local facilitator receipts instead of raising.
"""
from __future__ import annotations

import asyncio
import hashlib
import os
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from .canonical_cbor import encode_canonical_evidence, evidence_sha256, validate_provenance_sha256

MAX_EXPIRY_WINDOW_SECONDS: int = 3600


class FacilitatorError(ValueError):
    """Raised when facilitator verification, policy hook, or settlement fails."""


@dataclass(frozen=True)
class FormativeAttestationRequest:
    """Typed attestation request mirroring `FormativeAttestationVault.sol`."""

    student_commitment: str
    lo_key: str
    mastery_bp: int
    celtic_bonus_bp: int
    attester_kind: int  # 0=AI_AGENT, 1=TEACHER_ORACLE, 2=PEER_TUTOR
    provenance_sha256: str
    language_code: str
    nonce: int
    expiry: int
    attempt_version: int = 1
    response_digest: str = ""

    def compute_evidence_hash(self) -> str:
        raw = encode_canonical_evidence(
            student_commitment=self.student_commitment,
            lo_key=self.lo_key,
            mastery_bp=self.mastery_bp,
            provenance_sha256=self.provenance_sha256,
            language_code=self.language_code,
            celtic_bonus_bp=self.celtic_bonus_bp,
            attester_kind=self.attester_kind,
            attempt_version=self.attempt_version,
            response_digest=self.response_digest,
        )
        return evidence_sha256(raw)


@dataclass(frozen=True)
class FacilitatorReceipt:
    """Result of the unified `verify` -> `settle` facilitator lifecycle."""

    accepted: bool
    mode: str  # "offline_simulated" | "base_l2_relayed"
    evidence_hash: str
    tx_hash: str | None
    attempt_version: int
    reason: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class AttestationFacilitatorClient:
    """Gas-sponsoring facilitator for Base L2 `FormativeAttestationVault`."""

    def __init__(
        self,
        *,
        on_before_settle: Callable[[FormativeAttestationRequest, str], tuple[bool, str]] | None = None,
    ) -> None:
        self._on_before_settle = on_before_settle
        self._seen_digests: set[str] = set()

    def verify(
        self,
        req: FormativeAttestationRequest,
        *,
        now_ts: int | None = None,
    ) -> str:
        """Validate Gate G7, mastery/bonus bounds, expiry window, and replay protection."""
        now = int(time.time()) if now_ts is None else int(now_ts)
        validate_provenance_sha256(req.provenance_sha256)
        if not (0 <= req.mastery_bp <= 10_000):
            raise FacilitatorError(f"mastery_bp out of range: {req.mastery_bp}")
        if req.celtic_bonus_bp not in (10_000, 15_000):
            raise FacilitatorError(f"invalid celtic_bonus_bp: {req.celtic_bonus_bp}")
        if req.attester_kind not in (0, 1, 2):
            raise FacilitatorError(f"invalid attester_kind: {req.attester_kind}")
        if req.expiry < now:
            raise FacilitatorError("attestation expired")
        if req.expiry - now > MAX_EXPIRY_WINDOW_SECONDS:
            raise FacilitatorError("attestation expiry exceeds 1-hour window")

        ev_hash = req.compute_evidence_hash()
        replay_key = hashlib.sha256(f"{ev_hash}:{req.nonce}".encode("utf-8")).hexdigest()
        if replay_key in self._seen_digests:
            raise FacilitatorError("attestation replay detected")
        return ev_hash

    async def verify_and_settle(
        self,
        req: FormativeAttestationRequest,
        *,
        now_ts: int | None = None,
    ) -> FacilitatorReceipt:
        """Run `verify` -> `on_before_settle` hook -> gas-sponsored `settle`."""
        ev_hash = self.verify(req, now_ts=now_ts)
        if self._on_before_settle is not None:
            allowed, reason = self._on_before_settle(req, ev_hash)
            if not allowed:
                return FacilitatorReceipt(
                    accepted=False,
                    mode="aborted_by_hook",
                    evidence_hash=ev_hash,
                    tx_hash=None,
                    attempt_version=req.attempt_version,
                    reason=reason or "aborted by on_before_settle hook",
                )

        replay_key = hashlib.sha256(f"{ev_hash}:{req.nonce}".encode("utf-8")).hexdigest()
        contract_address = os.environ.get("CIANFHOGHLAIM_ATTESTATION_VAULT_ADDRESS", "").strip()
        if not contract_address:
            self._seen_digests.add(replay_key)
            sim_tx = "0x" + hashlib.sha256(f"sim:{replay_key}".encode("utf-8")).hexdigest()
            return FacilitatorReceipt(
                accepted=True,
                mode="offline_simulated",
                evidence_hash=ev_hash,
                tx_hash=sim_tx,
                attempt_version=req.attempt_version,
                metadata={"non_financial": True, "gas_sponsored_by": "platform_treasury"},
            )

        def _submit() -> str:
            # Deferred live web3.py integration point when Base L2 contract address is configured.
            raise RuntimeError(
                f"Live Base L2 submission to {contract_address} requires configured relayer signer."
            )

        tx_hash = await asyncio.to_thread(_submit)
        self._seen_digests.add(replay_key)
        return FacilitatorReceipt(
            accepted=True,
            mode="base_l2_relayed",
            evidence_hash=ev_hash,
            tx_hash=tx_hash,
            attempt_version=req.attempt_version,
        )


__all__ = [
    "AttestationFacilitatorClient",
    "FacilitatorError",
    "FacilitatorReceipt",
    "FormativeAttestationRequest",
    "MAX_EXPIRY_WINDOW_SECONDS",
]
