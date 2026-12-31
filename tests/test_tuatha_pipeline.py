"""Tests for scripts/tuatha_pipeline.py unified multimodal & academic subcommands."""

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
    hydrate_vectors_command,
    ingest_duchas_command,
    ingest_hidden_heritages_command,
    ingest_zotero_command,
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


def test_describe_capture_run_enforces_zero_pixel_shippable_false_for_game_and_animation(
    tmp_path: Path,
) -> None:
    run_dir = tmp_path / "atla_test_run"
    frames_dir = run_dir / "keyframes"
    frames_dir.mkdir(parents=True)
    frame_png = frames_dir / "frame_0000.png"
    Image.new("RGB", (64, 64), color=(245, 158, 11)).save(frame_png)

    manifest = run_dir / "manifest.jsonl"
    manifest.write_text(
        json.dumps(
            {
                "run_id": "atla_test_run",
                "frame_index": 0,
                "media_class": "animation",
                "work_slug": "atla",
                "local_path": str(frame_png),
                "sha256": "c" * 64,
                "stream_timing": {"subtitle_streams": 1, "subtitle_languages": ["eng"]},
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
    assert row["structured_extractor"] == "ExtractAnimationDescriptor"
    assert row["provenance"]["shippable"] is False
    assert row["provenance"]["shippable_art_path"] is None
    assert row["provenance"]["licence"] == CANONICAL_LICENCE
    assert row["provenance"]["zero_pixels_persisted"] is True
    assert "thumb_blob" not in row
    assert "image_bytes" not in row
    assert (run_dir / "descriptors.jsonl").exists()


def test_unified_duchas_hidden_heritages_zotero_and_vectors_commands(tmp_path: Path) -> None:
    duchas_res = ingest_duchas_command(collection="cbes", max_pages=3, use_local_scrapes=True)
    assert duchas_res["pages_ingested"] >= 1
    assert duchas_res["caighdean_normalized"] >= 1

    hh_res = ingest_hidden_heritages_command(
        languages=("ga", "gd"), max_tales=4, use_local_scrapes=True
    )
    assert hh_res["tales_ingested"] >= 2
    assert hh_res["cross_gaelic_atu_alignments"] >= 1

    zot_res = ingest_zotero_command(limit=2)
    assert zot_res["papers_processed"] >= 1

    rec = RunLineageRecorder(db_path=tmp_path / "vec_lineage.duckdb", enable_remote_telemetry=False)
    vec_res = hydrate_vectors_command(dry_run=True, recorder=rec)
    assert len(vec_res["flows_verified"]) >= 7


def test_doctor_returns_structured_status() -> None:
    report = run_doctor()
    assert "services" in report
    assert report["services"]["unsloth_gemma4_vlm"]["port"] == 8888
    assert report["services"]["langfuse_v4"]["port"] == 3001
    assert report["services"]["mlflow_v3"]["port"] == 5050
