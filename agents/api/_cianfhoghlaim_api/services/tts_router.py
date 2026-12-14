"""agents.api._cianfhoghlaim_api.services.tts_router — dialect-aware Celtic TTS dispatch.

Per the 2026-09-01-cianfhoghlaim-nua-end-to-end-showcase-v1 change (Phase 6 oral
study plans) and `epic-09`. Routes TTS requests to the canonical provider per
Celtic dialect / language:

  - dialect == "standard"        -> Chatterbox (English / standard fallback)
  - dialect in ("connacht", "munster", "ulster", "ga")
                                 -> facebook/mms-tts-gle (with ABAIR opt-in)
  - dialect in ("cy", "welsh")   -> facebook/mms-tts-cym (Welsh)
  - dialect in ("gd", "scottish_gaelic")
                                 -> facebook/mms-tts-gla (Scottish Gaelic)
  - dialect == "abair"           -> ABAIR.ie (Trinity College Dublin Irish TTS)

Uses real ``transformers`` ``VitsModel`` + ``AutoTokenizer`` synthesis when
``transformers`` and ``torch`` are installed in the active environment, falling
back gracefully to ``MockTTSService`` (or silent WAV) ONLY when those ML
dependencies are absent or model loading fails.
"""

from __future__ import annotations

import io
import logging
import os
import struct
import urllib.error
import urllib.parse
import urllib.request
import wave
from dataclasses import dataclass
from typing import Any, Literal

logger = logging.getLogger(__name__)


IrishDialect = Literal[
    "standard",
    "connacht",
    "munster",
    "ulster",
    "ga",
    "cy",
    "welsh",
    "gd",
    "scottish_gaelic",
    "abair",
]
TTSProvider = Literal[
    "chatterbox",
    "orpheus-tts-3b-ft",
    "facebook-mms-tts-gle",
    "facebook-mms-tts-cym",
    "facebook-mms-tts-gla",
    "abair",
    "mock_chatterbox",
]

_MMS_MODEL_REPO: dict[str, str] = {
    "facebook-mms-tts-gle": "facebook/mms-tts-gle",
    "facebook-mms-tts-cym": "facebook/mms-tts-cym",
    "facebook-mms-tts-gla": "facebook/mms-tts-gla",
}

_MMS_MODEL_CACHE: dict[str, tuple[Any, Any]] = {}


@dataclass(frozen=True)
class TTSRequest:
    """The canonical TTS request."""

    text: str
    dialect: IrishDialect = "standard"
    voice_id: str = ""


@dataclass(frozen=True)
class TTSResponse:
    """The canonical TTS response."""

    audio_bytes: bytes
    provider: TTSProvider
    voice_id: str
    duration_sec: float


# ─── Waveform encoding helper ────────────────────────────────────────────


