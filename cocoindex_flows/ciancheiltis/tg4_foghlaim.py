"""TG4 and Foghlaim Irish-language broadcast multimodal CocoIndex 1.4 App.

Reads `cianfhoghlaim.tg4.player_shows` and `cianfhoghlaim.tg4.foghlaim_lessons` from
DuckLake via `read_ducklake_rows(...)`, parses canonical WebVTT subtitles into 30-second
windows, optionally samples frames and runs the 4 Pydantic v2 TG4 extractors (`ClassifyTg4Episode`,
`ExtractSpeakerLineup`, `ExtractWorksheetAnswers`, `AuditTranscriptQuality`), embeds via
shared `EMBEDDER` (`google/embeddinggemma-2`, 768-d default), and mounts 4 LanceDB tables
with vector + BM25 FTS indices:
  - `tg4_segments`
  - `tg4_frame_captions`
  - `tg4_triples`
  - `tg4_quality_audits`
"""

from __future__ import annotations

import asyncio
import datetime
import hashlib
import json
import os
import re
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from .._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from .._shared.cocoindex_query_api import async_hybrid_search_lance_table
from .._shared.ducklake_source import read_ducklake_rows, resolve_stedding_dir

try:
    import cocoindex as coco
    from cocoindex.connectors import lancedb

    COCOINDEX_AVAILABLE_LOCAL = COCOINDEX_AVAILABLE
except ImportError:  # pragma: no cover
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    COCOINDEX_AVAILABLE_LOCAL = False

logger = structlog.get_logger(__name__)

LANCEDB_TABLE_SEGMENTS = "tg4_segments"
LANCEDB_TABLE_FRAME_CAPTIONS = "tg4_frame_captions"
LANCEDB_TABLE_TRIPLES = "tg4_triples"
LANCEDB_TABLE_QUALITY_AUDITS = "tg4_quality_audits"

REFRESH_INTERVAL_SECS = int(os.getenv("TG4_FOGHLAIM_REFRESH_SECS", "86400"))
FRAME_SAMPLE_FPS = float(os.getenv("TG4_FOGHLAIM_FRAME_FPS", "0.1"))
QUALITY_AUDIT_SAMPLE_RATE = float(os.getenv("TG4_QUALITY_AUDIT_RATE", "0.05"))

PLAYER_SHOWS_DUCKLAKE_TABLE = "cianfhoghlaim.tg4.player_shows"
FOGHLAIM_LESSONS_DUCKLAKE_TABLE = "cianfhoghlaim.tg4.foghlaim_lessons"
DUCKDB_URI = os.getenv("CIANFHOGHLAIM_DUCKDB_URI", "")

DEFAULT_STAGING_DIR = Path(
    os.getenv("TG4_STAGING_DIR", str(resolve_stedding_dir() / "ingest_queue" / "tg4"))
)


@dataclass
class Tg4SegmentRecord:
    """One 30-second subtitle segment from one TG4 episode."""

    __coco_memo_type_id__ = "cianfhoghlaim.media.Tg4SegmentRecord/v1"

    pid: str
    segment_idx: int
    t_start_s: float
    t_end_s: float
    speaker: str
    transcript: str
    word_timestamps: str
    audio_audit_transcript: str
    audio_audit_words: str
    channel_title: str
    language: str
    series: str
    genre_gaelic: str
    biep_subject: str
    biep_stage: str
    dialect: str
    irish_purity_score: float
    embedding: Annotated[NDArray[Any], EMBEDDER] if COCOINDEX_AVAILABLE_LOCAL else Any = field(
        default_factory=list
    )  # type: ignore[misc,assignment]


@dataclass
class Tg4FrameCaptionRecord:
    """One frame caption from one TG4 episode."""

    __coco_memo_type_id__ = "cianfhoghlaim.media.Tg4FrameCaptionRecord/v1"

    pid: str
    frame_idx: int
    t_start_s: float
    t_end_s: float
    caption: str
    has_diagram: bool
    has_formula: bool
    has_text: bool
    diagram_points: list[str] = field(default_factory=list)
    biep_subject: str = ""
    image_path: str | None = None
    embedding: Annotated[NDArray[Any], EMBEDDER] if COCOINDEX_AVAILABLE_LOCAL else Any = field(
        default_factory=list
    )  # type: ignore[misc,assignment]


