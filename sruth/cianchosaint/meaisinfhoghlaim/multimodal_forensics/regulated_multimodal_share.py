# CIANCHOSAINT — Regulated Cryptographic Multimodal Cross-Agency Sharing.
#
# Packages multimodal evidence (images, audio, BWV clips, RF/X.509 telemetry) into
# 64 KiB chunked Merkle manifests, validates British Isles statutory sharing gateways,
# seals envelopes with X25519 + Ed25519 + AES-256-GCM, and emits GCHQ Bailo v2 /
# Stroom event-logging JSONL audit artefacts.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Regulated, Merkle-sealed, E2EE multimodal evidence sharing between British Isles agencies."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from ..crypto_custody.canonical_cbor import build_merkle_batch_root, compute_custody_sha256
from ..datasite.crypto_channel import (
    DatasiteKeyPair,
    DatasitePublicKeyBundle,
    EncryptedDatasiteEnvelope,
    open_datasite_envelope,
    seal_datasite_envelope,
)

CHUNK_SIZE_BYTES: int = 65_536  # 64 KiB chunks

# Canonical statutory gateways authorizing regulated British Isles multimodal sharing.
STATUTORY_MULTIMODAL_GATEWAYS: dict[str, str] = {
    "cork_summit_2026_mou": "March 2026 Cork UK–Ireland Summit Defence & Security MoU",
    "psni_garda_strategy_2025_2027": "PSNI–An Garda Síochána Cross-Border Policing Strategy 2025–2027",
    "uk_eu_tca_part_3": "UK–EU Trade and Cooperation Agreement Part III (Law Enforcement)",
    "pace_1984_ew": "PACE 1984 (England & Wales) / DPA 2018 Part 3",
    "pace_ni_1989": "PACE (Northern Ireland) Order 1989 / DPA 2018 Part 3",
    "ie_criminal_evidence_1992": "Criminal Evidence Act 1992 (IE) / Irish DPA 2018 Part 5 (LED)",
    "uk_ipa_2016": "Investigatory Powers Act 2016 (UKIC / IPCO Oversight)",
    "ie_recording_devices_2023": "Garda Síochána (Recording Devices) Act 2023 (BWV)",
}


def compute_chunked_merkle_manifest(
    payload_bytes: bytes,
    *,
    chunk_size: int = CHUNK_SIZE_BYTES,
) -> dict[str, Any]:
    """Split `payload_bytes` into bounded chunks and compute a sorted-leaf Merkle root."""
    if chunk_size < 1:
        raise ValueError("chunk_size must be >= 1")
    raw = bytes(payload_bytes)
    chunk_hashes: list[str] = []
    for offset in range(0, max(1, len(raw)), chunk_size):
        chunk = raw[offset : offset + chunk_size]
        chunk_hashes.append(hashlib.sha256(chunk).hexdigest())
    if len(chunk_hashes) > 50:
        # Compress deterministically into 50 buckets to satisfy custody batch limit.
        bucket_size = (len(chunk_hashes) + 49) // 50
        compressed = [
            hashlib.sha256("".join(chunk_hashes[i : i + bucket_size]).encode("ascii")).hexdigest()
            for i in range(0, len(chunk_hashes), bucket_size)
        ]
        merkle_root = build_merkle_batch_root(compressed)
    else:
        merkle_root = build_merkle_batch_root(chunk_hashes)
    return {
        "total_bytes": len(raw),
        "chunk_size": chunk_size,
        "chunk_count": len(chunk_hashes),
        "payload_sha256": hashlib.sha256(raw).hexdigest(),
        "merkle_root_sha256": merkle_root,
    }


@dataclass(frozen=True)
class RegulatedMultimodalEnvelopeBundle:
    """Encrypted inter-agency multimodal package + Bailo v2 Data Card + Stroom JSONL."""

    package_id: str
    statutory_gateway_id: str
    envelope: EncryptedDatasiteEnvelope
    manifest: dict[str, Any]
    bailo_data_card: dict[str, Any]
    stroom_audit_jsonl: str


