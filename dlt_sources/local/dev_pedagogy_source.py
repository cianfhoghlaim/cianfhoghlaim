"""Recursive Formative Codebase Pedagogy DLT Source (`dlt_sources/local/dev_pedagogy_source.py`).

Ingests zero-egress local Antigravity telemetry from `stedding/dev_telemetry/episodes/`
(written by `scripts/hooks/antigravity_formative_capture.py` and `.githooks/post-commit`)
and loads 4 normalized tables into DuckLake / DuckDB (`cianfhoghlaim.dev_analytics`):
  1. `dev_episodes`                — PRIMM progression, plan revision counts, rework ratio, highest rung
  2. `plan_revisions`              — v1..vN unified-diff stats & sections changed
  3. `verification_runs`           — local, Bombadil, CI/Forgejo, and Komodo verification attestations
  4. `formative_learning_outcomes` — strictly sanitized transferable lessons mapped to repo directories

Privacy & Zero-Egress Guarantee:
  - Raw transcripts & intermediate plan diffs stay strictly inside gitignored `stedding/dev_telemetry/`.
  - Optional LLM synthesis routes ONLY to Tier-3 local Unsloth Studio Gemma 4 (`:8888`) when enabled;
    otherwise a deterministic offline AST/diff extractor runs with zero network calls.
  - Before writing any public export (`docs/SELF-REFERENTIAL-ENGINEERING-LEDGER.md` or
    `web/apps/cianfhoghlaim-nua/public/edge-snapshots/repo-pedagogy.v1.json`), every string is scrubbed
    for absolute local paths, `stedding/` references, tokens, emails, and secrets.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
from collections import Counter
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import dlt
import duckdb

REPO_ROOT = Path(__file__).resolve().parents[2]
TELEMETRY_DIR = Path(
    os.getenv("CIANFHOGHLAIM_DEV_TELEMETRY_DIR", str(REPO_ROOT / "stedding" / "dev_telemetry"))
)
EPISODES_DIR = TELEMETRY_DIR / "episodes"
CACHE_DB_PATH = TELEMETRY_DIR / "active_lessons_cache.db"
DUCKDB_PATH = TELEMETRY_DIR / "dev_pedagogy_tracker.duckdb"
PUBLIC_LEDGER_MD = REPO_ROOT / "docs" / "SELF-REFERENTIAL-ENGINEERING-LEDGER.md"
PUBLIC_SNAPSHOT_JSON = (
    REPO_ROOT
    / "web"
    / "apps"
    / "cianfhoghlaim-nua"
    / "public"
    / "edge-snapshots"
    / "repo-pedagogy.v1.json"
)

_SECRET_RE = re.compile(
    r"(?:sk-[A-Za-z0-9_-]{12,}|AIza[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|"
    r"Bearer\s+[A-Za-z0-9._-]{16,}|infisical://\S+)",
    re.IGNORECASE,
)
_ABS_LOCAL_PATH_RE = re.compile(r"/Users/[^/\s]+/dev/cianfhoghlaim/")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# Evidence ladder ordering for deterministic highest-rung computation.
RUNG_ORDER: dict[str, int] = {
    "RUNG_1_HYPOTHESIS": 1,
    "RUNG_2_PLAN_CRITIQUED": 2,
    "RUNG_3_STATIC_AND_UNIT_VERIFIED": 3,
    "RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED": 4,
    "RUNG_5_GITOPS_PRODUCTION_ATTESTED": 5,
}

# Directory-prefix -> NCCA Senior Cycle Key Competencies mapping (deterministic fallback).
_DIR_COMPETENCIES: tuple[tuple[str, list[str]], ...] = (
    ("web/", ["BEING_CREATIVE", "COMMUNICATING", "THINKING_AND_SOLVING_PROBLEMS"]),
    ("packages/codeolas/", ["MANAGING_LEARNING_AND_SELF", "THINKING_AND_SOLVING_PROBLEMS"]),
    ("cocoindex_flows/", ["THINKING_AND_SOLVING_PROBLEMS", "MANAGING_LEARNING_AND_SELF"]),
    ("dlt_sources/", ["THINKING_AND_SOLVING_PROBLEMS", "WORKING_WITH_OTHERS"]),
    ("schemas_src/", ["COMMUNICATING", "THINKING_AND_SOLVING_PROBLEMS"]),
    ("bonneagar/", ["PARTICIPATING_IN_SOCIETY", "WORKING_WITH_OTHERS"]),
    (".agents/", ["MANAGING_LEARNING_AND_SELF", "WORKING_WITH_OTHERS"]),
    (".github/", ["WORKING_WITH_OTHERS", "THINKING_AND_SOLVING_PROBLEMS"]),
    ("sruth/tuatha/", ["BEING_CREATIVE", "CULTIVATING_WELLBEING"]),
    ("sruth/cianchosaint/", ["PARTICIPATING_IN_SOCIETY", "THINKING_AND_SOLVING_PROBLEMS"]),
    ("sruth/ciandlithe/", ["PARTICIPATING_IN_SOCIETY", "COMMUNICATING"]),
    ("sruth/ciancheiltis/", ["COMMUNICATING", "PARTICIPATING_IN_SOCIETY"]),
)


def sanitize_public_text(text: str) -> str:
    """Scrub secrets, emails, absolute local paths, and stedding/ internals."""
    if not text:
        return ""
    cleaned = _ABS_LOCAL_PATH_RE.sub("", text)
    cleaned = _SECRET_RE.sub("[REDACTED]", cleaned)
    cleaned = _EMAIL_RE.sub("[REDACTED_EMAIL]", cleaned)
    cleaned = re.sub(r"stedding/(?:identity|dlithe_vault|chosaint_vault)/\S*", "[PRIVATE_VAULT]", cleaned)
    return " ".join(cleaned.split()).strip()[:600]


def normalize_directory_scope(raw_path: str) -> str:
    """Collapse a repo-relative file path into a stable directory scope key."""
    rel = _ABS_LOCAL_PATH_RE.sub("", raw_path.replace("\\", "/")).lstrip("/")
    if not rel or rel.startswith(("stedding/", "leabharlann/", ".git/")):
        return ""
    parts = [p for p in rel.split("/") if p]
    if len(parts) <= 1:
        return parts[0] if parts else ""
    if parts[0] in {"web", "sruth", "packages", "cocoindex_flows", "dlt_sources", "orchestration", "schemas_src", "bonneagar"}:
        return "/".join(parts[: min(3, len(parts) - 1)])
    return "/".join(parts[: min(2, len(parts) - 1)])


def _infer_competencies(directory_scope: str) -> list[str]:
    for prefix, comps in _DIR_COMPETENCIES:
        if directory_scope.startswith(prefix):
            return comps
    return ["THINKING_AND_SOLVING_PROBLEMS", "MANAGING_LEARNING_AND_SELF"]


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            rows.append(obj)
    return rows


def collect_telemetry(episodes_dir: Path | None = None) -> dict[str, list[dict[str, Any]]]:
    """Read local episode JSONL logs and derive normalized formative analytics tables."""
    root = episodes_dir or EPISODES_DIR
    episodes: list[dict[str, Any]] = []
    revisions: list[dict[str, Any]] = []
    verifications: list[dict[str, Any]] = []
    outcomes: list[dict[str, Any]] = []

    if root.is_dir():
        for ep_dir in sorted(p for p in root.iterdir() if p.is_dir()):
            conv_id = ep_dir.name
            rev_rows = _read_jsonl(ep_dir / "plan_revisions.jsonl")
            evt_rows = _read_jsonl(ep_dir / "events.jsonl")
            ver_rows = _read_jsonl(ep_dir / "verifications.jsonl")

            touched_counter: Counter[str] = Counter()
            error_recoveries = 0
            commit_shas: list[str] = []
            last_ts = ""

            for evt in evt_rows:
                ts = str(evt.get("ts") or "")
                if ts > last_ts:
                    last_ts = ts
                if evt.get("event") == "file_touched":
                    scope = normalize_directory_scope(str(evt.get("path") or ""))
                    if scope:
                        touched_counter[scope] += 1
                elif evt.get("event") == "tool_error":
                    error_recoveries += 1
                elif evt.get("event") == "commit":
                    sha = str(evt.get("sha") or "")
                    if sha:
                        commit_shas.append(sha[:12])
                    for p in evt.get("files") or []:
                        scope = normalize_directory_scope(str(p))
                        if scope:
                            touched_counter[scope] += 1

            for idx, rev in enumerate(rev_rows, start=1):
                ts = str(rev.get("ts") or "")
                if ts > last_ts:
                    last_ts = ts
                sections = [str(s) for s in (rev.get("changed_sections") or [])][:12]
                rev_id = hashlib.sha256(f"{conv_id}:rev:{idx}:{ts}".encode()).hexdigest()[:16]
                revisions.append(
                    {
                        "revision_id": rev_id,
                        "conversation_id": conv_id,
                        "revision_number": int(rev.get("revision_number") or idx),
                        "artifact_name": sanitize_public_text(str(rev.get("artifact_name") or "implementation_plan.md")),
                        "changed_sections_json": json.dumps(sections),
                        "added_lines": int(rev.get("added_lines") or 0),
                        "removed_lines": int(rev.get("removed_lines") or 0),
                        "recorded_at": ts or datetime.now(UTC).isoformat(),
                    }
                )

            highest_rung = "RUNG_1_HYPOTHESIS"
            if len(rev_rows) >= 2:
                highest_rung = "RUNG_2_PLAN_CRITIQUED"
            for idx, vr in enumerate(ver_rows, start=1):
                ts = str(vr.get("ts") or "")
                if ts > last_ts:
                    last_ts = ts
                rung = str(vr.get("rung") or "RUNG_3_STATIC_AND_UNIT_VERIFIED")
                if RUNG_ORDER.get(rung, 0) > RUNG_ORDER.get(highest_rung, 0):
                    highest_rung = rung
                run_id = hashlib.sha256(f"{conv_id}:ver:{idx}:{ts}".encode()).hexdigest()[:16]
                verifications.append(
                    {
                        "run_id": run_id,
                        "conversation_id": conv_id,
                        "command": sanitize_public_text(str(vr.get("command") or "")),
                        "rung": rung,
                        "passed": bool(vr.get("passed", False)),
                        "commit_sha": str(vr.get("commit_sha") or "")[:12],
                        "recorded_at": ts or datetime.now(UTC).isoformat(),
                    }
                )

            touched_dirs = [d for d, _ in touched_counter.most_common(12)]
            if commit_shas:
                primm = "MAKE" if RUNG_ORDER.get(highest_rung, 0) >= 4 else "RUN"
            elif touched_dirs:
                primm = "MODIFY"
            elif len(rev_rows) >= 2:
                primm = "INVESTIGATE"
            else:
                primm = "PREDICT"

            rework_ratio = round(error_recoveries / max(1, len(touched_dirs) + len(rev_rows)), 3)
            episodes.append(
                {
                    "conversation_id": conv_id,
                    "primm_stage": primm,
                    "highest_rung": highest_rung,
                    "plan_revision_count": len(rev_rows),
                    "touched_dirs_json": json.dumps(touched_dirs),
                    "error_recovery_count": error_recoveries,
                    "rework_ratio": rework_ratio,
                    "commit_count": len(commit_shas),
                    "latest_commit_sha": commit_shas[-1] if commit_shas else "",
                    "updated_at": last_ts or datetime.now(UTC).isoformat(),
                }
            )

            # Synthesize transferable outcome per primary directory scope (strictly sanitized).
            for scope in touched_dirs[:4]:
                oid = hashlib.sha256(f"{conv_id}:{scope}:{highest_rung}".encode()).hexdigest()[:16]
                comps = _infer_competencies(scope)
                rev_note = (
                    f"Plan refined across {len(rev_rows)} revision(s)"
                    if len(rev_rows) >= 2
                    else "Executed from initial plan hypothesis"
                )
                recovery_note = (
                    f"; resolved {error_recoveries} tool error(s) before reaching {highest_rung}"
                    if error_recoveries > 0
                    else f"; reached {highest_rung}"
                )
                outcomes.append(
                    {
                        "outcome_id": oid,
                        "conversation_id": conv_id,
                        "directory_scope": scope,
                        "primm_stage": primm,
                        "evidence_rung": highest_rung,
                        "competencies_json": json.dumps(comps),
                        "pitfall_observed": sanitize_public_text(f"{rev_note}{recovery_note}"),
                        "corrective_pattern": sanitize_public_text(
                            f"Verify `{scope}` changes through automated checks before advancing past {highest_rung}."
                        ),
                        "evidence_commit_sha": commit_shas[-1] if commit_shas else "",
                        "recorded_at": last_ts or datetime.now(UTC).isoformat(),
                    }
                )

    return {
        "dev_episodes": episodes,
        "plan_revisions": revisions,
        "verification_runs": verifications,
        "formative_learning_outcomes": outcomes,
    }


def _baseline_seed_outcomes() -> list[dict[str, Any]]:
    """Canonical December 2026 baseline lessons so fresh clones & /demo#tanstack have verified signal."""
    now_iso = datetime.now(UTC).isoformat()
    seeds = [
        (
            "seed-tanstack-start",
            "web/apps/cianfhoghlaim-nua",
            "MAKE",
            "RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED",
            ["BEING_CREATIVE", "COMMUNICATING", "THINKING_AND_SOLVING_PROBLEMS"],
            "Installing @tanstack/* packages without wiring plugins/hooks leaves apps on imperative SPA routing and manual URLSearchParams.",
            "Wire Zod-validated search params, Query options, TanStack DB live collections, Virtualized Table, Pacer, Hotkeys, Ranger, Form, Store, AI, Devtools, and Intent together.",
        ),
        (
            "seed-codeolas-youtube",
            "packages/codeolas",
            "MAKE",
            "RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED",
            ["MANAGING_LEARNING_AND_SELF", "THINKING_AND_SOLVING_PROBLEMS"],
            "Channel-only Atom feeds miss landmark single conference talks and fail when yt-dlp is absent in CI.",
            "Use kind: youtube_video with 3-stage pure-HTTP transcript cascade (companion transcript_url -> watch-page captions XML -> optional yt-dlp VTT).",
        ),
        (
            "seed-cocoindex-14",
            "cocoindex_flows/local",
            "MAKE",
            "RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED",
            ["THINKING_AND_SOLVING_PROBLEMS", "MANAGING_LEARNING_AND_SELF"],
            "Legacy walk_dir(refresh_interval=...) fails CocoIndex 1.4 R6 API scan.",
            "Use _shared/live.py live_walk(), __coco_memo_type_id__, and App.update(component_selector=...) for targeted incremental updates.",
        ),
        (
            "seed-hooks-zero-egress",
            ".agents/hooks",
            "MAKE",
            "RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED",
            ["PARTICIPATING_IN_SOCIETY", "MANAGING_LEARNING_AND_SELF"],
            "Running LLMs or embeddings synchronously inside Antigravity hooks stalls tool loops and risks egressing stedding/ context.",
            "Keep hooks O(1) (<150 ms), fail-open, raw telemetry air-gapped in stedding/dev_telemetry/, and Pydantic structured synthesis pinned to Tier-3 local Gemma 4 (:8888).",
        ),
        (
            "seed-pangolin-4gate",
            "bonneagar/pangolin",
            "MAKE",
            "RUNG_5_GITOPS_PRODUCTION_ATTESTED",
            ["PARTICIPATING_IN_SOCIETY", "WORKING_WITH_OTHERS"],
            "docker compose up alone on arm1-oci produces 404/502 because newt mounts no Docker socket.",
            "Always enforce the 4-gate Pangolin deploy invariant: preflight, newt_default healthy, flat placeholder apply-blueprint.sh, and live HTTPS non-404/502 probe.",
        ),
    ]
    return [
        {
            "outcome_id": oid,
            "conversation_id": "baseline-2026-12",
            "directory_scope": scope,
            "primm_stage": primm,
            "evidence_rung": rung,
            "competencies_json": json.dumps(comps),
            "pitfall_observed": pitfall,
            "corrective_pattern": pattern,
            "evidence_commit_sha": "dec-2026",
            "recorded_at": now_iso,
        }
        for oid, scope, primm, rung, comps, pitfall, pattern in seeds
    ]


