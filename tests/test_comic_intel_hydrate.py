"""tests/test_comic_intel_hydrate.py — Unit & contract tests for the Comic Scholarship, Stack Bridge & Tuatha Media-Intel pipeline."""
from __future__ import annotations

import io
import json
import os
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from PIL import Image

from agents.adk.tools.comic_stack_tools import (
    COMIC_SCHOLARSHIP_TOOLS,
    find_cbl_reading_orders,
    project_comic_capture_to_tuatha,
    query_comic_scholarship_lakehouse,
    queue_wanted_in_issuarr,
)
from cocoindex_flows.media.comic_scholarship_embedding import (
    build_scholarship_embedding_text,
    validate_capture_for_embedding,
)
from dlt_sources.media_comics.schemas import (
    COMIC_CANONICAL_TABLE_NAMES,
    COMIC_PRIMARY_KEYS,
    COMIC_TABLE_SCHEMAS,
    assert_comic_row_description_only,
)
from meaisinfhoghlaim.models.model_registry import MODEL_REGISTRY
from scripts.comic_intel_hydrate import (
    build_lakehouse_rows,
    cluster_captures_into_sessions,
    extract_deterministic_palette,
    persist_to_duckdb_or_dlt,
)


def _make_synthetic_png(colors: list[tuple[int, int, int]]) -> bytes:
    im = Image.new("RGB", (120, 120))
    band_h = max(1, 120 // len(colors))
    for idx, rgb in enumerate(colors):
        for y in range(idx * band_h, min(120, (idx + 1) * band_h)):
            for x in range(120):
                im.putpixel((x, y), rgb)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_model_registry_resolves_comic_scholarship_role() -> None:
    resolved = MODEL_REGISTRY.resolve("ocr_vision", "comic_scholarship")
    assert resolved == "comic-scholarship-vlm"
    entry = MODEL_REGISTRY.get(resolved)
    assert entry is not None
    assert entry.family == "ocr_vision"
    assert entry.available is True


def test_canonical_comic_table_schemas_and_primary_keys() -> None:
    expected_tables = {
        "media_comics_captures",
        "media_comics_series_catalog",
        "media_comics_creator_styles",
        "media_comics_tuatha_descriptors",
    }
    assert set(COMIC_TABLE_SCHEMAS.keys()) == expected_tables
    assert set(COMIC_PRIMARY_KEYS.keys()) == expected_tables
    assert set(COMIC_CANONICAL_TABLE_NAMES.keys()) == expected_tables
    assert COMIC_CANONICAL_TABLE_NAMES["media_comics_captures"] == "cianfhoghlaim.media.comics.captures"


def test_description_only_invariant_rejects_shippable_or_pixel_blobs() -> None:
    valid_row = {"capture_id": "abc123", "provenance_shippable": False}
    assert_comic_row_description_only(valid_row)
    assert validate_capture_for_embedding(valid_row) is True

    with pytest.raises(ValueError, match="description-only invariant"):
        assert_comic_row_description_only({"capture_id": "bad", "provenance_shippable": True})

    with pytest.raises(ValueError, match="forbidden pixel payload"):
        assert_comic_row_description_only(
            {"capture_id": "bad2", "provenance_shippable": False, "image_bytes": b"123"}
        )

    assert validate_capture_for_embedding({"provenance": {"shippable": True}}) is False
    assert validate_capture_for_embedding({"provenance_shippable": False, "raw_png": "abc"}) is False


def test_deterministic_palette_trims_black_letterbox_and_extracts_hex() -> None:
    png_bytes = _make_synthetic_png(
        [(0, 0, 0), (72, 92, 78), (43, 70, 79), (242, 243, 238)]
    )
    pal = extract_deterministic_palette(png_bytes)
    assert len(pal["dominant_hex"]) >= 2
    assert all(hx.startswith("#") and len(hx) == 7 for hx in pal["dominant_hex"])
    assert len(pal["emissive_hex"]) >= 1
    assert "#080808" not in pal["dominant_hex"]


def test_temporal_session_clustering_groups_adjacent_captures(tmp_path: Path) -> None:
    png = _make_synthetic_png([(80, 100, 90), (235, 235, 230)])
    p1 = tmp_path / "IMG_0001.PNG"
    p2 = tmp_path / "IMG_0002.PNG"
    p3 = tmp_path / "IMG_0009.PNG"
    for p in (p1, p2, p3):
        p.write_bytes(png)

    base_ts = 1_610_409_600.0  # 2021-01-12
    os.utime(p1, (base_ts, base_ts))
    os.utime(p2, (base_ts + 180, base_ts + 180))         # +3 min -> same session
    os.utime(p3, (base_ts + 86_400 * 7, base_ts + 86_400 * 7))  # +7 days -> new session

    clustered = cluster_captures_into_sessions([p3, p1, p2])
    assert [c.filename for c in clustered] == ["IMG_0001.PNG", "IMG_0002.PNG", "IMG_0009.PNG"]
    assert clustered[0].reading_session_id == clustered[1].reading_session_id
    assert clustered[2].reading_session_id != clustered[0].reading_session_id


def test_offline_hydration_and_jsonl_persistence_end_to_end(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    captures_dir = tmp_path / "captures"
    comics_dir = tmp_path / "comics"
    cbl_dir = tmp_path / "cbls"
    out_dir = tmp_path / "ingest"
    captures_dir.mkdir()
    comics_dir.mkdir()
    cbl_dir.mkdir()

    # Seed a CBL reading list
    cbl_xml = ET.Element("ReadingList")
    ET.SubElement(cbl_xml, "Name").text = "Moon Knight (2016) Complete Run"
    books = ET.SubElement(cbl_xml, "Books")
    b1 = ET.SubElement(books, "Book", Series="Moon Knight", Number="1", Volume="2016", Year="2016")
    ET.SubElement(b1, "Database", Name="cv", Series="89749")
    (cbl_dir / "Moon_Knight_2016.cbl").write_bytes(ET.tostring(cbl_xml))

    p1 = captures_dir / "IMG_0001.PNG"
    p1.write_bytes(_make_synthetic_png([(72, 92, 78), (43, 70, 79), (242, 243, 238)]))

    clustered = cluster_captures_into_sessions([p1])
    cap_rows, cat_rows, creator_rows, tuatha_rows = build_lakehouse_rows(
        clustered,
        captures_dir=captures_dir,
        comics_dir=comics_dir,
        cbl_dir=cbl_dir,
        offline=True,
    )
    assert len(cap_rows) == 1
    assert cap_rows[0]["provenance_shippable"] is False
    assert len(cat_rows) == 1
    assert len(tuatha_rows) == 1
    assert tuatha_rows[0]["provenance_shippable"] is False

    emb_text = build_scholarship_embedding_text(dict(cap_rows[0]))
    assert "dominant_hex" in emb_text

    res = persist_to_duckdb_or_dlt(
        cap_rows,
        cat_rows,
        creator_rows,
        tuatha_rows,
        dry_run=True,
        out_dir=out_dir,
    )
    assert res["mode"] == "dry-run-jsonl"
    assert res["counts"]["media_comics_captures"] == 1
    written = json.loads((out_dir / "media_comics_captures.jsonl").read_text().splitlines()[0])
    assert written["provenance_shippable"] is False

    # Verify ADK tools query & project against the hydrated JSONL directory
    import agents.adk.tools.comic_stack_tools as tools_mod

    monkeypatch.setattr(tools_mod, "DEFAULT_INGEST_DIR", out_dir)
    monkeypatch.setattr(tools_mod, "DEFAULT_CBL_DIR", cbl_dir)

    q_res = query_comic_scholarship_lakehouse(query="Unattributed")
    assert q_res["count"] == 1

    proj = project_comic_capture_to_tuatha(cap_rows[0]["capture_id"], register_in_media_library=False)
    assert proj["shippable"] is False
    assert proj["capture_id"] == cap_rows[0]["capture_id"]

    cbl_matches = find_cbl_reading_orders("Moon_Knight")
    assert cbl_matches["count"] == 1


def test_adk_comic_scholarship_tools_and_issuarr_guard(monkeypatch: pytest.MonkeyPatch) -> None:
    assert len(COMIC_SCHOLARSHIP_TOOLS) == 7
    monkeypatch.delenv("MYLAR_API_KEY", raising=False)
    queued = queue_wanted_in_issuarr("4050-89749", series_title="Moon Knight")
    assert queued["status"] == "pending_api_key"
    assert queued["comicvine_volume_id"] == "89749"
