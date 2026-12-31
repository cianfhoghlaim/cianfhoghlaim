"""YouTube educational video knowledge-graph CocoIndex 1.4 App (`knowledge_graph.youtube_kg`).

Reads curated video metadata from DuckLake (`cianfhoghlaim.youtube.youtube_videos`),
aligns audio transcripts via WhisperX, samples frames via ffmpeg and captions them
through the 3-tier vision model registry (`cianfhoghlaim.model_registry.model_for("vision")`
-> `gemini-4-neon-aistudio`), extracts typed triples via Pydantic v2 (`ExtractVideoKnowledgeTriple`,
`ExtractConceptChain`), embeds via shared `EMBEDDER` (`google/embeddinggemma-2`, 768-d),
and mounts 3 LanceDB tables with vector + BM25 FTS indices:
  - `video_segments`
  - `video_frame_captions`
  - `video_triples`
"""

from __future__ import annotations

import asyncio
import base64
import os
import subprocess
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path
from typing import Annotated, Any

import structlog
from numpy.typing import NDArray

from ._shared._lifespan import (
    COCOINDEX_AVAILABLE,
    EMBEDDER,
    LANCE_DB,
    shared_lifespan,
)
from ._shared.cocoindex_query_api import async_hybrid_search_lance_table
from ._shared.ducklake_source import read_ducklake_rows

try:
    import cocoindex as coco
    from cocoindex.connectors import lancedb

    COCOINDEX_AVAILABLE_LOCAL = COCOINDEX_AVAILABLE
except ImportError:  # pragma: no cover
    coco = None  # type: ignore[assignment]
    lancedb = None  # type: ignore[assignment]
    COCOINDEX_AVAILABLE_LOCAL = False

logger = structlog.get_logger(__name__)

LANCEDB_TABLE_SEGMENTS = "video_segments"
LANCEDB_TABLE_FRAME_CAPTIONS = "video_frame_captions"
LANCEDB_TABLE_TRIPLES = "video_triples"
REFRESH_INTERVAL_SECS = int(os.getenv("YOUTUBE_KG_REFRESH_SECS", "86400"))
FRAME_SAMPLE_FPS = float(os.getenv("YOUTUBE_KG_FRAME_FPS", "0.1"))
YOUTUBE_VIDEOS_DUCKLAKE_TABLE = "cianfhoghlaim.youtube.youtube_videos"


@dataclass
class VideoSegmentRecord:
    """One 30-second audio transcript segment from one video."""

    __coco_memo_type_id__ = "cianfhoghlaim.knowledge_graph.VideoSegmentRecord/v1"

    video_id: str
    segment_idx: int
    t_start_s: float
    t_end_s: float
    speaker: str
    transcript: str
    word_timestamps: str
    channel_title: str
    language: str
    embedding: Annotated[NDArray[Any], EMBEDDER] if COCOINDEX_AVAILABLE_LOCAL else list[float] = (
        field(default_factory=list)
    )  # type: ignore[misc,assignment]


@dataclass
class VideoFrameCaptionRecord:
    """One frame caption from one video."""

    __coco_memo_type_id__ = "cianfhoghlaim.knowledge_graph.VideoFrameCaptionRecord/v1"

    video_id: str
    frame_idx: int
    t_start_s: float
    t_end_s: float
    caption: str
    has_diagram: bool
    has_formula: bool
    has_code: bool
    diagram_points: list[str] = field(default_factory=list)
    image_path: str | None = None
    embedding: Annotated[NDArray[Any], EMBEDDER] if COCOINDEX_AVAILABLE_LOCAL else list[float] = (
        field(default_factory=list)
    )  # type: ignore[misc,assignment]


@dataclass
class VideoTripleRecord:
    """One typed knowledge triple extracted by Pydantic v2."""

    __coco_memo_type_id__ = "cianfhoghlaim.knowledge_graph.VideoTripleRecord/v1"

    video_id: str
    subject: str
    verb: str
    object: str
    triple_kind: str
    confidence: float
    source_frame_idx: int | None = None
    source_segment_idx: int | None = None
    chain_summary: str | None = None
    embedding: Annotated[NDArray[Any], EMBEDDER] if COCOINDEX_AVAILABLE_LOCAL else list[float] = (
        field(default_factory=list)
    )  # type: ignore[misc,assignment]