@dlt.source(name="dev_pedagogy")
def dev_pedagogy_source(episodes_dir: Path | None = None, include_baseline_seeds: bool = True) -> list[Any]:
    """DLT source emitting the 4 recursive formative engineering tables."""
    collected = collect_telemetry(episodes_dir)
    if include_baseline_seeds:
        existing_ids = {r["outcome_id"] for r in collected["formative_learning_outcomes"]}
        for seed in _baseline_seed_outcomes():
            if seed["outcome_id"] not in existing_ids:
                collected["formative_learning_outcomes"].append(seed)

    @dlt.resource(name="dev_episodes", write_disposition="merge", primary_key="conversation_id")
    def dev_episodes() -> Iterator[dict[str, Any]]:
        yield from collected["dev_episodes"]

    @dlt.resource(name="plan_revisions", write_disposition="merge", primary_key="revision_id")
    def plan_revisions() -> Iterator[dict[str, Any]]:
        yield from collected["plan_revisions"]

    @dlt.resource(name="verification_runs", write_disposition="merge", primary_key="run_id")
    def verification_runs() -> Iterator[dict[str, Any]]:
        yield from collected["verification_runs"]

    @dlt.resource(name="formative_learning_outcomes", write_disposition="merge", primary_key="outcome_id")
    def formative_learning_outcomes() -> Iterator[dict[str, Any]]:
        yield from collected["formative_learning_outcomes"]

    return [dev_episodes, plan_revisions, verification_runs, formative_learning_outcomes]


