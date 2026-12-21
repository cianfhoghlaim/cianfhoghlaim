"""`baml_src.media` — Backwards-compatible Python bridge to compiled `baml_client` media extractors.

Re-exports the TG4 + Foghlaim broadcast extractors (`baml_src/media/broadcast/tg4_classification.baml`)
and reference-corpus media descriptors (`baml_src/media/descriptors/*.baml`) from the compiled
`baml_client` package so legacy imports (`from baml_src.media import ClassifyTg4Episode`, etc.)
resolve cleanly without importing raw `.baml` files.
"""
from __future__ import annotations

from typing import Any

try:
    from baml_client import b as _async_b
    from baml_client import types as _types
    from baml_client.sync_client import b as _sync_b

    AuditTranscriptQuality = _async_b.AuditTranscriptQuality
    ClassifyTg4Episode = _async_b.ClassifyTg4Episode
    ExtractSpeakerLineup = _async_b.ExtractSpeakerLineup
    ExtractWorksheetAnswers = _async_b.ExtractWorksheetAnswers
    ExtractProseDescriptor = _sync_b.ExtractProseDescriptor
    ExtractOfficialDocumentDescriptor = _sync_b.ExtractOfficialDocumentDescriptor

    Speaker = _types.Speaker
    SpeakerLineup = _types.SpeakerLineup
    SpeakerTurn = _types.SpeakerTurn
    Tg4EpisodeClassification = _types.Tg4EpisodeClassification
    TranscriptQualityAudit = _types.TranscriptQualityAudit
    WorksheetAnswers = _types.WorksheetAnswers
    WorksheetQuestion = _types.WorksheetQuestion
    ProseDescriptor = _types.ProseDescriptor
    OfficialDocumentDescriptor = _types.OfficialDocumentDescriptor
except Exception:
    def _unavailable(*_args: Any, **_kwargs: Any) -> Any:
        raise RuntimeError("baml_client is not generated; run `mise run baml:generate`.")

    AuditTranscriptQuality = _unavailable  # type: ignore[assignment]
    ClassifyTg4Episode = _unavailable  # type: ignore[assignment]
    ExtractSpeakerLineup = _unavailable  # type: ignore[assignment]
    ExtractWorksheetAnswers = _unavailable  # type: ignore[assignment]
    ExtractProseDescriptor = _unavailable  # type: ignore[assignment]
    ExtractOfficialDocumentDescriptor = _unavailable  # type: ignore[assignment]
    Speaker = Any  # type: ignore[assignment,misc]
    SpeakerLineup = Any  # type: ignore[assignment,misc]
    SpeakerTurn = Any  # type: ignore[assignment,misc]
    Tg4EpisodeClassification = Any  # type: ignore[assignment,misc]
    TranscriptQualityAudit = Any  # type: ignore[assignment,misc]
    WorksheetAnswers = Any  # type: ignore[assignment,misc]
    WorksheetQuestion = Any  # type: ignore[assignment,misc]
    ProseDescriptor = Any  # type: ignore[assignment,misc]
    OfficialDocumentDescriptor = Any  # type: ignore[assignment,misc]

__all__ = [
    "AuditTranscriptQuality",
    "ClassifyTg4Episode",
    "ExtractOfficialDocumentDescriptor",
    "ExtractProseDescriptor",
    "ExtractSpeakerLineup",
    "ExtractWorksheetAnswers",
    "OfficialDocumentDescriptor",
    "ProseDescriptor",
    "Speaker",
    "SpeakerLineup",
    "SpeakerTurn",
    "Tg4EpisodeClassification",
    "TranscriptQualityAudit",
    "WorksheetAnswers",
    "WorksheetQuestion",
]
