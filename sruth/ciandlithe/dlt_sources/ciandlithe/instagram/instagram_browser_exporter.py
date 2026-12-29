"""Human-in-the-Loop (HITL) Instagram Account Export Request, Download Watcher & Safe Extractor.

Follows the exact safety boundary of `email_browser_exporter.py`:
  1. Strict HTTPS Meta domain allowlist (`accountscenter.instagram.com`,
     `www.instagram.com`, `accountscenter.meta.com`).
  2. Never stores or types passwords; never bypasses CAPTCHAs, anti-bot challenges, or 2FA.
  3. Attaches to local authenticated Chrome via CDP (`127.0.0.1:9222`) or a gitignored
     per-account profile under `stedding/browser_profiles/ciandlithe_instagram_export/`.
  4. Validates every downloaded `.zip` against zip-slip path traversal before extraction
     and records SHA-256 chain-of-custody `.receipt.json` manifests inside `stedding/`.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import yaml

CIANDLITHE_ROOT = Path(__file__).resolve().parents[3]
REPO_ROOT = Path(__file__).resolve().parents[5]
DEV_ROOT = REPO_ROOT.parent
DEFAULT_STEDDING_ROOT = Path(os.environ.get("CIANFHOGHLAIM_STEDDING_ROOT", str(DEV_ROOT / "stedding")))
DEFAULT_IG_EXPORTS_ROOT = DEFAULT_STEDDING_ROOT / "dlithe_vault" / "instagram_exports"
DEFAULT_IG_ACCOUNTS_YAML = DEFAULT_STEDDING_ROOT / "dlithe_vault" / "instagram_accounts.yaml"
DEFAULT_IG_PROFILES_DIR = DEFAULT_STEDDING_ROOT / "browser_profiles" / "ciandlithe_instagram_export"
DEFAULT_CDP_URL = os.environ.get("CIANDLITHE_IG_CDP_URL", "http://127.0.0.1:9222")
EXAMPLE_IG_ACCOUNTS_YAML = Path(__file__).resolve().parent / "_vault_instagram_accounts.example.yaml"

ALLOWED_INSTAGRAM_DOMAINS: frozenset[str] = frozenset(
    {
        "accountscenter.instagram.com",
        "www.instagram.com",
        "accountscenter.meta.com",
    }
)

META_DYI_URL = "https://accountscenter.instagram.com/info_and_permissions/dyi/"


class DisallowedDomainError(ValueError):
    """Raised when navigation targets a host outside `ALLOWED_INSTAGRAM_DOMAINS`."""


class UnsafeArchiveError(ValueError):
    """Raised when a ZIP archive contains absolute or `..` path traversal entries."""


def assert_allowed_instagram_url(url: str) -> str:
    """Validate that `url` uses HTTPS and belongs to `ALLOWED_INSTAGRAM_DOMAINS`."""
    parsed = urlparse((url or "").strip())
    host = (parsed.hostname or "").lower()
    if parsed.scheme.lower() != "https" or host not in ALLOWED_INSTAGRAM_DOMAINS:
        raise DisallowedDomainError(
            f"Blocked navigation to {url!r}: host {host!r} not in {sorted(ALLOWED_INSTAGRAM_DOMAINS)}."
        )
    return url


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_extract_zip(zip_path: Path, dest_dir: Path) -> dict[str, Any]:
    """Extract a `.zip` archive after rejecting zip-slip / symlink traversal entries."""
    dest_resolved = dest_dir.resolve()
    dest_resolved.mkdir(parents=True, exist_ok=True)
    extracted = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            member_name = info.filename
            if member_name.startswith("/") or member_name.startswith("\\"):
                raise UnsafeArchiveError(f"Absolute path forbidden in archive: {member_name!r}")
            target = (dest_resolved / member_name).resolve()
            if target != dest_resolved and dest_resolved not in target.parents:
                raise UnsafeArchiveError(f"Path traversal (zip-slip) blocked: {member_name!r}")
            zf.extract(info, path=dest_resolved)
            if not info.is_dir():
                extracted += 1
    return {"ok": True, "extracted_files": extracted, "dest_dir": str(dest_resolved)}


def load_instagram_accounts(config_path: Path | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Load Instagram account config from gitignored vault YAML (falling back to `.example.yaml`)."""
    target = config_path or DEFAULT_IG_ACCOUNTS_YAML
    if not target.is_file():
        target = EXAMPLE_IG_ACCOUNTS_YAML
    if not target.is_file():
        return [], {}
    data = yaml.safe_load(target.read_text(encoding="utf-8")) or {}
    accounts = list(data.get("accounts") or [])
    defaults = dict(data.get("export_defaults") or {})
    for acc in accounts:
        for forbidden in ("password", "sessionid", "cookie", "totp_secret", "secret"):
            if acc.get(forbidden):
                raise ValueError(f"Refusing plaintext credential field '{forbidden}' in {target.name}.")
    return accounts, defaults


