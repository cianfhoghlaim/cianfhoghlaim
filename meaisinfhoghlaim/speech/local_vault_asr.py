"""Strictly local, zero-egress ASR + forced alignment + speaker diarization wrapper.

Designed for ``PRIVATE_VAULT`` audio/video exhibits (``.opus``, ``.mov``, ``.mp4``,
``.m4a``, ``.wav``, ``.mp3``). No external network calls are permitted: any optional
endpoint URL must resolve to a loopback host (``127.0.0.1``, ``localhost``, ``::1``),
and local model libraries are invoked with ``local_files_only=True`` where supported.

Dependency-injected runners (``whisper_runner``, ``aligner_runner``, ``diarizer_runner``)
allow deterministic offline unit testing without multi-GB local model weights. When
optional local packages (``faster_whisper``, ``whisperx``, ``pyannote.audio``) or cached
weights are unavailable, :func:`transcribe_vault_media` degrades gracefully with
``backend_status="offline_deferred"``.
"""

from __future__ import annotations

import hashlib
import importlib.util
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SUPPORTED_AUDIO_VIDEO_EXTS: frozenset[str] = frozenset(
    {".opus", ".mov", ".mp4", ".m4a", ".wav", ".mp3"}
)
VIDEO_EXTS: frozenset[str] = frozenset({".mov", ".mp4"})
LOOPBACK_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})

DEFAULT_MODEL_ID: str = "whisper-large-v3"
DEFAULT_ALIGNER_ID: str = "whisperx"


class ZeroEgressViolationError(RuntimeError):
    """Raised when a local vault ASR call targets a non-loopback endpoint."""


def assert_loopback_endpoint(url: str) -> str:
    """Validate that ``url`` targets only a loopback host.

    Raises :class:`ZeroEgressViolationError` for empty, unparseable, or
    non-loopback endpoint URLs.
    """
    raw = (url or "").strip()
    if not raw:
        raise ZeroEgressViolationError(
            "empty endpoint URL is not permitted for zero-egress local vault ASR"
        )
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    if host not in LOOPBACK_HOSTS:
        raise ZeroEgressViolationError(
            f"endpoint host {host!r} (from {raw!r}) violates zero-egress local vault ASR policy; "
            f"allowed loopback hosts: {sorted(LOOPBACK_HOSTS)}"
        )
    return raw


@dataclass(frozen=True)
class TranscriptSegment:
    """A single timestamped, optionally diarized transcript segment."""

    segment_id: str
    start_ms: int
    end_ms: int
    speaker_label: str | None
    text_content: str
    confidence: float | None = None
    language: str | None = None


@dataclass(frozen=True)
class LocalVaultTranscriptResult:
    """Result returned by :func:`transcribe_vault_media`."""

    source_path: str
    sha256: str
    model_id: str
    aligner_id: str | None
    diarization_enabled: bool
    duration_ms: int
    segments: list[TranscriptSegment] = field(default_factory=list)
    backend_status: str = "offline_deferred"
    is_zero_egress: bool = True


def _compute_file_sha256(path: Path) -> str:
    if not path.is_file():
        return ""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _make_segment_id(source_key: str, index: int, start_ms: int, end_ms: int) -> str:
    raw = f"{source_key}:{index}:{start_ms}:{end_ms}"
    return f"seg_{hashlib.sha256(raw.encode('utf-8')).hexdigest()[:16]}"


def _to_ms(item: Mapping[str, Any], ms_key: str, sec_key: str, default: int = 0) -> int:
    if ms_key in item and item[ms_key] is not None:
        return max(0, int(round(float(item[ms_key]))))
    if sec_key in item and item[sec_key] is not None:
        return max(0, int(round(float(item[sec_key]) * 1000.0)))
    return default


def _normalize_segments(
    raw_items: Iterable[TranscriptSegment | Mapping[str, Any]],
    *,
    source_key: str,
    default_language: str | None = None,
) -> list[TranscriptSegment]:
    normalized: list[TranscriptSegment] = []
    for idx, item in enumerate(raw_items):
        if isinstance(item, TranscriptSegment):
            normalized.append(item)
            continue
        start_ms = _to_ms(item, "start_ms", "start", default=0)
        end_ms = _to_ms(item, "end_ms", "end", default=start_ms)
        if end_ms < start_ms:
            end_ms = start_ms
        text_raw = item.get("text_content", item.get("text", ""))
        text_content = str(text_raw or "").strip()
        speaker_raw = item.get("speaker_label", item.get("speaker"))
        speaker_label = str(speaker_raw).strip() if speaker_raw else None
        conf_raw = item.get("confidence")
        confidence = float(conf_raw) if conf_raw is not None else None
        lang_raw = item.get("language", default_language)
        language = str(lang_raw).strip() if lang_raw else None
        seg_id = str(
            item.get("segment_id") or _make_segment_id(source_key, idx, start_ms, end_ms)
        )
        normalized.append(
            TranscriptSegment(
                segment_id=seg_id,
                start_ms=start_ms,
                end_ms=end_ms,
                speaker_label=speaker_label,
                text_content=text_content,
                confidence=confidence,
                language=language,
            )
        )
    return normalized


