"""Unit tests for Phase 1 multimodal spans, local vault ASR & email HTML backfill.

Strictly isolated: uses `tmp_path` DuckDB and synthetic temporary fixtures only.
Zero `stedding/` access, zero live GPU/HTTP calls required.
"""
from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import pytest
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[3]
CIANDLITHE_ROOT = REPO_ROOT / "sruth" / "ciandlithe"
# Keep REPO_ROOT before CIANDLITHE_ROOT so `dlt_sources.local` and `meaisinfhoghlaim`
# resolve cleanly from the monorepo root.
if str(CIANDLITHE_ROOT) not in sys.path:
    sys.path.insert(0, str(CIANDLITHE_ROOT))
if str(REPO_ROOT) in sys.path:
    sys.path.remove(str(REPO_ROOT))
sys.path.insert(0, str(REPO_ROOT))

from case_studies.multimodal_extractor import (
    MultimodalSpan,
    assert_airgapped_endpoint as _extractor_assert_airgapped,
    detect_scanned_pdf,
    extract_image_multimodal_spans,
    extract_pdf_multimodal_spans,
)
from case_studies.private_case_engine import _init_schema, upsert_multimodal_spans
from dlt_sources.local.email_correspondence import (
    parse_email_date_to_iso,
    parse_html_email_capture,
)
from meaisinfhoghlaim.speech.local_vault_asr import (
    LocalVaultTranscriptResult,
    TranscriptSegment,
    ZeroEgressViolationError as ASRZeroEgressViolationError,
    segments_to_multimodal_spans,
    transcribe_vault_media,
)

VaultZeroEgressViolationError = _extractor_assert_airgapped.__globals__[
    "ZeroEgressViolationError"
]

try:
    import pymupdf as fitz  # type: ignore[import-untyped]
except ImportError:
    try:
        import fitz  # type: ignore[import-untyped]
    except ImportError:
        fitz = None  # type: ignore[assignment]


