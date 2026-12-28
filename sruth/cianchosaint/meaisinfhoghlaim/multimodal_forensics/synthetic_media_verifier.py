# CIANCHOSAINT — Offline Multimodal Authenticity & AI Image/Audio Verifier.
#
# Combines deterministic cryptographic provenance (C2PA JUMBF boxes + Apple Secure
# Enclave ECDSA P-256 CustodyAttestation) with explainable signal forensics:
#   - Image: EXIF generator markers, 2D-FFT spectral periodicity/upsampling spikes,
#            and JPEG Error Level Analysis (ELA) splice variance.
#   - Audio: WAV/PCM STFT high-frequency vocoder cutoff shelf & digital-zero silence ratio.
#
# Per UK Forensic Science Regulator & NPCC digital-evidence principles, statistical
# scores are emitted strictly as triage indicators (`analyst_review_required = True`),
# never as standalone courtroom proof. Zero external cloud egress.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Offline C2PA/Secure-Enclave provenance and AI-generated image/audio triage verifier."""

from __future__ import annotations

import hashlib
import io
import wave
from collections.abc import Mapping
from typing import Any

import numpy as np
from PIL import Image
from scipy import signal

from ..crypto_custody.structured_attestation import (
    AttestationError,
    CustodyAttestation,
    verify_attestation,
)

_C2PA_MARKERS: tuple[bytes, ...] = (b"jumb", b"c2pa", b"caBX")
_AI_SOFTWARE_HINTS: tuple[str, ...] = (
    "midjourney",
    "stable diffusion",
    "dall-e",
    "dalle",
    "comfyui",
    "flux",
    "sora",
    "elevenlabs",
    "whisper-tts",
)


