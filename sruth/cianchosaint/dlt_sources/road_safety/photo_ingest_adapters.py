"""Pluggable photo ingestion adapters for macOS Image Capture & Google Drive exports."""
from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import os
import plistlib
import shutil
import subprocess
import tempfile
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal, Protocol

from dlt_sources.media_personal.library_export import _is_screenshot, _read_exif

from .solar_and_jurisdiction import GeofenceSpec, matches_geofence

DEFAULT_IMAGE_CAPTURE_DIR = Path(
    os.getenv(
        "CIANCHOSAINT_IMAGE_CAPTURE_DIR",
        "/Users/cianmacandeisigh/Documents/iphone",
    )
)

STILL_IMAGE_EXTS = {".heic", ".heif", ".jpg", ".jpeg", ".png", ".gif", ".tiff", ".tif", ".dng"}
VIDEO_EXTS = {".mov", ".mp4", ".m4v"}
SIDECAR_EXTS = {".aae", ".xmp"}

TriageKind = Literal[
    "CAMERA_LIVE_PHOTO_PAIR",
    "CAMERA_PHOTO",
    "SCREENSHOT_OR_GRAPHIC",
    "STANDALONE_VIDEO",
]


@dataclass(frozen=True)
class MediaBundleRecord:
    """Canonical deterministic Stage-0 manifest record for one Image Capture item or Live Photo bundle."""

    media_id: str
    stem_key: str
    primary_filename: str
    primary_uri: str
    primary_ext: str
    file_size_bytes: int
    companion_mov_uri: str | None
    companion_aae_uri: str | None
    triage_kind: TriageKind
    is_screenshot: bool
    is_optical_camera_capture: bool
    has_gps: bool
    capture_timestamp_utc: str
    capture_epoch_s: float
    subsec_precision_available: bool
    latitude: float | None
    longitude: float | None
    altitude_m: float | None
    gps_speed_mps: float | None
    gps_img_direction_deg: float | None
    camera_make: str
    camera_model: str
    focal_length_mm: float | None
    focal_length_35mm: float | None
    exposure_time_s: float | None
    f_number: float | None
    iso: int | None
    width: int
    height: int
    source_adapter: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class PhotoSourceAdapter(Protocol):
    """Pluggable source contract for local Image Capture directories vs cloud Google Drive folders."""

    adapter_name: str

    def iter_bundles(
        self,
        *,
        limit: int | None = None,
        stratified_sample: bool = False,
        include_gps: bool = True,
    ) -> Iterator[MediaBundleRecord]:
        ...


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while chunk := fh.read(131072):
            h.update(chunk)
    return h.hexdigest()


def _batch_mdls_metadata(paths: list[Path], batch_size: int = 200) -> dict[Path, dict[str, Any]]:
    out: dict[Path, dict[str, Any]] = {}
    if not paths or shutil.which("mdls") is None:
        return out

    for start in range(0, len(paths), batch_size):
        chunk = paths[start : start + batch_size]
        try:
            proc = subprocess.run(
                ["mdls", "-plist", "-", *[str(p) for p in chunk]],
                capture_output=True,
                timeout=30,
                check=False,
            )
            if proc.returncode != 0 or not proc.stdout:
                continue
            parsed = plistlib.loads(proc.stdout)
            records = parsed if isinstance(parsed, list) else [parsed]
            if len(records) == len(chunk):
                for p, rec in zip(chunk, records, strict=False):
                    if isinstance(rec, dict):
                        out[p] = rec
        except Exception:
            continue
    return out


def _normalize_timestamp(raw_val: Any, fallback_mtime: float) -> tuple[str, float, bool]:
    if isinstance(raw_val, dt.datetime):
        aware = raw_val.astimezone(dt.UTC) if raw_val.tzinfo else raw_val.replace(tzinfo=dt.UTC)
        return aware.isoformat(), aware.timestamp(), (aware.microsecond > 0)

    if isinstance(raw_val, str) and raw_val.strip():
        txt = raw_val.strip()
        for fmt in ("%Y:%m:%d %H:%M:%S.%f", "%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S %z"):
            try:
                parsed = dt.datetime.strptime(txt, fmt)  # noqa: DTZ007
                aware = parsed.astimezone(dt.UTC) if parsed.tzinfo else parsed.replace(tzinfo=dt.UTC)
                return aware.isoformat(), aware.timestamp(), ("." in txt)
            except ValueError:
                pass
        try:
            parsed = dt.datetime.fromisoformat(txt)
            aware = parsed.astimezone(dt.UTC) if parsed.tzinfo else parsed.replace(tzinfo=dt.UTC)
            return aware.isoformat(), aware.timestamp(), (aware.microsecond > 0)
        except ValueError:
            pass

    fallback_dt = dt.datetime.fromtimestamp(fallback_mtime, tz=dt.UTC)
    return fallback_dt.isoformat(), fallback_mtime, False


