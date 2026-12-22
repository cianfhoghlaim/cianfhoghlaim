"""Air-Gapped Incremental Apple Photos Processor (Zero Cloud Egress).

Strictly local Tier-3 processing pipeline for personal Apple Photos exports:
- Enforces **zero cloud egress** via ``assert_airgapped_endpoint()`` — any
  external cloud host (Gemini API, OpenAI, Anthropic, Vertex AI, public IPs)
  raises ``CloudEgressViolationError``.
- Uses local Tier-3 Unsloth Studio Gemma 4 E4B Vision on ``http://127.0.0.1:8888``
  plus local OCR (``docling-serve`` / ``paddleocr``) for document-vs-vehicle
  classification.
- Stages classified document scans into a local Paperless-ngx consumer queue
  directory (idempotent JSON manifest + sidecar metadata).
- Computes cross-frame vehicle velocity estimates from successive GPS sightings
  of the same license plate using the WGS84 Haversine formula and encodes
  3D coordinates as ISO WKB ``POINT Z`` (little-endian, type ``1001``).
"""

from __future__ import annotations

import hashlib
import ipaddress
import itertools
import json
import math
import os
import re
import struct
from collections.abc import Iterator, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

import dlt
import httpx
import structlog
from pydantic import BaseModel, Field

logger = structlog.get_logger(__name__)

DEFAULT_LOCAL_GEMMA4_URL = os.getenv(
    "LOCAL_GEMMA4_VISION_URL", "http://127.0.0.1:8888/v1/chat/completions"
)
DEFAULT_LOCAL_GEMMA4_MODEL = os.getenv(
    "LOCAL_GEMMA4_VISION_MODEL", "unsloth/gemma-4-E4B-it-GGUF"
)
DEFAULT_LOCAL_SYSTEM1_URL = os.getenv(
    "LOCAL_SYSTEM1_URL", "http://127.0.0.1:8892/v1/systemone"
)
DEFAULT_LOCAL_OCR_URL = os.getenv("LOCAL_OCR_URL", "http://127.0.0.1:5001/v1/convert/file")
DEFAULT_PAPERLESS_QUEUE_DIR = Path(
    os.getenv("PAPERLESS_LOCAL_QUEUE_DIR", "stedding/paperless_queue")
)

EARTH_RADIUS_M = 6_371_008.8
ISO_WKB_POINT_Z_TYPE = 1001  # ISO/OGC SQL/MM WKB type code for Point Z

PhotoCategory = Literal["document_scan", "vehicle", "personal_other"]

# Explicit denylist of well-known cloud AI/API suffixes (belt-and-suspenders
# on top of the strict local-only allowlist).
_CLOUD_HOST_DENY_SUFFIXES: tuple[str, ...] = (
    "googleapis.com",
    "openai.com",
    "anthropic.com",
    "firecrawl.dev",
    "huggingface.co",
    "amazonaws.com",
    "azure.com",
    "cloudflare.com",
)

_DOCUMENT_KEYWORDS = (
    "invoice",
    "receipt",
    "statement",
    "certificate",
    "transcript",
    "letter",
    "scan",
    "form",
    "revenue",
    "tax",
    "contract",
)
_VEHICLE_KEYWORDS = (
    "plate",
    "vehicle",
    "car",
    "van",
    "truck",
    "registration",
    "motorway",
    "dashcam",
)
# Matches common Irish/UK license plate shapes (e.g. 241-G-1234, 191-D-44210, AB12 CDE).
_PLATE_PATTERN = re.compile(
    r"\b(\d{2,3}[-\s]?[A-Z]{1,2}[-\s]?\d{1,6}|[A-Z]{2}\d{2}\s?[A-Z]{3})\b"
)


class CloudEgressViolationError(PermissionError):
    """Raised when an air-gapped pipeline attempts to contact a non-local host."""


