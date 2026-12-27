# CIANCHOSAINT — Algorithm-Agile Structured Custody Attestations & Versioned Ledger.
#
# Adapts Havona's EIP-712 `setSignedBlob` delegated attestation model and
# `blobVersions` auto-versioning into pure Python (`cryptography` library, zero
# external blockchain dependency) with PQC agility headers (`ml-dsa-65` reserved),
# replay protection (`nonce` + used-digest registry + bounded expiry), and
# context-scoped HMAC-SHA256 pseudonymous commitments (fail-closed outside dev).
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Replay-proof custody attestations, HMAC commitments, and versioned dossier ledger."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec, ed25519

from .canonical_cbor import compute_custody_sha256, encode_canonical_cbor

ALLOWED_ALGORITHMS: frozenset[str] = frozenset({"ed25519", "ecdsa-p256"})
RESERVED_PQC_ALGORITHMS: frozenset[str] = frozenset({"ml-dsa-65", "ml-dsa-87"})
DEFAULT_EXPIRY_SECONDS: int = 900  # 15 minutes
MAX_EXPIRY_SECONDS: int = 3600  # 1 hour hard cap (matches HavonaPersistor)
MAX_VERSIONS_PER_RECORD: int = 50  # Tighter anti-spam cap than Havona's 100
DOMAIN_SEPARATOR: bytes = b"cianchosaint-custody-v1\x00"


class AttestationError(ValueError):
    """Raised when attestation validation, expiry, replay, or signature check fails."""


def _validate_hex64(value: str, *, label: str) -> str:
    norm = value.strip().lower()
    if norm.startswith("0x"):
        norm = norm[2:]
    if len(norm) != 64:
        raise AttestationError(f"{label} must be 64 hex chars, got {len(norm)}")
    try:
        bytes.fromhex(norm)
    except ValueError as exc:
        raise AttestationError(f"{label} must be valid hexadecimal") from exc
    return norm


def derive_context_commitment(
    ref_id: str,
    *,
    agency_context: str,
    secret_key: bytes | None = None,
    allow_dev_fallback: bool = False,
) -> str:
    """Derive a non-reversible, context-scoped `HMAC-SHA256` pseudonymous commitment.

    Unlike Havona's `SHA256(hardcoded_seed:member_id)`, this function:
    1. Uses `HMAC-SHA256` with domain + agency-context separation (preventing
       cross-agency / cross-jurisdiction identifier correlation).
    2. Fails closed if `CIANCHOSAINT_CUSTODY_HMAC_KEY` is absent unless
       `allow_dev_fallback=True` is passed explicitly in tests/dev.
    """
    if not ref_id.strip():
        raise AttestationError("ref_id must not be empty")
    if not agency_context.strip():
        raise AttestationError("agency_context must not be empty")

    key = secret_key
    if key is None:
        env_key = os.environ.get("CIANCHOSAINT_CUSTODY_HMAC_KEY", "").strip()
        if env_key:
            key = env_key.encode("utf-8")
        elif allow_dev_fallback:
            key = b"dev-only-non-production-ephemeral-key"
        else:
            raise AttestationError(
                "Missing CIANCHOSAINT_CUSTODY_HMAC_KEY (Infisical-managed secret required; "
                "hardcoded production seed fallbacks are forbidden)."
            )

    msg = DOMAIN_SEPARATOR + agency_context.strip().encode("utf-8") + b"\x00" + ref_id.strip().encode("utf-8")
    return hmac.new(key, msg, hashlib.sha256).hexdigest()