def _extract_bundle_metadata(
    primary: Path,
    mdls_rec: dict[str, Any] | None,
    *,
    include_gps: bool,
) -> dict[str, Any]:
    stat = primary.stat()
    if mdls_rec:
        cdt = mdls_rec.get("kMDItemContentCreationDate")
        iso_ts, epoch_s, has_subsec = _normalize_timestamp(cdt, stat.st_mtime)
        camera_make = str(mdls_rec.get("kMDItemAcquisitionMake") or "").strip()
        camera_model = str(mdls_rec.get("kMDItemAcquisitionModel") or "").strip()
        focal_mm = (
            float(mdls_rec["kMDItemFocalLength"])
            if mdls_rec.get("kMDItemFocalLength") is not None
            else None
        )
        focal_35 = (
            float(mdls_rec["kMDItemFocalLength35mm"])
            if mdls_rec.get("kMDItemFocalLength35mm") is not None
            else None
        )
        exp_s = (
            float(mdls_rec["kMDItemExposureTimeSeconds"])
            if mdls_rec.get("kMDItemExposureTimeSeconds") is not None
            else None
        )
        f_num = (
            float(mdls_rec["kMDItemFNumber"])
            if mdls_rec.get("kMDItemFNumber") is not None
            else None
        )
        iso_val = (
            int(mdls_rec["kMDItemISOSpeed"])
            if mdls_rec.get("kMDItemISOSpeed") is not None
            else None
        )
        width = int(mdls_rec.get("kMDItemPixelWidth") or 0)
        height = int(mdls_rec.get("kMDItemPixelHeight") or 0)
        is_sc_flag = bool(mdls_rec.get("kMDItemIsScreenCapture"))

        lat = lon = alt = spd = img_dir = None
        if include_gps:
            if mdls_rec.get("kMDItemLatitude") is not None and mdls_rec.get("kMDItemLongitude") is not None:
                lat = float(mdls_rec["kMDItemLatitude"])
                lon = float(mdls_rec["kMDItemLongitude"])
            if mdls_rec.get("kMDItemAltitude") is not None:
                alt = float(mdls_rec["kMDItemAltitude"])
            if mdls_rec.get("kMDItemSpeed") is not None:
                spd = float(mdls_rec["kMDItemSpeed"])
            if mdls_rec.get("kMDItemImageDirection") is not None:
                img_dir = float(mdls_rec["kMDItemImageDirection"])

        if width > 0 or primary.suffix.lower() in VIDEO_EXTS:
            return {
                "capture_timestamp_utc": iso_ts,
                "capture_epoch_s": epoch_s,
                "subsec_precision_available": has_subsec,
                "latitude": lat,
                "longitude": lon,
                "altitude_m": alt,
                "gps_speed_mps": spd,
                "gps_img_direction_deg": img_dir,
                "camera_make": camera_make,
                "camera_model": camera_model,
                "focal_length_mm": focal_mm,
                "focal_length_35mm": focal_35,
                "exposure_time_s": exp_s,
                "f_number": f_num,
                "iso": iso_val,
                "width": width,
                "height": height,
                "is_screen_capture_flag": is_sc_flag,
                "user_comment": "",
            }

    ex = _read_exif(primary, include_gps=include_gps)
    iso_ts, epoch_s, has_subsec = _normalize_timestamp(ex.get("capture_date"), stat.st_mtime)
    return {
        "capture_timestamp_utc": iso_ts,
        "capture_epoch_s": epoch_s,
        "subsec_precision_available": has_subsec,
        "latitude": ex.get("latitude"),
        "longitude": ex.get("longitude"),
        "altitude_m": ex.get("altitude_m"),
        "gps_speed_mps": ex.get("gps_speed_mps"),
        "gps_img_direction_deg": ex.get("gps_img_direction_deg"),
        "camera_make": ex.get("camera_make", ""),
        "camera_model": ex.get("camera_model", ""),
        "focal_length_mm": ex.get("focal_length_mm"),
        "focal_length_35mm": ex.get("focal_length_35mm"),
        "exposure_time_s": ex.get("exposure_time_s"),
        "f_number": ex.get("f_number"),
        "iso": ex.get("iso"),
        "width": int(ex.get("width") or 0),
        "height": int(ex.get("height") or 0),
        "is_screen_capture_flag": bool(ex.get("is_screen_capture_flag")),
        "user_comment": ex.get("user_comment", ""),
    }