def build_instagram_export_plan(
    accounts: list[dict[str, Any]] | None = None,
    *,
    exports_root: Path = DEFAULT_IG_EXPORTS_ROOT,
    config_path: Path | None = None,
) -> dict[str, Any]:
    """Build deterministic HITL request/download plans for configured Instagram accounts."""
    assert_allowed_instagram_url(META_DYI_URL)
    loaded_accs, defaults = load_instagram_accounts(config_path)
    selected = accounts if accounts is not None else [a for a in loaded_accs if a.get("enabled", True)]
    plans = []
    for acc in selected:
        slug = str(acc.get("account_slug") or "").strip()
        handle = str(acc.get("ig_handle") or slug).strip()
        subdir = str(acc.get("export_subdir") or slug).strip()
        dest_dir = exports_root / subdir
        plans.append(
            {
                "account_slug": slug,
                "ig_handle": handle,
                "dyi_url": META_DYI_URL,
                "destination_dir": str(dest_dir),
                "dest_exists": dest_dir.is_dir(),
                "format": defaults.get("format", "json"),
                "date_range": defaults.get("date_range", "all_time"),
                "media_quality": defaults.get("media_quality", "high"),
                "categories": list(
                    defaults.get("categories")
                    or ["messages", "comments", "content", "connections", "personal_information"]
                ),
                "hitl_sign_in_required": True,
                "automates_passwords_or_mfa": False,
                "clearance_zone": "PRIVATE_VAULT",
            }
        )
    return {
        "ok": True,
        "dyi_url": META_DYI_URL,
        "accounts_planned": len(plans),
        "plans": plans,
        "exports_root": str(exports_root),
        "generated_at_utc": datetime.now(UTC).isoformat(),
    }


def ingest_downloaded_instagram_zip(
    zip_path: Path,
    account_slug: str,
    *,
    exports_root: Path = DEFAULT_IG_EXPORTS_ROOT,
    move_source: bool = False,
) -> dict[str, Any]:
    """Copy/move a Meta export `.zip` into `stedding/`, record SHA-256 receipt, and safely extract."""
    day_dir = exports_root / account_slug / datetime.now(UTC).strftime("%Y-%m-%d")
    day_dir.mkdir(parents=True, exist_ok=True)
    dest_zip = day_dir / zip_path.name
    if zip_path.resolve() != dest_zip.resolve():
        if move_source:
            shutil.move(str(zip_path), str(dest_zip))
        else:
            shutil.copy2(str(zip_path), str(dest_zip))
    sha = _sha256_file(dest_zip)
    extract_dir = day_dir / dest_zip.stem
    extract_res = safe_extract_zip(dest_zip, extract_dir)
    receipt = {
        "account_slug": account_slug,
        "archive_name": dest_zip.name,
        "archive_path": str(dest_zip),
        "size_bytes": dest_zip.stat().st_size,
        "sha256": sha,
        "extracted_dir": extract_res["dest_dir"],
        "extracted_files": extract_res["extracted_files"],
        "clearance_zone": "PRIVATE_VAULT",
        "recorded_at_utc": datetime.now(UTC).isoformat(),
    }
    receipt_path = day_dir / f"{dest_zip.stem}.receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return {**receipt, "receipt_path": str(receipt_path), "ok": True}


def scan_downloads_for_instagram_zips(
    downloads_dir: Path | None = None,
    *,
    config_path: Path | None = None,
) -> list[dict[str, str]]:
    """Scan local Downloads directory for matching Meta export ZIP archives (read-only discovery)."""
    dl = downloads_dir or (Path.home() / "Downloads")
    if not dl.is_dir():
        return []
    accounts, _ = load_instagram_accounts(config_path)
    matches: list[dict[str, str]] = []
    for zpath in sorted(dl.glob("instagram-*.zip")):
        lname = zpath.name.lower()
        matched_slug = "unassigned"
        for acc in accounts:
            handle = str(acc.get("ig_handle") or "").lower().lstrip("@")
            slug = str(acc.get("account_slug") or "")
            if handle and not handle.startswith("replace_with_") and handle in lname:
                matched_slug = slug
                break
        matches.append({"zip_path": str(zpath), "account_slug": matched_slug, "name": zpath.name})
    return matches


def trigger_hitl_instagram_request(
    account_slug: str,
    ig_handle: str,
    *,
    cdp_url: str = DEFAULT_CDP_URL,
    profiles_dir: Path = DEFAULT_IG_PROFILES_DIR,
) -> dict[str, Any]:
    """Attach to local Chrome CDP / per-account profile and open Meta DYI for HITL export request."""
    target_url = assert_allowed_instagram_url(META_DYI_URL)
    profile_dir = profiles_dir / account_slug
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = None
        attached = False
        try:
            browser = pw.chromium.connect_over_cdp(cdp_url, timeout=3000)
            attached = True
            context = browser.contexts[0] if browser.contexts else browser.new_context()
        except Exception:
            profile_dir.mkdir(parents=True, exist_ok=True)
            context = pw.chromium.launch_persistent_context(user_data_dir=str(profile_dir), headless=False)
        page = context.new_page()
        try:
            page.goto(target_url, wait_until="domcontentloaded")
            print(
                f"\n[HUMAN ACTION REQUIRED] Sign into Instagram account @{ig_handle} if prompted.\n"
                "  1. Click 'Create export' / 'Download your information'\n"
                "  2. Select: Download to device · All time · Format: JSON · Media: High\n"
                "  3. Categories: Messages, Comments, Content/Media, Connections, Account info\n"
                f"  4. Save the ready archive to ~/Downloads/ or {DEFAULT_IG_EXPORTS_ROOT / account_slug}/"
            )
            input("Press ENTER once export request is submitted... ")
        finally:
            if not attached and context is not None:
                context.close()
    return {
        "ok": True,
        "account_slug": account_slug,
        "ig_handle": ig_handle,
        "status": "operator_requested",
        "dyi_url": target_url,
        "recorded_at_utc": datetime.now(UTC).isoformat(),
    }


__all__ = [
    "ALLOWED_INSTAGRAM_DOMAINS",
    "DEFAULT_IG_ACCOUNTS_YAML",
    "DEFAULT_IG_EXPORTS_ROOT",
    "DisallowedDomainError",
    "META_DYI_URL",
    "UnsafeArchiveError",
    "assert_allowed_instagram_url",
    "build_instagram_export_plan",
    "ingest_downloaded_instagram_zip",
    "load_instagram_accounts",
    "safe_extract_zip",
    "scan_downloads_for_instagram_zips",
    "trigger_hitl_instagram_request",
]
