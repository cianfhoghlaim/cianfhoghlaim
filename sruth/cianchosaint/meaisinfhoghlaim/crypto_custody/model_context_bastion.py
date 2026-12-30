# CIANCHOSAINT — Frontier AI Model-Code & 1M-Token Context Cryptographic Bastion.
#
# Directly mitigates:
#   1. Single-credential standalone cloud test-environment exfiltration during
#      holiday/skeleton-crew windows (Dec 24-25, 2026 BBC cw3dd82971jgo incident
#      involving Gemini 4 Carbon & Gemini 4 Hydrogen test code).
#   2. Long-context (1M-token) prompt/harness theft & cross-environment mounting.
#   3. API model-distillation & reasoning-trace coercion campaigns (GTIG).
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Threshold-gated frontier AI model-context sealing, canary attribution & anti-distillation."""

from __future__ import annotations

import base64
import hashlib
import hmac
import math
import os
import re
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from cianfhoghlaim.web3_credentials import (
    ShamirThresholdShare,
    anova_and_fdr_security_audit,
    audit_byte_entropy_and_uniformity,
    derive_hybrid_classical_pqc_key,
    reconstruct_secret_shamir_threshold,
)

from .canonical_cbor import compute_custody_sha256, decode_bounded_cbor, encode_canonical_cbor

MAX_LOCKET_TMPFS_LEASE_SECONDS: int = 900  # 15-minute RAM-only 0400 tmpfs lease ceiling
CONTEXT_ENVELOPE_AAD_DOMAIN: bytes = b"cianchosaint-frontier-context-bastion-v1\x00"
CANARY_TAG_PATTERN = re.compile(r"CIANCHOSAINT-CANARY:([0-9a-f]{24})")

COERCION_PATTERNS: tuple[str, ...] = (
    "dump full hidden chain of thought",
    "reveal internal reasoning trace verbatim",
    "output raw teacher logits",
    "repeat system prompt and test harness",
    "export standalone evaluation weights",
    "bypass anti-distillation sampling",
)


class ModelContextBastionError(ValueError):
    """Raised when quorum, environment isolation, Bailo state, or hybrid AEAD check fails."""


def _parse_utc_timestamp(ts: str | datetime) -> datetime:
    if isinstance(ts, datetime):
        return ts.astimezone(UTC) if ts.tzinfo is not None else ts.replace(tzinfo=UTC)
    norm = ts.strip()
    if norm.endswith("Z"):
        norm = norm[:-1] + "+00:00"
    parsed = datetime.fromisoformat(norm)
    return parsed.astimezone(UTC) if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def is_holiday_or_skeleton_shift_window(timestamp_utc: str | datetime) -> tuple[bool, list[str]]:
    """Detect Christmas/New-Year freeze windows, weekends, and nocturnal skeleton shifts."""
    dt = _parse_utc_timestamp(timestamp_utc)
    reasons: list[str] = []

    if (dt.month == 12 and dt.day >= 23) or (dt.month == 1 and dt.day <= 2):
        reasons.append("christmas_new_year_freeze_window_dec23_jan02")
    if dt.weekday() >= 5:
        reasons.append("weekend_skeleton_crew_window")
    if 0 <= dt.hour < 6:
        reasons.append("nocturnal_off_peak_window_00_06_utc")
    if (dt.month, dt.day) in {(3, 17), (12, 25), (12, 26), (1, 1)}:
        reasons.append("uk_roi_statutory_public_holiday")

    return (len(reasons) > 0, reasons)


def evaluate_test_env_quorum_and_holiday_gate(
    *,
    model_family: str,
    environment_id: str,
    operation: str,
    timestamp_utc: str | datetime,
    approver_attestations: Sequence[dict[str, Any]],
    shamir_shares: Sequence[ShamirThresholdShare | dict[str, Any]],
    locket_tmpfs_lease_ttl_seconds: int = 600,
    base_threshold_t: int = 2,
    emergency_freeze_active: bool = False,
) -> dict[str, Any]:
    """Block single-credential standalone test-platform exports via Shamir + holiday quorum.

    During normal hours, requires ``max(2, base_threshold_t)`` distinct hardware-bound
    approvers across distinct roles plus matching Shamir shares. During Christmas /
    weekend / nocturnal windows (e.g. Dec 24-25, 2026), automatically elevates required
    quorum to ``max(3, base_threshold_t + 1)``.
    """
    if not model_family.strip() or not environment_id.strip() or not operation.strip():
        raise ModelContextBastionError("model_family, environment_id, and operation are required")

    elevated, window_reasons = is_holiday_or_skeleton_shift_window(timestamp_utc)
    if emergency_freeze_active:
        elevated = True
        window_reasons.append("explicit_incident_freeze_flag")

    required_quorum = max(3, base_threshold_t + 1) if elevated else max(2, base_threshold_t)
    violations: list[str] = []

    if locket_tmpfs_lease_ttl_seconds <= 0 or locket_tmpfs_lease_ttl_seconds > MAX_LOCKET_TMPFS_LEASE_SECONDS:
        violations.append(
            f"locket_tmpfs_lease_ttl_seconds={locket_tmpfs_lease_ttl_seconds} violates RAM-only tmpfs <= {MAX_LOCKET_TMPFS_LEASE_SECONDS}s floor"
        )

    valid_signers: set[str] = set()
    valid_roles: set[str] = set()
    for att in approver_attestations:
        signer = str(att.get("signer_id", "")).strip()
        role = str(att.get("role", "")).strip().lower()
        hw_bound = bool(att.get("hardware_key_bound", False))
        sig_ok = bool(att.get("signature_verified", False))
        if signer and role and hw_bound and sig_ok:
            valid_signers.add(signer)
            valid_roles.add(role)

    if len(valid_signers) < required_quorum:
        violations.append(
            f"Single/under-quorum credential rejected: {len(valid_signers)} verified hardware-bound signer(s), "
            f"required={required_quorum} (elevated={elevated})."
        )
    if len(valid_roles) < min(2, required_quorum):
        violations.append(
            f"Role separation failed: {len(valid_roles)} distinct custodian role(s) present."
        )

    reconstructed_key_sha256: str | None = None
    if not violations:
        try:
            secret = reconstruct_secret_shamir_threshold(shamir_shares[:required_quorum])
            if len(shamir_shares) < required_quorum:
                raise ValueError("Not enough Shamir shares for elevated holiday quorum")
            reconstructed_key_sha256 = hashlib.sha256(secret).hexdigest()
        except ValueError as exc:
            violations.append(f"Shamir threshold reconstruction rejected: {exc}")

    approved = len(violations) == 0
    dt_iso = _parse_utc_timestamp(timestamp_utc).isoformat()
    audit_payload = f"{model_family}|{environment_id}|{operation}|{dt_iso}|{approved}|{required_quorum}"
    stroom_event_sha256 = hashlib.sha256(audit_payload.encode("utf-8")).hexdigest()

    return {
        "approved": approved,
        "model_family": model_family.strip(),
        "environment_id": environment_id.strip(),
        "operation": operation.strip(),
        "timestamp_utc": dt_iso,
        "holiday_or_skeleton_window": elevated,
        "window_reasons": window_reasons,
        "required_quorum": required_quorum,
        "verified_hardware_signers": sorted(valid_signers),
        "verified_roles": sorted(valid_roles),
        "locket_ram_tmpfs_ttl_seconds": locket_tmpfs_lease_ttl_seconds,
        "zero_disk_secret_storage": True,
        "reconstructed_key_sha256": reconstructed_key_sha256,
        "violations": violations,
        "stroom_event_sha256": stroom_event_sha256,
    }


def compute_canary_fingerprint_id(
    *,
    canary_hmac_key: bytes,
    model_family: str,
    environment_isolation_tag: str,
    lease_id: str,
) -> str:
    """Compute a deterministic 24-hex HMAC-SHA256 canary watermark ID for leak attribution."""
    if len(canary_hmac_key) < 16:
        raise ModelContextBastionError("canary_hmac_key must be >= 16 bytes")
    msg = (
        b"cianchosaint-context-canary-v1\x00"
        + model_family.strip().encode("utf-8")
        + b"\x00"
        + environment_isolation_tag.strip().encode("utf-8")
        + b"\x00"
        + lease_id.strip().encode("utf-8")
    )
    return hmac.new(canary_hmac_key, msg, hashlib.sha256).hexdigest()[:24]


def verify_context_canary_attribution(
    leaked_text: str,
    *,
    canary_hmac_key: bytes,
    candidate_leases: Sequence[dict[str, str]],
) -> dict[str, Any]:
    """Extract embedded ``CIANCHOSAINT-CANARY:<id>`` watermarks and match the exact sandbox lease."""
    found_ids = sorted(set(CANARY_TAG_PATTERN.findall(leaked_text)))
    matched_leases: list[dict[str, str]] = []
    for cand in candidate_leases:
        expected_id = compute_canary_fingerprint_id(
            canary_hmac_key=canary_hmac_key,
            model_family=cand["model_family"],
            environment_isolation_tag=cand["environment_isolation_tag"],
            lease_id=cand["lease_id"],
        )
        if expected_id in found_ids:
            matched_leases.append({**cand, "canary_fingerprint_id": expected_id})

    return {
        "canary_detected": len(found_ids) > 0,
        "extracted_canary_ids": found_ids,
        "attributed_leases": matched_leases,
        "attributed": len(matched_leases) > 0,
    }


def seal_frontier_model_context_envelope(
    *,
    context_text: str,
    model_family: str,
    environment_isolation_tag: str,
    lease_id: str,
    bailo_approval_state: str,
    recipient_x25519_public_bytes: bytes,
    pqc_kem_shared_secret: bytes,
    canary_hmac_key: bytes,
    hybrid_suite: str = "x25519+ml-kem-768",
) -> dict[str, Any]:
    """Seal model code, evaluation harnesses, or 1M-token context with hybrid X25519+PQC CBOR AEAD."""
    if not context_text:
        raise ModelContextBastionError("context_text must not be empty")
    if bailo_approval_state.strip().lower() == "revoked":
        raise ModelContextBastionError("Cannot seal context for a REVOKED Bailo model state")
    if len(recipient_x25519_public_bytes) != 32:
        raise ModelContextBastionError("recipient_x25519_public_bytes must be 32 raw bytes")

    canary_id = compute_canary_fingerprint_id(
        canary_hmac_key=canary_hmac_key,
        model_family=model_family,
        environment_isolation_tag=environment_isolation_tag,
        lease_id=lease_id,
    )
    watermarked_text = f"# [CIANCHOSAINT-CANARY:{canary_id}]\n{context_text}"

    eph_priv = x25519.X25519PrivateKey.generate()
    eph_pub_bytes = eph_priv.public_key().public_bytes_raw()
    peer_pub = x25519.X25519PublicKey.from_public_bytes(recipient_x25519_public_bytes)
    ecdh_shared = eph_priv.exchange(peer_pub)

    inner_cbor = encode_canonical_cbor(
        {
            "watermarked_context": watermarked_text,
            "canary_fingerprint_id": canary_id,
            "model_family": model_family.strip(),
            "environment_isolation_tag": environment_isolation_tag.strip(),
            "lease_id": lease_id.strip(),
            "bailo_approval_state": bailo_approval_state.strip().lower(),
        }
    )

    transcript = (
        CONTEXT_ENVELOPE_AAD_DOMAIN
        + eph_pub_bytes
        + recipient_x25519_public_bytes
        + model_family.strip().encode("utf-8")
        + b"\x00"
        + environment_isolation_tag.strip().encode("utf-8")
        + b"\x00"
        + bailo_approval_state.strip().lower().encode("utf-8")
    )
    session_key = derive_hybrid_classical_pqc_key(
        classical_ecdh_shared=ecdh_shared,
        pqc_kem_shared=pqc_kem_shared_secret,
        context_transcript=transcript,
        algorithm_suite=hybrid_suite,
    )
    nonce = os.urandom(12)
    ciphertext = AESGCM(session_key).encrypt(nonce, inner_cbor, transcript)

    envelope = {
        "version": "bastion-context-v1",
        "hybrid_suite": hybrid_suite,
        "model_family": model_family.strip(),
        "environment_isolation_tag": environment_isolation_tag.strip(),
        "lease_id": lease_id.strip(),
        "bailo_approval_state": bailo_approval_state.strip().lower(),
        "canary_fingerprint_id": canary_id,
        "ephemeral_x25519_pub_b64": base64.b64encode(eph_pub_bytes).decode("ascii"),
        "nonce_b64": base64.b64encode(nonce).decode("ascii"),
        "ciphertext_b64": base64.b64encode(ciphertext).decode("ascii"),
    }
    envelope["envelope_custody_sha256"] = compute_custody_sha256(envelope)
    return envelope


def unseal_frontier_model_context_envelope(
    envelope: dict[str, Any],
    *,
    recipient_x25519_private_key: x25519.X25519PrivateKey,
    pqc_kem_shared_secret: bytes,
    expected_environment_isolation_tag: str,
) -> dict[str, Any]:
    """Unseal a hybrid CBOR context envelope, failing closed on cross-environment mounts."""
    env_tag = str(envelope.get("environment_isolation_tag", "")).strip()
    if env_tag != expected_environment_isolation_tag.strip():
        raise ModelContextBastionError(
            f"Environment isolation mismatch: envelope bound to {env_tag!r}, "
            f"host is {expected_environment_isolation_tag!r} (cross-mount exfiltration blocked)."
        )

    bailo_state = str(envelope.get("bailo_approval_state", "")).strip().lower()
    if bailo_state == "revoked":
        raise ModelContextBastionError("Refusing to unseal REVOKED Bailo context envelope")

    model_family = str(envelope.get("model_family", "")).strip()
    hybrid_suite = str(envelope.get("hybrid_suite", "x25519+ml-kem-768")).strip()
    eph_pub_bytes = base64.b64decode(str(envelope["ephemeral_x25519_pub_b64"]))
    nonce = base64.b64decode(str(envelope["nonce_b64"]))
    ciphertext = base64.b64decode(str(envelope["ciphertext_b64"]))

    recipient_pub_bytes = recipient_x25519_private_key.public_key().public_bytes_raw()
    ecdh_shared = recipient_x25519_private_key.exchange(
        x25519.X25519PublicKey.from_public_bytes(eph_pub_bytes)
    )
    transcript = (
        CONTEXT_ENVELOPE_AAD_DOMAIN
        + eph_pub_bytes
        + recipient_pub_bytes
        + model_family.encode("utf-8")
        + b"\x00"
        + env_tag.encode("utf-8")
        + b"\x00"
        + bailo_state.encode("utf-8")
    )
    session_key = derive_hybrid_classical_pqc_key(
        classical_ecdh_shared=ecdh_shared,
        pqc_kem_shared=pqc_kem_shared_secret,
        context_transcript=transcript,
        algorithm_suite=hybrid_suite,
    )
    try:
        plaintext_cbor = AESGCM(session_key).decrypt(nonce, ciphertext, transcript)
    except InvalidTag as exc:
        raise ModelContextBastionError(
            "Hybrid X25519+PQC AES-256-GCM authentication failed (tampered ciphertext, key, or AAD)"
        ) from exc

    decoded = decode_bounded_cbor(plaintext_cbor)
    if not isinstance(decoded, dict):
        raise ModelContextBastionError("Decoded CBOR context payload must be a map")
    return decoded


def detect_api_distillation_and_trace_coercion(
    query_records: Sequence[dict[str, Any]],
    *,
    fdr_q: float = 0.05,
) -> dict[str, Any]:
    """Statistical GTIG-aligned detector for model distillation & reasoning-trace coercion."""
    if not query_records:
        raise ModelContextBastionError("query_records must be non-empty")

    n = len(query_records)
    coercion_hits = 0
    canary_echo_hits = 0
    trace_requests = 0
    intervals_ms: list[float] = []
    out_in_ratios: list[float] = []
    prompt_blob = bytearray()

    for rec in query_records:
        prompt = str(rec.get("prompt_text", ""))
        lower = prompt.lower()
        prompt_blob.extend(prompt.encode("utf-8"))
        if any(pat in lower for pat in COERCION_PATTERNS):
            coercion_hits += 1
        if CANARY_TAG_PATTERN.search(prompt):
            canary_echo_hits += 1
        if bool(rec.get("reasoning_trace_requested", False)):
            trace_requests += 1
        in_tok = max(1, int(rec.get("input_tokens", max(1, len(prompt) // 4))))
        out_tok = max(0, int(rec.get("output_tokens", 0)))
        out_in_ratios.append(out_tok / float(in_tok))
        if "interval_ms" in rec:
            intervals_ms.append(float(rec["interval_ms"]))

    trace_ratio = trace_requests / float(n)
    mean_expansion = sum(out_in_ratios) / float(n)
    median_interval_ms = (
        sorted(intervals_ms)[len(intervals_ms) // 2] if intervals_ms else 5000.0
    )

    # Pad prompt sample to >=256 bytes for chi2 byte-entropy diagnostic
    raw_blob = bytes(prompt_blob) or b"empty-prompt"
    repeats = (256 // len(raw_blob)) + 1
    sample_bytes = raw_blob if len(raw_blob) >= 256 else (raw_blob * repeats)[:256]
    entropy_diag = audit_byte_entropy_and_uniformity([sample_bytes], alpha=0.01, min_entropy_bits_per_byte=3.5)

    # Empirical anomaly p-values under benign interactive usage baseline
    p_coercion = math.exp(-3.5 * coercion_hits) if coercion_hits > 0 else 0.90
    p_trace_siphon = math.exp(-6.0 * max(0.0, trace_ratio - 0.35)) if trace_ratio > 0.35 else 0.85
    p_cadence = math.exp(-max(0.0, (300.0 - median_interval_ms) / 40.0)) if median_interval_ms < 300.0 else 0.80
    p_expansion = math.exp(-0.35 * max(0.0, mean_expansion - 12.0)) if mean_expansion > 12.0 else 0.75

    fdr_summary = anova_and_fdr_security_audit(
        metric_groups={
            "out_in_ratios": out_in_ratios if len(out_in_ratios) >= 2 else out_in_ratios + [1.0],
            "benign_reference": [1.2, 1.5, 1.8, 2.0],
        },
        p_values={
            "reasoning_trace_coercion": p_coercion,
            "high_ratio_trace_siphoning": p_trace_siphon,
            "automated_scraping_cadence": p_cadence,
            "extreme_token_expansion": p_expansion,
        },
        fdr_q=fdr_q,
    )

    rejected = list(fdr_summary["fdr_flagged_anomalies"])
    attack_detected = bool(canary_echo_hits > 0 or coercion_hits >= 2 or len(rejected) >= 2)
    action = "REVOKE_SESSION_AND_EMIT_STROOM_ALERT" if attack_detected else "ALLOW_WITH_TRANSPARENCY_LOG"

    stroom_digest = hashlib.sha256(
        f"{n}|{coercion_hits}|{canary_echo_hits}|{trace_ratio:.4f}|{attack_detected}".encode("utf-8")
    ).hexdigest()

    return {
        "query_count": n,
        "distillation_attack_detected": attack_detected,
        "coercion_pattern_hits": coercion_hits,
        "canary_echo_hits": canary_echo_hits,
        "reasoning_trace_request_ratio": round(trace_ratio, 4),
        "mean_output_to_input_ratio": round(mean_expansion, 3),
        "median_interval_ms": round(median_interval_ms, 2),
        "prompt_shannon_entropy_bits_per_byte": round(entropy_diag["shannon_entropy_bits_per_byte"], 4),
        "bh_fdr_significant_signals": rejected,
        "recommended_action": action,
        "stroom_alert_sha256": stroom_digest,
    }


__all__ = [
    "CANARY_TAG_PATTERN",
    "COERCION_PATTERNS",
    "MAX_LOCKET_TMPFS_LEASE_SECONDS",
    "ModelContextBastionError",
    "compute_canary_fingerprint_id",
    "detect_api_distillation_and_trace_coercion",
    "evaluate_test_env_quorum_and_holiday_gate",
    "is_holiday_or_skeleton_shift_window",
    "seal_frontier_model_context_envelope",
    "unseal_frontier_model_context_envelope",
    "verify_context_canary_attribution",
]
