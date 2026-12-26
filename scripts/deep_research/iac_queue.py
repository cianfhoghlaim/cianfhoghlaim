"""Declarative IaC CLI for verifying, queueing, and tracking Gemini Deep Research prompts.

Subcommands:
  - verify-prompts : Fail-closed validation of all public IaC prompt specs
  - status         : Show READY vs DEDUP_SKIP queue + tier budget summary
  - record         : Record a Tier-0/1/2 dispatch event in local DuckDB registry
  - budget         : Emit JSON budget summary (optional --fail-on-overage)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

from cianfhoghlaim.model_registry.offline_registry import is_zone_b_private

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PROMPTS_DIR = REPO_ROOT / "docs" / "examples" / "antigravity" / "prompts" / "deep_research"
_META_FILES = {"readme.md", "runbook.md"}
_FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_KV_RE = re.compile(r"^([a-z0-9_]+):\s*(.*)$")

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dispatch_registry  # noqa: E402
import prompt_gate  # noqa: E402


def parse_prompt_frontmatter(path: Path) -> dict[str, str]:
    """Extract scalar top-level YAML frontmatter keys from an IaC prompt file."""
    text = path.read_text(encoding="utf-8")
    match = _FRONTMATTER_RE.match(text)
    if not match:
        raise ValueError(f"{path}: missing YAML frontmatter")
    data: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if not line or line[0].isspace():
            continue
        kv = _KV_RE.match(line)
        if kv:
            data[kv.group(1)] = kv.group(2).strip().strip('"').strip("'")
    if "## Prompt" not in text:
        raise ValueError(f"{path}: missing '## Prompt' section")
    return data


def iter_prompt_files(prompts_dir: Path) -> list[Path]:
    """Return sorted IaC prompt Markdown files, excluding README/RUNBOOK."""
    if not prompts_dir.is_dir():
        return []
    return [
        p
        for p in sorted(prompts_dir.glob("*.md"))
        if p.name.lower() not in _META_FILES
    ]


def verify_prompt_file(path: Path) -> dict[str, Any]:
    """Validate one IaC prompt file and return its metadata + file SHA-256."""
    if is_zone_b_private(path):
        raise prompt_gate.EgressBlockedError(f"{path}: resolves inside Zone B")
    meta = parse_prompt_frontmatter(path)
    if meta.get("egress_classification") != "PUBLIC_REPO_ONLY":
        raise prompt_gate.EgressBlockedError(
            f"{path}: egress_classification={meta.get('egress_classification')!r}"
        )
    text = path.read_text(encoding="utf-8")
    markers = prompt_gate.detect_zone_b_markers(text)
    # Ignore the word 'identity' only if it appears inside a quoted code citation? No — fail closed.
    if markers:
        raise prompt_gate.EgressBlockedError(
            f"{path}: Zone-B markers detected in body: {markers}"
        )
    for req in ("prompt_id", "target_surface", "prompt_sha256"):
        if not meta.get(req):
            raise ValueError(f"{path}: missing required frontmatter key {req!r}")
    return {
        "file": path.name,
        "path": str(path),
        "prompt_id": meta["prompt_id"],
        "target_surface": meta["target_surface"],
        "gap_kind": meta.get("gap_kind", "UNKNOWN"),
        "prompt_sha256": meta["prompt_sha256"],
        "file_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def cmd_verify(args: argparse.Namespace) -> int:
    files = iter_prompt_files(Path(args.prompts_dir))
    if not files:
        print(f"No IaC prompts found in {args.prompts_dir}")
        return 0
    for f in files:
        info = verify_prompt_file(f)
        print(f"OK  {info['file']}  ({info['gap_kind']}, sha256={info['prompt_sha256'][:16]})")
    print(f"PASS: verified {len(files)} public IaC prompt(s).")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    files = iter_prompt_files(Path(args.prompts_dir))
    con = dispatch_registry.open_registry_con()
    try:
        for f in files:
            info = verify_prompt_file(f)
            ready = dispatch_registry.should_dispatch(
                con,
                prompt_sha256=info["prompt_sha256"],
                ttl_days=args.ttl_days,
            )
            state = "READY" if ready else "DEDUP_SKIP"
            print(f"{state:<10}  {info['prompt_id']}  [{info['gap_kind']}]  {info['target_surface']}")
        summary = dispatch_registry.compute_budget_summary(con)
    finally:
        con.close()
    print("\nBudget (24h / 30d / cap):")
    for tier, stats in summary["tiers"].items():
        flag = " OVER_BUDGET" if stats["over_budget"] else ""
        print(
            f"  {tier:<24} {stats['runs_24h']:>3} / {stats['runs_30d']:>3} / "
            f"{stats['monthly_allocation']:>3} ({stats['utilization_ratio']:.0%}){flag}"
        )
    return 0


def cmd_record(args: argparse.Namespace) -> int:
    info = verify_prompt_file(Path(args.prompt))
    con = dispatch_registry.open_registry_con()
    try:
        dispatch_registry.record_dispatch(
            con,
            prompt_id=info["prompt_id"],
            prompt_sha256=info["prompt_sha256"],
            target_surface=info["target_surface"],
            tier=args.tier,
            status=args.status,
            ttl_days=args.ttl_days,
            gdrive_doc_id=args.gdrive_doc_id,
        )
    finally:
        con.close()
    print(
        f"RECORDED {info['prompt_id']} tier={args.tier} status={args.status} "
        f"sha256={info['prompt_sha256'][:16]}"
    )
    return 0


def cmd_budget(args: argparse.Namespace) -> int:
    con = dispatch_registry.open_registry_con()
    try:
        summary = dispatch_registry.compute_budget_summary(con)
    finally:
        con.close()
    print(json.dumps(summary, indent=2))
    if args.fail_on_overage and summary["over_budget_tiers"]:
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_verify = sub.add_parser("verify-prompts", help="Validate all public IaC prompt files")
    p_verify.add_argument("--prompts-dir", default=str(DEFAULT_PROMPTS_DIR))
    p_verify.set_defaults(func=cmd_verify)

    p_status = sub.add_parser("status", help="Show READY vs DEDUP_SKIP prompt queue")
    p_status.add_argument("--prompts-dir", default=str(DEFAULT_PROMPTS_DIR))
    p_status.add_argument("--ttl-days", type=int, default=14)
    p_status.set_defaults(func=cmd_status)

    p_record = sub.add_parser("record", help="Record a dispatch event in DuckDB registry")
    p_record.add_argument("--prompt", required=True)
    p_record.add_argument(
        "--tier",
        required=True,
        choices=["tier0_local", "tier1_web_ultra", "tier2_interactions_api"],
    )
    p_record.add_argument(
        "--status",
        default="queued",
        choices=["queued", "running", "completed", "failed"],
    )
    p_record.add_argument("--ttl-days", type=int, default=14)
    p_record.add_argument("--gdrive-doc-id", default=None)
    p_record.set_defaults(func=cmd_record)

    p_budget = sub.add_parser("budget", help="Print JSON tier budget summary")
    p_budget.add_argument("--fail-on-overage", action="store_true")
    p_budget.set_defaults(func=cmd_budget)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