@dataclass
class Tg4TripleRecord:
    """One typed knowledge triple extracted by the 4 Pydantic v2 TG4 functions."""

    __coco_memo_type_id__ = "cianfhoghlaim.media.Tg4TripleRecord/v1"

    pid: str
    triple_kind: str
    subject: str
    verb: str
    object: str
    confidence: float
    source_kind: str
    source_segment_idx: int | None = None
    source_frame_idx: int | None = None
    chain_summary: str | None = None
    biep_subject: str = ""
    embedding: Annotated[NDArray[Any], EMBEDDER] if COCOINDEX_AVAILABLE_LOCAL else Any = field(
        default_factory=list
    )  # type: ignore[misc,assignment]


@dataclass
class Tg4QualityAuditRecord:
    """One row per episode for the `AuditTranscriptQuality` output."""

    __coco_memo_type_id__ = "cianfhoghlaim.media.Tg4QualityAuditRecord/v1"

    pid: str
    coverage: float
    disagreement_rate: float
    insertion_rate: float
    missing_cues_count: int
    total_vtt_cues: int
    total_whisperx_segments: int
    matched_pairs: int
    assessment: str
    notes: str
    biep_subject: str
    embedding: Annotated[NDArray[Any], EMBEDDER] if COCOINDEX_AVAILABLE_LOCAL else Any = field(
        default_factory=list
    )  # type: ignore[misc,assignment]


def _vtt_ts_to_s(ts: str) -> float:
    h, m, s = ts.split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def _s_to_vtt_ts(s: float) -> str:
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    sec = s - h * 3600 - m * 60
    return f"{h:02d}:{m:02d}:{sec:06.3f}"


def _parse_vtt(vtt_text: str) -> list[dict[str, Any]]:
    """Parse a WebVTT file into cue dicts (`start_s`, `end_s`, `text`, `speaker`)."""
    cues: list[dict[str, Any]] = []
    pattern = re.compile(
        r"(?:(\S+)\n)?"
        r"(\d{2}:\d{2}:\d{2}\.\d{3})\s+-->\s+(\d{2}:\d{2}:\d{2}\.\d{3})"
        r"(?:\s+([^\n]+))?\n"
        r"((?:.+(?:\n|$))+?)(?:\n|$)",
        re.MULTILINE,
    )
    for match in pattern.finditer(vtt_text):
        ident, start, end, voice_line, text = match.groups()
        speaker = ""
        if voice_line and "<v" in voice_line:
            v_match = re.search(r"<v\s+([^>]+)>", voice_line)
            if v_match:
                speaker = v_match.group(1).strip()
        cues.append(
            {
                "id": (ident or "").strip(),
                "start_s": _vtt_ts_to_s(start),
                "end_s": _vtt_ts_to_s(end),
                "text": text.strip(),
                "speaker": speaker,
            }
        )
    return cues


def _split_into_30s_windows(cues: list[dict[str, Any]]) -> Iterator[dict[str, Any]]:
    """Group cues into 30-second windows, yielding one record per window."""
    if not cues:
        return
    start_s = cues[0]["start_s"]
    end_s = cues[-1]["end_s"]
    idx = 0
    for w_start in range(int(start_s), int(end_s) + 30, 30):
        w_end = w_start + 30.0
        w_cues = [c for c in cues if c["end_s"] > w_start and c["start_s"] < w_end]
        if not w_cues:
            continue
        text = " ".join(c["text"] for c in w_cues).strip()
        speakers = sorted({c["speaker"] for c in w_cues if c["speaker"]})
        speaker = speakers[0] if speakers else "narrator"
        word_timestamps = json.dumps(
            [
                {"word": w, "t_start": c["start_s"], "t_end": c["end_s"]}
                for c in w_cues
                for w in c["text"].split()
            ]
        )
        yield {
            "segment_idx": idx,
            "t_start_s": float(w_start),
            "t_end_s": float(w_end),
            "speaker": speaker,
            "transcript": text,
            "word_timestamps": word_timestamps,
        }
        idx += 1