def assert_airgapped_endpoint(url: str) -> str:
    """Assert that ``url`` targets strictly local/private infrastructure.

    Permits only:
    - Loopback hosts (``localhost``, ``127.0.0.1``, ``::1``)
    - Private RFC1918 / RFC4193 IP addresses (``10/8``, ``172.16/12``, ``192.168/16``)
    - Single-label Docker/compose service names (e.g. ``paperless-ngx``, ``paddleocr``)
      or ``.local`` / ``.internal`` suffixes.

    Raises ``CloudEgressViolationError`` for any public domain or public IP.
    """
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise CloudEgressViolationError(
            f"Unsupported scheme {parsed.scheme!r} for air-gapped endpoint {url!r}"
        )
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise CloudEgressViolationError(f"Missing hostname in endpoint {url!r}")

    if any(host == suffix or host.endswith(f".{suffix}") for suffix in _CLOUD_HOST_DENY_SUFFIXES):
        raise CloudEgressViolationError(
            f"Cloud egress blocked for air-gapped Apple Photos pipeline: {host!r}"
        )

    if host in {"localhost", "127.0.0.1", "::1"}:
        return url

    try:
        ip = ipaddress.ip_address(host)
        if ip.is_loopback or ip.is_private:
            return url
        raise CloudEgressViolationError(
            f"Public IP egress blocked for air-gapped pipeline: {host!r}"
        )
    except ValueError:
        pass

    # Allow single-label Docker service hostnames (no dot) or .local / .internal
    if "." not in host or host.endswith((".local", ".internal")):
        return url

    raise CloudEgressViolationError(
        f"External host egress blocked for air-gapped Apple Photos pipeline: {host!r}"
    )


class ApplePhotoItem(BaseModel):
    """Input metadata row for an exported Apple Photos item."""

    photo_id: str
    file_path: str
    capture_timestamp: datetime
    file_hash: str = ""
    ocr_text: str = ""
    latitude: float | None = None
    longitude: float | None = None
    altitude_m: float = 0.0
    width: int = 0
    height: int = 0
    camera_model: str = ""
    plate_text: str = ""


class ClassifiedPhotoRecord(BaseModel):
    """Output of the air-gapped document-vs-vehicle classifier."""

    photo_id: str
    file_path: str
    capture_timestamp: datetime
    category: PhotoCategory
    confidence: float = Field(ge=0.0, le=1.0)
    classifier_backend: str = "local_heuristic"
    extracted_plate: str = ""
    ocr_excerpt: str = ""
    wkb_point_z_hex: str | None = None


class PaperlessQueuedDocument(BaseModel):
    """Staged Paperless-ngx queue entry (local filesystem only)."""

    queue_id: str
    photo_id: str
    source_path: str
    manifest_path: str
    staged_at: str
    tags: list[str]
    ocr_excerpt: str = ""


class CrossFrameVelocityEstimate(BaseModel):
    """Cross-frame vehicle velocity estimate derived from two GPS sightings."""

    plate_text: str
    start_photo_id: str
    end_photo_id: str
    start_timestamp: datetime
    end_timestamp: datetime
    distance_m: float
    delta_t_s: float
    velocity_mps: float
    velocity_kmh: float
    is_plausible: bool = True
    start_wkb_point_z_hex: str
    end_wkb_point_z_hex: str


def haversine_distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in metres between two WGS84 coordinates."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return EARTH_RADIUS_M * c


def encode_wkb_point_z(lon: float, lat: float, alt: float = 0.0) -> bytes:
    """Encode ``(lon, lat, alt)`` as little-endian ISO WKB ``POINT Z`` (29 bytes)."""
    return struct.pack("<BI3d", 1, ISO_WKB_POINT_Z_TYPE, float(lon), float(lat), float(alt))


def decode_wkb_point_z(wkb: bytes) -> tuple[float, float, float]:
    """Decode a 29-byte ISO WKB ``POINT Z`` payload back into ``(lon, lat, alt)``."""
    if len(wkb) != 29:
        raise ValueError(f"Expected 29-byte WKB POINT Z, got {len(wkb)} bytes")
    byte_order, geom_type, lon, lat, alt = struct.unpack("<BI3d", wkb)
    if byte_order != 1 or geom_type != ISO_WKB_POINT_Z_TYPE:
        raise ValueError(
            f"Unsupported WKB header: byte_order={byte_order}, geom_type={geom_type}"
        )
    return lon, lat, alt


