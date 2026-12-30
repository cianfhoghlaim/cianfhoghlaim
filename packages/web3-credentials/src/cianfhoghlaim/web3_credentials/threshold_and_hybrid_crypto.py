"""Prime-field Shamir threshold secret sharing & Hybrid Classical+PQC combiners.

Built on Cianfhoghlaim's Tier-1 ``CS402`` finite-field number-theory substrate:
1. ``split_secret_shamir_threshold`` / ``reconstruct_secret_shamir_threshold`` over the
   521-bit Mersenne prime field ``GF(2^521 - 1)`` supporting up to 64-byte (512-bit)
   vault keys with information-theoretic secrecy below threshold ``t``.
2. ``derive_hybrid_classical_pqc_key`` & ``bind_hybrid_classical_pqc_signature_manifest``
   implementing GCHQ / NCSC-aligned dual-PRF hybrid ``X25519 + ML-KEM-768`` key
   derivation and ``Ed25519 + ML-DSA-65`` dual-hash transcript binding so security
   holds as long as *either* the classical *or* the post-quantum primitive holds.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from cianfhoghlaim.web3_credentials.math_security_verification import mod_inverse

# 13th Mersenne prime M_521 = 2^521 - 1 (521 bits > 512 bits, safely embeds 64-byte secrets)
MERSENNE_521_PRIME: int = (1 << 521) - 1
MAX_SHAMIR_SECRET_BYTES: int = 64
MAX_SHAMIR_SHARES: int = 32

SUPPORTED_HYBRID_KEM_SUITES: frozenset[str] = frozenset(
    {"x25519+ml-kem-768", "x25519+ml-kem-1024", "ecdh-p384+ml-kem-1024"}
)
SUPPORTED_HYBRID_SIG_SUITES: frozenset[str] = frozenset(
    {"ed25519+ml-dsa-65", "ecdsa-p256+ml-dsa-65", "ed25519+ml-dsa-87"}
)


@dataclass(frozen=True)
class ShamirThresholdShare:
    """Single share ``(x_i, f(x_i) mod M_521)`` of a ``t``-of-``n`` threshold secret."""

    index: int
    y_hex: str
    threshold_t: int
    secret_len: int
    prime_id: str = "M521"

    def to_dict(self) -> dict[str, Any]:
        return {
            "index": self.index,
            "y_hex": self.y_hex,
            "threshold_t": self.threshold_t,
            "secret_len": self.secret_len,
            "prime_id": self.prime_id,
        }


def _eval_polynomial_mod_p(coeffs: Sequence[int], x: int, p: int) -> int:
    """Evaluate ``f(x) = sum_{j} coeffs[j] * x^j mod p`` via Horner's rule."""
    acc = 0
    for c in reversed(coeffs):
        acc = (acc * x + c) % p
    return acc


def split_secret_shamir_threshold(
    secret_bytes: bytes,
    *,
    threshold_t: int,
    total_shares_n: int,
) -> list[ShamirThresholdShare]:
    """Split ``secret_bytes`` (1..64 bytes) into ``n`` shares requiring ``t`` to reconstruct."""
    if not isinstance(secret_bytes, (bytes, bytearray)) or len(secret_bytes) == 0:
        raise ValueError("secret_bytes must be non-empty bytes")
    if len(secret_bytes) > MAX_SHAMIR_SECRET_BYTES:
        raise ValueError(
            f"secret_bytes length {len(secret_bytes)} exceeds {MAX_SHAMIR_SECRET_BYTES} bytes for GF(2^521-1)"
        )
    if threshold_t < 2:
        raise ValueError("threshold_t must be >= 2 to prevent single-credential compromise")
    if total_shares_n < threshold_t or total_shares_n > MAX_SHAMIR_SHARES:
        raise ValueError(
            f"total_shares_n={total_shares_n} must satisfy {threshold_t} <= n <= {MAX_SHAMIR_SHARES}"
        )

    a0 = int.from_bytes(secret_bytes, "big")
    # Independent non-zero CSPRNG coefficients in [1, p - 1] guarantee exact degree (t - 1)
    coeffs = [a0] + [
        secrets.randbelow(MERSENNE_521_PRIME - 1) + 1 for _ in range(threshold_t - 1)
    ]

    shares: list[ShamirThresholdShare] = []
    for idx in range(1, total_shares_n + 1):
        y_val = _eval_polynomial_mod_p(coeffs, idx, MERSENNE_521_PRIME)
        shares.append(
            ShamirThresholdShare(
                index=idx,
                y_hex=format(y_val, "0132x"),
                threshold_t=threshold_t,
                secret_len=len(secret_bytes),
            )
        )
    return shares


