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
EVAL_BRIEF_PATH = Path(
    os.getenv(
        "CIANFHOGHLAIM_EVAL_BRIEF_JSON",
        str(REPO_ROOT / "stedding" / "dev_telemetry" / "observability_eval_brief.json"),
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


def seed_academic_foundation_lessons(cache_path: Path | None = None) -> int:
    """Idempotently seed UoG CS/Maths schematics & module bridges into SQLite FTS5 cache."""
    db = cache_path or CACHE_DB_PATH
    db.parent.mkdir(parents=True, exist_ok=True)
    if str(REPO_ROOT) not in sys.path:
        sys.path.insert(0, str(REPO_ROOT))
    from schemas_src.academic_foundations import build_fts_lesson_rows

    rows = build_fts_lesson_rows()
    conn = sqlite3.connect(str(db), timeout=1.0)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS lessons (
                outcome_id TEXT PRIMARY KEY,
                directory_scope TEXT,
                primm_stage TEXT,
                evidence_rung TEXT,
                pitfall_observed TEXT,
                corrective_pattern TEXT,
                recorded_at TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS lessons_fts USING fts5(
                outcome_id UNINDEXED,
                directory_scope,
                pitfall_observed,
                corrective_pattern
            )
            """
        )
        for r in rows:
            conn.execute(
                """
                INSERT OR REPLACE INTO lessons
                (outcome_id, directory_scope, primm_stage, evidence_rung,
                 pitfall_observed, corrective_pattern, recorded_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    r["outcome_id"],
                    r["directory_scope"],
                    r["primm_stage"],
                    r["evidence_rung"],
                    r["pitfall_observed"],
                    r["corrective_pattern"],
                    r["recorded_at"],
                ),
            )
            conn.execute("DELETE FROM lessons_fts WHERE outcome_id = ?", (r["outcome_id"],))
            conn.execute(
                """
                INSERT INTO lessons_fts
                (outcome_id, directory_scope, pitfall_observed, corrective_pattern)
                VALUES (?, ?, ?, ?)
                """,
                (
                    r["outcome_id"],
                    r["directory_scope"],
                    r["pitfall_observed"],
                    r["corrective_pattern"],
                ),
            )
        conn.commit()
        return len(rows)
    finally:
        conn.close()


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


def format_eval_brief_message(brief_path: Path | None = None) -> str:
    p = brief_path or EVAL_BRIEF_PATH
    if not p.is_file():
        return ""
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        passed = int(data.get("tracks_passed", 0))
        total = int(data.get("tracks_total", 0))
        mean = data.get("mean_composite_score", 0.0)
        failing = [t.get("track") for t in data.get("tracks", []) if not t.get("passed")]
        status = "ALL_PASSED" if data.get("all_passed") else f"REGRESSION({','.join(str(x) for x in failing)})"
        return (
            f"[Live Observability & Valid Eval Brief] "
            f"5-Track Valid Evals: {passed}/{total} ({status}, mean={mean}) | "
            f"MLflow={data.get('mlflow_reachable', False)} ({data.get('mlflow_url', '')})"
        )
    except Exception:
        return ""


def handle_payload(
    payload: dict[str, Any],
    *,
    cache_path: Path | None = None,
    brief_path: Path | None = None,
) -> dict[str, Any]:
    event = str(payload.get("hookEventName") or "")
    # Debounce PreInvocation strictly to turn-0 so reminders never repeat per tool step.
    if event == "PreInvocation" and int(payload.get("invocationNum", 0)) != 0:
        return {"injectSteps": [], "terminationBehavior": ""}
    if event not in {"SessionStart", "PreInvocation"}:
        return {"injectSteps": [], "terminationBehavior": ""}

    last_input = str(payload.get("lastUserInput") or "")
    lessons = query_lessons(last_input, cache_path=cache_path, limit=5)
    parts = [
        p
        for p in (
            format_injection_message(lessons),
            format_eval_brief_message(brief_path=brief_path),
        )
        if p
    ]
    if not parts:
        return {"injectSteps": [], "terminationBehavior": ""}

    return {
        "injectSteps": [{"systemMessage": {"systemMessage": "\n".join(parts)}}],
        "terminationBehavior": "",
    }


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "--seed-academic":
        count = seed_academic_foundation_lessons()
        print(f"Seeded {count} UoG academic & SE schematic lessons into {CACHE_DB_PATH}")
        return 0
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
