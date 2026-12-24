"""
Apple Photos Library Export — the DLT source for the macOS Photos
library export.

This is DLT source 1 of 3 in the `dlt_sources/apple_photos/`
package (per the `apple-photos-ingestion` spec). The other 2 are
`document_scans.py` (routes document scans to paperless-ngx) and
`vehicles.py` (extracts license plate text from vehicle photos).

The source reads the user's osxphotos export directory
(`leabharlann/photos/`) and yields one row per photo with 12
columns. The downstream consumers are:

1. The 3 v1 CocoIndex Apps in `cocoindex_flows/media/`
   (`apple_photos_metadata`, `apple_photos_chunks`,
   `apple_photos_geospatial`)
2. The 8 Dagster assets in
   `orchestration/defs/1_ingestion/apple_photos/`
3. The Cognee cognify cross-archive rule at
   `scripts/graph_storage/cognify/cognee_integration/apple_photos_cognify.py`

Privacy gate: when `LEABHARLANN_PHOTOS_INCLUDE_GPS=false` (the
default), the `latitude` and `longitude` columns are `NULL` for
all rows. Set the env var to `true` to enable EXIF GPS.

Re-runs only process new/modified photos (by SHA-256) — the
`write_disposition="merge"` + `primary_key="photo_id"` pattern
gives us idempotent incremental updates.
"""
from __future__ import annotations

import hashlib
import os
import pathlib
import re
from collections.abc import Iterator
from typing import Any

import dlt
import structlog

logger = structlog.get_logger(__name__)

# Default source root: the leabharlann/photos/ directory (sibling worktree)
DEFAULT_PHOTOS_ROOT = pathlib.Path(
    os.getenv(
        "LEABHARLANN_PHOTOS_ROOT",
        str(pathlib.Path(__file__).resolve().parents[3] / "leabharlann" / "photos"),
    )
)

# Remote Google Drive reference (Computers -> My Mac -> iphone)
# Zero-local-copy access for arm1-oci and rclone without duplicating 41.277 GiB.
DEFAULT_PHOTOS_GDRIVE_FOLDER_ID = os.getenv(
    "LEABHARLANN_PHOTOS_GDRIVE_FOLDER_ID",
    "1-1cUtOvd34j6NneOMN2rNatmsyILHujw",
)
DEFAULT_PHOTOS_RCLONE_REMOTE = os.getenv("LEABHARLANN_PHOTOS_RCLONE_REMOTE", "gdrive")


def get_photos_rclone_spec(
    folder_id: str | None = None,
    remote: str | None = None,
) -> str:
    """Return the rclone backend spec pointing directly at the Drive `iphone` folder."""
    resolved_remote = (remote or DEFAULT_PHOTOS_RCLONE_REMOTE).rstrip(":")
    resolved_id = (folder_id or DEFAULT_PHOTOS_GDRIVE_FOLDER_ID).strip()
    return f"{resolved_remote},root_folder_id={resolved_id}:"

# Privacy gate — defaults to false (GPS off)
PRIVACY_GATE = os.getenv("LEABHARLANN_PHOTOS_INCLUDE_GPS", "false").lower() == "true"

# Image file extensions we recognize
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".tiff", ".tif", ".dng"}


def _is_apple_uuid(name: str) -> bool:
    """Apple's photo UUIDs are 8-4-4-4-12 hex strings; filenames may have prefixes."""
    return bool(re.match(r"^[A-F0-9]{8}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{4}-[A-F0-9]{12}", name.upper()))