def share_regulated_multimodal_package(
    *,
    package_id: str,
    modality: str,
    media_bytes: bytes,
    sender_keypair: DatasiteKeyPair,
    recipient_bundle: DatasitePublicKeyBundle,
    statutory_gateway_id: str,
    authenticity_report: Mapping[str, Any],
    nonce: int,
    clearance_scope: str = "internal",
) -> RegulatedMultimodalEnvelopeBundle:
    """Seal a multimodal verification manifest inside an E2EE statutory-gated envelope."""
    gw = statutory_gateway_id.strip().lower()
    if gw not in STATUTORY_MULTIMODAL_GATEWAYS:
        raise ValueError(
            f"Unknown statutory_gateway_id={statutory_gateway_id!r}; "
            f"allowed={sorted(STATUTORY_MULTIMODAL_GATEWAYS)}"
        )
    if not media_bytes:
        raise ValueError("media_bytes must not be empty")

    manifest = compute_chunked_merkle_manifest(media_bytes)
    ts = datetime.now(UTC).isoformat()
    payload: dict[str, Any] = {
        "package_id": package_id.strip(),
        "modality": modality.strip().lower(),
        "clearance_scope": clearance_scope.strip().lower(),
        "statutory_gateway_id": gw,
        "statutory_basis": STATUTORY_MULTIMODAL_GATEWAYS[gw],
        "manifest": manifest,
        "authenticity_summary": {
            "provenance_status": (authenticity_report.get("provenance") or {}).get("provenance_status"),
            "synthetic_probability_indicator": authenticity_report.get("synthetic_probability_indicator"),
            "triage_band": authenticity_report.get("triage_band"),
            "analyst_review_required": True,
        },
        "sealed_at": ts,
    }
    envelope = seal_datasite_envelope(
        sender=sender_keypair,
        recipient_bundle=recipient_bundle,
        endpoint="multimodal.evidence.share",
        payload=payload,
        nonce=nonce,
    )
    bailo_card = {
        "schemaId": "hmgcc-bailo-data-card-v2",
        "datasetId": package_id.strip(),
        "modality": modality.strip().lower(),
        "senderOrg": sender_keypair.org_id,
        "recipientOrg": recipient_bundle.org_id,
        "statutoryGateway": gw,
        "merkleRootSha256": manifest["merkle_root_sha256"],
        "clearanceScope": clearance_scope.strip().lower(),
        "licencePosture": "BUSL-1.1 (British-Isles-only)",
        "analystReviewRequired": True,
    }
    stroom_event = {
        "EventTime": ts,
        "EventSource": {
            "System": "cianchosaint-regulated-multimodal-share",
            "PackageId": package_id.strip(),
        },
        "EventDetail": {
            "TypeId": "multimodal_evidence_sealed",
            "SenderOrg": sender_keypair.org_id,
            "RecipientOrg": recipient_bundle.org_id,
            "StatutoryGateway": gw,
            "MerkleRootSha256": manifest["merkle_root_sha256"],
            "EnvelopeSha256": envelope.digest_sha256(),
            "TriageBand": authenticity_report.get("triage_band"),
        },
    }
    return RegulatedMultimodalEnvelopeBundle(
        package_id=package_id.strip(),
        statutory_gateway_id=gw,
        envelope=envelope,
        manifest=manifest,
        bailo_data_card=bailo_card,
        stroom_audit_jsonl=json.dumps(stroom_event, sort_keys=True),
    )


def verify_received_multimodal_package(
    *,
    envelope: EncryptedDatasiteEnvelope,
    media_bytes: bytes,
    recipient_keypair: DatasiteKeyPair,
    sender_bundle: DatasitePublicKeyBundle,
) -> dict[str, Any]:
    """Open an E2EE multimodal envelope and verify chunked Merkle integrity of `media_bytes`."""
    payload = open_datasite_envelope(
        envelope,
        recipient=recipient_keypair,
        sender_bundle=sender_bundle,
    )
    actual = compute_chunked_merkle_manifest(media_bytes)
    expected = payload["manifest"]
    if actual["merkle_root_sha256"] != expected["merkle_root_sha256"]:
        raise ValueError("Multimodal payload Merkle root mismatch (tampered or truncated bytes)")
    return {
        "verified": True,
        "package_id": payload["package_id"],
        "statutory_gateway_id": payload["statutory_gateway_id"],
        "merkle_root_sha256": actual["merkle_root_sha256"],
        "authenticity_summary": payload["authenticity_summary"],
        "verification_digest": compute_custody_sha256(
            {"pkg": payload["package_id"], "root": actual["merkle_root_sha256"]}
        ),
    }