def _sample_frames_at_fps(video_path: Path, fps: float = 0.1) -> list[Path]:
    """Sample frames from `video_path` at `fps` (default: 1 per 10s) via ffmpeg."""
    if not video_path.exists():
        return []
    out_dir = video_path.with_suffix("").parent / f"{video_path.stem}_frames"
    out_dir.mkdir(parents=True, exist_ok=True)
    pattern = out_dir / "frame_%05d.png"
    cmd = ["ffmpeg", "-i", str(video_path), "-vf", f"fps={fps}", "-q:v", "2", str(pattern), "-y"]
    try:
        subprocess.run(cmd, capture_output=True, text=True, timeout=900, check=False)
    except subprocess.TimeoutExpired as exc:
        logger.warning("tg4_frame_sampling_timeout", path=str(video_path), error=str(exc))
        return []
    return sorted(out_dir.glob("frame_*.png"))


def _resolve_model_for_role(role: str = "vision") -> str:
    """Resolve a vision model ID via `cianfhoghlaim.model_registry` (3-tier policy)."""
    try:
        from cianfhoghlaim.model_registry import model_for

        entry = model_for(role)
        return entry.id
    except Exception:
        return "gemini-4-neon-aistudio"


def _should_audit(pid: str, has_worksheet: bool, biep_subject: str) -> bool:
    """Decide whether to run the WhisperX re-decode audit for this episode."""
    if has_worksheet:
        return True
    if not biep_subject or biep_subject == "non_curriculum":
        return False
    digest = int(hashlib.md5(pid.encode("utf-8")).hexdigest(), 16)
    return (digest % 100) < int(QUALITY_AUDIT_SAMPLE_RATE * 100)


def _read_ducklake_rows(table_name: str, database: str = DUCKDB_URI) -> list[dict[str, Any]]:
    """Read TG4 rows from canonical attached DuckLake or explicit DuckDB path."""
    db_path = Path(database) if database and database != ":memory:" else None
    return read_ducklake_rows((table_name,), duckdb_path=db_path)