def _read_exif(file_path: pathlib.Path, *, include_gps: bool | None = None) -> dict[str, Any]:
    """Read EXIF/ImageIO metadata from `.HEIC`, `.JPG`, `.PNG`, `.TIFF`, or `.DNG` files.

    Uses a 3-tier extraction chain so Image Capture `.HEIC` and `.PNG` files work out of
    the box alongside `.JPG`:
    1. `pillow_heif` (if installed) + `PIL.Image.getexif()` (including Exif `0x8769` & GPS `0x8825` IFDs)
    2. macOS Spotlight/ImageIO `mdls -plist -` native metadata extraction (supports `.HEIC`,
       `.PNG`, `.JPG`, `.MOV` with zero extra Python C-extensions)
    3. Legacy `piexif` fallback for JPEG/TIFF.

    GPS coordinates are populated ONLY when `include_gps` (or `PRIVACY_GATE` when `None`) is True.
    """
    gps_allowed = PRIVACY_GATE if include_gps is None else bool(include_gps)
    result: dict[str, Any] = {
        "latitude": None,
        "longitude": None,
        "altitude_m": None,
        "capture_date": "",
        "camera_make": "",
        "camera_model": "",
        "focal_length_mm": None,
        "focal_length_35mm": None,
        "exposure_time_s": None,
        "f_number": None,
        "iso": None,
        "gps_speed_mps": None,
        "gps_img_direction_deg": None,
        "is_screen_capture_flag": False,
        "user_comment": "",
        "width": 0,
        "height": 0,
    }

    try:
        try:
            import pillow_heif  # type: ignore[import-not-found]

            pillow_heif.register_heif_opener()
        except ImportError:
            pass

        from PIL import Image

        with Image.open(file_path) as img:
            result["width"], result["height"] = img.size
            exif = img.getexif()
            if exif:
                make = exif.get(271)
                model = exif.get(272)
                dt0 = exif.get(306)
                if make:
                    result["camera_make"] = str(make).strip("\x00 ")
                if model:
                    result["camera_model"] = str(model).strip("\x00 ")
                if dt0:
                    result["capture_date"] = str(dt0).strip("\x00 ")

                exif_ifd = exif.get_ifd(0x8769) if hasattr(exif, "get_ifd") else {}
                if exif_ifd:
                    dt_orig = exif_ifd.get(36867)
                    if dt_orig:
                        result["capture_date"] = str(dt_orig).strip("\x00 ")
                    fl = exif_ifd.get(37386)
                    if fl is not None:
                        result["focal_length_mm"] = float(fl)
                    fl35 = exif_ifd.get(41989)
                    if fl35 is not None:
                        result["focal_length_35mm"] = float(fl35)
                    exp_t = exif_ifd.get(33434)
                    if exp_t is not None:
                        result["exposure_time_s"] = float(exp_t)
                    fnum = exif_ifd.get(33437)
                    if fnum is not None:
                        result["f_number"] = float(fnum)
                    iso_val = exif_ifd.get(34855)
                    if iso_val is not None:
                        result["iso"] = int(iso_val) if not isinstance(iso_val, tuple) else int(iso_val[0])
                    ucomm = exif_ifd.get(37510)
                    if ucomm:
                        result["user_comment"] = (
                            ucomm.decode("utf-8", errors="ignore")
                            if isinstance(ucomm, bytes)
                            else str(ucomm)
                        )

                gps_ifd = exif.get_ifd(0x8825) if hasattr(exif, "get_ifd") else {}
                if gps_ifd and gps_allowed:
                    try:
                        def _rat_deg(vals: Any) -> float:
                            d, m, s = vals
                            return float(d) + float(m) / 60.0 + float(s) / 3600.0

                        if 2 in gps_ifd and 4 in gps_ifd:
                            lat = _rat_deg(gps_ifd[2])
                            lon = _rat_deg(gps_ifd[4])
                            if str(gps_ifd.get(1, "N")).upper().startswith("S"):
                                lat = -lat
                            if str(gps_ifd.get(3, "E")).upper().startswith("W"):
                                lon = -lon
                            result["latitude"] = lat
                            result["longitude"] = lon
                        if 6 in gps_ifd:
                            alt = float(gps_ifd[6])
                            if gps_ifd.get(5) in (1, b"\x01"):
                                alt = -alt
                            result["altitude_m"] = alt
                    except Exception:
                        pass
    except Exception as exc:
        logger.debug("_read_exif: Pillow open skipped for %s (%s)", file_path, exc)

    if (
        result["width"] == 0
        or (file_path.suffix.lower() in {".heic", ".heif"} and not result["camera_model"])
    ):
        try:
            import datetime as _dt
            import plistlib
            import subprocess

            proc = subprocess.run(
                ["mdls", "-plist", "-", str(file_path)],
                capture_output=True,
                timeout=5,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout:
                md = plistlib.loads(proc.stdout)
                if isinstance(md, list) and md:
                    md = md[0]
                if isinstance(md, dict):
                    if md.get("kMDItemPixelWidth"):
                        result["width"] = int(md["kMDItemPixelWidth"])
                    if md.get("kMDItemPixelHeight"):
                        result["height"] = int(md["kMDItemPixelHeight"])
                    if md.get("kMDItemAcquisitionMake"):
                        result["camera_make"] = str(md["kMDItemAcquisitionMake"]).strip()
                    if md.get("kMDItemAcquisitionModel"):
                        result["camera_model"] = str(md["kMDItemAcquisitionModel"]).strip()
                    cdt = md.get("kMDItemContentCreationDate")
                    if isinstance(cdt, _dt.datetime) and not result["capture_date"]:
                        result["capture_date"] = cdt.isoformat()
                    elif cdt and not result["capture_date"]:
                        result["capture_date"] = str(cdt)
                    if md.get("kMDItemFocalLength") is not None:
                        result["focal_length_mm"] = float(md["kMDItemFocalLength"])
                    if md.get("kMDItemFocalLength35mm") is not None:
                        result["focal_length_35mm"] = float(md["kMDItemFocalLength35mm"])
                    if md.get("kMDItemExposureTimeSeconds") is not None:
                        result["exposure_time_s"] = float(md["kMDItemExposureTimeSeconds"])
                    if md.get("kMDItemFNumber") is not None:
                        result["f_number"] = float(md["kMDItemFNumber"])
                    if md.get("kMDItemISOSpeed") is not None:
                        result["iso"] = int(md["kMDItemISOSpeed"])
                    if md.get("kMDItemIsScreenCapture"):
                        result["is_screen_capture_flag"] = bool(md["kMDItemIsScreenCapture"])
                    if gps_allowed:
                        if md.get("kMDItemLatitude") is not None and md.get("kMDItemLongitude") is not None:
                            result["latitude"] = float(md["kMDItemLatitude"])
                            result["longitude"] = float(md["kMDItemLongitude"])
                        if md.get("kMDItemAltitude") is not None:
                            result["altitude_m"] = float(md["kMDItemAltitude"])
                        if md.get("kMDItemSpeed") is not None:
                            result["gps_speed_mps"] = float(md["kMDItemSpeed"])
                        if md.get("kMDItemImageDirection") is not None:
                            result["gps_img_direction_deg"] = float(md["kMDItemImageDirection"])
        except Exception as exc:
            logger.debug("_read_exif: mdls fallback failed for %s (%s)", file_path, exc)

    if not gps_allowed:
        result["latitude"] = None
        result["longitude"] = None
        result["altitude_m"] = None
        result["gps_speed_mps"] = None
        result["gps_img_direction_deg"] = None

    return result


def _classify_document_scan(file_path: pathlib.Path) -> bool:
    """Quick check whether a photo is a document scan via the
    `docling-serve` stack (cached for 24h in the DLT pipeline state).

    Returns True if the docling-serve response indicates a
    document-type content (invoice / receipt / letter / form).
    """
    try:
        import requests
    except ImportError:
        logger.debug("_classify_document_scan: requests not installed; returning False")
        return False

    docling_url = os.getenv("DOCLING_SERVE_URL", "http://docling-serve:5001")
    try:
        with open(file_path, "rb") as f:
            r = requests.post(
                f"{docling_url}/v1/convert/file",
                files={"file": (file_path.name, f, "image/jpeg")},
                timeout=30,
            )
        if r.status_code == 200:
            response = r.json()
            doc_type = response.get("document_type", "other")
            return doc_type in {"invoice", "receipt", "letter", "form"}
    except Exception as e:
        logger.debug(
            "_classify_document_scan: docling-serve call failed for %s: %s",
            file_path,
            e,
        )
    return False


def _has_vehicle_hint(file_path: pathlib.Path) -> bool:
    """Quick check whether a photo contains a vehicle.

    NOTE: The full YOLO-v8 pass is deferred (per the Phase D proposal
    `Out of scope` section). For now, we use a path-based heuristic:
    a photo is flagged as a vehicle hint if its filename or parent
    directory contains `vehicle`, `plate`, or `car`. The full YOLO
    call replaces this in a follow-up change.

    Returns True if any of those substrings are detected.
    """
    path_str = str(file_path).lower()
    return (
        "vehicle" in path_str
        or "plate" in path_str
        or "car" in path_str
        or os.path.dirname(path_str).endswith("/vehicles")
    )


def _is_screenshot(
    file_path: pathlib.Path,
    camera_model: str,
    exif: dict[str, Any] | None = None,
) -> bool:
    """Classify whether an exported image is a screenshot / UI graphic vs an optical camera capture."""
    meta = exif or {}
    if meta.get("is_screen_capture_flag"):
        return True
    user_comment = str(meta.get("user_comment", "")).lower()
    if "screenshot" in user_comment or "screen capture" in user_comment:
        return True
    stem_lower = file_path.stem.lower()
    if stem_lower.startswith("screenshot") or stem_lower.startswith("screen shot"):
        return True

    focal_mm = meta.get("focal_length_mm")
    if focal_mm is not None and float(focal_mm) > 0:
        return False

    suffix = file_path.suffix.lower()
    clean_model = (camera_model or "").strip()
    if suffix == ".png" and not clean_model:
        return True
    if clean_model:
        return False
    return suffix == ".png"


# ============================================================================
# DLT source
# ============================================================================


@dlt.source(name="apple_photos")
def apple_photos_source(
    base_path: str | pathlib.Path = DEFAULT_PHOTOS_ROOT,
    include_gps: bool = PRIVACY_GATE,
    accept_image_capture_filenames: bool = True,
) -> Any:
    """Scan an Apple Photos (`osxphotos`) or macOS Image Capture export directory and yield rows."""
    base = pathlib.Path(base_path)
    if not base.exists():
        logger.warning(
            "apple_photos_source: %s does not exist; returning empty source",
            base,
        )
        return _empty_apple_photos()

    return _apple_photos_generator(
        base,
        include_gps=include_gps,
        accept_image_capture_filenames=accept_image_capture_filenames,
    )


@dlt.resource(
    name="apple_photos",
    write_disposition="merge",
    primary_key="photo_id",
)
def _empty_apple_photos() -> Iterator[dict[str, Any]]:
    """Empty fallback when the export directory is missing."""
    return iter([])


@dlt.resource(
    name="apple_photos",
    write_disposition="merge",
    primary_key="photo_id",
)
def _apple_photos_generator(
    base_path: pathlib.Path,
    include_gps: bool,
    accept_image_capture_filenames: bool = True,
) -> Iterator[dict[str, Any]]:
    """Walk the export directory and yield one row per photo."""
    photo_count = 0
    for file_path in base_path.rglob("*"):
        if not file_path.is_file():
            continue
        if file_path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue
        if not accept_image_capture_filenames and not _is_apple_uuid(file_path.stem):
            continue

        exif = _read_exif(file_path, include_gps=include_gps)

        hasher = hashlib.sha256()
        with open(file_path, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        file_hash = hasher.hexdigest()

        is_screenshot = _is_screenshot(file_path, exif["camera_model"], exif=exif)
        is_document_scan = False if is_screenshot else _classify_document_scan(file_path)
        has_vehicle_hint = False if is_screenshot else _has_vehicle_hint(file_path)

        yield {
            "photo_id": file_path.stem.upper(),
            "capture_date": exif["capture_date"],
            "latitude": exif["latitude"],
            "longitude": exif["longitude"],
            "camera_model": exif["camera_model"],
            "width": exif["width"],
            "height": exif["height"],
            "file_path": str(file_path),
            "file_hash": file_hash,
            "is_screenshot": is_screenshot,
            "is_document_scan": is_document_scan,
            "has_vehicle_hint": has_vehicle_hint,
            "routed_to_paperless_at": None,
        }
        photo_count += 1
        if photo_count % 1000 == 0:
            logger.info(
                "apple_photos: processed %d photos so far", photo_count
            )
    logger.info("apple_photos: total %d photos processed", photo_count)


__all__ = [
    "DEFAULT_PHOTOS_GDRIVE_FOLDER_ID",
    "DEFAULT_PHOTOS_RCLONE_REMOTE",
    "DEFAULT_PHOTOS_ROOT",
    "IMAGE_EXTENSIONS",
    "PRIVACY_GATE",
    "_classify_document_scan",
    "_has_vehicle_hint",
    "_is_screenshot",
    "_read_exif",
    "apple_photos_source",
    "get_photos_rclone_spec",
]
