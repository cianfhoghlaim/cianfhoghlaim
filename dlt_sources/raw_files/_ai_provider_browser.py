"""Human-in-the-Loop (HITL) Chrome CDP / Playwright automation for AI migration.

Safety rules (per `.agents/skills/browser-tools/SKILL.md`):
1. Strict domain allowlist (`chatgpt.com`, `privacy.openai.com`, `claude.ai`,
   `privacy.anthropic.com`, `gemini.google.com`). Any navigation outside this
   allowlist raises `DisallowedDomainError`.
2. Never inline passwords/credentials or bypass CAPTCHAs, Turnstile, or MFA.
   Connects to your local authenticated Chrome over CDP (`http://127.0.0.1:9222`)
   or a persistent profile under `stedding/browser_profiles/ai_migration/` and
   pauses cleanly via `wait_for_human_gate()` whenever sign-in, MFA, email
   verification, or final deletion confirmation is required.
3. Consumer deletion flows are hard-gated by `assert_erasure_gate()` and default
   to `dry_run=True`.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import structlog

from ._ai_provider_api import append_erasure_audit_event, assert_erasure_gate
from ._ai_provider_parsers import ExportVerificationReceipt, ProviderName

logger = structlog.get_logger(__name__)

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CDP_URL = os.environ.get("AI_MIGRATION_CDP_URL", "http://127.0.0.1:9222")
DEFAULT_BROWSER_PROFILE = REPO_ROOT / "stedding" / "browser_profiles" / "ai_migration"

ALLOWED_DOMAINS: frozenset[str] = frozenset(
    {
        "chatgpt.com",
        "privacy.openai.com",
        "claude.ai",
        "privacy.anthropic.com",
        "gemini.google.com",
    }
)

PROVIDER_URLS: dict[str, str] = {
    "openai_app": "https://chatgpt.com/#settings/DataControls",
    "openai_privacy": "https://privacy.openai.com/policies",
    "anthropic_app": "https://claude.ai/settings/data-privacy-controls",
    "anthropic_account": "https://claude.ai/settings/account",
    "anthropic_privacy": "https://privacy.anthropic.com/",
    "gemini_app": "https://gemini.google.com/app",
}


class DisallowedDomainError(ValueError):
    """Raised when navigation targets a host outside `ALLOWED_DOMAINS`."""


def assert_allowed_url(url: str) -> str:
    """Ensure `url` uses HTTPS and belongs to `ALLOWED_DOMAINS`."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host not in ALLOWED_DOMAINS:
        raise DisallowedDomainError(
            f"Navigation blocked for URL {url!r}: host {host!r} is not in {sorted(ALLOWED_DOMAINS)}."
        )
    return url


def wait_for_human_gate(prompt: str) -> None:
    """Pause execution so the operator can complete sign-in, MFA, or final clicks."""
    print(f"\n[HUMAN ACTION REQUIRED] {prompt}")
    input("Press ENTER once you have completed this step in Chrome... ")


