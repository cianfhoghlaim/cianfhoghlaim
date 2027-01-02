#!/usr/bin/env python3
"""Antigravity PostToolUse & Stop hook for zero-egress formative engineering capture.

Captures plan -> plan-edit (delta) -> file-edit -> tool-error -> verification
checkpoints into gitignored `stedding/dev_telemetry/episodes/<conversationId>/`.

Performance & Safety Contract:
  - Runs in <50 ms synchronously; zero LLM calls, zero embedding calls, zero network.
  - Always fails open (exits 0 with `{}` on any unexpected error).
  - Never writes to tracked repo files or `leabharlann/`.
  - On `Stop` (`fullyIdle=True`, `NO_TOOL_CALL`), spawns a debounced detached
    refresh of `dlt_sources.local.dev_pedagogy_source --incremental` (at most once / 120 s).
"""

from __future__ import annotations

import difflib
import json
import os
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
TELEMETRY_ROOT = Path(
    os.getenv("CIANFHOGHLAIM_DEV_TELEMETRY_DIR", str(REPO_ROOT / "stedding" / "dev_telemetry"))
)
DEBOUNCE_SECONDS = 120
_HEADING_RE = re.compile(r"^#{1,4}\s+(.+)$")

_VERIFY_RUNG_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(
            r"\b(?:valid_eval_suite|eval:smoke|eval:live|state:snapshot\b.*--verify-restore|iac(?:/cli\.ts)?\s+reproduce)\b",
            re.I,
        ),
        "RUNG_5_GITOPS_PRODUCTION_ATTESTED",
    ),
    (
        re.compile(
            r"\bbombadil\b|cocoindex_v1_conformance|stack-doctor|pangolin-doctor|observability:doctor|komodo:security-gate|harden:fleet|lock:digests|check_env_contracts|preflight-blueprint",
            re.I,
        ),
        "RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED",
    ),
    (
        re.compile(r"\b(pytest|ruff|tsc|typecheck|biome|lint|build|codeolas\s+validate|dry-run)\b", re.I),
        "RUNG_3_STATIC_AND_UNIT_VERIFIED",
    ),
)


def _utc_now() -> str:
    return datetime.now(UTC).isoformat()


def _safe_conv_id(raw: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]", "", raw or "default")
    return cleaned[:64] or "default"


def _append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def _record_plan_revision(ep_dir: Path, target_path: Path) -> None:
    """Snapshot artifact text & record structural diff against prior revision."""
    if not target_path.is_file():
        return
    name = target_path.name
    snapshots_dir = ep_dir / "plan_snapshots"
    snapshots_dir.mkdir(parents=True, exist_ok=True)
    prev_file = snapshots_dir / f"{name}.latest"
    new_text = target_path.read_text(encoding="utf-8", errors="replace")
    old_text = prev_file.read_text(encoding="utf-8", errors="replace") if prev_file.is_file() else ""
    if new_text == old_text:
        return

    diff_lines = list(
        difflib.unified_diff(
            old_text.splitlines(),
            new_text.splitlines(),
            lineterm="",
        )
    )
    added = sum(1 for ln in diff_lines if ln.startswith("+") and not ln.startswith("+++"))
    removed = sum(1 for ln in diff_lines if ln.startswith("-") and not ln.startswith("---"))
    changed_sections: list[str] = []
    for ln in diff_lines:
        if ln.startswith(("+", "-")) and not ln.startswith(("+++", "---")):
            m = _HEADING_RE.match(ln[1:].strip())
            if m:
                sec = m.group(1).strip()
                if sec not in changed_sections:
                    changed_sections.append(sec)

    rev_log = ep_dir / "plan_revisions.jsonl"
    rev_num = 1
    if rev_log.is_file():
        rev_num = sum(1 for _ in rev_log.read_text(encoding="utf-8", errors="replace").splitlines() if _.strip()) + 1

    prev_file.write_text(new_text, encoding="utf-8")
    _append_jsonl(
        rev_log,
        {
            "ts": _utc_now(),
            "revision_number": rev_num,
            "artifact_name": name,
            "changed_sections": changed_sections[:12],
            "added_lines": added,
            "removed_lines": removed,
        },
    )


def _classify_verification_rung(command: str) -> str | None:
    for pat, rung in _VERIFY_RUNG_RULES:
        if pat.search(command):
            return rung
    return None


def _maybe_spawn_background_refresh() -> None:
    """Spawn detached incremental DLT + FTS cache refresh at most once per DEBOUNCE_SECONDS."""
    TELEMETRY_ROOT.mkdir(parents=True, exist_ok=True)
    stamp = TELEMETRY_ROOT / ".last_refresh_ts"
    now = time.time()
    try:
        if stamp.is_file() and (now - float(stamp.read_text().strip() or "0")) < DEBOUNCE_SECONDS:
            return
        stamp.write_text(str(now), encoding="utf-8")
    except OSError:
        return

    py_bin = REPO_ROOT / ".venv" / "bin" / "python"
    exe = str(py_bin) if py_bin.is_file() else sys.executable
    try:
        subprocess.Popen(
            [exe, "-m", "dlt_sources.local.dev_pedagogy_source", "--incremental"],
            cwd=str(REPO_ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        subprocess.Popen(
            [exe, "-m", "observability.valid_eval_suite", "--tier", "A"],
            cwd=str(REPO_ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError:
        pass


def handle_payload(payload: dict[str, Any], *, spawn_refresh: bool = True) -> dict[str, Any]:
    event = str(payload.get("hookEventName") or "")
    conv_id = _safe_conv_id(str(payload.get("conversationId") or "default"))
    ep_dir = TELEMETRY_ROOT / "episodes" / conv_id
    artifact_dir = str(payload.get("artifactDirectoryPath") or "")

    if event == "PostToolUse":
        tool_call = payload.get("toolCall") or {}
        tool_name = str(tool_call.get("name") or "")
        args = tool_call.get("args") or {}
        error = str(payload.get("error") or "")

        if error:
            _append_jsonl(
                ep_dir / "events.jsonl",
                {"ts": _utc_now(), "event": "tool_error", "tool": tool_name},
            )

        if tool_name in {"write_file", "edit_file"}:
            raw_path = str(args.get("Path") or args.get("path") or "")
            if raw_path:
                target = Path(raw_path)
                is_artifact = bool(artifact_dir and str(target).startswith(artifact_dir))
                if is_artifact and target.suffix == ".md":
                    _record_plan_revision(ep_dir, target)
                else:
                    _append_jsonl(
                        ep_dir / "events.jsonl",
                        {"ts": _utc_now(), "event": "file_touched", "path": raw_path},
                    )
        elif tool_name == "run_command":
            cmd = str(args.get("CommandLine") or args.get("command") or "")
            rung = _classify_verification_rung(cmd)
            if rung:
                _append_jsonl(
                    ep_dir / "verifications.jsonl",
                    {
                        "ts": _utc_now(),
                        "command": cmd[:200],
                        "rung": rung,
                        "passed": not bool(error),
                    },
                )
        return {}

    if event == "Stop":
        fully_idle = bool(payload.get("fullyIdle", True))
        reason = str(payload.get("terminationReason") or "")
        if fully_idle and reason == "NO_TOOL_CALL":
            _append_jsonl(
                ep_dir / "events.jsonl",
                {"ts": _utc_now(), "event": "turn_complete", "reason": reason},
            )
            if spawn_refresh:
                _maybe_spawn_background_refresh()
        return {"decision": "allow"}

    return {}


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
        out = handle_payload(payload)
    except Exception:
        out = {}
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
