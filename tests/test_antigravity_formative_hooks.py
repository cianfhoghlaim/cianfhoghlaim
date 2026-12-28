"""Unit tests for Antigravity formative pedagogy capture & <150ms recall hooks."""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts" / "hooks"))

import antigravity_context_inject as inject  # noqa: E402
import antigravity_formative_capture as capture  # noqa: E402
from dlt_sources.local.dev_pedagogy_source import (  # noqa: E402
    collect_telemetry,
    rebuild_fast_fts_cache,
    sanitize_public_text,
)


def test_plan_revision_capture_and_sanitize(tmp_path: Path, monkeypatch) -> None:
    telemetry = tmp_path / "telemetry"
    art_dir = tmp_path / "artifacts"
    art_dir.mkdir(parents=True)
    monkeypatch.setattr(capture, "TELEMETRY_ROOT", telemetry)

    plan_file = art_dir / "implementation_plan.md"
    plan_file.write_text("# Plan\n## Proposed Changes\n- Wire TanStack Start\n", encoding="utf-8")
    out1 = capture.handle_payload(
        {
            "hookEventName": "PostToolUse",
            "conversationId": "conv-abc-123",
            "artifactDirectoryPath": str(art_dir),
            "toolCall": {"name": "write_file", "args": {"Path": str(plan_file)}},
        },
        spawn_refresh=False,
    )
    assert out1 == {}

    plan_file.write_text(
        "# Plan\n## Proposed Changes\n- Wire TanStack Start 1.0\n## Verification Plan\n- Run Bombadil\n",
        encoding="utf-8",
    )
    capture.handle_payload(
        {
            "hookEventName": "PostToolUse",
            "conversationId": "conv-abc-123",
            "artifactDirectoryPath": str(art_dir),
            "toolCall": {"name": "edit_file", "args": {"Path": str(plan_file)}},
        },
        spawn_refresh=False,
    )
    capture.handle_payload(
        {
            "hookEventName": "PostToolUse",
            "conversationId": "conv-abc-123",
            "artifactDirectoryPath": str(art_dir),
            "toolCall": {"name": "run_command", "args": {"CommandLine": "uv run pytest tests/ -q"}},
        },
        spawn_refresh=False,
    )

    data = collect_telemetry(telemetry / "episodes")
    assert len(data["dev_episodes"]) == 1
    assert data["dev_episodes"][0]["plan_revision_count"] == 2
    assert data["dev_episodes"][0]["highest_rung"] == "RUNG_3_STATIC_AND_UNIT_VERIFIED"
    assert sanitize_public_text("key sk-1234567890abcdef /Users/alice/dev/cianfhoghlaim/foo.py") == "key [REDACTED] foo.py"


def test_context_inject_debounces_and_fast(tmp_path: Path) -> None:
    cache = tmp_path / "active_lessons_cache.db"
    rebuild_fast_fts_cache(
        [
            {
                "outcome_id": "o1",
                "directory_scope": "web/apps/cianfhoghlaim-nua",
                "primm_stage": "MAKE",
                "evidence_rung": "RUNG_4_PROPERTY_AND_CONFORMANCE_VERIFIED",
                "pitfall_observed": "Unwired TanStack Start plugin.",
                "corrective_pattern": "Wire tanstackStart() and cloudflare() plugins in vite.config.ts.",
                "recorded_at": "2026-12-28T18:00:00Z",
            }
        ],
        cache_path=cache,
    )

    # invocationNum > 0 MUST debounce to empty injectSteps
    debounced = inject.handle_payload(
        {"hookEventName": "PreInvocation", "invocationNum": 2, "lastUserInput": "tanstack web"},
        cache_path=cache,
    )
    assert debounced == {"injectSteps": [], "terminationBehavior": ""}

    # SessionStart / turn-0 MUST inject quickly (<150ms)
    t0 = time.perf_counter()
    res = inject.handle_payload(
        {"hookEventName": "PreInvocation", "invocationNum": 0, "lastUserInput": "refactor tanstack"},
        cache_path=cache,
    )
    elapsed_ms = (time.perf_counter() - t0) * 1000
    assert elapsed_ms < 150
    assert len(res["injectSteps"]) == 1
    msg = res["injectSteps"][0]["systemMessage"]["systemMessage"]
    assert "web/apps/cianfhoghlaim-nua" in msg
    assert json.loads(json.dumps(res)) == res
