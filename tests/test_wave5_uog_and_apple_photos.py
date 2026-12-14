"""Offline tests for Wave 5: UoG OSS Browser Discovery & Air-Gapped Apple Photos."""

from __future__ import annotations

import json
import math
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pytest

_REPO_ROOT = str(Path(__file__).resolve().parents[1])
if _REPO_ROOT not in sys.path or sys.path[0] != _REPO_ROOT:
    sys.path.insert(0, _REPO_ROOT)

from cianfhoghlaim.oss_browser import OssBrowserRouter  # noqa: E402
from dlt_sources.british_isles.republic_of_ireland.education.university import (  # noqa: E402
    uog_oss_catalogue_discovery as uog_mod,
)
from dlt_sources.media_personal.apple_photos_airgapped_pipeline import (  # noqa: E402
    ApplePhotoItem,
    CloudEgressViolationError,
    assert_airgapped_endpoint,
    classify_photo_airgapped,
    compute_cross_frame_velocities,
    decode_wkb_point_z,
    encode_wkb_point_z,
    haversine_distance_m,
    stage_to_paperless_queue,
)

# --------------------------------------------------------------------------- #
# 1. UoG OSS Browser Discovery (Mocked httpx, Zero Firecrawl, Archive Join)
# --------------------------------------------------------------------------- #


def test_uog_discovery_module_has_zero_firecrawl_references() -> None:
    source_text = Path(uog_mod.__file__).read_text(encoding="utf-8").lower()
    assert "firecrawl" not in source_text


def test_uog_oss_browser_discovery_with_mocked_httpx(tmp_path: Path) -> None:
    schools_html = """
    <html><head><title>Colleges & Schools</title></head><body>
      <h1>School of Computer Science</h1>
      <h2>School of Mathematical and Statistical Sciences</h2>
      <h2>Scoil na Gaeilge</h2>
      <a href="/science-engineering/school-of-computer-science/">CS</a>
    </body></html>
    """
    modules_html = """
    <html><head><title>UoG Modules</title></head><body>
      <ul>
        <li>CS4423 - Networks</li>
        <li>MP491 - Nonlinear Systems</li>
        <li>GA100 - Cruinneas na Gaeilge</li>
        <li>GA201 - Ceart na Gaeilge 2</li>
        <li>GA81010 - Éisteacht agus Labhairt C1</li>
      </ul>
    </body></html>
    """

    def handler(request: httpx.Request) -> httpx.Response:
        if "colleges-and-schools" in str(request.url):
            return httpx.Response(
                200, text=schools_html, headers={"content-type": "text/html; charset=utf-8"}
            )
        return httpx.Response(
            200, text=modules_html, headers={"content-type": "text/html; charset=utf-8"}
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    router = OssBrowserRouter(
        allow_domains=uog_mod.UOG_ALLOWED_DOMAINS,
        client=client,
    )

    # Create a simulated local leabharlann/ollscoil_na_gaillimhe layout in tmp_path
    archive_root = tmp_path / "ollscoil_na_gaillimhe"
    for rel_file in (
        "mata/networks/lecture01.pdf",
        "mata/non_linear_systems/notes.pdf",
        "irish/g100_cruinneas_na_gaeilge/gramadach.pdf",
        "irish/ga201_ceart_na_gaeilge_2/ceacht1.pdf",
        "irish/ga81010_éisteach_agus_labhairt_c1/c1_notes.pdf",
    ):
        p = archive_root / rel_file
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("stub", encoding="utf-8")

    bundle = uog_mod.discover_uog_catalogue(
        router=router,
        archive_root=archive_root,
        use_offline_fallback=False,
    )

    assert bundle.used_offline_fallback is False
    assert len(bundle.schools) >= 3
    codes = {m.module_code for m in bundle.modules}
    assert codes == {"CS4423", "MP491", "GA100", "GA201", "GA81010"}
    for mod in bundle.modules:
        assert mod.discovery_backend == "httpx"
        assert mod.archive_matched is True
        assert mod.archive_file_count == 1


def test_uog_offline_fixture_fallback_when_network_unavailable(tmp_path: Path) -> None:
    def failing_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("offline", request=request)

    client = httpx.Client(transport=httpx.MockTransport(failing_handler))
    router = OssBrowserRouter(
        allow_domains=uog_mod.UOG_ALLOWED_DOMAINS,
        client=client,
    )
    bundle = uog_mod.discover_uog_catalogue(
        router=router,
        archive_root=tmp_path / "missing_archive",
        use_offline_fallback=True,
    )

    assert bundle.used_offline_fallback is True
    assert {m.module_code for m in bundle.modules} == {
        "CS4423",
        "MP491",
        "GA100",
        "GA201",
        "GA81010",
    }
    assert all(m.archive_matched is False for m in bundle.modules)


# --------------------------------------------------------------------------- #
# 2. Air-Gapped Cloud-Egress Guard, Classifier & Paperless Queue Staging
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "allowed_url",
    [
        "http://127.0.0.1:8888/v1/chat/completions",
        "http://localhost:8888/v1/models",
        "http://paperless-ngx:8000/api/documents/",
        "http://192.168.1.42:8888/v1/chat/completions",
        "http://gemma4.local:8888/v1/chat/completions",
    ],
)
def test_airgapped_guard_allows_local_endpoints(allowed_url: str) -> None:
    assert assert_airgapped_endpoint(allowed_url) == allowed_url