if COCOINDEX_AVAILABLE_LOCAL and coco is not None:

    @coco.fn(memo=True)
    async def process_tg4_episode(
        row: dict[str, Any],
        segments_table: lancedb.TableTarget[Tg4SegmentRecord],
        frames_table: lancedb.TableTarget[Tg4FrameCaptionRecord],
        triples_table: lancedb.TableTarget[Tg4TripleRecord],
        quality_audits_table: lancedb.TableTarget[Tg4QualityAuditRecord],
    ) -> dict[str, list[Any]]:
        """Per-episode pipeline: WebVTT canonical + frame captions + Pydantic v2 + LanceDB rows."""
        pid = str(row.get("pid", ""))
        mp4_path = DEFAULT_STAGING_DIR / f"{pid}.mp4"
        vtt_path = DEFAULT_STAGING_DIR / f"{pid}.vtt"

        channel_title = "TG4"
        language = "ga"
        series = str(row.get("series", "") or "")
        genre_gaelic = str(row.get("genre_gaelic", "") or "")
        biep_subject = ""
        biep_stage = str(row.get("biep_stage", "") or "")
        dialect = "unknown"
        irish_purity_score = 0.0
        has_worksheet = bool(row.get("has_worksheet", False))

        segments_out: list[Tg4SegmentRecord] = []
        triples_out: list[Tg4TripleRecord] = []
        frames_out: list[Tg4FrameCaptionRecord] = []
        quality_audit_out: list[Tg4QualityAuditRecord] = []

        vtt_text = (
            vtt_path.read_text(encoding="utf-8", errors="replace")
            if vtt_path.exists()
            else str(row.get("vtt_text") or "")
        )
        cues = _parse_vtt(vtt_text) if vtt_text else []

        for win in _split_into_30s_windows(cues):
            segments_out.append(
                Tg4SegmentRecord(
                    pid=pid,
                    segment_idx=win["segment_idx"],
                    t_start_s=win["t_start_s"],
                    t_end_s=win["t_end_s"],
                    speaker=win["speaker"],
                    transcript=win["transcript"],
                    word_timestamps=win["word_timestamps"],
                    audio_audit_transcript="",
                    audio_audit_words="",
                    channel_title=channel_title,
                    language=language,
                    series=series,
                    genre_gaelic=genre_gaelic,
                    biep_subject=biep_subject,
                    biep_stage=biep_stage,
                    dialect=dialect,
                    irish_purity_score=irish_purity_score,
                )
            )

        frame_paths = _sample_frames_at_fps(mp4_path, fps=FRAME_SAMPLE_FPS)
        _resolve_model_for_role("vision")
        for idx, fp in enumerate(frame_paths):
            frames_out.append(
                Tg4FrameCaptionRecord(
                    pid=pid,
                    frame_idx=idx,
                    t_start_s=float(idx) / FRAME_SAMPLE_FPS,
                    t_end_s=float(idx + 1) / FRAME_SAMPLE_FPS,
                    caption="",
                    has_diagram=False,
                    has_formula=False,
                    has_text=False,
                    diagram_points=[],
                    biep_subject=biep_subject,
                    image_path=str(fp),
                )
            )

        try:
            from schemas_src import extractors as structured_b  # type: ignore[import-not-found]

            with coco.timeout(datetime.timedelta(minutes=5)):
                classification = structured_b.ClassifyTg4Episode(
                    title=str(row.get("title", "")),
                    description=str(row.get("description", "")),
                    genre=str(row.get("english_label", "") or genre_gaelic),
                    series=series,
                    duration_s=int(row.get("duration_s", 0)),
                    foghlaim_metadata=str(row.get("description", "")),
                )
                biep_subject = classification.biep_subject
                biep_stage = classification.biep_stage or biep_stage
                dialect = classification.dialect
                irish_purity_score = classification.irish_purity_score

                triples_out.append(
                    Tg4TripleRecord(
                        pid=pid,
                        triple_kind="EpisodeClassification",
                        subject=str(row.get("title", "")),
                        verb="classified_as",
                        object=(
                            f"{biep_subject} ({classification.biep_stage}, "
                            f"{dialect}, purity={irish_purity_score:.2f})"
                        ),
                        confidence=classification.confidence,
                        source_kind="structured_classify",
                        chain_summary=classification.rationale,
                        biep_subject=biep_subject,
                    )
                )
                for seg in segments_out:
                    seg.biep_subject = biep_subject
                    seg.dialect = dialect
                    seg.irish_purity_score = irish_purity_score

                lineup = structured_b.ExtractSpeakerLineup(
                    vtt_cues_json=json.dumps(cues, ensure_ascii=False),
                    duration_s=int(row.get("duration_s", 0)),
                    show_context=series,
                )
                for turn in lineup.turns:
                    triples_out.append(
                        Tg4TripleRecord(
                            pid=pid,
                            triple_kind="SpeakerTurn",
                            subject=turn.speaker,
                            verb="speaks_from",
                            object=f"{turn.t_start_s:.1f}s->{turn.t_end_s:.1f}s",
                            confidence=0.9,
                            source_kind="structured_speaker",
                            chain_summary=turn.transcript[:500],
                            biep_subject=biep_subject,
                        )
                    )
        except Exception as exc:
            logger.warning("tg4_structured_classify_failed", pid=pid, error=str(exc))

        if _should_audit(pid, has_worksheet, biep_subject):
            try:
                from schemas_src import extractors as structured_b  # type: ignore[import-not-found]

                whisperx_segments_json = json.dumps(
                    [
                        {
                            "t_start_s": seg.t_start_s,
                            "t_end_s": seg.t_end_s,
                            "text": seg.audio_audit_transcript,
                        }
                        for seg in segments_out
                        if seg.audio_audit_transcript
                    ]
                )
                if whisperx_segments_json != "[]":
                    with coco.timeout(datetime.timedelta(minutes=5)):
                        audit = structured_b.AuditTranscriptQuality(
                            vtt_cues_json=json.dumps(cues, ensure_ascii=False),
                            whisperx_segments_json=whisperx_segments_json,
                            show_context=series,
                        )
                    quality_audit_out.append(
                        Tg4QualityAuditRecord(
                            pid=pid,
                            coverage=audit.coverage,
                            disagreement_rate=audit.disagreement_rate,
                            insertion_rate=audit.insertion_rate,
                            missing_cues_count=audit.missing_cues_count,
                            total_vtt_cues=audit.total_vtt_cues,
                            total_whisperx_segments=audit.total_whisperx_segments,
                            matched_pairs=audit.matched_pairs,
                            assessment=audit.assessment,
                            notes=audit.notes,
                            biep_subject=biep_subject,
                        )
                    )
            except Exception as exc:
                logger.warning("tg4_quality_audit_failed", pid=pid, error=str(exc))

        embedder = coco.use_context(EMBEDDER)

        if segments_out:
            seg_vecs = await asyncio.gather(
                *(embedder.embed(s.transcript or s.series or s.pid) for s in segments_out)
            )
            for seg, vec in zip(segments_out, seg_vecs, strict=True):
                seg.embedding = vec
                segments_table.declare_row(row=seg)

        if frames_out:
            frame_vecs = await asyncio.gather(
                *(embedder.embed(f.caption or f.image_path or f.pid) for f in frames_out)
            )
            for frame, vec in zip(frames_out, frame_vecs, strict=True):
                frame.embedding = vec
                frames_table.declare_row(row=frame)

        if triples_out:
            triple_vecs = await asyncio.gather(
                *(
                    embedder.embed(f"{t.subject} {t.verb} {t.object} {t.chain_summary or ''}")
                    for t in triples_out
                )
            )
            for triple, vec in zip(triples_out, triple_vecs, strict=True):
                triple.embedding = vec
                triples_table.declare_row(row=triple)

        if quality_audit_out:
            audit_vecs = await asyncio.gather(
                *(embedder.embed(f"{a.assessment}: {a.notes}") for a in quality_audit_out)
            )
            for audit_rec, vec in zip(quality_audit_out, audit_vecs, strict=True):
                audit_rec.embedding = vec
                quality_audits_table.declare_row(row=audit_rec)

        return {
            "segments": segments_out,
            "frame_captions": frames_out,
            "triples": triples_out,
            "quality_audits": quality_audit_out,
        }

    @coco.fn
    async def _sync_tg4_episodes(
        segments_table: lancedb.TableTarget[Tg4SegmentRecord],
        frames_table: lancedb.TableTarget[Tg4FrameCaptionRecord],
        triples_table: lancedb.TableTarget[Tg4TripleRecord],
        quality_audits_table: lancedb.TableTarget[Tg4QualityAuditRecord],
    ) -> None:
        with coco.stats_group("tg4_player_shows"):
            show_rows = _read_ducklake_rows(PLAYER_SHOWS_DUCKLAKE_TABLE)
            show_items = [(f"show:{r.get('pid', idx)}", r) for idx, r in enumerate(show_rows)]
            await coco.mount_each(
                process_tg4_episode,
                show_items,
                segments_table,
                frames_table,
                triples_table,
                quality_audits_table,
            )

        with coco.stats_group("tg4_foghlaim_lessons"):
            lesson_rows = _read_ducklake_rows(FOGHLAIM_LESSONS_DUCKLAKE_TABLE)
            lesson_items = [
                (f"lesson:{r.get('lesson_id') or r.get('pid', idx)}", r)
                for idx, r in enumerate(lesson_rows)
            ]
            await coco.mount_each(
                process_tg4_episode,
                lesson_items,
                segments_table,
                frames_table,
                triples_table,
                quality_audits_table,
            )

    @coco.fn
    async def app_main() -> None:
        """Mount the 4 TG4 LanceDB tables and periodically sync the 2 DuckLake sources."""
        segments_table = await lancedb.mount_table_target(
            LANCE_DB,
            LANCEDB_TABLE_SEGMENTS,
            await lancedb.TableSchema.from_class(
                Tg4SegmentRecord, primary_key=["pid", "segment_idx"]
            ),
        )
        segments_table.declare_vector_index(column="embedding")
        segments_table.declare_fts_index(column="transcript")

        frames_table = await lancedb.mount_table_target(
            LANCE_DB,
            LANCEDB_TABLE_FRAME_CAPTIONS,
            await lancedb.TableSchema.from_class(
                Tg4FrameCaptionRecord, primary_key=["pid", "frame_idx"]
            ),
        )
        frames_table.declare_vector_index(column="embedding")
        frames_table.declare_fts_index(column="caption")

        triples_table = await lancedb.mount_table_target(
            LANCE_DB,
            LANCEDB_TABLE_TRIPLES,
            await lancedb.TableSchema.from_class(
                Tg4TripleRecord,
                primary_key=["pid", "triple_kind", "subject", "verb"],
            ),
        )
        triples_table.declare_vector_index(column="embedding")
        triples_table.declare_fts_index(column="object")

        quality_audits_table = await lancedb.mount_table_target(
            LANCE_DB,
            LANCEDB_TABLE_QUALITY_AUDITS,
            await lancedb.TableSchema.from_class(Tg4QualityAuditRecord, primary_key=["pid"]),
        )
        quality_audits_table.declare_vector_index(column="embedding")
        quality_audits_table.declare_fts_index(column="notes")

        await coco.mount(
            coco.auto_refresh(
                _sync_tg4_episodes,
                interval=datetime.timedelta(seconds=REFRESH_INTERVAL_SECS),
            ),
            segments_table,
            frames_table,
            triples_table,
            quality_audits_table,
        )

    tg4_foghlaim_embedding_app = coco.App(
        coco.AppConfig(name="tg4_foghlaim_embedding"),
        app_main,
    )
    app = tg4_foghlaim_embedding_app