def reconstruct_secret_shamir_threshold(
    shares: Sequence[ShamirThresholdShare | dict[str, Any]],
    *,
    expected_threshold_t: int | None = None,
    expected_secret_len: int | None = None,
) -> bytes:
    """Reconstruct ``secret_bytes`` via Lagrange interpolation at ``x = 0`` in ``GF(2^521 - 1)``."""
    if not shares:
        raise ValueError("No Shamir shares provided")

    parsed: list[tuple[int, int, int, int]] = []
    seen_indices: set[int] = set()
    for item in shares:
        if isinstance(item, ShamirThresholdShare):
            idx = item.index
            y_val = int(item.y_hex, 16)
            t_val = item.threshold_t
            s_len = item.secret_len
            prime_id = item.prime_id
        elif isinstance(item, dict):
            idx = int(item["index"])
            y_val = int(str(item["y_hex"]), 16)
            t_val = int(item["threshold_t"])
            s_len = int(item["secret_len"])
            prime_id = str(item.get("prime_id", "M521"))
        else:
            raise TypeError(f"Unsupported share type: {type(item)!r}")

        if prime_id != "M521":
            raise ValueError(f"Unsupported prime field {prime_id!r}; expected 'M521'")
        if idx <= 0 or idx >= MERSENNE_521_PRIME:
            raise ValueError(f"Invalid share index {idx}")
        if idx in seen_indices:
            raise ValueError(f"Duplicate share index {idx} cannot satisfy distinct quorum")
        seen_indices.add(idx)
        parsed.append((idx, y_val % MERSENNE_521_PRIME, t_val, s_len))

    thresholds = {p[2] for p in parsed}
    lengths = {p[3] for p in parsed}
    if len(thresholds) != 1 or len(lengths) != 1:
        raise ValueError("Inconsistent threshold_t or secret_len across provided shares")

    required_t = expected_threshold_t if expected_threshold_t is not None else next(iter(thresholds))
    secret_len = expected_secret_len if expected_secret_len is not None else next(iter(lengths))
    if required_t != next(iter(thresholds)):
        raise ValueError(f"Share threshold mismatch: expected {required_t}, got {next(iter(thresholds))}")
    if secret_len <= 0 or secret_len > MAX_SHAMIR_SECRET_BYTES:
        raise ValueError(f"Invalid secret_len={secret_len}")
    if len(parsed) < required_t:
        raise ValueError(
            f"Insufficient threshold quorum: {len(parsed)} share(s) provided, {required_t} required"
        )

    subset = parsed[:required_t]
    secret_int = 0
    p = MERSENNE_521_PRIME
    for j, (x_j, y_j, _, _) in enumerate(subset):
        num = 1
        den = 1
        for m, (x_m, _, _, _) in enumerate(subset):
            if m == j:
                continue
            num = (num * (-x_m % p)) % p
            den = (den * ((x_j - x_m) % p)) % p
        basis_j = (num * mod_inverse(den, p)) % p
        secret_int = (secret_int + y_j * basis_j) % p

    max_for_len = 1 << (8 * secret_len)
    if secret_int >= max_for_len:
        raise ValueError("Corrupted or mismatched shares produced out-of-range secret element")
    return secret_int.to_bytes(secret_len, "big")


def _length_framed_transcript(*parts: bytes) -> bytes:
    out = bytearray()
    for part in parts:
        out.extend(len(part).to_bytes(4, "big"))
        out.extend(part)
    return bytes(out)