def _load_youtube_videos_sync(
    duckdb_path: str,
    table_name: str,
) -> dict[str, dict[str, Any]]:
    """Read YouTube video metadata rows from attached DuckLake or explicit DuckDB path."""
    explicit = Path(duckdb_path) if duckdb_path and Path(duckdb_path).exists() else None
    rows = read_ducklake_rows((table_name, "youtube.youtube_videos"), duckdb_path=explicit)
    items: dict[str, dict[str, Any]] = {}
    for idx, row in enumerate(rows):
        key = str(row.get("video_id") or idx)
        items[key] = row
    return items


def _resolve_vision_model_id() -> str:
    """Resolve the active 3-tier vision model ID (`gemini-4-neon-aistudio` default)."""
    env_override = os.environ.get("CIANFHOGHLAIM_VISION_MODEL")
    if env_override:
        return env_override
    try:
        from cianfhoghlaim.model_registry import model_for

        return model_for("vision").id
    except Exception:
        return "gemini-4-neon-aistudio"


if COCOINDEX_AVAILABLE_LOCAL and coco is not None:

    @coco.fn(memo=True)
    async def process_video(
        row: dict[str, Any],
        segments_table: lancedb.TableTarget[VideoSegmentRecord],
        frames_table: lancedb.TableTarget[VideoFrameCaptionRecord],
        triples_table: lancedb.TableTarget[VideoTripleRecord],
    ) -> None:
        """Per-video pipeline: WhisperX + ffmpeg + Vision captioning + Pydantic v2 -> LanceDB."""
        video_id = str(row.get("video_id", ""))
        mp4_path = Path(os.getenv("YOUTUBE_STAGING_DIR", "/tmp")) / str(
            row.get("file_path", f"{video_id}.mp4")
        )
        if not mp4_path.exists():
            logger.warning(
                "youtube_kg.missing_mp4",
                video_id=video_id,
                expected_path=str(mp4_path),
            )
            return

        with coco.timeout(timedelta(minutes=15)):
            audio_path = await _extract_audio(mp4_path)
            transcript_segments = await _transcribe_with_whisperx(
                audio_path,
                language=row.get("language"),
            )

            frames_dir = mp4_path.parent / f"{video_id}_frames"
            frame_paths = await _sample_frames(mp4_path, frames_dir, fps=FRAME_SAMPLE_FPS)
            frame_caption_records = await _caption_frames(frame_paths, video_id)

            transcript_text = "\n".join(
                f"[{s['t_start_s']:.1f}-{s['t_end_s']:.1f}] {s['transcript']}"
                for s in transcript_segments
            )
            triples_records, chain = await _extract_via_structured(
                video_id=video_id,
                transcript=transcript_text,
                frame_caption_strings=[f.caption for f in frame_caption_records],
            )

            embedder = coco.use_context(EMBEDDER)

            if transcript_segments:
                seg_vecs = await asyncio.gather(
                    *(embedder.embed(s["transcript"]) for s in transcript_segments)
                )
                for idx, (seg, vec) in enumerate(
                    zip(transcript_segments, seg_vecs, strict=True), start=1
                ):
                    segments_table.declare_row(
                        row=VideoSegmentRecord(
                            video_id=video_id,
                            segment_idx=idx,
                            t_start_s=seg["t_start_s"],
                            t_end_s=seg["t_end_s"],
                            speaker=seg.get("speaker", "unknown"),
                            transcript=seg["transcript"],
                            word_timestamps=seg.get("word_timestamps", "[]"),
                            channel_title=str(row.get("channel_title", "")),
                            language=str(seg.get("language") or row.get("language") or "en"),
                            embedding=vec,
                        )
                    )

            if frame_caption_records:
                frame_vecs = await asyncio.gather(
                    *(embedder.embed(f.caption) for f in frame_caption_records)
                )
                for f_rec, vec in zip(frame_caption_records, frame_vecs, strict=True):
                    f_rec.embedding = vec
                    frames_table.declare_row(row=f_rec)

            if triples_records:
                triple_texts = [f"{t.subject} {t.verb} {t.object}" for t in triples_records]
                triple_vecs = await asyncio.gather(*(embedder.embed(text) for text in triple_texts))
                for triple, vec in zip(triples_records, triple_vecs, strict=True):
                    triples_table.declare_row(
                        row=VideoTripleRecord(
                            video_id=video_id,
                            subject=triple.subject,
                            verb=triple.verb,
                            object=triple.object,
                            triple_kind=(
                                triple.triple_kind.value
                                if hasattr(triple.triple_kind, "value")
                                else str(triple.triple_kind)
                            ),
                            confidence=triple.confidence,
                            source_frame_idx=triple.source_frame_idx,
                            source_segment_idx=triple.source_segment_idx,
                            chain_summary=chain.summary if chain else None,
                            embedding=vec,
                        )
                    )

    @coco.fn
    async def _youtube_kg_poll(
        duckdb_path: str,
        table_name: str,
        segments_table: lancedb.TableTarget[VideoSegmentRecord],
        frames_table: lancedb.TableTarget[VideoFrameCaptionRecord],
        triples_table: lancedb.TableTarget[VideoTripleRecord],
    ) -> None:
        videos = await asyncio.to_thread(_load_youtube_videos_sync, duckdb_path, table_name)
        await coco.mount_each(
            process_video,
            videos.items(),
            segments_table,
            frames_table,
            triples_table,
        )

    @coco.fn
    async def _youtube_kg_main(duckdb_path: str, table_name: str) -> None:
        """Mount the 3 YouTube KG LanceDB tables and periodically poll DuckLake."""
        segments_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE_SEGMENTS,
            table_schema=await lancedb.TableSchema.from_class(
                VideoSegmentRecord,
                primary_key=["video_id", "segment_idx"],
            ),
        )
        segments_table.declare_vector_index(column="embedding")
        segments_table.declare_fts_index(column="transcript")

        frames_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE_FRAME_CAPTIONS,
            table_schema=await lancedb.TableSchema.from_class(
                VideoFrameCaptionRecord,
                primary_key=["video_id", "frame_idx"],
            ),
        )
        frames_table.declare_vector_index(column="embedding")
        frames_table.declare_fts_index(column="caption")

        triples_table = await lancedb.mount_table_target(
            LANCE_DB,
            table_name=LANCEDB_TABLE_TRIPLES,
            table_schema=await lancedb.TableSchema.from_class(
                VideoTripleRecord,
                primary_key=["video_id", "subject", "verb", "object"],
            ),
        )
        triples_table.declare_vector_index(column="embedding")
        triples_table.declare_fts_index(column="object")

        refresher = coco.auto_refresh(
            _youtube_kg_poll,
            interval=timedelta(seconds=REFRESH_INTERVAL_SECS),
        )
        await coco.mount(
            refresher,
            duckdb_path,
            table_name,
            segments_table,
            frames_table,
            triples_table,
        )

    youtube_kg_embedding_app = coco.App(
        coco.AppConfig(name="YoutubeKGEmbedding"),
        _youtube_kg_main,
        duckdb_path=os.getenv("YOUTUBE_KG_DUCKDB_PATH", ""),
        table_name=YOUTUBE_VIDEOS_DUCKLAKE_TABLE,
    )
    app = youtube_kg_embedding_app