def _normalize_plate(raw: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", raw.upper())


def _extract_plate_from_text(text: str) -> str:
    match = _PLATE_PATTERN.search(text.upper())
    return match.group(1).strip() if match else ""


def classify_photo_airgapped(
    item: ApplePhotoItem,
    *,
    vision_endpoint: str = DEFAULT_LOCAL_GEMMA4_URL,
    model_name: str = DEFAULT_LOCAL_GEMMA4_MODEL,
    include_gps: bool = False,
    http_client: httpx.Client | None = None,
    use_vision_api: bool = False,
    system1_precheck: Any = None,
    system1_endpoint: str = DEFAULT_LOCAL_SYSTEM1_URL,
) -> ClassifiedPhotoRecord:
    """Classify an Apple Photo into ``document_scan``, ``vehicle``, or ``personal_other``.

    Always validates ``vision_endpoint`` (and ``system1_endpoint``) with
    ``assert_airgapped_endpoint`` before any request can be made.
    """
    assert_airgapped_endpoint(vision_endpoint)
    assert_airgapped_endpoint(system1_endpoint)

    wkb_hex: str | None = None
    if include_gps and item.latitude is not None and item.longitude is not None:
        wkb_hex = encode_wkb_point_z(item.longitude, item.latitude, item.altitude_m).hex()

    if system1_precheck is not None:
        s1 = system1_precheck(
            item,
            endpoint=system1_endpoint,
            trust_env=False,
        )
        if isinstance(s1, dict) and s1.get("skip_vision"):
            s1_cat: PhotoCategory = s1.get("category", "personal_other")
            return ClassifiedPhotoRecord(
                photo_id=item.photo_id,
                file_path=item.file_path,
                capture_timestamp=item.capture_timestamp,
                category=s1_cat,
                confidence=float(s1.get("confidence", 0.9)),
                classifier_backend="local_system1_zone_b",
                extracted_plate=str(s1.get("plate") or item.plate_text or ""),
                ocr_excerpt=item.ocr_text[:240],
                wkb_point_z_hex=wkb_hex,
            )

    if use_vision_api:
        client = http_client or httpx.Client(timeout=15.0)
        own = http_client is None
        try:
            payload = {
                "model": model_name,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Classify the photo as JSON with keys: category "
                            "(document_scan|vehicle|personal_other), confidence (0..1), plate."
                        ),
                    },
                    {
                        "role": "user",
                        "content": f"path={item.file_path} ocr={item.ocr_text[:400]}",
                    },
                ],
                "temperature": 0.0,
            }
            resp = client.post(vision_endpoint, json=payload)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            cat: PhotoCategory = parsed.get("category", "personal_other")
            return ClassifiedPhotoRecord(
                photo_id=item.photo_id,
                file_path=item.file_path,
                capture_timestamp=item.capture_timestamp,
                category=cat,
                confidence=float(parsed.get("confidence", 0.9)),
                classifier_backend=f"gemma4_local:{model_name}",
                extracted_plate=str(parsed.get("plate") or item.plate_text or ""),
                ocr_excerpt=item.ocr_text[:240],
                wkb_point_z_hex=wkb_hex,
            )
        except Exception as exc:
            logger.warning(
                "apple_photos_airgapped.vision_fallback",
                photo_id=item.photo_id,
                error=str(exc),
            )
        finally:
            if own:
                client.close()

    # Deterministic local heuristic classifier (zero network)
    combined = f"{Path(item.file_path).name} {item.ocr_text}".lower()
    plate = item.plate_text.strip() or _extract_plate_from_text(item.ocr_text)

    if plate or any(kw in combined for kw in _VEHICLE_KEYWORDS):
        return ClassifiedPhotoRecord(
            photo_id=item.photo_id,
            file_path=item.file_path,
            capture_timestamp=item.capture_timestamp,
            category="vehicle",
            confidence=0.92 if plate else 0.78,
            classifier_backend="local_heuristic",
            extracted_plate=plate,
            ocr_excerpt=item.ocr_text[:240],
            wkb_point_z_hex=wkb_hex,
        )

    if any(kw in combined for kw in _DOCUMENT_KEYWORDS) or len(item.ocr_text.strip()) >= 80:
        return ClassifiedPhotoRecord(
            photo_id=item.photo_id,
            file_path=item.file_path,
            capture_timestamp=item.capture_timestamp,
            category="document_scan",
            confidence=0.88,
            classifier_backend="local_heuristic",
            extracted_plate="",
            ocr_excerpt=item.ocr_text[:240],
            wkb_point_z_hex=wkb_hex,
        )

    return ClassifiedPhotoRecord(
        photo_id=item.photo_id,
        file_path=item.file_path,
        capture_timestamp=item.capture_timestamp,
        category="personal_other",
        confidence=0.75,
        classifier_backend="local_heuristic",
        extracted_plate="",
        ocr_excerpt=item.ocr_text[:240],
        wkb_point_z_hex=wkb_hex,
    )


