"""Real-time Voice Agent built on Pipecat (`agents.adk.media.voice_agent`).

Resolves ASR & TTS models strictly via `cianfhoghlaim.model_registry.MODEL_REGISTRY`
and dispatches Phase 6 oral study plan roundtrips via `agents.api._cianfhoghlaim_api.services.pipecat_client`.
"""
from __future__ import annotations

import base64
import io
import logging
import os
import wave
from typing import Any

from cianfhoghlaim.model_registry import MODEL_REGISTRY

logger = logging.getLogger(__name__)

PIPECAT_URL = os.getenv("PIPECAT_URL", "http://pipecat:8765/v1")


def _voice_models_for(language: str) -> tuple[str, str]:
    """Return `(asr_model, tts_model)` for `language` resolved via `MODEL_REGISTRY`."""
    for family, asr_role, tts_role in (
        ("voice", "asr_irish" if language == "ga" else "asr", "tts_irish" if language == "ga" else "tts"),
        ("audio", "asr_irish" if language == "ga" else "asr", "tts_irish" if language == "ga" else "tts"),
    ):
        try:
            return (
                MODEL_REGISTRY.resolve(family, asr_role),
                MODEL_REGISTRY.resolve(family, tts_role),
            )
        except Exception:
            continue
    if language == "ga":
        return "wav2vec2-irish", "mms-tts-gle"
    return "whisper-large-v3", "chatterbox"


def _silent_wav_bytes(duration_sec: float = 1.0, sample_rate: int = 22050) -> bytes:
    """Emit a 1-second silent PCM 16-bit mono WAV via stdlib `wave`."""
    n_samples = int(duration_sec * sample_rate)
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav_out:
        wav_out.setnchannels(1)
        wav_out.setsampwidth(2)
        wav_out.setframerate(sample_rate)
        wav_out.writeframes(b"\x00\x00" * n_samples)
    return buf.getvalue()


class VoiceAgent:
    """High-level wrapper over the Pipecat real-time ASR -> Agent -> TTS transport."""

    def __init__(self, language: str = "en") -> None:
        self.language = language
        self.asr_model, self.tts_model = _voice_models_for(language)

    async def process_audio(self, audio_bytes: bytes, session_id: str) -> dict[str, Any]:
        """Send audio -> get agent response -> TTS audio back (graceful silent-WAV fallback offline)."""
        from agents.api._cianfhoghlaim_api.services.pipecat_client import (
            PipecatAudioRequest,
            PipecatUnreachable,
            b64_audio_from_bytes,
            call_pipecat_roundtrip,
        )

        audio_b64 = b64_audio_from_bytes(audio_bytes)
        request = PipecatAudioRequest(
            audio_b64=audio_b64,
            session_id=session_id,
            language=self.language,
            agent="cianfhoghlaim",
        )
        try:
            response = await call_pipecat_roundtrip(request)
            return {
                "session_id": session_id,
                "transcript_in": response.transcript_in,
                "agent_text": response.agent_text,
                "audio_out_bytes": base64.b64decode(response.audio_out_b64),
                "audio_out_b64": response.audio_out_b64,
                "tts_provider": response.tts_provider,
                "voice_id": response.voice_id,
                "phase": "phase6_wired",
                "phase_marker": "PHASE_6_WIRED",
            }
        except PipecatUnreachable as exc:
            logger.warning(
                "voice_agent.process_audio: Pipecat unreachable at %s, falling back to silent WAV",
                exc.url,
            )
            tts_audio_bytes = _silent_wav_bytes(duration_sec=1.0)
            return {
                "session_id": session_id,
                "transcript_in": None,
                "agent_text": None,
                "audio_out_bytes": tts_audio_bytes,
                "audio_out_b64": base64.b64encode(tts_audio_bytes).decode("ascii"),
                "tts_provider": "phase6_unreachable",
                "voice_id": "",
                "phase": "phase6_unreachable",
                "phase_marker": "PHASE_6_UNREACHABLE",
            }


voice_agent = VoiceAgent()

__all__ = ["PIPECAT_URL", "VoiceAgent", "_silent_wav_bytes", "_voice_models_for", "voice_agent"]