@dataclass(frozen=True)
class CustodyAttestation:
    """Structured, typed attestation envelope (pure-Python EIP-712 analogue)."""

    dossier_id: str
    jurisdiction: str  # "ie" | "en" | "ni" | "cross_border_cta"
    clearance_scope: str  # "public" | "internal" | "restricted"
    custody_sha256: str
    source_allowlist_sha256: str
    version: int
    previous_version_sha256: str
    signer_org: str
    nonce: int
    issued_at: int
    expires_at: int
    alg: str = "ed25519"
    pqc_alg_hint: str | None = None  # reserved e.g. "ml-dsa-65" for future hybrid mode
    signature_b64: str = ""
    public_key_b64: str = ""

    def canonical_payload(self) -> dict[str, Any]:
        """Return the typed payload dictionary covered by the signature."""
        valid_jurs = {"ie", "en", "ni", "cross_border_cta"}
        if self.jurisdiction not in valid_jurs:
            raise AttestationError(
                f"Invalid jurisdiction {self.jurisdiction!r}; expected one of {sorted(valid_jurs)}"
            )
        if self.version < 1 or self.version > MAX_VERSIONS_PER_RECORD:
            raise AttestationError(
                f"version={self.version} out of range 1..{MAX_VERSIONS_PER_RECORD}"
            )
        if self.nonce < 0:
            raise AttestationError("nonce must be >= 0")
        if self.expires_at < self.issued_at:
            raise AttestationError("expires_at must be >= issued_at")
        if self.expires_at - self.issued_at > MAX_EXPIRY_SECONDS:
            raise AttestationError(
                f"Attestation validity window exceeds MAX_EXPIRY_SECONDS={MAX_EXPIRY_SECONDS}"
            )
        if self.alg not in ALLOWED_ALGORITHMS:
            raise AttestationError(
                f"Unsupported algorithm {self.alg!r}; allowed={sorted(ALLOWED_ALGORITHMS)}"
            )
        if self.pqc_alg_hint is not None and self.pqc_alg_hint not in RESERVED_PQC_ALGORITHMS:
            raise AttestationError(
                f"Unknown pqc_alg_hint {self.pqc_alg_hint!r}; reserved={sorted(RESERVED_PQC_ALGORITHMS)}"
            )

        return {
            "alg": self.alg,
            "clearance_scope": self.clearance_scope,
            "custody_sha256": _validate_hex64(self.custody_sha256, label="custody_sha256"),
            "dossier_id": self.dossier_id.strip(),
            "expires_at": int(self.expires_at),
            "issued_at": int(self.issued_at),
            "jurisdiction": self.jurisdiction,
            "nonce": int(self.nonce),
            "pqc_alg_hint": self.pqc_alg_hint or "",
            "previous_version_sha256": _validate_hex64(
                self.previous_version_sha256, label="previous_version_sha256"
            ),
            "signer_org": self.signer_org.strip(),
            "source_allowlist_sha256": _validate_hex64(
                self.source_allowlist_sha256, label="source_allowlist_sha256"
            ),
            "version": int(self.version),
        }

    def signing_bytes(self) -> bytes:
        """Return domain-separated canonical CBOR bytes to sign or verify."""
        return DOMAIN_SEPARATOR + encode_canonical_cbor(self.canonical_payload())

    def signature_digest(self) -> str:
        return hashlib.sha256(self.signature_b64.encode("ascii")).hexdigest()


def sign_attestation_ed25519(
    attestation: CustodyAttestation,
    private_key: ed25519.Ed25519PrivateKey,
) -> CustodyAttestation:
    """Sign a `CustodyAttestation` using Ed25519."""
    if attestation.alg != "ed25519":
        raise AttestationError(f"Expected alg='ed25519', got {attestation.alg!r}")
    sig = private_key.sign(attestation.signing_bytes())
    pub_raw = private_key.public_key().public_bytes_raw()
    return CustodyAttestation(
        **{
            **attestation.__dict__,
            "signature_b64": base64.b64encode(sig).decode("ascii"),
            "public_key_b64": base64.b64encode(pub_raw).decode("ascii"),
        }
    )


def sign_attestation_p256(
    attestation: CustodyAttestation,
    private_key: ec.EllipticCurvePrivateKey,
) -> CustodyAttestation:
    """Sign a `CustodyAttestation` using ECDSA over NIST P-256 (SHA-256)."""
    if attestation.alg != "ecdsa-p256":
        raise AttestationError(f"Expected alg='ecdsa-p256', got {attestation.alg!r}")
    from cryptography.hazmat.primitives import serialization

    sig = private_key.sign(attestation.signing_bytes(), ec.ECDSA(hashes.SHA256()))
    pub_der = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return CustodyAttestation(
        **{
            **attestation.__dict__,
            "signature_b64": base64.b64encode(sig).decode("ascii"),
            "public_key_b64": base64.b64encode(pub_der).decode("ascii"),
        }
    )