def _waveform_to_wav_bytes(samples: Any, sample_rate: int = 16_000) -> bytes:
    """Encode a 1-D float sequence (-1.0..1.0) into 16-bit mono PCM WAV bytes."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        clamped = [max(-1.0, min(1.0, float(s))) for s in samples]
        pcm = struct.pack(f"<{len(clamped)}h", *(int(s * 32767) for s in clamped))
        wf.writeframes(pcm)
    return buf.getvalue()


async def _fallback_mock_audio(request: TTSRequest) -> bytes:
    """Generate mock audio bytes when heavy ML deps are absent."""
    try:
        from agents.api._cianfhoghlaim_api.services.chatterbox import MockTTSService

        mock = MockTTSService()
        return await mock.synthesize(text=f"[{request.dialect}] {request.text}")
    except Exception as inner:  # noqa: BLE001 — torch unavailable
        from agents.adk.voice_agent import _silent_wav_bytes

        logger.debug("tts_router: MockTTSService unavailable: %s", inner)
        return _silent_wav_bytes(duration_sec=1.0)


# ─── Provider implementations ────────────────────────────────────────────


async def _synthesize_with_chatterbox(request: TTSRequest) -> TTSResponse:
    """Use the canonical ChatterboxTTSService (English + Irish standard)."""
    try:
        from agents.api._cianfhoghlaim_api.services.chatterbox import (
            ChatterboxTTSService,
        )
    except ImportError as e:
        raise RuntimeError(f"Chatterbox unavailable: {e}") from e

    service = ChatterboxTTSService()
    audio = await service.synthesize(text=request.text)
    duration = max(len(request.text) * 0.1, 1.0)
    return TTSResponse(
        audio_bytes=audio,
        provider="chatterbox",
        voice_id=request.voice_id,
        duration_sec=duration,
    )


async def _synthesize_with_abair(request: TTSRequest) -> TTSResponse:
    """Synthesize Irish dialect speech via ABAIR.ie HTTP API (Connacht/Munster/Ulster)."""
    abair_url = os.environ.get(
        "ABAIR_TTS_URL",
        "https://api.abair.ie/v3/synthesis",
    )
    voice_map = {
        "connacht": "ga_CO_pmc_nnmnkwii",
        "munster": "ga_MU_nnc_nnmnkwii",
        "ulster": "ga_UL_anb_nnmnkwii",
    }
    voice = request.voice_id or voice_map.get(request.dialect, "ga_CO_pmc_nnmnkwii")
    params = urllib.parse.urlencode(
        {"input": request.text, "voice": voice, "outputType": "WAV"}
    )
    req = urllib.request.Request(
        f"{abair_url}?{params}",
        headers={"Accept": "audio/wav", "User-Agent": "cianfhoghlaim-tts/1.0"},
    )
    try:
        with urllib.request.urlopen(req, timeout=8.0) as resp:  # noqa: S310
            audio_bytes = resp.read()
        if not audio_bytes:
            raise RuntimeError("Empty audio response from ABAIR.ie")
        return TTSResponse(
            audio_bytes=audio_bytes,
            provider="abair",
            voice_id=voice,
            duration_sec=max(len(request.text) * 0.09, 1.0),
        )
    except (urllib.error.URLError, TimeoutError, OSError, RuntimeError) as exc:
        logger.debug("tts_router._synthesize_with_abair failed (%s), falling back to MMS-TTS-GLE", exc)
        return await _synthesize_with_mms(request, provider="facebook-mms-tts-gle")


async def _synthesize_with_mms(
    request: TTSRequest,
    provider: Literal[
        "facebook-mms-tts-gle",
        "facebook-mms-tts-cym",
        "facebook-mms-tts-gla",
    ] = "facebook-mms-tts-gle",
) -> TTSResponse:
    """Synthesize Celtic speech with Facebook MMS VITS (`transformers` + `torch`).

    Supports:
      - ``facebook/mms-tts-gle`` (Irish: Connacht / Munster / Ulster)
      - ``facebook/mms-tts-cym`` (Welsh)
      - ``facebook/mms-tts-gla`` (Scottish Gaelic)

    Falls back gracefully to ``MockTTSService`` ONLY when ``transformers`` /
    ``torch`` are not installed or model loading fails.
    """
    repo_id = _MMS_MODEL_REPO[provider]
    try:
        import torch  # type: ignore[import-not-found]
        from transformers import AutoTokenizer, VitsModel  # type: ignore[import-not-found]
    except ImportError as exc:
        logger.debug(
            "tts_router._synthesize_with_mms(%s): transformers/torch unavailable (%s); using mock fallback",
            repo_id,
            exc,
        )
        audio = await _fallback_mock_audio(request)
        duration = max(len(request.text) * 0.1, 1.0)
        return TTSResponse(
            audio_bytes=audio,
            provider=provider,
            voice_id=request.voice_id or f"{provider.split('-')[-1]}-{request.dialect}",
            duration_sec=duration,
        )

    try:
        if repo_id not in _MMS_MODEL_CACHE:
            model = VitsModel.from_pretrained(repo_id)
            tokenizer = AutoTokenizer.from_pretrained(repo_id)
            _MMS_MODEL_CACHE[repo_id] = (model, tokenizer)
        model, tokenizer = _MMS_MODEL_CACHE[repo_id]

        inputs = tokenizer(request.text, return_tensors="pt")
        with torch.no_grad():
            waveform = model(**inputs).waveform
        samples = waveform.squeeze().cpu().tolist()
        if isinstance(samples, float):
            samples = [samples]
        sample_rate = int(getattr(model.config, "sampling_rate", 16_000))
        audio_bytes = _waveform_to_wav_bytes(samples, sample_rate=sample_rate)
        duration = max(len(samples) / float(sample_rate), 0.1)
        return TTSResponse(
            audio_bytes=audio_bytes,
            provider=provider,
            voice_id=request.voice_id or f"{provider.split('-')[-1]}-{request.dialect}",
            duration_sec=duration,
        )
    except Exception as exc:  # noqa: BLE001
        logger.warning(
            "tts_router._synthesize_with_mms(%s) inference failed (%s); falling back to mock",
            repo_id,
            exc,
        )
        audio = await _fallback_mock_audio(request)
        duration = max(len(request.text) * 0.1, 1.0)
        return TTSResponse(
            audio_bytes=audio,
            provider=provider,
            voice_id=request.voice_id or f"{provider.split('-')[-1]}-{request.dialect}",
            duration_sec=duration,
        )


async def _synthesize_with_mms_tts_gle(request: TTSRequest) -> TTSResponse:
    """Backward-compatible wrapper for Irish ``facebook/mms-tts-gle``."""
    return await _synthesize_with_mms(request, provider="facebook-mms-tts-gle")


# ─── The router ────────────────────────────────────────────────────────────


_PROVIDER_FOR_DIALECT: dict[IrishDialect, TTSProvider] = {
    "standard": "chatterbox",
    "connacht": "facebook-mms-tts-gle",
    "munster": "facebook-mms-tts-gle",
    "ulster": "facebook-mms-tts-gle",
    "ga": "facebook-mms-tts-gle",
    "cy": "facebook-mms-tts-cym",
    "welsh": "facebook-mms-tts-cym",
    "gd": "facebook-mms-tts-gla",
    "scottish_gaelic": "facebook-mms-tts-gla",
    "abair": "abair",
}


async def synthesize_oral_study_segment(
    request: TTSRequest,
) -> TTSResponse:
    """Route the request to the canonical provider per dialect/language.

    Falls back to the mock service when the canonical provider is
    unavailable. Returns the canonical TTSResponse shape so callers
    can consume it end-to-end regardless of provider availability.
    """
    provider = _PROVIDER_FOR_DIALECT.get(request.dialect, "chatterbox")

    if provider == "abair":
        return await _synthesize_with_abair(request)

    if provider == "chatterbox":
        try:
            return await _synthesize_with_chatterbox(request)
        except Exception as exc:  # noqa: BLE001 — provider unavailable
            logger.warning(
                "tts_router.synthesize_oral_study_segment: "
                "chatterbox unavailable (%s), falling back to mock",
                exc,
            )

    if provider in ("facebook-mms-tts-gle", "facebook-mms-tts-cym", "facebook-mms-tts-gla"):
        try:
            return await _synthesize_with_mms(request, provider=provider)
        except Exception as exc:  # noqa: BLE001 — provider unavailable
            logger.warning(
                "tts_router.synthesize_oral_study_segment: "
                "%s unavailable (%s), falling back to mock",
                provider,
                exc,
            )

    # Mock fallback (silent WAV)
    from agents.adk.voice_agent import _silent_wav_bytes

    return TTSResponse(
        audio_bytes=_silent_wav_bytes(duration_sec=1.0),
        provider="mock_chatterbox",
        voice_id=request.voice_id or "mock",
        duration_sec=1.0,
    )


async def synthesize_oral_study_plan_segments(
    segments: list[tuple[int, str]],
    dialect: IrishDialect = "standard",
) -> list[tuple[int, TTSResponse]]:
    """Synthesize audio for each `(week_number, text)` segment."""
    out: list[tuple[int, TTSResponse]] = []
    for week_number, text in segments:
        resp = await synthesize_oral_study_segment(
            TTSRequest(text=text, dialect=dialect),
        )
        out.append((week_number, resp))
    return out


__all__ = [
    "IrishDialect",
    "TTSProvider",
    "TTSRequest",
    "TTSResponse",
    "synthesize_oral_study_segment",
    "synthesize_oral_study_plan_segments",
]