def derive_hybrid_classical_pqc_key(
    *,
    classical_ecdh_shared: bytes,
    pqc_kem_shared: bytes,
    context_transcript: bytes,
    algorithm_suite: str = "x25519+ml-kem-768",
) -> bytes:
    """Derive a 32-byte hybrid session key combining classical ECDH and PQC KEM secrets.

    Uses domain-separated dual-PRF extraction + length-framed transcript binding so
    that confidentiality holds if *either* classical ECDH *or* PQC KEM remains unbroken
    (mitigating single-primitive subversion risks such as the Dual_EC_DRBG precedent).
    """
    suite = algorithm_suite.strip().lower()
    if suite not in SUPPORTED_HYBRID_KEM_SUITES:
        raise ValueError(
            f"Unsupported hybrid KEM suite {algorithm_suite!r}; expected one of {sorted(SUPPORTED_HYBRID_KEM_SUITES)}"
        )
    if len(classical_ecdh_shared) < 32 or classical_ecdh_shared == b"\x00" * len(classical_ecdh_shared):
        raise ValueError("classical_ecdh_shared must be >= 32 bytes and non-zero (small-subgroup guard)")
    if len(pqc_kem_shared) < 32 or pqc_kem_shared == b"\x00" * len(pqc_kem_shared):
        raise ValueError("pqc_kem_shared must be >= 32 bytes and non-zero")
    if not context_transcript:
        raise ValueError("context_transcript must be non-empty to prevent key-substitution attacks")

    prk_classical = hmac.new(
        b"cianchosaint-hybrid-classical-prf-v1",
        classical_ecdh_shared,
        hashlib.sha256,
    ).digest()
    prk_pqc = hmac.new(
        b"cianchosaint-hybrid-pqc-prf-v1",
        pqc_kem_shared,
        hashlib.sha256,
    ).digest()

    transcript_sha256 = hashlib.sha256(context_transcript).digest()
    transcript_sha3 = hashlib.sha3_256(context_transcript).digest()
    framed_info = _length_framed_transcript(
        b"cianchosaint-hybrid-kem-v1",
        suite.encode("ascii"),
        transcript_sha256,
        transcript_sha3,
    )

    # HKDF-Extract + HKDF-Expand (32 bytes = 1 SHA-256 block)
    master_prk = hmac.new(
        transcript_sha256,
        prk_classical + prk_pqc,
        hashlib.sha256,
    ).digest()
    return hmac.new(master_prk, framed_info + b"\x01", hashlib.sha256).digest()


def bind_hybrid_classical_pqc_signature_manifest(
    *,
    payload_bytes: bytes,
    classical_signature: bytes,
    pqc_signature_or_commitment: bytes,
    signer_id: str,
    signature_suite: str = "ed25519+ml-dsa-65",
) -> dict[str, str]:
    """Bind classical + PQC signature artefacts to dual SHA-256 / SHA3-256 payload digests."""
    suite = signature_suite.strip().lower()
    if suite not in SUPPORTED_HYBRID_SIG_SUITES:
        raise ValueError(
            f"Unsupported hybrid signature suite {signature_suite!r}; expected {sorted(SUPPORTED_HYBRID_SIG_SUITES)}"
        )
    if not payload_bytes:
        raise ValueError("payload_bytes must be non-empty")
    if len(classical_signature) < 64:
        raise ValueError("classical_signature must be >= 64 bytes")
    if len(pqc_signature_or_commitment) < 32:
        raise ValueError("pqc_signature_or_commitment must be >= 32 bytes")
    if not signer_id.strip():
        raise ValueError("signer_id must be non-empty")

    sha256_hex = hashlib.sha256(payload_bytes).hexdigest()
    sha3_256_hex = hashlib.sha3_256(payload_bytes).hexdigest()
    framed = _length_framed_transcript(
        b"cianchosaint-hybrid-sig-v1",
        suite.encode("ascii"),
        signer_id.strip().encode("utf-8"),
        bytes.fromhex(sha256_hex),
        bytes.fromhex(sha3_256_hex),
        classical_signature,
        pqc_signature_or_commitment,
    )
    return {
        "signature_suite": suite,
        "signer_id": signer_id.strip(),
        "payload_sha256": sha256_hex,
        "payload_sha3_256": sha3_256_hex,
        "hybrid_manifest_digest": hashlib.sha256(framed).hexdigest(),
        "classical_sig_sha256": hashlib.sha256(classical_signature).hexdigest(),
        "pqc_sig_sha256": hashlib.sha256(pqc_signature_or_commitment).hexdigest(),
    }


__all__ = [
    "MAX_SHAMIR_SECRET_BYTES",
    "MAX_SHAMIR_SHARES",
    "MERSENNE_521_PRIME",
    "SUPPORTED_HYBRID_KEM_SUITES",
    "SUPPORTED_HYBRID_SIG_SUITES",
    "ShamirThresholdShare",
    "bind_hybrid_classical_pqc_signature_manifest",
    "derive_hybrid_classical_pqc_key",
    "reconstruct_secret_shamir_threshold",
    "split_secret_shamir_threshold",
]
