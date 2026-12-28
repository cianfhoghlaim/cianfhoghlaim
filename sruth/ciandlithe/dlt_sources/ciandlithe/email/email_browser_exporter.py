"""Human-in-the-Loop (HITL) Chrome CDP / Playwright Email Export Assistant (`sruth/ciandlithe`).

Follows the safety architecture of `dlt_sources/local/_ai_provider_browser.py`:
  1. Strict HTTPS domain allowlist covering ONLY Hotmail/Outlook.com, M365, Gmail/Takeout,
     and Apple iCloud / Privacy portals.
  2. Never stores or types passwords, never bypasses CAPTCHAs, Turnstile, or MFA.
  3. Attaches to your local authenticated Chrome over CDP (`127.0.0.1:9222`) or a
     gitignored profile under `stedding/browser_profiles/ciandlithe_email_export/`.
  4. Writes SHA-256 custody receipts alongside harvested `.html`/archive exports.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

REPO_ROOT = Path(__file__).resolve().parents[5]
DEV_ROOT = REPO_ROOT.parent
DEFAULT_STEDDING_ROOT = Path(os.environ.get("CIANFHOGHLAIM_STEDDING_ROOT", str(DEV_ROOT / "stedding")))
DEFAULT_CDP_URL = os.environ.get("CIANDLITHE_EMAIL_CDP_URL", "http://127.0.0.1:9222")
DEFAULT_BROWSER_PROFILE = DEFAULT_STEDDING_ROOT / "browser_profiles" / "ciandlithe_email_export"
DEFAULT_EXPORTS_ROOT = DEFAULT_STEDDING_ROOT / "dlithe_vault" / "email_exports"

ALLOWED_EMAIL_EXPORT_DOMAINS: frozenset[str] = frozenset(
    {
        "outlook.live.com",
        "outlook.office.com",
        "outlook.office365.com",
        "takeout.google.com",
        "mail.google.com",
        "privacy.apple.com",
        "www.icloud.com",
    }
)

PROVIDER_EXPORT_URLS: dict[str, str] = {
    "hotmail_outlook_com": "https://outlook.live.com/mail/0/options/general/export",
    "microsoft_365": "https://outlook.office.com/mail/0/options/general/export",
    "gmail": "https://takeout.google.com/settings/takeout/custom/gmail",
    "icloud_mail": "https://privacy.apple.com/",
}

WEBMAIL_SEARCH_URLS: dict[str, str] = {
    "hotmail_outlook_com": "https://outlook.live.com/mail/0/",
    "microsoft_365": "https://outlook.office.com/mail/0/",
    "gmail": "https://mail.google.com/mail/u/0/",
    "icloud_mail": "https://www.icloud.com/mail/",
}


class DisallowedDomainError(ValueError):
    """Raised when an email export browser action targets a host outside the strict allowlist."""


def assert_allowed_email_url(url: str) -> str:
    """Ensure `url` uses HTTPS and belongs to `ALLOWED_EMAIL_EXPORT_DOMAINS`."""
    parsed = urlparse((url or "").strip())
    host = (parsed.hostname or "").lower()
    if parsed.scheme.lower() != "https" or host not in ALLOWED_EMAIL_EXPORT_DOMAINS:
        raise DisallowedDomainError(
            f"Blocked navigation to {url!r}: host {host!r} is not in {sorted(ALLOWED_EMAIL_EXPORT_DOMAINS)}."
        )
    return url


def build_browser_export_plan(
    provider: str,
    account_slug: str,
    compiled_queries: list[str] | None = None,
    *,
    exports_root: Path = DEFAULT_EXPORTS_ROOT,
) -> dict[str, Any]:
    """Build a deterministic HITL browser export plan without launching Chrome."""
    export_url = PROVIDER_EXPORT_URLS.get(provider)
    search_url = WEBMAIL_SEARCH_URLS.get(provider)
    if not export_url or not search_url:
        raise ValueError(f"Unsupported email provider for browser export: {provider!r}")
    assert_allowed_email_url(export_url)
    assert_allowed_email_url(search_url)
    target_dir = exports_root / account_slug
    return {
        "ok": True,
        "provider": provider,
        "account_slug": account_slug,
        "bulk_export_url": export_url,
        "webmail_search_url": search_url,
        "destination_dir": str(target_dir),
        "compiled_queries": list(compiled_queries or []),
        "hitl_sign_in_required": True,
        "automates_passwords_or_mfa": False,
        "clearance_zone": "PRIVATE_VAULT",
        "generated_at_utc": datetime.now(UTC).isoformat(),
    }


def record_export_archive_receipt(
    archive_path: Path,
    account_slug: str,
    provider: str,
    *,
    receipts_dir: Path | None = None,
) -> dict[str, Any]:
    """Compute SHA-256 chain-of-custody receipt for a downloaded mailbox archive."""
    digest = hashlib.sha256()
    with archive_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    sha = digest.hexdigest()
    receipt = {
        "account_slug": account_slug,
        "provider": provider,
        "archive_name": archive_path.name,
        "archive_path": str(archive_path),
        "size_bytes": archive_path.stat().st_size,
        "sha256": sha,
        "clearance_zone": "PRIVATE_VAULT",
        "recorded_at_utc": datetime.now(UTC).isoformat(),
    }
    target_dir = receipts_dir or (archive_path.parent / "_custody_receipts")
    target_dir.mkdir(parents=True, exist_ok=True)
    receipt_path = target_dir / f"{archive_path.stem}.receipt.json"
    receipt_path.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return {**receipt, "receipt_path": str(receipt_path)}


def trigger_bulk_mailbox_export(
    provider: str,
    account_slug: str,
    *,
    cdp_url: str = DEFAULT_CDP_URL,
    profile_dir: Path = DEFAULT_BROWSER_PROFILE,
    exports_root: Path = DEFAULT_EXPORTS_ROOT,
) -> dict[str, Any]:
    """Open the provider mailbox export page in local Chrome CDP and pause for human sign-in."""
    plan = build_browser_export_plan(provider, account_slug, exports_root=exports_root)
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
            page.goto(assert_allowed_email_url(plan["bulk_export_url"]), wait_until="domcontentloaded")
            print(
                f"\n[HUMAN ACTION REQUIRED] Sign into {provider} ({account_slug}) if prompted, "
                f"confirm the mailbox export, and save the archive to:\n  {plan['destination_dir']}"
            )
            input("Press ENTER once export is triggered... ")
        finally:
            if not attached and context is not None:
                context.close()
    return {**plan, "status": "operator_triggered"}


__all__ = [
    "ALLOWED_EMAIL_EXPORT_DOMAINS",
    "DisallowedDomainError",
    "PROVIDER_EXPORT_URLS",
    "WEBMAIL_SEARCH_URLS",
    "assert_allowed_email_url",
    "build_browser_export_plan",
    "record_export_archive_receipt",
    "trigger_bulk_mailbox_export",
]
