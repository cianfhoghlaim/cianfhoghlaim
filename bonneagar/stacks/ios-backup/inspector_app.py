"""Read-only zero-egress FastAPI inspector for mounted MobileSync backups & IPSW bundles."""

from __future__ import annotations

import os
import plistlib
import re
import shutil
import zipfile
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException

app = FastAPI(
    title="Bonneagar iOS & iPadOS Backup Inspector",
    version="0.1.0",
    docs_url="/docs",
)

BACKUP_ROOT = Path(os.getenv("IOS_BACKUP_ROOT", "/backups"))
_MODERN_UDID_RE = re.compile(
    r"^(?P<cpid>[0-9A-Fa-f]{8})-(?P<ecid>[0-9A-Fa-f]{16})(?:-(?P<ts>\d{8}-\d{6}))?$"
)


def _read_plist(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        with path.open("rb") as fh:
            obj = plistlib.load(fh)
            return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


@app.get("/healthz")
def healthz() -> dict[str, Any]:
    return {
        "status": "ok",
        "backup_root": str(BACKUP_ROOT),
        "backup_root_mounted": BACKUP_ROOT.is_dir(),
        "passphrase_hydrated": bool(os.getenv("IOS_BACKUP_PASSPHRASE")),
        "zero_egress": os.getenv("IOS_BACKUP_ZERO_EGRESS", "true") == "true",
    }


@app.get("/tools")
def tools() -> dict[str, bool]:
    return {
        "idevicebackup2": shutil.which("idevicebackup2") is not None,
        "ideviceinfo": shutil.which("ideviceinfo") is not None,
        "pymobiledevice3": shutil.which("pymobiledevice3") is not None,
        "plistutil": shutil.which("plistutil") is not None,
        "sqlite3": shutil.which("sqlite3") is not None,
        "rclone": shutil.which("rclone") is not None,
    }


@app.get("/backups")
def list_backups() -> dict[str, Any]:
    if not BACKUP_ROOT.is_dir():
        return {"mounted": False, "backups": [], "ipsw_archives": []}

    backups: list[dict[str, Any]] = []
    ipsws: list[dict[str, Any]] = []
    for child in sorted(BACKUP_ROOT.iterdir()):
        if child.is_file() and child.suffix.lower() == ".ipsw":
            ipsws.append({"name": child.name, "size_bytes": child.stat().st_size})
        elif child.is_dir() and any(
            (child / m).is_file() for m in ("Manifest.plist", "Info.plist", "Status.plist")
        ):
            m = _MODERN_UDID_RE.match(child.name)
            manifest = _read_plist(child / "Manifest.plist")
            status = _read_plist(child / "Status.plist")
            backups.append(
                {
                    "directory": child.name,
                    "chip_cpid": m.group("cpid").upper() if m else None,
                    "is_archived_snapshot": bool(m and m.group("ts")),
                    "snapshot_tag": m.group("ts") if (m and m.group("ts")) else "rolling",
                    "is_encrypted": bool(manifest.get("IsEncrypted", False)),
                    "snapshot_state": status.get("SnapshotState"),
                    "has_manifest_db": (child / "Manifest.db").is_file(),
                }
            )
    return {"mounted": True, "backups": backups, "ipsw_archives": ipsws}


@app.get("/backups/{name}/summary")
def backup_summary(name: str) -> dict[str, Any]:
    target = (BACKUP_ROOT / name).resolve()
    if BACKUP_ROOT.resolve() not in target.parents:
        raise HTTPException(status_code=400, detail="Invalid backup name")

    if target.is_file() and target.suffix.lower() == ".ipsw":
        with zipfile.ZipFile(target, "r") as zf:
            names = set(zf.namelist())
            bm = plistlib.loads(zf.read("BuildManifest.plist")) if "BuildManifest.plist" in names else {}
        return {
            "kind": "ipsw_firmware",
            "name": target.name,
            "product_version": bm.get("ProductVersion"),
            "product_build_version": bm.get("ProductBuildVersion"),
            "supported_product_types": bm.get("SupportedProductTypes", []),
        }

    if not target.is_dir():
        raise HTTPException(status_code=404, detail="Backup directory not found")

    info = _read_plist(target / "Info.plist")
    manifest = _read_plist(target / "Manifest.plist")
    status = _read_plist(target / "Status.plist")
    return {
        "kind": "mobilesync_backup",
        "directory": target.name,
        "product_type": info.get("Product Type"),
        "product_version": info.get("Product Version"),
        "build_version": info.get("Build Version"),
        "is_encrypted": bool(manifest.get("IsEncrypted", False)),
        "was_passcode_set": bool(manifest.get("WasPasscodeSet", False)),
        "is_full_backup": bool(status.get("IsFullBackup", False)),
        "snapshot_state": status.get("SnapshotState"),
        "installed_app_count": len(info.get("Installed Applications") or []),
    }