def verify_attestation(
    attestation: CustodyAttestation,
    *,
    now_ts: int | None = None,
    used_signature_digests: set[str] | None = None,
    expected_nonce: int | None = None,
) -> bool:
    """Verify signature, expiry, nonce, and replay protection for `attestation`."""
    current = int(datetime.now(UTC).timestamp()) if now_ts is None else int(now_ts)
    payload = attestation.canonical_payload()

    if current > payload["expires_at"]:
        raise AttestationError("Attestation expired")
    if payload["expires_at"] - current > MAX_EXPIRY_SECONDS:
        raise AttestationError("Attestation expiry too far in the future")
    if expected_nonce is not None and payload["nonce"] != expected_nonce:
        raise AttestationError(
            f"Invalid nonce: expected {expected_nonce}, got {payload['nonce']}"
        )
    if not attestation.signature_b64 or not attestation.public_key_b64:
        raise AttestationError("Attestation is unsigned")

    sig_digest = attestation.signature_digest()
    if used_signature_digests is not None and sig_digest in used_signature_digests:
        raise AttestationError("Attestation signature replay detected")

    sig = base64.b64decode(attestation.signature_b64)
    pub_bytes = base64.b64decode(attestation.public_key_b64)
    message = attestation.signing_bytes()

    try:
        if attestation.alg == "ed25519":
            pub = ed25519.Ed25519PublicKey.from_public_bytes(pub_bytes)
            pub.verify(sig, message)
        elif attestation.alg == "ecdsa-p256":
            from cryptography.hazmat.primitives import serialization

            pub_ec = serialization.load_der_public_key(pub_bytes)
            if not isinstance(pub_ec, ec.EllipticCurvePublicKey):
                raise AttestationError("Public key is not an EC key")
            pub_ec.verify(sig, message, ec.ECDSA(hashes.SHA256()))
        else:
            raise AttestationError(f"Unsupported alg {attestation.alg!r}")
    except InvalidSignature as exc:
        raise AttestationError("Cryptographic signature verification failed") from exc

    if used_signature_digests is not None:
        used_signature_digests.add(sig_digest)
    return True


@dataclass(frozen=True)
class CustodyRecordVersion:
    """One immutable version entry in the append-only custody ledger."""

    dossier_id: str
    version: int
    custody_sha256: str
    previous_version_sha256: str
    timestamp: str
    actor: str
    attestation: CustodyAttestation | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


class CustodyLedger:
    """Append-only versioned custody ledger (capped at 50 versions, paginated reads)."""

    ZERO_HASH = "0" * 64

    def __init__(self) -> None:
        self._versions: dict[str, list[CustodyRecordVersion]] = {}
        self._used_signatures: set[str] = set()
        self._nonces: dict[str, int] = {}
        self._lock = threading.Lock()

    def next_nonce(self, signer_org: str) -> int:
        with self._lock:
            return self._nonces.get(signer_org.strip(), 0)

    def append_version(
        self,
        dossier_id: str,
        payload: dict[str, Any],
        *,
        actor: str,
        attestation: CustodyAttestation | None = None,
        now_ts: int | None = None,
    ) -> CustodyRecordVersion:
        """Append a new immutable version for `dossier_id` (enforcing cap + replay check)."""
        key = dossier_id.strip()
        if not key:
            raise AttestationError("dossier_id must not be empty")
        custody_sha = compute_custody_sha256(payload)

        with self._lock:
            history = self._versions.setdefault(key, [])
            if len(history) >= MAX_VERSIONS_PER_RECORD:
                raise AttestationError(
                    f"MAX_VERSIONS_PER_RECORD={MAX_VERSIONS_PER_RECORD} reached for {key!r}"
                )
            version_num = len(history) + 1
            prev_sha = history[-1].custody_sha256 if history else self.ZERO_HASH

            if attestation is not None:
                expected_nonce = self._nonces.get(attestation.signer_org.strip(), 0)
                if attestation.dossier_id.strip() != key:
                    raise AttestationError("Attestation dossier_id mismatch")
                if attestation.custody_sha256.lower() != custody_sha:
                    raise AttestationError("Attestation custody_sha256 does not match payload")
                if attestation.version != version_num:
                    raise AttestationError(
                        f"Attestation version {attestation.version} != expected {version_num}"
                    )
                if attestation.previous_version_sha256.lower() != prev_sha:
                    raise AttestationError("Attestation previous_version_sha256 chain broken")
                verify_attestation(
                    attestation,
                    now_ts=now_ts,
                    used_signature_digests=self._used_signatures,
                    expected_nonce=expected_nonce,
                )
                self._nonces[attestation.signer_org.strip()] = expected_nonce + 1

            record = CustodyRecordVersion(
                dossier_id=key,
                version=version_num,
                custody_sha256=custody_sha,
                previous_version_sha256=prev_sha,
                timestamp=datetime.now(UTC).isoformat(),
                actor=actor,
                attestation=attestation,
                metadata={"payload_keys": sorted(str(k) for k in payload.keys())},
            )
            history.append(record)
            return record

    def get_history_paginated(
        self,
        dossier_id: str,
        *,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[CustodyRecordVersion], int]:
        """Return a bounded page of versions for `dossier_id` (no unbounded loops)."""
        if offset < 0 or limit < 1 or limit > MAX_VERSIONS_PER_RECORD:
            raise ValueError(
                f"Invalid pagination: offset={offset}, limit={limit} (1..{MAX_VERSIONS_PER_RECORD})"
            )
        with self._lock:
            history = self._versions.get(dossier_id.strip(), [])
            return list(history[offset : offset + limit]), len(history)