def render_image_to_jpeg_bytes(
    image_path: Path,
    *,
    max_edge: int = 1600,
    quality: int = 85,
) -> bytes:
    from PIL import Image

    suffix = image_path.suffix.lower()
    if suffix in {".heic", ".heif"}:
        try:
            import pillow_heif  # type: ignore[import-not-found]

            pillow_heif.register_heif_opener()
            with Image.open(image_path) as img:
                rgb = img.convert("RGB")
                rgb.thumbnail((max_edge, max_edge))
                buf = io.BytesIO()
                rgb.save(buf, format="JPEG", quality=quality)
                return buf.getvalue()
        except ImportError:
            pass

        if shutil.which("sips") is not None:
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                tmp_path = Path(tmp.name)
            try:
                subprocess.run(
                    [
                        "sips",
                        "-s",
                        "format",
                        "jpeg",
                        "-Z",
                        str(max_edge),
                        str(image_path),
                        "--out",
                        str(tmp_path),
                    ],
                    capture_output=True,
                    timeout=15,
                    check=True,
                )
                return tmp_path.read_bytes()
            finally:
                tmp_path.unlink(missing_ok=True)

    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        rgb.thumbnail((max_edge, max_edge))
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=quality)
        return buf.getvalue()


class ImageCaptureLocalAdapter:
    adapter_name = "macos_image_capture_local"

    def __init__(self, root_dir: str | Path = DEFAULT_IMAGE_CAPTURE_DIR) -> None:
        self.root_dir = Path(root_dir)

    def _group_files_by_stem(self) -> list[tuple[str, dict[str, list[Path]]]]:
        groups: dict[str, dict[str, list[Path]]] = defaultdict(
            lambda: {"stills": [], "videos": [], "sidecars": []}
        )
        if not self.root_dir.exists():
            return []

        for entry in sorted(self.root_dir.iterdir(), key=lambda p: p.name):
            if not entry.is_file() or entry.name.startswith("."):
                continue
            ext = entry.suffix.lower()
            stem_key = entry.stem.upper()
            if ext in STILL_IMAGE_EXTS:
                groups[stem_key]["stills"].append(entry)
            elif ext in VIDEO_EXTS:
                groups[stem_key]["videos"].append(entry)
            elif ext in SIDECAR_EXTS:
                groups[stem_key]["sidecars"].append(entry)

        return sorted(groups.items(), key=lambda item: item[0])

    def _select_bundles(
        self,
        grouped: list[tuple[str, dict[str, list[Path]]]],
        *,
        limit: int | None,
        stratified_sample: bool,
    ) -> list[tuple[str, Path, Path | None, Path | None]]:
        candidates: list[tuple[str, Path, Path | None, Path | None]] = []
        for stem_key, bucket in grouped:
            mov = bucket["videos"][0] if bucket["videos"] else None
            aae = bucket["sidecars"][0] if bucket["sidecars"] else None
            if bucket["stills"]:
                stills_sorted = sorted(
                    bucket["stills"],
                    key=lambda p: (0 if p.suffix.lower() in {".heic", ".heif"} else 1, p.name),
                )
                primary = stills_sorted[0]
                candidates.append((stem_key, primary, mov, aae))
                for extra_still in stills_sorted[1:]:
                    candidates.append((f"{stem_key}:{extra_still.suffix.upper()}", extra_still, None, aae))
            elif bucket["videos"]:
                for vid in bucket["videos"]:
                    candidates.append((stem_key, vid, None, aae))

        if limit is None or limit <= 0 or len(candidates) <= limit:
            return candidates

        if not stratified_sample:
            return candidates[:limit]

        heics = [c for c in candidates if c[1].suffix.lower() in {".heic", ".heif"}]
        heics_img = [c for c in heics if c[0].startswith("IMG_")]
        heics_other = [c for c in heics if not c[0].startswith("IMG_")]
        heics_ordered = heics_img + heics_other

        jpgs = [c for c in candidates if c[1].suffix.lower() in {".jpg", ".jpeg"}]
        pngs = [c for c in candidates if c[1].suffix.lower() == ".png"]
        vids = [c for c in candidates if c[1].suffix.lower() in VIDEO_EXTS]

        n_heic = min(len(heics_ordered), max(1, round(limit * 0.65)))
        n_jpg = min(len(jpgs), max(1, round(limit * 0.15))) if jpgs else 0
        n_vid = min(len(vids), max(1, round(limit * 0.05))) if vids else 0
        n_png = max(0, min(len(pngs), limit - n_heic - n_jpg - n_vid))

        picked = heics_ordered[:n_heic] + jpgs[:n_jpg] + pngs[:n_png] + vids[:n_vid]
        if len(picked) < limit:
            seen = {c[1] for c in picked}
            for item in candidates:
                if item[1] not in seen:
                    picked.append(item)
                    if len(picked) >= limit:
                        break
        return picked[:limit]

    @staticmethod
    def _parse_bound(raw: str | dt.datetime | None, *, end_of_day: bool = False) -> float | None:
        if raw is None:
            return None
        if isinstance(raw, dt.datetime):
            aware = raw.astimezone(dt.UTC) if raw.tzinfo else raw.replace(tzinfo=dt.UTC)
            return aware.timestamp()
        txt = raw.strip()
        if not txt:
            return None
        if len(txt) == 10 and txt[4] == "-" and txt[7] == "-":
            parsed = dt.datetime.fromisoformat(txt).replace(tzinfo=dt.UTC)
            if end_of_day:
                parsed = parsed.replace(hour=23, minute=59, second=59, microsecond=999999)
            return parsed.timestamp()
        parsed = dt.datetime.fromisoformat(txt)
        aware = parsed.astimezone(dt.UTC) if parsed.tzinfo else parsed.replace(tzinfo=dt.UTC)
        return aware.timestamp()

    def iter_bundles(
        self,
        *,
        limit: int | None = None,
        stratified_sample: bool = False,
        include_gps: bool = True,
        since_utc: str | dt.datetime | None = None,
        until_utc: str | dt.datetime | None = None,
        geofence: GeofenceSpec | None = None,
        optical_only: bool = False,
        include_ungeotagged: bool = False,
    ) -> Iterator[MediaBundleRecord]:
        grouped = self._group_files_by_stem()
        # Pre-filter candidates before mdls / SHA-256 when optical_only=True
        if optical_only:
            optical_exts = {".heic", ".heif", ".jpg", ".jpeg", ".dng", ".tiff", ".tif"}
            grouped = [
                (stem, bucket)
                for stem, bucket in grouped
                if any(p.suffix.lower() in optical_exts for p in bucket["stills"])
            ]

        since_epoch = self._parse_bound(since_utc, end_of_day=False)
        until_epoch = self._parse_bound(until_utc, end_of_day=True)
        has_stage0_filter = (since_epoch is not None) or (until_epoch is not None) or (geofence is not None)

        # When filtering by date/geofence, inspect all candidates with batched mdls BEFORE applying `limit`
        selected = self._select_bundles(
            grouped,
            limit=None if has_stage0_filter else limit,
            stratified_sample=False if has_stage0_filter else stratified_sample,
        )
        primaries = [item[1] for item in selected]
        mdls_map = _batch_mdls_metadata(primaries)

        yielded = 0
        for stem_key, primary, mov_path, aae_path in selected:
            meta = _extract_bundle_metadata(primary, mdls_map.get(primary), include_gps=include_gps)

            # Fast Stage-0 date-range & geospatial pre-filter BEFORE expensive SHA-256 disk read
            if since_epoch is not None and meta["capture_epoch_s"] < since_epoch:
                continue
            if until_epoch is not None and meta["capture_epoch_s"] > until_epoch:
                continue
            if not matches_geofence(
                meta["latitude"],
                meta["longitude"],
                geofence,
                include_ungeotagged=include_ungeotagged,
            ):
                continue

            ext = primary.suffix.lower()
            stat = primary.stat()

            if ext in VIDEO_EXTS:
                if optical_only:
                    continue
                is_sc = False
                is_cam = True
                triage: TriageKind = "STANDALONE_VIDEO"
            else:
                is_sc = _is_screenshot(primary, meta["camera_model"], exif=meta)
                if optical_only and is_sc:
                    continue
                is_cam = not is_sc
                if is_sc:
                    triage = "SCREENSHOT_OR_GRAPHIC"
                elif mov_path is not None:
                    triage = "CAMERA_LIVE_PHOTO_PAIR"
                else:
                    triage = "CAMERA_PHOTO"

            sha = compute_sha256(primary)
            has_gps = meta["latitude"] is not None and meta["longitude"] is not None
            yield MediaBundleRecord(
                media_id=sha,
                stem_key=stem_key,
                primary_filename=primary.name,
                primary_uri=f"file://{primary.resolve()}",
                primary_ext=ext,
                file_size_bytes=stat.st_size,
                companion_mov_uri=f"file://{mov_path.resolve()}" if mov_path else None,
                companion_aae_uri=f"file://{aae_path.resolve()}" if aae_path else None,
                triage_kind=triage,
                is_screenshot=is_sc,
                is_optical_camera_capture=is_cam,
                has_gps=has_gps,
                capture_timestamp_utc=meta["capture_timestamp_utc"],
                capture_epoch_s=meta["capture_epoch_s"],
                subsec_precision_available=meta["subsec_precision_available"],
                latitude=meta["latitude"],
                longitude=meta["longitude"],
                altitude_m=meta["altitude_m"],
                gps_speed_mps=meta["gps_speed_mps"],
                gps_img_direction_deg=meta["gps_img_direction_deg"],
                camera_make=meta["camera_make"],
                camera_model=meta["camera_model"],
                focal_length_mm=meta["focal_length_mm"],
                focal_length_35mm=meta["focal_length_35mm"],
                exposure_time_s=meta["exposure_time_s"],
                f_number=meta["f_number"],
                iso=meta["iso"],
                width=meta["width"],
                height=meta["height"],
                source_adapter=self.adapter_name,
            )
            yielded += 1
            if limit is not None and limit > 0 and yielded >= limit:
                break


