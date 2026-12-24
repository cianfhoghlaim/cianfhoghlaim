#!/usr/bin/env python3
"""Read-only HTTP / optional Playwright 404 & soft-404 checker for Cianfhoghlaim sites.

Checks deployed public endpoints and optional Pangolin Integration API registered
resources for hard 404/5xx/TLS failures and soft-404s (e.g., HTTP 200 HTML error
pages or SPA `index.html` fallback returned on `/api/*`).

Strictly read-only (GET only). Never bypasses authentication, CAPTCHAs, or WAF rules.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_URLS: list[str] = [
    "https://demo.cianfhoghlaim.ie/",
    "https://demo.cianfhoghlaim.ie/education",
    "https://demo.cianfhoghlaim.ie/ciancheiltis",
    "https://demo.cianfhoghlaim.ie/cianchosaint",
    "https://demo.cianfhoghlaim.ie/ciandlithe",
    "https://demo.cianfhoghlaim.ie/mmo",
    "https://demo.cianfhoghlaim.ie/api/edge/health",
    "https://api.cianfhoghlaim.ie/api/health",
    "https://docs.cianfhoghlaim.ie/",
    "https://notebooks.cianfhoghlaim.ie/",
]

SOFT_404_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"<title[^>]*>[^<]*\b(404|not found|page not found)\b[^<]*</title>", re.I),
    re.compile(r"\b(page not found|404\s*[-–:]\s*not found|cannot get\s+/)\b", re.I),
)

USER_AGENT = "Cianfhoghlaim-404-Checker/1.0 (+read-only)"
MAX_BODY_SAMPLE_BYTES = 16_384


@dataclass
class CheckResult:
    url: str
    source: str
    mode: str
    status: int | None
    final_url: str | None
    content_type: str | None
    latency_ms: int
    classification: str  # ok | hard_404 | soft_404 | api_spa_fallback | server_error | client_error | auth_gated | tls_error | network_error | disabled_resource
    reason: str
    title: str | None = None
    console_errors: list[str] = field(default_factory=list)
    failed_requests: list[str] = field(default_factory=list)
    suggested_devtools_mcp: list[dict[str, Any]] = field(default_factory=list)


def _extract_title(html: str) -> str | None:
    match = re.search(r"<title[^>]*>(.*?)</title>", html, re.I | re.S)
    if not match:
        return None
    title = re.sub(r"\s+", " ", match.group(1)).strip()
    return title[:120] if title else None


def _is_api_path(url: str) -> bool:
    path = urllib.parse.urlsplit(url).path
    return path == "/api" or path.startswith("/api/")


def _suggest_devtools(url: str) -> list[dict[str, Any]]:
    return [
        {"tool": "chrome_navigate_page", "args": {"url": url}},
        {"tool": "chrome_list_network_requests", "args": {"resourceTypes": ["document", "xhr", "fetch"]}},
        {"tool": "chrome_list_console_messages", "args": {}},
        {"tool": "chrome_take_snapshot", "args": {"verbose": False}},
    ]


def _classify_response(
    url: str,
    status: int,
    content_type: str,
    body_text: str,
) -> tuple[str, str]:
    ctype = (content_type or "").lower()
    if status == 404:
        return "hard_404", "HTTP 404 Not Found"
    if status in (401, 403):
        return "auth_gated", f"HTTP {status} (protected/blocked — not bypassed)"
    if 500 <= status <= 599:
        return "server_error", f"HTTP {status} server error"
    if 400 <= status <= 499:
        return "client_error", f"HTTP {status} client error"

    if status == 200 and "text/html" in ctype:
        if _is_api_path(url):
            return (
                "api_spa_fallback",
                "HTTP 200 text/html returned on /api/* path (likely SPA index.html fallback)",
            )
        for pattern in SOFT_404_PATTERNS:
            if pattern.search(body_text):
                return "soft_404", f"HTTP 200 HTML matched soft-404 pattern ({pattern.pattern[:48]}...)"

    return "ok", f"HTTP {status}"


def probe_http(url: str, source: str, timeout: float) -> CheckResult:
    start = time.monotonic()
    req = urllib.request.Request(
        url,
        method="GET",
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/json;q=0.9,*/*;q=0.5"},
    )
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            status = getattr(resp, "status", resp.getcode())
            final_url = resp.geturl()
            content_type = resp.headers.get("Content-Type", "")
            raw = resp.read(MAX_BODY_SAMPLE_BYTES)
            text = raw.decode("utf-8", errors="replace")
            latency_ms = int((time.monotonic() - start) * 1000)
            classification, reason = _classify_response(url, status, content_type, text)
            title = _extract_title(text) if "text/html" in content_type.lower() else None
            return CheckResult(
                url=url,
                source=source,
                mode="http",
                status=status,
                final_url=final_url,
                content_type=content_type or None,
                latency_ms=latency_ms,
                classification=classification,
                reason=reason,
                title=title,
                suggested_devtools_mcp=_suggest_devtools(url) if classification != "ok" else [],
            )
    except urllib.error.HTTPError as exc:
        latency_ms = int((time.monotonic() - start) * 1000)
        content_type = exc.headers.get("Content-Type", "") if exc.headers else ""
        try:
            text = exc.read(MAX_BODY_SAMPLE_BYTES).decode("utf-8", errors="replace")
        except Exception:
            text = ""
        classification, reason = _classify_response(url, exc.code, content_type, text)
        return CheckResult(
            url=url,
            source=source,
            mode="http",
            status=exc.code,
            final_url=getattr(exc, "url", url),
            content_type=content_type or None,
            latency_ms=latency_ms,
            classification=classification,
            reason=reason,
            title=_extract_title(text) if "text/html" in content_type.lower() else None,
            suggested_devtools_mcp=_suggest_devtools(url) if classification not in ("ok", "auth_gated") else [],
        )
    except urllib.error.URLError as exc:
        latency_ms = int((time.monotonic() - start) * 1000)
        err_reason = str(exc.reason)
        if isinstance(exc.reason, ssl.SSLError) or "CERTIFICATE_VERIFY_FAILED" in err_reason or "SSL" in err_reason.upper():
            classification = "tls_error"
        else:
            classification = "network_error"
        return CheckResult(
            url=url,
            source=source,
            mode="http",
            status=None,
            final_url=None,
            content_type=None,
            latency_ms=latency_ms,
            classification=classification,
            reason=err_reason,
            suggested_devtools_mcp=_suggest_devtools(url),
        )
    except Exception as exc:  # pragma: no cover - defensive fallback
        latency_ms = int((time.monotonic() - start) * 1000)
        return CheckResult(
            url=url,
            source=source,
            mode="http",
            status=None,
            final_url=None,
            content_type=None,
            latency_ms=latency_ms,
            classification="network_error",
            reason=f"{type(exc).__name__}: {exc}",
            suggested_devtools_mcp=_suggest_devtools(url),
        )


def probe_browser(url: str, source: str, timeout: float) -> CheckResult:
    """Optional Playwright Chromium probe; caller ensures playwright is importable."""
    from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]

    start = time.monotonic()
    console_errors: list[str] = []
    failed_requests: list[str] = []
    timeout_ms = int(timeout * 1000)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(user_agent=USER_AGENT)
            page = context.new_page()
            page.on(
                "console",
                lambda msg: console_errors.append(msg.text[:240]) if msg.type == "error" else None,
            )
            page.on(
                "response",
                lambda res: failed_requests.append(f"{res.status} {res.url}")
                if res.status >= 400
                else None,
            )
            resp = page.goto(url, wait_until="domcontentloaded", timeout=timeout_ms)
            page.wait_for_timeout(500)
            status = resp.status if resp else None
            content_type = (resp.headers.get("content-type", "") if resp else "") or ""
            final_url = page.url
            html = page.content()[:MAX_BODY_SAMPLE_BYTES]
            title = page.title()[:120] if page.title() else None
            browser.close()
        latency_ms = int((time.monotonic() - start) * 1000)
        if status is None:
            classification, reason = "network_error", "No document response received"
        else:
            classification, reason = _classify_response(url, status, content_type, html)
        return CheckResult(
            url=url,
            source=source,
            mode="browser",
            status=status,
            final_url=final_url,
            content_type=content_type or None,
            latency_ms=latency_ms,
            classification=classification,
            reason=reason,
            title=title,
            console_errors=console_errors[:10],
            failed_requests=failed_requests[:10],
            suggested_devtools_mcp=_suggest_devtools(url) if classification not in ("ok", "auth_gated") else [],
        )
    except Exception as exc:
        latency_ms = int((time.monotonic() - start) * 1000)
        msg = str(exc)
        classification = "tls_error" if "SSL" in msg.upper() or "CERT" in msg.upper() else "network_error"
        return CheckResult(
            url=url,
            source=source,
            mode="browser",
            status=None,
            final_url=None,
            content_type=None,
            latency_ms=latency_ms,
            classification=classification,
            reason=f"{type(exc).__name__}: {msg[:240]}",
            console_errors=console_errors[:10],
            failed_requests=failed_requests[:10],
            suggested_devtools_mcp=_suggest_devtools(url),
        )


def _normalize_pangolin_api_url(raw_url: str) -> tuple[str, list[str]]:
    """Normalize Pangolin Integration API URL, stripping Swagger UI /v1/docs suffixes."""
    cleaned = raw_url.strip().rstrip("/")
    warnings: list[str] = []
    parsed = urllib.parse.urlsplit(cleaned)
    path = parsed.path.rstrip("/")

    for docs_suffix in ("/api/v1/docs", "/v1/docs"):
        if path.lower().endswith(docs_suffix):
            new_path = path[: -len(docs_suffix)]
            normalized = urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, new_path, "", "")).rstrip("/")
            warnings.append(
                f"Normalized Pangolin API URL from Swagger UI path ({docs_suffix}) to base URL: {normalized}"
            )
            return normalized, warnings

    return cleaned, warnings


def _fetch_pangolin_resources(timeout: float) -> tuple[list[tuple[str, bool, str]], list[str]]:
    """Query Pangolin Integration API read-only for registered resource hostnames.

    Accepts either PANGOLIN_INTEGRATIONS_API_URL (plural) or
    PANGOLIN_INTEGRATION_API_URL (singular). Never logs PANGOLIN_API_KEY.

    Returns ([(url, enabled, label), ...], warnings).
    """
    plural_url = os.environ.get("PANGOLIN_INTEGRATIONS_API_URL", "").strip()
    singular_url = os.environ.get("PANGOLIN_INTEGRATION_API_URL", "").strip()
    raw_base_url = plural_url or singular_url
    api_key = os.environ.get("PANGOLIN_API_KEY", "").strip()
    org_id = os.environ.get("PANGOLIN_ORG_ID", "").strip()

    missing = [
        name
        for name, val in (
            ("PANGOLIN_INTEGRATIONS_API_URL (or PANGOLIN_INTEGRATION_API_URL)", raw_base_url),
            ("PANGOLIN_API_KEY", api_key),
            ("PANGOLIN_ORG_ID", org_id),
        )
        if not val
    ]
    if missing:
        return [], [f"Skipping --pangolin-api: missing env var(s): {', '.join(missing)}"]

    base_url, norm_warnings = _normalize_pangolin_api_url(raw_base_url)

    # Integration API docs (`Enable Integration API.md`) expose /v1 on port 3003;
    # keep /api/v1 fallback for control-plane proxy deployments.
    quoted_org = urllib.parse.quote(org_id, safe="")
    if base_url.endswith("/v1") or base_url.endswith("/api/v1"):
        candidates = [f"{base_url}/org/{quoted_org}/resources"]
    else:
        candidates = [
            f"{base_url}/v1/org/{quoted_org}/resources",
            f"{base_url}/api/v1/org/{quoted_org}/resources",
        ]

    ctx = ssl.create_default_context()
    last_err = ""
    payload: Any = None
    for endpoint in candidates:
        req = urllib.request.Request(
            endpoint,
            method="GET",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                payload = json.loads(resp.read().decode("utf-8", errors="replace"))
                break
        except urllib.error.HTTPError as exc:
            last_err = f"{endpoint} -> HTTP {exc.code}"
            if exc.code in (401, 403):
                return [], norm_warnings + [f"Pangolin API auth failed ({last_err}); continuing without Pangolin discovery."]
        except Exception as exc:
            last_err = f"{endpoint} -> {type(exc).__name__}: {exc}"

    if payload is None:
        return [], norm_warnings + [f"Could not read Pangolin resources ({last_err}); continuing without Pangolin discovery."]

    data = payload.get("data", payload) if isinstance(payload, dict) else payload
    if isinstance(data, dict):
        items = data.get("resources", [])
    elif isinstance(data, list):
        items = data
    else:
        items = []

    discovered: list[tuple[str, bool, str]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        domain = item.get("fullDomain") or item.get("domain") or item.get("full_domain")
        if not domain or not isinstance(domain, str):
            continue
        enabled = bool(item.get("enabled", True))
        name = str(item.get("name") or item.get("niceId") or domain)
        protocol = "http" if str(item.get("protocol", "https")).lower() == "http" and not item.get("ssl", True) else "https"
        url = domain if domain.startswith(("http://", "https://")) else f"{protocol}://{domain}/"
        discovered.append((url, enabled, name))
    return discovered, norm_warnings


def _load_playwright_available() -> bool:
    try:
        import importlib.util

        return importlib.util.find_spec("playwright") is not None
    except Exception:
        return False


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read-only 404 & soft-404 probe for Cianfhoghlaim web endpoints and optional Pangolin resources.",
    )
    parser.add_argument(
        "--urls",
        nargs="+",
        default=None,
        help="Explicit URLs to check (defaults to core Cianfhoghlaim public endpoints).",
    )
    parser.add_argument(
        "--pangolin-api",
        action="store_true",
        help="Discover additional hostnames via Pangolin Integration API (read-only).",
    )
    parser.add_argument(
        "--browser",
        action="store_true",
        help="Use Playwright Chromium when available (falls back cleanly to HTTP mode).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=12.0,
        help="Per-URL timeout in seconds (default: 12.0).",
    )
    parser.add_argument(
        "--json",
        dest="json_path",
        default=None,
        help="Write structured JSON diagnostic report to this path.",
    )
    parser.add_argument(
        "--fail-on-404",
        action="store_true",
        help="Exit non-zero (1) if any hard 404, soft 404, SPA /api fallback, 5xx, TLS, or network error is found.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    warnings: list[str] = []

    use_browser = False
    if args.browser:
        if _load_playwright_available():
            use_browser = True
        else:
            warnings.append("Playwright is not installed; falling back cleanly to stdlib HTTP mode.")

    targets: list[tuple[str, str, bool]] = [(u, "cli" if args.urls else "default", True) for u in (args.urls or DEFAULT_URLS)]
    seen = {t[0] for t in targets}

    if args.pangolin_api:
        discovered, api_warnings = _fetch_pangolin_resources(args.timeout)
        warnings.extend(api_warnings)
        for url, enabled, name in discovered:
            if url in seen:
                continue
            seen.add(url)
            targets.append((url, f"pangolin:{name}", enabled))

    results: list[CheckResult] = []
    for url, source, enabled in targets:
        if not enabled:
            results.append(
                CheckResult(
                    url=url,
                    source=source,
                    mode="pangolin-meta",
                    status=None,
                    final_url=None,
                    content_type=None,
                    latency_ms=0,
                    classification="disabled_resource",
                    reason="Resource is registered in Pangolin but disabled",
                    suggested_devtools_mcp=[],
                )
            )
            continue
        res = probe_browser(url, source, args.timeout) if use_browser else probe_http(url, source, args.timeout)
        results.append(res)

    failing_classes = {"hard_404", "soft_404", "api_spa_fallback", "server_error", "tls_error", "network_error", "disabled_resource"}
    counts: dict[str, int] = {}
    for r in results:
        counts[r.classification] = counts.get(r.classification, 0) + 1
    failing_count = sum(1 for r in results if r.classification in failing_classes)

    report: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "browser" if use_browser else "http",
        "total_checked": len(results),
        "failing_count": failing_count,
        "summary_by_classification": counts,
        "warnings": warnings,
        "results": [asdict(r) for r in results],
    }

    if args.json_path:
        out_path = Path(args.json_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    for w in warnings:
        print(f"WARN: {w}", file=sys.stderr)

    print(f"Checked {len(results)} URL(s) in {report['mode']} mode — {failing_count} failing")
    for r in results:
        code = str(r.status) if r.status is not None else "ERR"
        print(f"  [{r.classification:17s}] {code:>3s} {r.latency_ms:>4d}ms  {r.url}  ({r.reason})")

    if args.fail_on_404 and failing_count > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