else:  # pragma: no cover
    youtube_kg_embedding_app = None  # type: ignore[assignment]
    app = None  # type: ignore[assignment]


async def _extract_audio(mp4_path: Path) -> Path:
    audio_path = mp4_path.with_suffix(".audio.m4a")
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp4_path), "-vn", "-c:a", "copy", str(audio_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    return audio_path


async def _transcribe_with_whisperx(
    audio_path: Path,
    language: str | None = None,
) -> list[dict[str, Any]]:
    try:
        from meaisinfhoghlaim.process.transcript_aligner import WhisperXAligner
    except ImportError:
        import whisperx  # type: ignore[import-not-found]

        model = whisperx.load_model("small", device="cpu", compute_type="int8")
        result = model.transcribe(str(audio_path), language=language or "en")
        return [
            {
                "t_start_s": float(seg["start"]),
                "t_end_s": float(seg["end"]),
                "transcript": seg["text"],
                "speaker": "narrator",
                "word_timestamps": "[]",
                "language": language or "en",
            }
            for seg in result.get("segments", [])
        ]

    aligner = WhisperXAligner()
    result = aligner.align(str(audio_path), language=language or "en")
    return [
        {
            "t_start_s": float(seg.start),
            "t_end_s": float(seg.end),
            "transcript": seg.text,
            "speaker": getattr(seg, "speaker", "narrator"),
            "word_timestamps": getattr(seg, "words", "[]"),
            "language": language or "en",
        }
        for seg in result.segments
    ]


async def _sample_frames(
    mp4_path: Path,
    frames_dir: Path,
    fps: float = 0.1,
) -> list[Path]:
    frames_dir.mkdir(parents=True, exist_ok=True)
    pattern = frames_dir / "frame_%05d.png"
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(mp4_path), "-vf", f"fps={fps}", str(pattern)],
        capture_output=True,
        text=True,
        check=True,
    )
    return sorted(frames_dir.glob("frame_*.png"))