@pytest.mark.parametrize(
    "blocked_url",
    [
        "https://generativelanguage.googleapis.com/v1beta/models",
        "https://api.openai.com/v1/chat/completions",
        "https://api.anthropic.com/v1/messages",
        "https://api.firecrawl.dev/v1/scrape",
        "https://8.8.8.8/v1/chat",
        "https://example.org/upload",
    ],
)
def test_airgapped_guard_blocks_cloud_egress(blocked_url: str) -> None:
    with pytest.raises(CloudEgressViolationError):
        assert_airgapped_endpoint(blocked_url)


def test_classifier_and_paperless_queue_staging(tmp_path: Path) -> None:
    now = datetime(2026, 12, 14, 10, 0, 0, tzinfo=UTC)
    doc_item = ApplePhotoItem(
        photo_id="IMG_DOC_001",
        file_path="/vault/photos/2026/revenue_tax_statement_scan.jpg",
        capture_timestamp=now,
        ocr_text="Revenue Commissioners Tax Statement 2026 — Total Due EUR 0.00",
    )
    veh_item = ApplePhotoItem(
        photo_id="IMG_VEH_001",
        file_path="/vault/photos/2026/galway_road_01.jpg",
        capture_timestamp=now,
        ocr_text="Silver hatchback registration 241-G-4812 on N6",
    )

    # Cloud endpoint must fail even before heuristic/API execution
    with pytest.raises(CloudEgressViolationError):
        classify_photo_airgapped(
            doc_item,
            vision_endpoint="https://generativelanguage.googleapis.com/v1beta/models",
        )

    doc_rec = classify_photo_airgapped(doc_item)
    veh_rec = classify_photo_airgapped(veh_item)

    assert doc_rec.category == "document_scan"
    assert veh_rec.category == "vehicle"
    assert veh_rec.extracted_plate == "241-G-4812"

    # Stage document scan into local Paperless-ngx queue
    staged = stage_to_paperless_queue(doc_rec, queue_dir=tmp_path / "paperless_queue")
    manifest = Path(staged.manifest_path)
    assert manifest.is_file()
    data = json.loads(manifest.read_text(encoding="utf-8"))
    assert data["photo_id"] == "IMG_DOC_001"
    assert "airgapped-tier3" in data["tags"]

    # Non-document items cannot be staged to Paperless-ngx
    with pytest.raises(ValueError, match="Only document_scan"):
        stage_to_paperless_queue(veh_rec, queue_dir=tmp_path / "paperless_queue")


def test_local_gemma4_vision_api_classification_mocked() -> None:
    def local_gemma_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.host == "127.0.0.1"
        assert request.url.port == 8888
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {
                                    "category": "vehicle",
                                    "confidence": 0.97,
                                    "plate": "231-D-9012",
                                }
                            )
                        }
                    }
                ]
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(local_gemma_handler))
    item = ApplePhotoItem(
        photo_id="IMG_V_002",
        file_path="/vault/photos/cam02.jpg",
        capture_timestamp=datetime(2026, 12, 14, 11, 0, 0, tzinfo=UTC),
        latitude=53.2707,
        longitude=-9.0568,
        altitude_m=18.5,
    )
    rec = classify_photo_airgapped(
        item,
        vision_endpoint="http://127.0.0.1:8888/v1/chat/completions",
        include_gps=True,
        http_client=client,
        use_vision_api=True,
    )
    assert rec.category == "vehicle"
    assert rec.extracted_plate == "231-D-9012"
    assert rec.classifier_backend.startswith("gemma4_local:")
    assert rec.wkb_point_z_hex is not None
    lon, lat, alt = decode_wkb_point_z(bytes.fromhex(rec.wkb_point_z_hex))
    assert math.isclose(lon, -9.0568, abs_tol=1e-6)
    assert math.isclose(lat, 53.2707, abs_tol=1e-6)
    assert math.isclose(alt, 18.5, abs_tol=1e-6)


