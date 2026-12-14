"""Tests for scripts/tuatha_pipeline.py capture -> zero-pixel VLM description flow."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from observability.run_lineage import RunLineageRecorder
from scripts.tuatha_pipeline import (
    CANONICAL_LICENCE,
    compute_dhash64,
    describe_capture_run,
    extract_palette_hex,
    hamming_distance64,
    run_doctor,
)


def test_dhash_and_palette_extraction(tmp_path: Path) -> None:
    img_a = tmp_path / "a.png"
    img_b = tmp_path / "b.png"
    Image.new("RGB", (64, 64), color=(45, 212, 191)).save(img_a)
    Image.new("RGB", (64, 64), color=(45, 212, 191)).save(img_b)

    assert hamming_distance64(compute_dhash64(img_a), compute_dhash64(img_b)) == 0
    palette = extract_palette_hex(img_a)
    assert palette[0] == "#2dd4bf"


def test_describe_capture_run_enforces_zero_pixel_shippable_false(tmp_path: Path) -> None:
    run_dir = tmp_path / "hades_test_run"
    frames_dir = run_dir / "keyframes"
    frames_dir.mkdir(parents=True)
    frame_png = frames_dir / "frame_0000.png"
    Image.new("RGB", (64, 64), color=(245, 158, 11)).save(frame_png)

    manifest = run_dir / "manifest.jsonl"
    manifest.write_text(
        json.dumps(
            {
                "run_id": "hades_test_run",
                "frame_index": 0,
                "media_class": "game",
                "work_slug": "hades",
                "local_path": str(frame_png),
                "sha256": "c" * 64,
            }
        )
        + "\n",
        encoding="utf-8",
    )

    recorder = RunLineageRecorder(
        db_path=tmp_path / "lineage.duckdb",
        enable_remote_telemetry=False,
    )
    rows = describe_capture_run(run_dir=run_dir, dry_run=True, recorder=recorder)
    assert len(rows) == 1
    row = rows[0]
    assert row["provenance"]["shippable"] is False
    assert row["provenance"]["licence"] == CANONICAL_LICENCE
    assert row["provenance"]["zero_pixels_persisted"] is True
    assert "thumb_blob" not in row
    assert "image_bytes" not in row
    assert (run_dir / "descriptors.jsonl").exists()


def test_doctor_returns_structured_status() -> None:
    report = run_doctor()
    assert "services" in report
    assert "unsloth_gemma4_vlm" in report["services"]
    assert report["services"]["unsloth_gemma4_vlm"]["port"] == 8888
    assert report["services"]["langfuse_v4"]["port"] == 3001
    assert report["services"]["mlflow_v3"]["port"] == 5050