async def _caption_frames(
    frame_paths: list[Path],
    video_id: str,
) -> list[VideoFrameCaptionRecord]:
    vision_model_id = _resolve_vision_model_id()
    out: list[VideoFrameCaptionRecord] = []
    for idx, frame_path in enumerate(frame_paths, start=1):
        caption = await _call_vl_model(
            vision_model_id,
            prompt=(
                "Describe what is shown in this frame of an educational "
                "video tutorial. Mention any diagrams, formulas, or code."
            ),
            image_path=frame_path,
        )
        caption_str = caption if isinstance(caption, str) else str(caption)
        has_diagram = await _detect_diagram(caption_str)
        has_formula = await _detect_formula(caption_str)
        has_code = await _detect_code(caption_str)
        diagram_points: list[str] = []
        if has_diagram:
            pts = await _call_vl_model(
                vision_model_id,
                prompt="List every labelled region in this diagram, one per line.",
                image_path=frame_path,
                task="grounding",
            )
            if isinstance(pts, list):
                diagram_points = pts
        out.append(
            VideoFrameCaptionRecord(
                video_id=video_id,
                frame_idx=idx,
                t_start_s=(idx - 1) / FRAME_SAMPLE_FPS,
                t_end_s=idx / FRAME_SAMPLE_FPS,
                caption=caption_str,
                has_diagram=has_diagram,
                has_formula=has_formula,
                has_code=has_code,
                diagram_points=diagram_points,
                image_path=str(frame_path),
                embedding=[],
            )
        )
    return out


async def _extract_via_structured(
    video_id: str,
    transcript: str,
    frame_caption_strings: list[str],
) -> tuple[list[Any], Any]:
    try:
        from schemas_src import extractors as b  # type: ignore[import-not-found]
    except ImportError as exc:
        logger.warning("youtube_kg.structured_client_missing", video_id=video_id, error=str(exc))
        return [], None

    triples = await b.ExtractVideoKnowledgeTriple(
        video_id=video_id,
        transcript=transcript,
        frame_captions=frame_caption_strings,
    )
    chain = await b.ExtractConceptChain(triples=triples, video_id=video_id)
    return triples, chain


async def _call_vl_model(
    model_id: str,
    prompt: str,
    image_path: Path | None = None,
    task: str = "caption",
) -> Any:
    try:
        import litellm  # type: ignore[import-not-found]

        messages: list[dict[str, Any]] = [{"role": "user", "content": prompt}]
        if image_path is not None:
            encoded = base64.b64encode(image_path.read_bytes()).decode("ascii")
            ext = image_path.suffix.lower().lstrip(".") or "png"
            mime = f"image/{'jpeg' if ext == 'jpg' else ext}"
            messages[0]["content"] = [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{encoded}"}},
            ]
        response = await litellm.acompletion(
            model=model_id,
            messages=messages,
            max_tokens=512,
            temperature=0.2,
        )
        text = response.choices[0].message.content or ""
        if task == "grounding":
            return [line.strip("-* ") for line in text.splitlines() if line.strip()]
        return text
    except Exception as exc:
        logger.warning("youtube_kg.vl_model_error", model_id=model_id, error=str(exc))
        return "" if task == "caption" else []


async def _detect_diagram(caption: str) -> bool:
    keywords = {"diagram", "graph", "figure", "whiteboard", "drawing", "chart", "illustration"}
    return any(kw in caption.lower() for kw in keywords)


async def _detect_formula(caption: str) -> bool:
    if "equation" in caption.lower() or "formula" in caption.lower():
        return True
    return "=" in caption and any(c in caption for c in "∑∫∂∇")


async def _detect_code(caption: str) -> bool:
    code_keywords = {"function", "class", "import", "def ", "return", "const ", "var ", "let "}
    return any(kw in caption.lower() for kw in code_keywords)


async def search_youtube_segments(query: str, *, limit: int = 10) -> list[dict[str, Any]]:
    """Hybrid RRF vector + BM25 search across `video_segments`."""
    return await async_hybrid_search_lance_table(
        LANCEDB_TABLE_SEGMENTS,
        query,
        limit=limit,
        text_column="transcript",
    )


__all__ = [
    "FRAME_SAMPLE_FPS",
    "LANCEDB_TABLE_FRAME_CAPTIONS",
    "LANCEDB_TABLE_SEGMENTS",
    "LANCEDB_TABLE_TRIPLES",
    "REFRESH_INTERVAL_SECS",
    "YOUTUBE_VIDEOS_DUCKLAKE_TABLE",
    "VideoFrameCaptionRecord",
    "VideoSegmentRecord",
    "VideoTripleRecord",
    "app",
    "search_youtube_segments",
    "shared_lifespan",
    "youtube_kg_embedding_app",
]