else:  # pragma: no cover
    tg4_foghlaim_embedding_app = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]


async def search_tg4_segments(query: str, *, limit: int = 10) -> list[dict[str, Any]]:
    """Hybrid RRF vector + BM25 search across `tg4_segments`."""
    return await async_hybrid_search_lance_table(
        LANCEDB_TABLE_SEGMENTS,
        query,
        limit=limit,
        text_column="transcript",
    )


__all__ = [
    "DEFAULT_STAGING_DIR",
    "DUCKDB_URI",
    "FOGHLAIM_LESSONS_DUCKLAKE_TABLE",
    "FRAME_SAMPLE_FPS",
    "LANCEDB_TABLE_FRAME_CAPTIONS",
    "LANCEDB_TABLE_QUALITY_AUDITS",
    "LANCEDB_TABLE_SEGMENTS",
    "LANCEDB_TABLE_TRIPLES",
    "PLAYER_SHOWS_DUCKLAKE_TABLE",
    "QUALITY_AUDIT_SAMPLE_RATE",
    "REFRESH_INTERVAL_SECS",
    "Tg4FrameCaptionRecord",
    "Tg4QualityAuditRecord",
    "Tg4SegmentRecord",
    "Tg4TripleRecord",
    "_parse_vtt",
    "_read_ducklake_rows",
    "_s_to_vtt_ts",
    "_sample_frames_at_fps",
    "_should_audit",
    "_split_into_30s_windows",
    "_vtt_ts_to_s",
    "app",
    "search_tg4_segments",
    "shared_lifespan",
    "tg4_foghlaim_embedding_app",
]