@contextmanager
def open_migration_page(
    *,
    cdp_url: str = DEFAULT_CDP_URL,
    profile_dir: Path = DEFAULT_BROWSER_PROFILE,
) -> Iterator[Any]:
    """Attach to local Chrome over CDP, falling back to a persistent Chromium profile."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Playwright is not installed. Run `uv add playwright && uv run playwright install chromium` "
            "or attach to an existing Chrome instance with Playwright installed."
        ) from exc

    with sync_playwright() as pw:
        browser = None
        context = None
        attached_via_cdp = False
        try:
            browser = pw.chromium.connect_over_cdp(cdp_url, timeout=3000)
            attached_via_cdp = True
            context = browser.contexts[0] if browser.contexts else browser.new_context()
            logger.info("ai_migration.browser_attached_cdp", cdp_url=cdp_url)
        except Exception:
            profile_dir.mkdir(parents=True, exist_ok=True)
            context = pw.chromium.launch_persistent_context(
                user_data_dir=str(profile_dir),
                headless=False,
            )
            logger.info("ai_migration.browser_launched_persistent", profile_dir=str(profile_dir))

        page = context.new_page()
        try:
            yield page
        finally:
            if not attached_via_cdp and context is not None:
                context.close()


def trigger_consumer_export(
    provider: ProviderName,
    *,
    cdp_url: str = DEFAULT_CDP_URL,
    profile_dir: Path = DEFAULT_BROWSER_PROFILE,
) -> None:
    """Guide the operator through triggering a consumer data export in Chrome."""
    target_url = (
        PROVIDER_URLS["openai_app"]
        if provider == "openai"
        else PROVIDER_URLS["anthropic_app"]
    )
    assert_allowed_url(target_url)

    with open_migration_page(cdp_url=cdp_url, profile_dir=profile_dir) as page:
        page.goto(target_url, wait_until="domcontentloaded")
        if provider == "openai":
            wait_for_human_gate(
                "Sign into ChatGPT if prompted, open Settings -> Data Controls -> Export Data, "
                "and click 'Confirm export'. Save the emailed `.zip` into "
                "`stedding/ai_provider_exports/openai/<YYYY-MM-DD>/`."
            )
        else:
            wait_for_human_gate(
                "Sign into Claude if prompted, open Settings -> Privacy -> Export Data, "
                "and confirm the export. Save the emailed `.zip` into "
                "`stedding/ai_provider_exports/anthropic/<YYYY-MM-DD>/`."
            )


def assist_gemini_import(
    zip_paths: list[Path],
    memory_summary_path: Path | None = None,
    *,
    cdp_url: str = DEFAULT_CDP_URL,
    profile_dir: Path = DEFAULT_BROWSER_PROFILE,
) -> None:
    """Open `gemini.google.com` and guide the operator through `.zip` & memory import."""
    target_url = assert_allowed_url(PROVIDER_URLS["gemini_app"])
    with open_migration_page(cdp_url=cdp_url, profile_dir=profile_dir) as page:
        page.goto(target_url, wait_until="domcontentloaded")
        print("\n=== Gemini Handoff Artifacts ===")
        for zp in zip_paths:
            print(f"  - Verified .zip for Chat History upload: {zp}")
        if memory_summary_path and memory_summary_path.exists():
            print(f"  - Reviewed Memory Summary (paste into 'Import memory to Gemini'): {memory_summary_path}")
        wait_for_human_gate(
            "In gemini.google.com -> Settings:\n"
            "  1. Open 'Import memory to Gemini' and paste your reviewed `memory_summary.md`.\n"
            "  2. Open Chat History / Import and upload the verified `.zip` archive(s) listed above."
        )


def assist_consumer_deletion(
    provider: ProviderName,
    receipt: ExportVerificationReceipt,
    audit_path: Path,
    *,
    duckdb_path: Path | None = None,
    require_duckdb_rows: bool = True,
    dry_run: bool = True,
    cdp_url: str = DEFAULT_CDP_URL,
    profile_dir: Path = DEFAULT_BROWSER_PROFILE,
) -> dict[str, Any]:
    """Hard-gated HITL browser helper for consumer account deletion + GDPR portal."""
    assert_erasure_gate(
        receipt,
        duckdb_path=duckdb_path,
        require_duckdb_rows=require_duckdb_rows,
    )

    app_url = assert_allowed_url(
        PROVIDER_URLS["openai_app"] if provider == "openai" else PROVIDER_URLS["anthropic_account"]
    )
    privacy_url = assert_allowed_url(
        PROVIDER_URLS["openai_privacy"] if provider == "openai" else PROVIDER_URLS["anthropic_privacy"]
    )

    if dry_run:
        return append_erasure_audit_event(
            audit_path,
            provider=provider,
            action="consumer_ui_deletion",
            target_id=app_url,
            status="dry_run_planned",
            dry_run=True,
            archive_sha256=receipt.archive_sha256,
            detail=f"Verified gate passed. Would open {app_url} and {privacy_url} for HITL deletion.",
        )

    print(
        "\n[PREREQUISITE CHECKLIST] Before deleting your account:\n"
        "  1. Cancel any active Plus / Pro / Max / Apple App Store / Google Play subscription.\n"
        "  2. Confirm your Gemini import & local DuckLake archive are complete.\n"
    )
    with open_migration_page(cdp_url=cdp_url, profile_dir=profile_dir) as page:
        page.goto(app_url, wait_until="domcontentloaded")
        wait_for_human_gate(
            f"Complete in-app account deletion for {provider.upper()} (Settings -> Account -> Delete Account)."
        )
        page.goto(privacy_url, wait_until="domcontentloaded")
        wait_for_human_gate(
            f"Submit the generated GDPR Article 17 erasure request at {privacy_url}."
        )

    return append_erasure_audit_event(
        audit_path,
        provider=provider,
        action="consumer_ui_deletion",
        target_id=app_url,
        status="operator_confirmed",
        dry_run=False,
        archive_sha256=receipt.archive_sha256,
        detail=f"Operator confirmed HITL deletion at {app_url} and privacy portal {privacy_url}.",
    )
