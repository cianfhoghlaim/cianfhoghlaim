"""Zero-egress local speech processing utilities for private vault media."""

from meaisinfhoghlaim.speech.local_vault_asr import (
    DEFAULT_ALIGNER_ID,
    DEFAULT_MODEL_ID,
    LOOPBACK_HOSTS,
    SUPPORTED_AUDIO_VIDEO_EXTS,
    VIDEO_EXTS,
    LocalVaultTranscriptResult,
    TranscriptSegment,
    ZeroEgressViolationError,
    assert_loopback_endpoint,
    segments_to_multimodal_spans,
    transcribe_vault_media,
)

__all__ = [
    "DEFAULT_ALIGNER_ID",
    "DEFAULT_MODEL_ID",
    "LOOPBACK_HOSTS",
    "SUPPORTED_AUDIO_VIDEO_EXTS",
    "VIDEO_EXTS",
    "LocalVaultTranscriptResult",
    "TranscriptSegment",
    "ZeroEgressViolationError",
    "assert_loopback_endpoint",
    "segments_to_multimodal_spans",
    "transcribe_vault_media",
]
