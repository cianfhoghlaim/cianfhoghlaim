"""tuatha.badges.canonical_cbor — Deterministic RFC 8949 canonical CBOR evidence hashing.

Zero external dependencies (self-contained inside `sruth/tuatha` to respect
strict `sruth` isolation). Enforces Evidence Ladder Gate G7 (strict 64-char hex
`provenance_sha256` validation) and bounded decode limits.
"""
from __future__ import annotations

import hashlib
import math
import struct
from collections.abc import Mapping, Sequence
from typing import Any

MAX_CBOR_BYTES: int = 262_144  # 256 KiB per formative evidence envelope
MAX_CBOR_DEPTH: int = 12


def validate_provenance_sha256(provenance_sha256: str) -> str:
    """Enforce Evidence Ladder Gate G7: strict 64-char lowercase hex SHA-256 digest."""
    if not isinstance(provenance_sha256, str):
        raise ValueError("Evidence Ladder G7 violation: provenance_sha256 must be a string")
    norm = provenance_sha256.strip().lower()
    if norm.startswith("0x"):
        norm = norm[2:]
    if len(norm) != 64:
        raise ValueError(
            f"Evidence Ladder G7 violation: provenance_sha256 must be 64 hex chars, got {len(norm)}"
        )
    try:
        bytes.fromhex(norm)
    except ValueError as exc:
        raise ValueError(
            "Evidence Ladder G7 violation: provenance_sha256 contains non-hex characters"
        ) from exc
    return norm


def _encode_head(major: int, value: int) -> bytes:
    prefix = major << 5
    if value < 24:
        return bytes([prefix | value])
    if value <= 0xFF:
        return struct.pack(">BB", prefix | 24, value)
    if value <= 0xFFFF:
        return struct.pack(">BH", prefix | 25, value)
    if value <= 0xFFFFFFFF:
        return struct.pack(">BI", prefix | 26, value)
    if value <= 0xFFFFFFFFFFFFFFFF:
        return struct.pack(">BQ", prefix | 27, value)
    raise ValueError(f"CBOR integer exceeds uint64 range: {value}")


def encode_canonical_cbor(value: Any, *, _depth: int = 0) -> bytes:
    """Encode a Python value using RFC 8949 §4.2 bytewise-sorted canonical CBOR."""
    if _depth > MAX_CBOR_DEPTH:
        raise ValueError(f"CBOR nesting depth exceeds MAX_CBOR_DEPTH={MAX_CBOR_DEPTH}")
    if value is None:
        return b"\xf6"
    if isinstance(value, bool):
        return b"\xf5" if value else b"\xf4"
    if isinstance(value, int):
        return _encode_head(0, value) if value >= 0 else _encode_head(1, -1 - value)
    if isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError(f"Non-finite float rejected in canonical CBOR: {value!r}")
        return struct.pack(">Bd", 0xFB, value)
    if isinstance(value, (bytes, bytearray)):
        raw = bytes(value)
        return _encode_head(2, len(raw)) + raw
    if isinstance(value, str):
        raw = value.encode("utf-8")
        return _encode_head(3, len(raw)) + raw
    if isinstance(value, Mapping):
        pairs = [
            (
                encode_canonical_cbor(k, _depth=_depth + 1),
                encode_canonical_cbor(v, _depth=_depth + 1),
            )
            for k, v in value.items()
        ]
        pairs.sort(key=lambda pair: pair[0])
        for i in range(1, len(pairs)):
            if pairs[i][0] == pairs[i - 1][0]:
                raise ValueError("Duplicate canonical CBOR map key")
        out = bytearray(_encode_head(5, len(pairs)))
        for ek, ev in pairs:
            out.extend(ek)
            out.extend(ev)
        result = bytes(out)
        if len(result) > MAX_CBOR_BYTES:
            raise ValueError(f"Encoded CBOR exceeds MAX_CBOR_BYTES={MAX_CBOR_BYTES}")
        return result
    if isinstance(value, Sequence):
        out = bytearray(_encode_head(4, len(value)))
        for item in value:
            out.extend(encode_canonical_cbor(item, _depth=_depth + 1))
        result = bytes(out)
        if len(result) > MAX_CBOR_BYTES:
            raise ValueError(f"Encoded CBOR exceeds MAX_CBOR_BYTES={MAX_CBOR_BYTES}")
        return result
    raise TypeError(f"Unsupported type for canonical CBOR: {type(value).__name__}")


def encode_canonical_evidence(
    *,
    student_commitment: str,
    lo_key: str,
    mastery_bp: int,
    provenance_sha256: str,
    language_code: str = "en",
    celtic_bonus_bp: int = 10_000,
    attester_kind: int = 0,
    attempt_version: int = 1,
    response_digest: str = "",
) -> bytes:
    """Encode a canonical formative-assessment evidence envelope (enforces Gate G7)."""
    checked_prov = validate_provenance_sha256(provenance_sha256)
    if not (0 <= mastery_bp <= 10_000):
        raise ValueError(f"mastery_bp must be in 0..10000, got {mastery_bp}")
    if celtic_bonus_bp not in (10_000, 15_000):
        raise ValueError(f"celtic_bonus_bp must be 10000 (1.0x) or 15000 (1.5x), got {celtic_bonus_bp}")
    if attester_kind not in (0, 1, 2):
        raise ValueError(f"attester_kind must be 0 (AI_AGENT), 1 (TEACHER_ORACLE), or 2 (PEER_TUTOR)")
    if attempt_version < 1 or attempt_version > 50:
        raise ValueError(f"attempt_version must be in 1..50, got {attempt_version}")

    payload = {
        "attempt_version": attempt_version,
        "attester_kind": attester_kind,
        "celtic_bonus_bp": celtic_bonus_bp,
        "language_code": language_code.strip().lower()[:8],
        "lo_key": lo_key.strip(),
        "mastery_bp": mastery_bp,
        "provenance_sha256": checked_prov,
        "response_digest": response_digest.strip().lower(),
        "student_commitment": student_commitment.strip().lower(),
    }
    return encode_canonical_cbor(payload)


def evidence_sha256(payload: Mapping[str, Any] | bytes) -> str:
    """Compute the deterministic 64-char lowercase SHA-256 hex digest of evidence."""
    raw = payload if isinstance(payload, (bytes, bytearray)) else encode_canonical_cbor(payload)
    return hashlib.sha256(bytes(raw)).hexdigest()


__all__ = [
    "MAX_CBOR_BYTES",
    "MAX_CBOR_DEPTH",
    "encode_canonical_cbor",
    "encode_canonical_evidence",
    "evidence_sha256",
    "validate_provenance_sha256",
]