class GoogleDriveFolderAdapter:
    adapter_name = "google_drive_folder"

    def __init__(
        self,
        folder_path_or_id: str | Path,
        *,
        staging_dir: Path | None = None,
    ) -> None:
        self.target = str(folder_path_or_id)
        self.staging_dir = staging_dir or Path(
            "/Users/cianmacandeisigh/dev/stedding/chosaint_vault/road_safety/gdrive_staging"
        )

    def _stage_remote_folder_if_needed(self, limit: int | None = None) -> Path:
        candidate_path = Path(self.target).expanduser()
        if candidate_path.exists() and candidate_path.is_dir():
            return candidate_path

        gdrive_bin = shutil.which("gdrive")
        if gdrive_bin is None:
            msg = f"Google Drive target {self.target!r} is not a local mount and `gdrive` CLI is not on PATH."
            raise FileNotFoundError(
                msg
            )

        self.staging_dir.mkdir(parents=True, exist_ok=True)
        max_items = str(limit or 500)
        proc = subprocess.run(
            [
                gdrive_bin,
                "files",
                "list",
                "--parent",
                self.target,
                "--max",
                max_items,
                "--format",
                "json",
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        )
        items: Iterable[dict[str, Any]] = json.loads(proc.stdout or "[]")
        for item in items:
            fid = item.get("id")
            name = item.get("name")
            if not fid or not name:
                continue
            dest = self.staging_dir / str(name)
            if not dest.exists():
                subprocess.run(
                    [gdrive_bin, "files", "download", "--destination", str(self.staging_dir), str(fid)],
                    capture_output=True,
                    timeout=120,
                    check=False,
                )
        return self.staging_dir

    def iter_bundles(
        self,
        *,
        limit: int | None = None,
        stratified_sample: bool = False,
        include_gps: bool = True,
        since_utc: str | dt.datetime | None = None,
        until_utc: str | dt.datetime | None = None,
        geofence: GeofenceSpec | None = None,
        optical_only: bool = False,
        include_ungeotagged: bool = False,
    ) -> Iterator[MediaBundleRecord]:
        local_dir = self._stage_remote_folder_if_needed(limit=limit)
        delegate = ImageCaptureLocalAdapter(local_dir)
        for rec in delegate.iter_bundles(
            limit=limit,
            stratified_sample=stratified_sample,
            include_gps=include_gps,
            since_utc=since_utc,
            until_utc=until_utc,
            geofence=geofence,
            optical_only=optical_only,
            include_ungeotagged=include_ungeotagged,
        ):
            d = rec.to_dict()
            d["source_adapter"] = self.adapter_name
            yield MediaBundleRecord(**d)
