#!/usr/bin/env python3
"""Zero-Egress PreToolUse Interceptor (opt-in hook for cloud Antigravity sessions).

Blocks access to air-gapped external clinical vault paths (`/Volumes/CianVault`,
`case_vault.duckdb`, `lancedb_clinical`, `falkor_evidentiary_graph`, `iphone_ingest`,
and macOS Keychain secret lookups). Emits `{}` ("no opinion") for permitted calls so
Antigravity's native permission flow remains active.
"""
from __future__ import annotations

import json
import re
import sys

AIRGAPPED_PATH_PATTERNS: tuple[re.Pattern[str], ...] = tuple(
    re.compile(p, re.IGNORECASE)
    for p in (
        r"/Volumes/CianVault",
        r"case_vault\.duckdb",
        r"lancedb_clinical",
        r"falkor_evidentiary_graph",
        r"iphone_ingest",
        r"find-generic-password",
        r"ciandlithe\.case_vault\.aes256",
    )
)


def main() -> int:
    raw_stdin = sys.stdin.read()
    if not raw_stdin.strip():
        sys.stdout.write("{}\n")
        return 0
    try:
        envelope = json.loads(raw_stdin)
    except json.JSONDecodeError:
        sys.stdout.write(
            json.dumps(
                {
                    "allow_tool": False,
                    "deny_reason": "Malformed PreToolUse JSON envelope; failing closed.",
                }
            )
            + "\n"
        )
        return 0

    serialized = json.dumps(envelope.get("toolCall", {}))
    for pattern in AIRGAPPED_PATH_PATTERNS:
        if pattern.search(serialized):
            sys.stdout.write(
                json.dumps(
                    {
                        "allow_tool": False,
                        "deny_reason": (
                            f"ZERO_EGRESS_VIOLATION: Blocked access matching '{pattern.pattern}'. "
                            "Execute locally offline outside cloud context."
                        ),
                    }
                )
                + "\n"
            )
            return 0

    sys.stdout.write("{}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