def inspect_c2pa_and_enclave_provenance(
    media_bytes: bytes,
    *,
    enclave_attestation: CustodyAttestation | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Check raw media for C2PA JUMBF declarations and/or Secure Enclave P-256 attestation."""
    raw = bytes(media_bytes)
    media_sha256 = hashlib.sha256(raw).hexdigest()
    lower_raw = raw.lower()

    has_c2pa_container = any(marker.lower() in lower_raw for marker in _C2PA_MARKERS)
    declares_ai = b"trainedalgorithmicmedia" in lower_raw or b"compositewithtrainedalgorithmicmedia" in lower_raw

    enclave_verified = False
    enclave_error: str | None = None
    if enclave_attestation is not None:
        try:
            verify_attestation(enclave_attestation)
            if enclave_attestation.custody_sha256.lower() != media_sha256:
                raise AttestationError("Attestation custody_sha256 does not match media bytes")
            enclave_verified = True
        except AttestationError as exc:
            enclave_error = str(exc)

    software_tag = str((metadata or {}).get("software", "")).lower()
    ai_software_hit = next((h for h in _AI_SOFTWARE_HINTS if h in software_tag), None)

    if declares_ai:
        status = "C2PA_DECLARED_AI_GENERATED"
    elif enclave_verified:
        status = "SECURE_ENCLAVE_VERIFIED"
    elif enclave_error is not None:
        status = "INVALID_ENCLAVE_SIGNATURE"
    elif has_c2pa_container:
        status = "C2PA_CONTAINER_PRESENT_UNVERIFIED"
    else:
        status = "UNATTESTED_OR_STRIPPED"

    return {
        "media_sha256": media_sha256,
        "provenance_status": status,
        "has_c2pa_container": has_c2pa_container,
        "c2pa_declares_ai_generated": declares_ai,
        "secure_enclave_verified": enclave_verified,
        "secure_enclave_error": enclave_error,
        "ai_software_tag_hit": ai_software_hit,
    }


def verify_image_authenticity(
    image_bytes: bytes,
    *,
    enclave_attestation: CustodyAttestation | None = None,
    exif_meta: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run provenance + 2D-FFT spectral periodicity + JPEG ELA triage on an image."""
    prov = inspect_c2pa_and_enclave_provenance(
        image_bytes,
        enclave_attestation=enclave_attestation,
        metadata=exif_meta,
    )
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    arr_rgb = np.asarray(img, dtype=np.float64)
    gray = 0.299 * arr_rgb[:, :, 0] + 0.587 * arr_rgb[:, :, 1] + 0.114 * arr_rgb[:, :, 2]

    # 1. 2D-FFT high-frequency periodic spike ratio (upsampling/VAE decoder grid indicator).
    centered = gray - float(np.mean(gray))
    fft_mag = np.abs(np.fft.fftshift(np.fft.fft2(centered)))
    h, w = fft_mag.shape
    cy, cx = h // 2, w // 2
    yy, xx = np.ogrid[:h, :w]
    radius = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
    max_r = max(1.0, float(min(cy, cx)))
    hf_mask = radius >= 0.45 * max_r
    hf_vals = fft_mag[hf_mask]
    hf_peak_ratio = (
        float(np.max(hf_vals) / (np.median(hf_vals) + 1e-6)) if hf_vals.size > 0 else 0.0
    )

    # 2. JPEG Error Level Analysis (ELA) variance ratio.
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    recomp = np.asarray(Image.open(io.BytesIO(buf.getvalue())).convert("RGB"), dtype=np.float64)
    ela_diff = np.abs(arr_rgb - recomp)
    ela_mean = float(np.mean(ela_diff))
    ela_std = float(np.std(ela_diff))
    ela_uniformity_ratio = ela_std / (ela_mean + 1e-6)

    score = 0.10
    signals: list[dict[str, Any]] = []
    if prov["c2pa_declares_ai_generated"]:
        score += 0.70
        signals.append({"signal": "C2PA_AI_MEDIA_DECLARATION", "detail": "Container declares trainedAlgorithmicMedia."})
    if prov["ai_software_tag_hit"]:
        score += 0.45
        signals.append({"signal": "AI_SOFTWARE_EXIF_TAG", "detail": f"EXIF software tag matched {prov['ai_software_tag_hit']!r}."})
    if hf_peak_ratio > 25.0:
        score += 0.25
        signals.append(
            {
                "signal": "FFT_PERIODIC_GRID_SPIKE",
                "value": round(hf_peak_ratio, 2),
                "detail": "Elevated high-frequency 2D-FFT peak-to-median ratio (possible synthetic upsampling grid).",
            }
        )
    if ela_uniformity_ratio > 2.8:
        score += 0.15
        signals.append(
            {
                "signal": "ELA_LOCAL_VARIANCE_ANOMALY",
                "value": round(ela_uniformity_ratio, 2),
                "detail": "High patchwise JPEG Error Level Analysis variance (possible splice/inpainting).",
            }
        )
    if prov["secure_enclave_verified"]:
        score = max(0.02, score - 0.35)

    indicator = round(min(1.0, max(0.0, score)), 4)
    return {
        "modality": "image",
        "provenance": prov,
        "metrics": {
            "width": w,
            "height": h,
            "fft_hf_peak_to_median": round(hf_peak_ratio, 4),
            "ela_mean": round(ela_mean, 4),
            "ela_uniformity_ratio": round(ela_uniformity_ratio, 4),
        },
        "synthetic_probability_indicator": indicator,
        "triage_band": "HIGH" if indicator >= 0.65 else "MEDIUM" if indicator >= 0.35 else "LOW",
        "signals": signals,
        "recommended_local_model": "gemma-4-e4b",
        "analyst_review_required": True,
        "evidential_notice": "Triage indicator only — not standalone courtroom proof.",
    }


def verify_audio_authenticity(
    wav_bytes: bytes,
    *,
    enclave_attestation: CustodyAttestation | None = None,
    metadata: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run provenance + STFT high-frequency vocoder cutoff & digital-zero silence triage on WAV PCM."""
    prov = inspect_c2pa_and_enclave_provenance(
        wav_bytes,
        enclave_attestation=enclave_attestation,
        metadata=metadata,
    )
    with wave.open(io.BytesIO(wav_bytes), "rb") as wf:
        sample_rate = wf.getframerate()
        n_channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        n_frames = wf.getnframes()
        raw_pcm = wf.readframes(n_frames)

    if sample_width == 2:
        samples = np.frombuffer(raw_pcm, dtype=np.int16).astype(np.float64) / 32768.0
    elif sample_width == 1:
        samples = (np.frombuffer(raw_pcm, dtype=np.uint8).astype(np.float64) - 128.0) / 128.0
    else:
        raise ValueError(f"Unsupported WAV sample width: {sample_width * 8}-bit")

    if n_channels > 1:
        samples = samples.reshape(-1, n_channels).mean(axis=1)

    digital_zero_ratio = float(np.mean(samples == 0.0)) if samples.size > 0 else 0.0

    # STFT spectral power balance between speech band (300-4000 Hz) and upper band (>8000 Hz).
    nperseg = min(512, max(64, samples.size))
    freqs, _, zxx = signal.stft(samples, fs=sample_rate, nperseg=nperseg)
    power = np.abs(zxx) ** 2
    low_band = (freqs >= 300.0) & (freqs <= 4000.0)
    high_band = freqs >= min(8000.0, 0.72 * (sample_rate / 2.0))
    low_energy = float(np.mean(power[low_band])) if np.any(low_band) else 0.0
    high_energy = float(np.mean(power[high_band])) if np.any(high_band) else 0.0
    hf_energy_ratio = high_energy / (low_energy + 1e-12)

    score = 0.10
    signals: list[dict[str, Any]] = []
    if prov["c2pa_declares_ai_generated"]:
        score += 0.70
        signals.append({"signal": "C2PA_AI_MEDIA_DECLARATION", "detail": "Audio container declares trainedAlgorithmicMedia."})
    if prov["ai_software_tag_hit"]:
        score += 0.45
        signals.append({"signal": "AI_SOFTWARE_TAG", "detail": f"Metadata matched {prov['ai_software_tag_hit']!r}."})
    if digital_zero_ratio > 0.12:
        score += 0.25
        signals.append(
            {
                "signal": "DIGITAL_ZERO_SILENCE_FLOOR",
                "value": round(digital_zero_ratio, 4),
                "detail": "Elevated exact-zero sample fraction (common in synthetic TTS pauses vs room noise).",
            }
        )
    if sample_rate >= 24000 and hf_energy_ratio < 1e-5:
        score += 0.25
        signals.append(
            {
                "signal": "VOCODER_HF_CUTOFF_SHELF",
                "value": round(hf_energy_ratio, 8),
                "detail": "Sharp high-frequency spectral drop-off consistent with band-limited neural vocoder upsampling.",
            }
        )
    if prov["secure_enclave_verified"]:
        score = max(0.02, score - 0.35)

    indicator = round(min(1.0, max(0.0, score)), 4)
    return {
        "modality": "audio",
        "provenance": prov,
        "metrics": {
            "sample_rate_hz": sample_rate,
            "duration_seconds": round(samples.size / max(1, sample_rate), 3),
            "digital_zero_ratio": round(digital_zero_ratio, 4),
            "hf_to_speech_energy_ratio": float(f"{hf_energy_ratio:.6e}"),
        },
        "synthetic_probability_indicator": indicator,
        "triage_band": "HIGH" if indicator >= 0.65 else "MEDIUM" if indicator >= 0.35 else "LOW",
        "signals": signals,
        "recommended_local_model": "gemma-4-e4b",
        "analyst_review_required": True,
        "evidential_notice": "Triage indicator only — not standalone courtroom proof.",
    }
