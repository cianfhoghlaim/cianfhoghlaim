"""Media directories (screenshots, captures, comics): manifest + image dimensions/EXIF date.

Local only — media never leaves the machine (media-intel ``shippable=false`` rule).
"""

from __future__ import annotations

from pathlib import Path

import httpx

from ..models import Snapshot, Source
from .local import manifest_snapshot

IMAGE_EXT = frozenset({".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".tif", ".tiff", ".bmp"})
VIDEO_EXT = frozenset({".mp4", ".mov", ".m4v", ".webm", ".mkv"})
DOC_EXT = frozenset({".cbz", ".cbr", ".cb7", ".pdf", ".epub"})  # comic archives / scans
MEDIA_EXT = IMAGE_EXT | VIDEO_EXT | DOC_EXT
_EXIF_DATETIME_ORIGINAL = 0x9003
_EXIF_DATETIME = 0x0132


def is_media(path: Path) -> bool:
    return path.suffix.lower() in MEDIA_EXT


def describe(path: Path) -> str:
    if path.suffix.lower() not in IMAGE_EXT:
        return ""
    try:
        from PIL import Image

        with Image.open(path) as im:
            w, h = im.size
            exif = im.getexif()
            taken = exif.get(_EXIF_DATETIME_ORIGINAL) or exif.get(_EXIF_DATETIME) or ""
        return f"\t{w}x{h}\t{taken}".rstrip()
    except Exception:
        return ""


def fetch(source: Source, client: httpx.Client) -> Snapshot:
    snap = manifest_snapshot(source, include=is_media, extra=describe)
    lines = snap.content.splitlines() if snap.content else []
    snap.summary["images"] = sum(
        1 for ln in lines if Path(ln.split("\t")[0]).suffix.lower() in IMAGE_EXT
    )
    snap.summary["videos"] = sum(
        1 for ln in lines if Path(ln.split("\t")[0]).suffix.lower() in VIDEO_EXT
    )
    snap.summary["documents"] = sum(
        1 for ln in lines if Path(ln.split("\t")[0]).suffix.lower() in DOC_EXT
    )
    return snap