class TestMultimodalSpansSchemaAndExtractor:
    def test_case_multimodal_spans_ddl_and_upsert_idempotency(
        self, tmp_path: Path
    ) -> None:
        con = duckdb.connect(str(tmp_path / "private_p1.duckdb"))
        try:
            _init_schema(con)

            span = MultimodalSpan(
                span_id="msp_test_001",
                artifact_id="art_001",
                case_id="case_001",
                sha256="a" * 64,
                modality="pdf_text",
                page_number=1,
                start_ms=None,
                end_ms=None,
                speaker_label=None,
                bbox_x0=0.1,
                bbox_y0=0.2,
                bbox_x1=0.9,
                bbox_y1=0.4,
                text_content="Initial synthetic paragraph.",
                extraction_backend="pymupdf_text_layer",
                confidence=1.0,
                is_ocr_required=False,
                extracted_at_utc="2026-12-26T12:00:00+00:00",
            )

            assert upsert_multimodal_spans(con, [span]) == 1
            # Re-upserting the same span_id must be idempotent (INSERT OR REPLACE)
            assert upsert_multimodal_spans(con, [span]) == 1

            count = con.execute(
                "SELECT COUNT(*) FROM ciandlithe_private.case_multimodal_spans"
            ).fetchone()[0]
            assert count == 1

            updated = MultimodalSpan(
                **{**span.to_dict(), "text_content": "Updated synthetic paragraph."}
            )
            upsert_multimodal_spans(con, [updated.to_dict()])
            row = con.execute(
                "SELECT COUNT(*), MAX(text_content) "
                "FROM ciandlithe_private.case_multimodal_spans"
            ).fetchone()
            assert row == (1, "Updated synthetic paragraph.")
        finally:
            con.close()

    @pytest.mark.parametrize(
        "external_url",
        [
            "https://api.openai.com/v1",
            "https://generativelanguage.googleapis.com/v1beta",
        ],
    )
    def test_multimodal_extractor_rejects_external_urls(
        self, tmp_path: Path, external_url: str
    ) -> None:
        png_path = tmp_path / "sample.png"
        Image.new("RGB", (16, 16), color="white").save(png_path)

        with pytest.raises(VaultZeroEgressViolationError):
            extract_image_multimodal_spans(
                png_path,
                "art_img",
                "case_001",
                "b" * 64,
                paddleocr_url=external_url,
            )

        with pytest.raises(VaultZeroEgressViolationError):
            extract_image_multimodal_spans(
                png_path,
                "art_img",
                "case_001",
                "b" * 64,
                gemma4_url=external_url,
            )

        if fitz is not None:
            pdf_path = tmp_path / "sample.pdf"
            doc = fitz.open()
            doc.new_page()
            doc.save(str(pdf_path))
            doc.close()

            with pytest.raises(VaultZeroEgressViolationError):
                extract_pdf_multimodal_spans(
                    pdf_path,
                    "art_pdf",
                    "case_001",
                    "c" * 64,
                    docling_url=external_url,
                )

    @pytest.mark.skipif(fitz is None, reason="PyMuPDF (fitz) is not installed")
    def test_pdf_text_layer_vs_scanned_detection_and_offline_fallback(
        self, tmp_path: Path
    ) -> None:
        # 1. Text-layer PDF
        text_pdf = tmp_path / "text_layer.pdf"
        doc = fitz.open()
        page = doc.new_page()
        page.insert_text(
            (72, 72),
            "Synthetic legal correspondence with plenty of selectable text content.",
        )
        doc.save(str(text_pdf))
        doc.close()

        assert detect_scanned_pdf(text_pdf) is False
        text_spans = extract_pdf_multimodal_spans(
            text_pdf,
            "art_text_pdf",
            "case_001",
            "d" * 64,
            docling_url="http://127.0.0.1:59901",
            paddleocr_url="http://127.0.0.1:59902",
            gemma4_url="http://127.0.0.1:59903/v1",
            timeout_s=0.25,
        )
        assert len(text_spans) >= 1
        assert text_spans[0].extraction_backend == "pymupdf_text_layer"
        assert text_spans[0].is_ocr_required is False
        assert "Synthetic legal correspondence" in text_spans[0].text_content

        # 2. Scanned/image-only PDF -> graceful offline_deferred fallback
        scanned_pdf = tmp_path / "scanned.pdf"
        doc2 = fitz.open()
        doc2.new_page()
        doc2.save(str(scanned_pdf))
        doc2.close()

        assert detect_scanned_pdf(scanned_pdf) is True
        scanned_spans = extract_pdf_multimodal_spans(
            scanned_pdf,
            "art_scanned_pdf",
            "case_001",
            "e" * 64,
            docling_url="http://127.0.0.1:59901",
            paddleocr_url="http://127.0.0.1:59902",
            gemma4_url="http://127.0.0.1:59903/v1",
            timeout_s=0.25,
        )
        assert len(scanned_spans) == 1
        assert scanned_spans[0].extraction_backend == "offline_deferred"
        assert scanned_spans[0].is_ocr_required is True

    def test_synthetic_png_extraction_offline_deferred_fallback(
        self, tmp_path: Path
    ) -> None:
        png_path = tmp_path / "screenshot.png"
        Image.new("RGB", (64, 32), color=(240, 240, 240)).save(png_path)

        spans = extract_image_multimodal_spans(
            png_path,
            "art_png_001",
            "case_001",
            "f" * 64,
            paddleocr_url="http://127.0.0.1:59902",
            gemma4_url="http://127.0.0.1:59903/v1",
            timeout_s=0.25,
        )
        assert len(spans) == 1
        assert spans[0].extraction_backend == "offline_deferred"
        assert spans[0].is_ocr_required is True
        assert spans[0].modality == "image_ocr"