def stage_to_paperless_queue(
    record: ClassifiedPhotoRecord,
    queue_dir: Path = DEFAULT_PAPERLESS_QUEUE_DIR,
    *,
    paperless_url: str = "http://paperless-ngx:8000",
) -> PaperlessQueuedDocument:
    """Stage a ``document_scan`` record into a local Paperless-ngx consumer queue."""
    assert_airgapped_endpoint(paperless_url)
    if record.category != "document_scan":
        raise ValueError(
            f"Only document_scan records can be staged to Paperless-ngx (got {record.category!r})"
        )

    queue_dir = Path(queue_dir)
    queue_dir.mkdir(parents=True, exist_ok=True)
    queue_id = hashlib.sha256(
        f"{record.photo_id}:{record.file_path}".encode()
    ).hexdigest()[:16]
    staged_at = datetime.now(UTC).isoformat()
    tags = ["apple-photos", "airgapped-tier3", "document-scan"]
    manifest_path = queue_dir / f"{queue_id}.paperless.json"

    payload = {
        "queue_id": queue_id,
        "photo_id": record.photo_id,
        "source_path": record.file_path,
        "paperless_url": paperless_url,
        "staged_at": staged_at,
        "tags": tags,
        "ocr_excerpt": record.ocr_excerpt,
    }
    manifest_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return PaperlessQueuedDocument(
        queue_id=queue_id,
        photo_id=record.photo_id,
        source_path=record.file_path,
        manifest_path=str(manifest_path),
        staged_at=staged_at,
        tags=tags,
        ocr_excerpt=record.ocr_excerpt,
    )


def compute_cross_frame_velocities(
    observations: Sequence[ApplePhotoItem],
    *,
    min_gps_m: float = 50.0,
    max_time_s: float = 120.0,
    max_plausible_mps: float = 85.0,
) -> list[CrossFrameVelocityEstimate]:
    """Compute cross-frame Haversine GPS velocities for repeated vehicle plates."""
    by_plate: dict[str, list[ApplePhotoItem]] = {}
    for obs in observations:
        if obs.latitude is None or obs.longitude is None:
            continue
        raw_plate = obs.plate_text.strip() or _extract_plate_from_text(obs.ocr_text)
        norm = _normalize_plate(raw_plate)
        if not norm:
            continue
        by_plate.setdefault(norm, []).append(obs)

    estimates: list[CrossFrameVelocityEstimate] = []
    for norm_plate, group in sorted(by_plate.items()):
        ordered = sorted(group, key=lambda o: o.capture_timestamp)
        for prev, curr in itertools.pairwise(ordered):
            assert prev.latitude is not None and prev.longitude is not None
            assert curr.latitude is not None and curr.longitude is not None
            delta_t = (curr.capture_timestamp - prev.capture_timestamp).total_seconds()
            if delta_t <= 0 or delta_t > max_time_s:
                continue
            dist_m = haversine_distance_m(
                prev.latitude, prev.longitude, curr.latitude, curr.longitude
            )
            if dist_m < min_gps_m:
                continue
            vel_mps = dist_m / delta_t
            estimates.append(
                CrossFrameVelocityEstimate(
                    plate_text=norm_plate,
                    start_photo_id=prev.photo_id,
                    end_photo_id=curr.photo_id,
                    start_timestamp=prev.capture_timestamp,
                    end_timestamp=curr.capture_timestamp,
                    distance_m=round(dist_m, 3),
                    delta_t_s=round(delta_t, 3),
                    velocity_mps=round(vel_mps, 3),
                    velocity_kmh=round(vel_mps * 3.6, 3),
                    is_plausible=vel_mps <= max_plausible_mps,
                    start_wkb_point_z_hex=encode_wkb_point_z(
                        prev.longitude, prev.latitude, prev.altitude_m
                    ).hex(),
                    end_wkb_point_z_hex=encode_wkb_point_z(
                        curr.longitude, curr.latitude, curr.altitude_m
                    ).hex(),
                )
            )
    return estimates