def _call_runner(runner: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    """Invoke a dependency-injected runner, tolerating simpler positional signatures."""
    try:
        return runner(*args, **kwargs)
    except TypeError:
        return runner(*args)


def _apply_diarization_turns(
    segments: list[TranscriptSegment],
    turns: Iterable[Mapping[str, Any]],
) -> list[TranscriptSegment]:
    """Attach speaker labels from diarization turns using maximum temporal overlap."""
    parsed_turns: list[tuple[int, int, str]] = []
    for turn in turns:
        label_raw = turn.get("speaker_label", turn.get("speaker"))
        if not label_raw:
            continue
        start_ms = _to_ms(turn, "start_ms", "start", default=0)
        end_ms = _to_ms(turn, "end_ms", "end", default=start_ms)
        parsed_turns.append((start_ms, end_ms, str(label_raw).strip()))

    if not parsed_turns:
        return segments

    labeled: list[TranscriptSegment] = []
    for seg in segments:
        best_label = seg.speaker_label
        best_overlap = 0
        for t_start, t_end, t_label in parsed_turns:
            overlap = min(seg.end_ms, t_end) - max(seg.start_ms, t_start)
            if overlap > best_overlap:
                best_overlap = overlap
                best_label = t_label
        labeled.append(
            TranscriptSegment(
                segment_id=seg.segment_id,
                start_ms=seg.start_ms,
                end_ms=seg.end_ms,
                speaker_label=best_label,
                text_content=seg.text_content,
                confidence=seg.confidence,
                language=seg.language,
            )
        )
    return labeled


def _module_available(module_name: str) -> bool:
    return importlib.util.find_spec(module_name) is not None


def _run_local_faster_whisper(
    media_path: Path,
    *,
    model_id: str,
    source_key: str,
) -> tuple[list[TranscriptSegment], int, str]:
    """Run local-only ``faster_whisper`` if installed and weights are cached."""
    from faster_whisper import WhisperModel  # type: ignore[import-not-found]

    model = WhisperModel(model_id, local_files_only=True)
    raw_segments, info = model.transcribe(str(media_path))
    detected_lang = getattr(info, "language", None)
    duration_sec = getattr(info, "duration", 0.0) or 0.0
    duration_ms = max(0, int(round(float(duration_sec) * 1000.0)))

    items: list[dict[str, Any]] = []
    for seg in raw_segments:
        items.append(
            {
                "start": getattr(seg, "start", 0.0),
                "end": getattr(seg, "end", 0.0),
                "text": getattr(seg, "text", ""),
                "language": detected_lang,
            }
        )
    segments = _normalize_segments(
        items, source_key=source_key, default_language=detected_lang
    )
    if duration_ms == 0 and segments:
        duration_ms = max(seg.end_ms for seg in segments)
    return segments, duration_ms, "ok_local_faster_whisper"


def transcribe_vault_media(
    media_path: str | Path,
    *,
    sha256: str = "",
    model_id: str = DEFAULT_MODEL_ID,
    aligner_id: str | None = DEFAULT_ALIGNER_ID,
    enable_diarization: bool = True,
    endpoint_url: str | None = None,
    whisper_runner: Callable[..., Any] | None = None,
    aligner_runner: Callable[..., Any] | None = None,
    diarizer_runner: Callable[..., Any] | None = None,
) -> LocalVaultTranscriptResult:
    """Transcribe a private-vault audio/video exhibit strictly locally.

    Parameters
    ----------
    media_path:
        Path to a local audio/video exhibit with extension in
        :data:`SUPPORTED_AUDIO_VIDEO_EXTS`.
    sha256:
        Optional pre-computed SHA-256 hex digest of the exhibit. Computed
        automatically if omitted and the file exists on disk.
    model_id:
        Local ASR model identifier (default ``"whisper-large-v3"``).
    aligner_id:
        Optional forced-aligner identifier (default ``"whisperx"``).
    enable_diarization:
        Whether to run speaker diarization when a diarizer runner/backend is available.
    endpoint_url:
        Optional local inference endpoint URL. Rejected via
        :class:`ZeroEgressViolationError` if not on a loopback host.
    whisper_runner, aligner_runner, diarizer_runner:
        Optional dependency-injected callables for offline execution and tests.
    """
    if endpoint_url is not None:
        assert_loopback_endpoint(endpoint_url)

    path = Path(media_path)
    ext = path.suffix.lower()
    if ext not in SUPPORTED_AUDIO_VIDEO_EXTS:
        raise ValueError(
            f"Unsupported media extension {ext!r} for {path.name!r}; "
            f"supported: {sorted(SUPPORTED_AUDIO_VIDEO_EXTS)}"
        )

    resolved_sha256 = sha256 or _compute_file_sha256(path)
    source_key = resolved_sha256 or str(path)

    segments: list[TranscriptSegment] = []
    duration_ms = 0
    backend_status = "offline_deferred"
    default_lang: str | None = None

    if whisper_runner is not None:
        raw_out = _call_runner(whisper_runner, path, model_id=model_id)
        if isinstance(raw_out, LocalVaultTranscriptResult):
            if not raw_out.is_zero_egress:
                raise ZeroEgressViolationError(
                    "injected whisper_runner returned a non-zero-egress result"
                )
            segments = list(raw_out.segments)
            duration_ms = raw_out.duration_ms
            backend_status = raw_out.backend_status
        elif isinstance(raw_out, Mapping):
            raw_duration = raw_out.get("duration_ms")
            if raw_duration is not None:
                duration_ms = max(0, int(round(float(raw_duration))))
            default_lang = raw_out.get("language")
            raw_segments = raw_out.get("segments", [])
            segments = _normalize_segments(
                raw_segments, source_key=source_key, default_language=default_lang
            )
            backend_status = str(raw_out.get("backend_status") or "ok")
        else:
            segments = _normalize_segments(raw_out, source_key=source_key)
            backend_status = "ok"
    elif _module_available("faster_whisper") and path.is_file():
        try:
            segments, duration_ms, backend_status = _run_local_faster_whisper(
                path, model_id=model_id, source_key=source_key
            )
        except Exception:
            return LocalVaultTranscriptResult(
                source_path=str(path),
                sha256=resolved_sha256,
                model_id=model_id,
                aligner_id=aligner_id,
                diarization_enabled=enable_diarization,
                duration_ms=0,
                segments=[],
                backend_status="offline_deferred",
                is_zero_egress=True,
            )
    else:
        return LocalVaultTranscriptResult(
            source_path=str(path),
            sha256=resolved_sha256,
            model_id=model_id,
            aligner_id=aligner_id,
            diarization_enabled=enable_diarization,
            duration_ms=0,
            segments=[],
            backend_status="offline_deferred",
            is_zero_egress=True,
        )

    if aligner_runner is not None and segments:
        aligned_out = _call_runner(
            aligner_runner, path, segments, aligner_id=aligner_id
        )
        if aligned_out is not None:
            segments = _normalize_segments(
                aligned_out, source_key=source_key, default_language=default_lang
            )

    if enable_diarization and diarizer_runner is not None and segments:
        diarized_out = _call_runner(diarizer_runner, path, segments)
        if diarized_out is not None:
            diarized_list = list(diarized_out)
            if diarized_list:
                first = diarized_list[0]
                has_text = (
                    isinstance(first, TranscriptSegment)
                    or (
                        isinstance(first, Mapping)
                        and ("text_content" in first or "text" in first)
                    )
                )
                if has_text:
                    segments = _normalize_segments(
                        diarized_list,
                        source_key=source_key,
                        default_language=default_lang,
                    )
                else:
                    segments = _apply_diarization_turns(segments, diarized_list)

    if duration_ms == 0 and segments:
        duration_ms = max(seg.end_ms for seg in segments)

    return LocalVaultTranscriptResult(
        source_path=str(path),
        sha256=resolved_sha256,
        model_id=model_id,
        aligner_id=aligner_id,
        diarization_enabled=enable_diarization,
        duration_ms=duration_ms,
        segments=segments,
        backend_status=backend_status,
        is_zero_egress=True,
    )


def segments_to_multimodal_spans(
    result: LocalVaultTranscriptResult,
    *,
    artifact_id: str,
    case_id: str,
) -> list[dict[str, Any]]:
    """Convert transcript segments to dicts matching ``ciandlithe_private.case_multimodal_spans``."""
    ext = Path(result.source_path).suffix.lower()
    modality = "video" if ext in VIDEO_EXTS else "audio"
    extraction_backend = (
        f"local_asr:{result.model_id}"
        if result.backend_status != "offline_deferred"
        else "offline_deferred"
    )
    extracted_at_utc = datetime.now(UTC).isoformat()

    spans: list[dict[str, Any]] = []
    for seg in result.segments:
        span_key = f"{artifact_id}:{seg.segment_id}:{seg.start_ms}:{seg.end_ms}"
        span_id = f"span_{hashlib.sha256(span_key.encode('utf-8')).hexdigest()[:16]}"
        spans.append(
            {
                "span_id": span_id,
                "artifact_id": artifact_id,
                "case_id": case_id,
                "sha256": result.sha256,
                "modality": modality,
                "page_number": None,
                "start_ms": seg.start_ms,
                "end_ms": seg.end_ms,
                "speaker_label": seg.speaker_label,
                "bbox_x0": None,
                "bbox_y0": None,
                "bbox_x1": None,
                "bbox_y1": None,
                "text_content": seg.text_content,
                "extraction_backend": extraction_backend,
                "confidence": seg.confidence,
                "is_ocr_required": False,
                "extracted_at_utc": extracted_at_utc,
            }
        )
    return spans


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