class TestLocalVaultASR:
    def test_transcribe_with_mock_runners_and_span_conversion(
        self, tmp_path: Path
    ) -> None:
        media_path = tmp_path / "call_exhibit.opus"
        media_path.write_bytes(b"synthetic-opus-bytes")

        def mock_whisper(path: Path, *, model_id: str) -> dict:
            return {
                "language": "en",
                "duration_ms": 5000,
                "segments": [
                    {
                        "start_ms": 0,
                        "end_ms": 2400,
                        "text": "Good morning, confirming receipt.",
                        "confidence": 0.94,
                    },
                    {
                        "start_ms": 2500,
                        "end_ms": 5000,
                        "text": "Thank you for confirming.",
                        "confidence": 0.91,
                    },
                ],
            }

        def mock_aligner(
            path: Path, segments: list[TranscriptSegment], *, aligner_id: str | None
        ) -> list[TranscriptSegment]:
            return [
                TranscriptSegment(
                    segment_id=s.segment_id,
                    start_ms=s.start_ms,
                    end_ms=s.end_ms,
                    speaker_label=s.speaker_label,
                    text_content=s.text_content,
                    confidence=s.confidence,
                    language=s.language,
                )
                for s in segments
            ]

        def mock_diarizer(path: Path, segments: list[TranscriptSegment]) -> list[dict]:
            return [
                {"start_ms": 0, "end_ms": 2450, "speaker": "SPEAKER_00"},
                {"start_ms": 2450, "end_ms": 5000, "speaker": "SPEAKER_01"},
            ]

        result = transcribe_vault_media(
            media_path,
            model_id="whisper-large-v3",
            whisper_runner=mock_whisper,
            aligner_runner=mock_aligner,
            diarizer_runner=mock_diarizer,
        )

        assert isinstance(result, LocalVaultTranscriptResult)
        assert result.is_zero_egress is True
        assert result.backend_status == "ok"
        assert result.duration_ms == 5000
        assert len(result.segments) == 2
        assert result.segments[0].speaker_label == "SPEAKER_00"
        assert result.segments[1].speaker_label == "SPEAKER_01"

        spans = segments_to_multimodal_spans(
            result, artifact_id="art_asr_001", case_id="case_001"
        )
        assert len(spans) == 2
        assert spans[0]["modality"] == "audio"
        assert spans[0]["speaker_label"] == "SPEAKER_00"
        assert spans[0]["extraction_backend"] == "local_asr:whisper-large-v3"

        # Verify spans persist cleanly into DuckDB schema
        con = duckdb.connect(str(tmp_path / "asr_spans.duckdb"))
        try:
            _init_schema(con)
            assert upsert_multimodal_spans(con, spans) == 2
            cnt = con.execute(
                "SELECT COUNT(*) FROM ciandlithe_private.case_multimodal_spans"
            ).fetchone()[0]
            assert cnt == 2
        finally:
            con.close()

    def test_rejects_non_loopback_endpoint_url(self, tmp_path: Path) -> None:
        media_path = tmp_path / "note.m4a"
        media_path.write_bytes(b"synthetic-m4a")

        with pytest.raises(ASRZeroEgressViolationError):
            transcribe_vault_media(
                media_path,
                endpoint_url="https://api.openai.com/v1/audio/transcriptions",
            )

    def test_missing_runners_graceful_offline_deferred(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import meaisinfhoghlaim.speech.local_vault_asr as asr_mod

        monkeypatch.setattr(asr_mod, "_module_available", lambda _name: False)
        media_path = tmp_path / "voicemail.wav"
        media_path.write_bytes(b"synthetic-wav")

        result = transcribe_vault_media(media_path)
        assert result.is_zero_egress is True
        assert result.backend_status == "offline_deferred"
        assert result.segments == []


class TestEmailDatesAndHtmlCapture:
    @pytest.mark.parametrize(
        ("raw_date", "expected_prefix"),
        [
            ("14/10/2024", "2024-10-14"),
            ("04/10/2024", "2024-10-04"),  # UK/IE DD/MM/YYYY must not flip
            ("14 October 2024 at 09:30", "2024-10-14T09:30:00"),
            ("Mon, 14 Oct 2024 09:30:12 +0100", "2024-10-14T08:30:12"),
            ("Sent: Monday, 14 October 2024 09:30", "2024-10-14T09:30:00"),
            ("10/14/2024", "2024-10-14"),  # Unambiguous US fallback (>12 in day slot)
        ],
    )
    def test_parse_email_date_to_iso(
        self, raw_date: str, expected_prefix: str
    ) -> None:
        parsed = parse_email_date_to_iso(raw_date)
        assert parsed is not None
        assert parsed.startswith(expected_prefix)

    def test_parse_html_email_capture_strips_noise_splits_turns_and_preserves_body(
        self, tmp_path: Path
    ) -> None:
        long_paragraph = (
            "Detailed synthetic accommodation request paragraph. " * 12
        ).strip()
        html_doc = f"""<!DOCTYPE html>
<html>
<head>
  <title>Synthetic Thread</title>
  <style>.hidden {{ display: none; }} body {{ color: #111; }}</style>
  <script>console.log("tracking-script-must-be-stripped");</script>
</head>
<body>
  <div class="header">
    <p>From: claimant@example.ie<br>
    Sent: 14 October 2024 at 09:30<br>
    To: registry@universityofgalway.ie<br>
    Subject: Re: Reasonable Accommodation Request</p>
  </div>
  <div class="body">
    <p>{long_paragraph}</p>
  </div>
  <hr>
  <div class="quoted">
    <p>From: registry@universityofgalway.ie<br>
    Sent: 13/10/2024 16:45<br>
    To: claimant@example.ie<br>
    Subject: Reasonable Accommodation Request</p>
    <p>We acknowledge receipt of your request under QA611.</p>
  </div>
</body>
</html>"""
        html_path = tmp_path / "thread_capture.html"
        html_path.write_text(html_doc, encoding="utf-8")

        turns = parse_html_email_capture(html_path)
        assert len(turns) == 2

        for turn in turns:
            assert "tracking-script-must-be-stripped" not in turn.full_body_text
            assert "display: none" not in turn.full_body_text
            assert turn.source_format == "html_email_capture"
            assert turn.full_body_chars == len(turn.full_body_text)

        dates = sorted(t.sent_at_iso for t in turns if t.sent_at_iso)
        assert len(dates) == 2
        assert dates[0].startswith("2024-10-13T16:45:00")
        assert dates[1].startswith("2024-10-14T09:30:00")

        longest = max(turns, key=lambda t: len(t.full_body_text))
        assert len(longest.full_body_text) > 500
        assert long_paragraph in longest.full_body_text