# --------------------------------------------------------------------------- #
# 3. Cross-Frame Haversine GPS Velocity Math & WKB POINT Z Encoder
# --------------------------------------------------------------------------- #


def test_wkb_point_z_roundtrip() -> None:
    wkb = encode_wkb_point_z(-9.0568, 53.2707, 22.4)
    assert len(wkb) == 29
    lon, lat, alt = decode_wkb_point_z(wkb)
    assert math.isclose(lon, -9.0568, abs_tol=1e-9)
    assert math.isclose(lat, 53.2707, abs_tol=1e-9)
    assert math.isclose(alt, 22.4, abs_tol=1e-9)


def test_cross_frame_haversine_velocity_math() -> None:
    # ~1,000 m due north from Galway (53.2707° N -> +0.0089932° lat ≈ 1000 m)
    lat1, lon1 = 53.2707, -9.0568
    lat2, lon2 = 53.2707 + 0.0089932, -9.0568
    dist_m = haversine_distance_m(lat1, lon1, lat2, lon2)
    assert 995.0 <= dist_m <= 1005.0

    t0 = datetime(2026, 12, 14, 12, 0, 0, tzinfo=UTC)
    observations = [
        ApplePhotoItem(
            photo_id="P1",
            file_path="/vault/p1.jpg",
            capture_timestamp=t0,
            latitude=lat1,
            longitude=lon1,
            altitude_m=15.0,
            plate_text="241-G-1234",
        ),
        ApplePhotoItem(
            photo_id="P2",
            file_path="/vault/p2.jpg",
            capture_timestamp=t0 + timedelta(seconds=50),
            latitude=lat2,
            longitude=lon2,
            altitude_m=16.0,
            plate_text="241 G 1234",  # normalized to same plate
        ),
        # Too far in time (>120s) -> must be skipped
        ApplePhotoItem(
            photo_id="P3",
            file_path="/vault/p3.jpg",
            capture_timestamp=t0 + timedelta(seconds=300),
            latitude=lat2 + 0.01,
            longitude=lon2,
            altitude_m=17.0,
            plate_text="241-G-1234",
        ),
        # Too close in space (<50m) -> must be skipped
        ApplePhotoItem(
            photo_id="P4",
            file_path="/vault/p4.jpg",
            capture_timestamp=t0,
            latitude=lat1,
            longitude=lon1,
            plate_text="191-D-5555",
        ),
        ApplePhotoItem(
            photo_id="P5",
            file_path="/vault/p5.jpg",
            capture_timestamp=t0 + timedelta(seconds=10),
            latitude=lat1 + 0.0001,  # ~11m
            longitude=lon1,
            plate_text="191-D-5555",
        ),
    ]

    estimates = compute_cross_frame_velocities(observations)
    assert len(estimates) == 1
    est = estimates[0]
    assert est.plate_text == "241G1234"
    assert est.start_photo_id == "P1"
    assert est.end_photo_id == "P2"
    assert math.isclose(est.delta_t_s, 50.0, abs_tol=1e-6)
    assert 19.9 <= est.velocity_mps <= 20.1
    assert 71.5 <= est.velocity_kmh <= 72.5
    assert est.is_plausible is True

    # Verify embedded WKB POINT Z payloads decode cleanly
    s_lon, s_lat, s_alt = decode_wkb_point_z(bytes.fromhex(est.start_wkb_point_z_hex))
    e_lon, e_lat, e_alt = decode_wkb_point_z(bytes.fromhex(est.end_wkb_point_z_hex))
    assert math.isclose(s_lat, lat1, abs_tol=1e-6)
    assert math.isclose(s_lon, lon1, abs_tol=1e-6)
    assert math.isclose(s_alt, 15.0, abs_tol=1e-6)
    assert math.isclose(e_lat, lat2, abs_tol=1e-6)
    assert math.isclose(e_lon, lon2, abs_tol=1e-6)
    assert math.isclose(e_alt, 16.0, abs_tol=1e-6)