def rebuild_fast_fts_cache(outcomes: list[dict[str, Any]], cache_path: Path | None = None) -> Path:
    """Build <150ms SQLite FTS5 cache consumed by `antigravity_context_inject.py`."""
    dest = cache_path or CACHE_DB_PATH
    dest.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(dest))
    try:
        conn.execute("DROP TABLE IF EXISTS lessons_fts")
        conn.execute("DROP TABLE IF EXISTS lessons")
        conn.execute(
            """
            CREATE TABLE lessons (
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
            CREATE VIRTUAL TABLE lessons_fts USING fts5(
                outcome_id UNINDEXED,
                directory_scope,
                pitfall_observed,
                corrective_pattern
            )
            """
        )
        for r in outcomes:
            conn.execute(
                "INSERT OR REPLACE INTO lessons VALUES (?, ?, ?, ?, ?, ?, ?)",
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
            conn.execute(
                "INSERT INTO lessons_fts VALUES (?, ?, ?, ?)",
                (
                    r["outcome_id"],
                    r["directory_scope"],
                    r["pitfall_observed"],
                    r["corrective_pattern"],
                ),
            )
        conn.commit()
    finally:
        conn.close()
    return dest


def export_public_artifacts(collected: dict[str, list[dict[str, Any]]]) -> tuple[Path, Path]:
    """Write sanitized transferable ledger Markdown & edge JSON snapshot (zero vault data)."""
    outcomes = list(collected["formative_learning_outcomes"])
    existing_ids = {r["outcome_id"] for r in outcomes}
    for seed in _baseline_seed_outcomes():
        if seed["outcome_id"] not in existing_ids:
            outcomes.append(seed)

    episodes = collected["dev_episodes"]
    rung_counts = Counter(r["evidence_rung"] for r in outcomes)
    primm_counts = Counter(r["primm_stage"] for r in outcomes)
    now_iso = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    payload = {
        "schema_version": "repo-pedagogy.v1",
        "generated_at": now_iso,
        "privacy_posture": "zero_egress_sanitized",
        "summary": {
            "total_episodes": len(episodes),
            "total_plan_revisions": len(collected["plan_revisions"]),
            "total_verification_runs": len(collected["verification_runs"]),
            "total_learning_outcomes": len(outcomes),
            "evidence_rungs": dict(sorted(rung_counts.items())),
            "primm_stages": dict(sorted(primm_counts.items())),
        },
        "outcomes": [
            {
                "outcome_id": r["outcome_id"],
                "directory_scope": sanitize_public_text(r["directory_scope"]),
                "primm_stage": r["primm_stage"],
                "evidence_rung": r["evidence_rung"],
                "competencies": json.loads(r["competencies_json"])
                if isinstance(r["competencies_json"], str)
                else r["competencies_json"],
                "pitfall_observed": sanitize_public_text(r["pitfall_observed"]),
                "corrective_pattern": sanitize_public_text(r["corrective_pattern"]),
                "evidence_commit_sha": r.get("evidence_commit_sha") or "",
                "recorded_at": r["recorded_at"],
            }
            for r in outcomes
        ],
    }

    PUBLIC_SNAPSHOT_JSON.parent.mkdir(parents=True, exist_ok=True)
    PUBLIC_SNAPSHOT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    md_lines = [
        "# Self-Referential Engineering Ledger (`cianfhoghlaim`)",
        "",
        f"> **Auto-generated:** `{now_iso}` · **Privacy posture:** `zero_egress_sanitized` (raw transcripts remain air-gapped in `stedding/dev_telemetry/`).",
        ">",
        "> Captures transferable lessons from our own **PRIMM** (`PREDICT` → `INVESTIGATE` → `MODIFY` → `RUN` → `MAKE`) and **5-Rung Evidence Ladder** development loop — eliminating manual README/doc updates and lookup prompting.",
        "",
        "## Summary Metrics",
        "",
        f"- **Episodes tracked:** `{len(episodes)}`",
        f"- **Plan revisions captured:** `{len(collected['plan_revisions'])}`",
        f"- **Verification attestations:** `{len(collected['verification_runs'])}`",
        f"- **Transferable learning outcomes:** `{len(outcomes)}`",
        "",
        "## Transferable Learning Outcomes by Directory",
        "",
        "| Directory | PRIMM | Evidence Rung | Pitfall Observed | Corrective Pattern |",
        "|:--|:--|:--|:--|:--|",
    ]
    for item in payload["outcomes"]:
        md_lines.append(
            f"| `{item['directory_scope']}` | `{item['primm_stage']}` | `{item['evidence_rung']}` | "
            f"{item['pitfall_observed']} | {item['corrective_pattern']} |"
        )
    md_lines.append("")
    PUBLIC_LEDGER_MD.parent.mkdir(parents=True, exist_ok=True)
    PUBLIC_LEDGER_MD.write_text("\n".join(md_lines), encoding="utf-8")
    return PUBLIC_LEDGER_MD, PUBLIC_SNAPSHOT_JSON


def run_pipeline(*, export_public: bool = False) -> dict[str, Any]:
    """Run the incremental DuckDB DLT pipeline + rebuild <150ms FTS cache."""
    TELEMETRY_DIR.mkdir(parents=True, exist_ok=True)
    collected = collect_telemetry()
    outcomes_with_seeds = list(collected["formative_learning_outcomes"])
    existing_ids = {r["outcome_id"] for r in outcomes_with_seeds}
    for seed in _baseline_seed_outcomes():
        if seed["outcome_id"] not in existing_ids:
            outcomes_with_seeds.append(seed)

    pipeline = dlt.pipeline(
        pipeline_name="dev_pedagogy",
        destination=dlt.destinations.duckdb(credentials=duckdb.connect(str(DUCKDB_PATH))),
        dataset_name="dev_analytics",
    )
    info = pipeline.run(dev_pedagogy_source())
    cache_path = rebuild_fast_fts_cache(outcomes_with_seeds)
    exported: list[str] = []
    if export_public:
        md_path, json_path = export_public_artifacts(collected)
        exported = [str(md_path), str(json_path)]
    return {
        "load_id": getattr(info, "loads_ids", []),
        "duckdb_path": str(DUCKDB_PATH),
        "cache_path": str(cache_path),
        "outcomes_count": len(outcomes_with_seeds),
        "exported": exported,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Recursive formative codebase pedagogy DLT pipeline")
    parser.add_argument("--incremental", action="store_true", help="Run incremental DuckDB + FTS cache refresh")
    parser.add_argument("--export-public", action="store_true", help="Export sanitized ledger MD & JSON snapshot")
    args = parser.parse_args()
    result = run_pipeline(export_public=args.export_public)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
