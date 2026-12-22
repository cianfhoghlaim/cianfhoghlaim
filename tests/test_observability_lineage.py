"""Verification tests for RunLineageRecorder, PlatformTracer, DuckLake time-travel, and real SSIM."""

from __future__ import annotations

import base64
import io
from pathlib import Path

import duckdb
import pytest
from PIL import Image

from dlt_sources.common.destinations.ducklake import (
    ducklake_cianfhoghlaim_at_timestamp,
    ducklake_cianfhoghlaim_at_version,
)
from meaisinfhoghlaim.certificate.rubric import compute_ssim
from observability.platform_tracer import PlatformTracer
from observability.run_lineage import RunLineageRecorder


def test_platform_tracer_span_reraises_exceptions() -> None:
    tracer = PlatformTracer()
    with (
        pytest.raises(RuntimeError, match="boom"),
        tracer.span("unit_test_span", span_type="workflow"),
    ):
        raise RuntimeError("boom")


def test_ducklake_time_travel_helpers_do_not_raise_name_error() -> None:
    sql_ts = ducklake_cianfhoghlaim_at_timestamp("2026-12-14T00:00:00Z")
    assert "AT (TIMESTAMP => '2026-12-14T00:00:00Z')" in sql_ts
    assert "METADATA_SCHEMA 'public'" in sql_ts

    sql_ver = ducklake_cianfhoghlaim_at_version(7)
    assert "AT (VERSION => 7)" in sql_ver
    assert "METADATA_SCHEMA 'public'" in sql_ver


def test_run_lineage_recorder_writes_all_four_observability_tables(tmp_path: Path) -> None:
    db_file = tmp_path / "lineage.duckdb"
    rec = RunLineageRecorder(db_path=db_file, enable_remote_telemetry=False)

    fp_id = rec.record_file_processing(
        pipeline_stage="ocr_ensemble",
        source_path="downloads/lc_chem.pdf",
        source_sha256="a" * 64,
        subject_slug="chemistry",
        model_key="gemma-4-26B-A4B",
        rows_emitted=5,
    )
    mc_id = rec.record_media_capture(
        media_class="game",
        work_slug="hades",
        capture_method="macos_screencapture_dhash",
        frames_captured=12,
        keyframes_kept=4,
        descriptors_emitted=4,
        shippable_enforced=True,
    )
    ag_id = rec.record_asset_generation(
        subject_slug="chemistry",
        language_code="ga",
        asset_key="chem.burette_50ml",
        asset_kind="gltf_apparatus",
        source_syllabus_sha256="b" * 64,
        passed_gate=True,
        vlm_accuracy_score=0.96,
    )
    ev_id = rec.record_evaluation(
        evaluator_kind="cie76_color_anchor",
        target_asset="anam_particles_v1",
        sample_count=10,
        delta_e_pass_rate=0.95,
        composite_score=0.95,
        threshold=0.85,
        passed=True,
        parent_run_id=mc_id,
    )

    with pytest.raises(ValueError, match="shippable_enforced=True"):
        rec.record_media_capture(
            media_class="game",
            work_slug="hades",
            capture_method="test",
            frames_captured=1,
            keyframes_kept=1,
            descriptors_emitted=1,
            shippable_enforced=False,
        )

    conn = duckdb.connect(str(db_file), read_only=True)
    try:
        assert conn.execute("SELECT count(*) FROM observability.file_processing_runs WHERE run_id = ?", [fp_id]).fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM observability.media_capture_runs WHERE run_id = ?", [mc_id]).fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM observability.asset_generation_runs WHERE run_id = ?", [ag_id]).fetchone()[0] == 1
        assert conn.execute("SELECT count(*) FROM observability.evaluation_runs WHERE eval_run_id = ?", [ev_id]).fetchone()[0] == 1
    finally:
        conn.close()


def test_real_pillow_ssim_distinguishes_identical_vs_inverted_images() -> None:
    def _make_b64(color: tuple[int, int, int]) -> str:
        buf = io.BytesIO()
        Image.new("RGB", (64, 64), color=color).save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode("ascii")

    white = _make_b64((240, 240, 240))
    black = _make_b64((15, 15, 15))
    assert compute_ssim(image_b64=white, reference_b64=white) == pytest.approx(1.0, abs=1e-4)
    assert compute_ssim(image_b64=white, reference_b64=black) < 0.25