@dlt.source(name="apple_photos_airgapped")
def apple_photos_airgapped_source(
    items: Sequence[ApplePhotoItem],
    *,
    vision_endpoint: str = DEFAULT_LOCAL_GEMMA4_URL,
    paperless_queue_dir: Path = DEFAULT_PAPERLESS_QUEUE_DIR,
    include_gps: bool = False,
) -> list[Any]:
    """Incremental air-gapped DLT source for Apple Photos classification & routing."""
    assert_airgapped_endpoint(vision_endpoint)

    classified: list[ClassifiedPhotoRecord] = [
        classify_photo_airgapped(
            item,
            vision_endpoint=vision_endpoint,
            include_gps=include_gps,
            use_vision_api=False,
        )
        for item in items
    ]

    incremental_cursor = dlt.sources.incremental(
        "capture_timestamp", initial_value="1970-01-01T00:00:00+00:00"
    )

    @dlt.resource(
        name="photos_classified",
        write_disposition="merge",
        primary_key="photo_id",
    )
    def photos_classified(
        capture_timestamp: dlt.sources.incremental[str] = incremental_cursor,
    ) -> Iterator[dict[str, Any]]:
        _ = capture_timestamp
        for rec in classified:
            row = rec.model_dump()
            row["capture_timestamp"] = rec.capture_timestamp.isoformat()
            yield row

    @dlt.resource(
        name="paperless_staged_queue",
        write_disposition="merge",
        primary_key="queue_id",
    )
    def paperless_staged_queue() -> Iterator[dict[str, Any]]:
        for rec in classified:
            if rec.category == "document_scan":
                staged = stage_to_paperless_queue(rec, queue_dir=paperless_queue_dir)
                yield staged.model_dump()

    @dlt.resource(
        name="vehicle_velocity_estimates",
        write_disposition="merge",
        primary_key=["plate_text", "start_photo_id", "end_photo_id"],
    )
    def vehicle_velocity_estimates() -> Iterator[dict[str, Any]]:
        if not include_gps:
            return
        for est in compute_cross_frame_velocities(items):
            row = est.model_dump()
            row["start_timestamp"] = est.start_timestamp.isoformat()
            row["end_timestamp"] = est.end_timestamp.isoformat()
            yield row

    return [photos_classified, paperless_staged_queue, vehicle_velocity_estimates]


__all__ = [
    "DEFAULT_LOCAL_GEMMA4_MODEL",
    "DEFAULT_LOCAL_GEMMA4_URL",
    "DEFAULT_LOCAL_OCR_URL",
    "DEFAULT_PAPERLESS_QUEUE_DIR",
    "ISO_WKB_POINT_Z_TYPE",
    "ApplePhotoItem",
    "ClassifiedPhotoRecord",
    "CloudEgressViolationError",
    "CrossFrameVelocityEstimate",
    "PaperlessQueuedDocument",
    "PhotoCategory",
    "apple_photos_airgapped_source",
    "assert_airgapped_endpoint",
    "classify_photo_airgapped",
    "compute_cross_frame_velocities",
    "decode_wkb_point_z",
    "encode_wkb_point_z",
    "haversine_distance_m",
    "stage_to_paperless_queue",
]
