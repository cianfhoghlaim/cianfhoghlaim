"""Compare a new snapshot with the previous one and describe the change."""

from __future__ import annotations

import difflib
from typing import Any

from .models import Change, ChangeKind, Snapshot, Source, SourceKind

MAX_DIFF_CHARS = 4000


def unified(prev: str | None, new: str | None, *, context: int = 1) -> str | None:
    if prev is None or new is None:
        return None
    lines = list(
        difflib.unified_diff(
            prev.splitlines(), new.splitlines(), "previous", "current", n=context, lineterm=""
        )
    )
    if not lines:
        return None
    text = "\n".join(lines)
    return text if len(text) <= MAX_DIFF_CHARS else text[:MAX_DIFF_CHARS] + "\n… (truncated)"


def _line_counts(prev: str | None, new: str | None) -> tuple[int, int]:
    if prev is None or new is None:
        return (0, 0)
    added = removed = 0
    for ln in difflib.ndiff(prev.splitlines(), new.splitlines()):
        if ln.startswith("+ "):
            added += 1
        elif ln.startswith("- "):
            removed += 1
    return added, removed


def _manifest(content: str | None) -> dict[str, str]:
    out: dict[str, str] = {}
    for ln in (content or "").splitlines():
        path, _, rest = ln.partition("\t")
        out[path] = rest.split("\t", 1)[0]
    return out


def headline(
    source: Source, prev: dict[str, Any] | None, new: Snapshot
) -> tuple[str, dict[str, Any]]:
    s = new.summary
    p = (prev or {}).get("summary") or {}
    match source.kind:
        case SourceKind.GITHUB_REPO:
            parts: list[str] = []
            old_rel = (p.get("latest_release") or {}).get("tag") or p.get("latest_tag")
            new_rel = (s.get("latest_release") or {}).get("tag") or s.get("latest_tag")
            if new_rel and new_rel != old_rel:
                parts.append(f"release {old_rel or '—'} → {new_rel}")
            old_shas = {c["sha"] for c in p.get("recent_commits") or []}
            fresh = [c for c in s.get("recent_commits") or [] if c["sha"] not in old_shas]
            if fresh:
                n = f"{len(fresh)}{'+' if len(fresh) >= 10 else ''}"
                parts.append(f"{n} new commit(s), latest: {fresh[0]['message']}")
            return ("; ".join(parts) or "repository updated", {"new_commits": fresh[:10]})
        case SourceKind.WIKIPEDIA_PAGE:
            extra: dict[str, Any] = {}
            text = f"rev {p.get('revid', '—')} → {s.get('revid')} by {s.get('rev_user')}"
            if s.get("rev_comment"):
                text += f": {s['rev_comment']}"
            if s.get("edited_since_clipped"):
                extra["edits_since_clipped"] = len(s.get("edits_since_clipped") or [])
                text += f" — edited since you clipped it ({extra['edits_since_clipped']} edits)"
            return text, extra
        case SourceKind.DOCS_SITE:
            a, r = _line_counts((prev or {}).get("content"), new.content)
            return (f"content changed (+{a}/-{r} lines)" if a or r else "content changed"), {}
        case SourceKind.BLOG_FEED:
            old_urls = set(p.get("latest_urls") or [])
            new_urls = list(s.get("latest_urls") or [])
            new_titles = list(s.get("latest_titles") or [])
            fresh_count = sum(1 for u in new_urls if u not in old_urls)
            latest = new_titles[0] if new_titles else "feed updated"
            label = f"{fresh_count} new article(s), latest: {latest}" if fresh_count else f"articles updated ({s.get('article_count', 0)} tracked)"
            return label, {"article_count": s.get("article_count", 0), "latest_urls": new_urls[:5]}
        case SourceKind.LOCAL_PATH | SourceKind.MEDIA_DIR:
            old, cur = _manifest((prev or {}).get("content")), _manifest(new.content)
            added = sorted(set(cur) - set(old))
            removed = sorted(set(old) - set(cur))
            modified = sorted(k for k in set(cur) & set(old) if cur[k] != old[k])
            return (
                f"+{len(added)} / -{len(removed)} / ~{len(modified)} files",
                {"added": added[:50], "removed": removed[:50], "modified": modified[:50]},
            )
    return "changed", {}


def compare(source: Source, prev: dict[str, Any] | None, new: Snapshot) -> Change | None:
    """Return a Change, or None when the fingerprint is unchanged."""
    if prev is not None and prev.get("fingerprint") == new.fingerprint:
        return None
    if prev is None:
        label = f" ({new.version_label})" if new.version_label else ""
        return Change(
            source_id=source.id,
            domain=source.domain,
            detected_at=new.taken_at,
            kind=ChangeKind.NEW,
            new_fingerprint=new.fingerprint,
            headline=f"first snapshot{label}",
        )
    text, details = headline(source, prev, new)
    diff = None if source.private else unified(prev.get("content"), new.content)
    return Change(
        source_id=source.id,
        domain=source.domain,
        detected_at=new.taken_at,
        kind=ChangeKind.UPDATED,
        previous_fingerprint=prev.get("fingerprint"),
        new_fingerprint=new.fingerprint,
        headline=text,
        diff=diff,
        details=details,
    )
