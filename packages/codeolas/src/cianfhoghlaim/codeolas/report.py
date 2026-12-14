"""Markdown digest of what changed, grouped by domain."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from . import store
from .catalog import load_catalog
from .models import SourceKind
from .paths import home_dir

DOMAIN_TITLES = {
    "software_stack": "Software stack",
    "tuatha_history": "Tuatha — Celtic history",
    "tuatha_media": "Tuatha — media (local only)",
    "lineage": "Lineage (Mac an Déisigh Uí Liatháin)",
    "education": "Education",
}


def _clipping_table(latest: dict[str, dict[str, Any]]) -> list[str]:
    rows = []
    for s in load_catalog():
        if s.kind != SourceKind.WIKIPEDIA_PAGE or s.clipping is None:
            continue
        summ = (latest.get(s.id) or {}).get("summary") or {}
        if not summ:
            rows.append(f"| {s.title} | — | — | not synced yet |")
            continue
        edits = summ.get("edits_since_clipped") or []
        status = (
            f"**edited since clipped ({len(edits)}{'+' if len(edits) >= 50 else ''} edits)**"
            if summ.get("edited_since_clipped")
            else "up to date"
        )
        clipped = (summ.get("clipped_at") or "—")[:10]
        rev = f"[{summ.get('revid')}]({(latest.get(s.id) or {}).get('url')}) ({(summ.get('rev_timestamp') or '')[:10]})"
        rows.append(f"| {s.title} | {clipped} | {rev} | {status} |")
    if not rows:
        return []
    return [
        "## Clipping freshness",
        "",
        "| Page | Clipped | Latest revision | Status |",
        "|:--|:--|:--|:--|",
        *rows,
        "",
    ]


def build_report(since: datetime) -> str:
    catalog = load_catalog()
    titles = {s.id: s.title for s in catalog}
    # ignore history for ids that have since been removed from the catalog
    changes = [c for c in store.changes_since(since) if c["source_id"] in titles]
    latest = {k: v for k, v in store.latest_snapshots().items() if k in titles}
    by_domain: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for c in changes:
        by_domain[c["domain"]].append(c)

    n_err = sum(1 for c in changes if c["kind"] == "error")
    out = [
        f"# Códeolas report — {datetime.now(UTC):%Y-%m-%d %H:%M} UTC",
        "",
        f"Changes since {since:%Y-%m-%d %H:%M} UTC: **{len(changes) - n_err}** "
        f"(errors: {n_err}) across {len(latest)} tracked sources.",
        "",
    ]
    out += _clipping_table(latest)
    for domain in DOMAIN_TITLES:
        items = by_domain.get(domain)
        if not items:
            continue
        out += [f"## {DOMAIN_TITLES[domain]}", ""]
        for c in items:
            icon = {"new": "🆕", "updated": "🔄", "error": "⚠️"}.get(c["kind"], "•")
            url = (latest.get(c["source_id"]) or {}).get("url")
            name = titles.get(c["source_id"], c["source_id"])
            link = f"[{name}]({url})" if url else name
            out.append(f"- {icon} {link} — {c['headline']}")
            if c.get("diff") and c["kind"] == "updated":
                out += ["", "  <details><summary>diff</summary>", "", "  ```diff"]
                out += [f"  {ln}" for ln in c["diff"].splitlines()[:60]]
                out += ["  ```", "", "  </details>", ""]
        out.append("")
    return "\n".join(out).rstrip() + "\n"


def write_report(since: datetime, path: Path | None = None) -> Path:
    path = path or home_dir() / "reports" / f"{datetime.now(UTC):%Y-%m-%d}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(build_report(since), encoding="utf-8")
    return path
