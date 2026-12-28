#!/usr/bin/env python3
"""Antigravity SessionStart & PreInvocation zero-prompt formative recall hook.

Queries the local <150 ms SQLite FTS5 cache (`stedding/dev_telemetry/active_lessons_cache.db`,
built from DuckLake `cianfhoghlaim.dev_analytics.formative_learning_outcomes`) and injects
up to 5 relevant, sanitized directory-scoped engineering lessons directly into context
on `SessionStart` or turn-0 `PreInvocation` (`invocationNum == 0`).

Zero LLM calls, zero network egress, strict protojson output, always fails open.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
CACHE_DB_PATH = Path(
    os.getenv(
        "CIANFHOGHLAIM_LESSONS_CACHE_DB",
        str(REPO_ROOT / "stedding" / "dev_telemetry" / "active_lessons_cache.db"),
    )
)
_TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_/-]{2,}")
_STOPWORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "with",
        "that",
        "this",
        "from",
        "into",
        "use",
        "using",
        "make",
        "want",
        "also",
        "are",
        "not",
        "all",
        "our",
        "your",
        "can",
        "will",
        "have",
        "been",
        "what",
        "how",
        "when",
        "where",
        "plan",
    }
)


def extract_query_terms(text: str, *, max_terms: int = 8) -> list[str]:
    terms: list[str] = []
    seen: set[str] = set()
    for raw in _TOKEN_RE.findall(text or ""):
        token = raw.lower().replace("-", " ").replace("/", " ").strip()
        for part in token.split():
            if len(part) < 3 or part in _STOPWORDS or part in seen:
                continue
            seen.add(part)
            terms.append(part)
            if len(terms) >= max_terms:
                return terms
    return terms


def query_lessons(query_text: str, *, cache_path: Path | None = None, limit: int = 5) -> list[dict[str, str]]:
    db = cache_path or CACHE_DB_PATH
    if not db.is_file():
        return []
    terms = extract_query_terms(query_text)
    conn = sqlite3.connect(str(db), timeout=0.5)
    conn.row_factory = sqlite3.Row
    try:
        if terms:
            fts_query = " OR ".join(f'"{t}"*' for t in terms)
            rows = conn.execute(
                """
                SELECT l.directory_scope, l.primm_stage, l.evidence_rung,
                       l.pitfall_observed, l.corrective_pattern
                FROM lessons_fts f
                JOIN lessons l ON l.outcome_id = f.outcome_id
                WHERE lessons_fts MATCH ?
                LIMIT ?
                """,
                (fts_query, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT directory_scope, primm_stage, evidence_rung,
                       pitfall_observed, corrective_pattern
                FROM lessons
                ORDER BY recorded_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]
    except sqlite3.Error:
        return []
    finally:
        conn.close()


def format_injection_message(lessons: list[dict[str, str]]) -> str:
    if not lessons:
        return ""
    lines = ["[Recursive Formative Recall — Auto-injected from DuckLake dev_analytics]"]
    for row in lessons:
        lines.append(
            f"- `{row['directory_scope']}` ({row['evidence_rung']}): "
            f"{row['corrective_pattern']} [Pitfall: {row['pitfall_observed']}]"
        )
    return "\n".join(lines)


def handle_payload(payload: dict[str, Any], *, cache_path: Path | None = None) -> dict[str, Any]:
    event = str(payload.get("hookEventName") or "")
    # Debounce PreInvocation strictly to turn-0 so reminders never repeat per tool step.
    if event == "PreInvocation" and int(payload.get("invocationNum", 0)) != 0:
        return {"injectSteps": [], "terminationBehavior": ""}
    if event not in {"SessionStart", "PreInvocation"}:
        return {"injectSteps": [], "terminationBehavior": ""}

    last_input = str(payload.get("lastUserInput") or "")
    lessons = query_lessons(last_input, cache_path=cache_path, limit=5)
    if not lessons:
        return {"injectSteps": [], "terminationBehavior": ""}

    msg = format_injection_message(lessons)
    return {
        "injectSteps": [{"systemMessage": {"systemMessage": msg}}],
        "terminationBehavior": "",
    }


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
        out = handle_payload(payload)
    except Exception:
        out = {"injectSteps": [], "terminationBehavior": ""}
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
