"""Tests for offline AI image/audio verification & regulated multimodal cross-agency sharing."""

from __future__ import annotations

import hashlib
import io
import wave
from datetime import UTC, datetime

import numpy as np
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from PIL import Image

from sruth.cianchosaint.meaisinfhoghlaim.crypto_custody.structured_attestation import (
    CustodyAttestation,
    sign_attestation_p256,
)
from sruth.cianchosaint.meaisinfhoghlaim.datasite.crypto_channel import DatasiteKeyPair
from sruth.cianchosaint.meaisinfhoghlaim.multimodal_forensics import (
    share_regulated_multimodal_package,
    verify_audio_authenticity,
    verify_image_authenticity,
    verify_received_multimodal_package,
)


def _make_png_bytes(*, grid_artifact: bool = False) -> bytes:
    rng = np.random.default_rng(123)
    if grid_artifact:
        yy, xx = np.mgrid[0:128, 0:128]
        pattern = ((np.sin(xx * np.pi / 2.0) * np.sin(yy * np.pi / 2.0)) * 90 + 128).clip(0, 255)
        arr = np.stack([pattern, pattern, pattern], axis=-1).astype(np.uint8)
    else:
        arr = rng.integers(80, 180, size=(128, 128, 3), dtype=np.uint8)
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, format="PNG")
    return buf.getvalue()


def _make_wav_bytes(*, synthetic_tts_like: bool = False) -> bytes:
    sr = 24000
    t = np.linspace(0.0, 0.5, sr // 2, endpoint=False)
    if synthetic_tts_like:
        sig = 0.4 * np.sin(2.0 * np.pi * 600.0 * t)
        sig[len(sig) // 2 :] = 0.0  # Exact digital-zero pause
    else:
        rng = np.random.default_rng(42)
        sig = 0.3 * np.sin(2.0 * np.pi * 600.0 * t) + rng.normal(0.0, 0.05, size=t.shape)
    pcm = np.clip(sig * 32767.0, -32768, 32767).astype(np.int16)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return buf.getvalue()


def test_image_c2pa_enclave_provenance_and_grid_triage() -> None:
    clean_png = _make_png_bytes(grid_artifact=False)
    enclave_key = ec.generate_private_key(ec.SECP256R1())
    now = int(datetime.now(UTC).timestamp())
    att = sign_attestation_p256(
        CustodyAttestation(
            dossier_id="field-bwv-001",
            jurisdiction="ni",
            clearance_scope="internal",
            custody_sha256=hashlib.sha256(clean_png).hexdigest(),
            source_allowlist_sha256="a" * 64,
            version=1,
            previous_version_sha256="0" * 64,
            signer_org="psni",
            nonce=0,
            issued_at=now,
            expires_at=now + 600,
            alg="ecdsa-p256",
        ),
        enclave_key,
    )
    ok_res = verify_image_authenticity(clean_png, enclave_attestation=att)
    assert ok_res["provenance"]["provenance_status"] == "SECURE_ENCLAVE_VERIFIED"
    assert ok_res["analyst_review_required"] is True
    assert ok_res["synthetic_probability_indicator"] < 0.35

    ai_bytes = _make_png_bytes(grid_artifact=True) + b"jumb c2pa trainedAlgorithmicMedia"
    ai_res = verify_image_authenticity(ai_bytes, exif_meta={"software": "ComfyUI v1"})
    assert ai_res["provenance"]["provenance_status"] == "C2PA_DECLARED_AI_GENERATED"
    assert ai_res["triage_band"] == "HIGH"
    assert ai_res["analyst_review_required"] is True


def test_audio_vocoder_cutoff_and_digital_zero_detection() -> None:
    natural = verify_audio_authenticity(_make_wav_bytes(synthetic_tts_like=False))
    synth = verify_audio_authenticity(_make_wav_bytes(synthetic_tts_like=True))
    assert synth["synthetic_probability_indicator"] > natural["synthetic_probability_indicator"]
    sig_names = {s["signal"] for s in synth["signals"]}
    assert "DIGITAL_ZERO_SILENCE_FLOOR" in sig_names
    assert synth["analyst_review_required"] is True


def test_regulated_multimodal_share_and_tamper_rejection() -> None:
    media = _make_png_bytes(grid_artifact=False)
    report = verify_image_authenticity(media)
    psni_keys = DatasiteKeyPair("psni")
    ga_keys = DatasiteKeyPair("ga")

    with pytest.raises(ValueError, match="statutory_gateway_id"):
        share_regulated_multimodal_package(
            package_id="pkg-bad",
            modality="image",
            media_bytes=media,
            sender_keypair=psni_keys,
            recipient_bundle=ga_keys.public_bundle(),
            statutory_gateway_id="unregulated_ad_hoc",
            authenticity_report=report,
            nonce=1,
        )

    bundle = share_regulated_multimodal_package(
        package_id="pkg-cork-001",
        modality="image",
        media_bytes=media,
        sender_keypair=psni_keys,
        recipient_bundle=ga_keys.public_bundle(),
        statutory_gateway_id="cork_summit_2026_mou",
        authenticity_report=report,
        nonce=1,
    )
    assert bundle.bailo_data_card["schemaId"] == "hmgcc-bailo-data-card-v2"
    verified = verify_received_multimodal_package(
        envelope=bundle.envelope,
        media_bytes=media,
        recipient_keypair=ga_keys,
        sender_bundle=psni_keys.public_bundle(),
    )
    assert verified["verified"] is True

    with pytest.raises(ValueError, match="Merkle root mismatch"):
        verify_received_multimodal_package(
            envelope=bundle.envelope,
            media_bytes=media + b"tampered",
            recipient_keypair=ga_keys,
            sender_bundle=psni_keys.public_bundle(),
        )
