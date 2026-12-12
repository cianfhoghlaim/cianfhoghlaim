"""Dynamic Workflow (/run-workflow): Parallel audit of all sruth/* verticals.

Run in Antigravity via:
    /run-workflow Run docs/examples/antigravity/workflows/audit_sruth_and_skills.py

Uses Antigravity's run_workflow primitives (`phase`, `parallel`, `agent`, `log`)
with `model="flash_lite"` (Gemini 4 Hydrogen) for fast, low-cost fan-out.
"""

from pathlib import Path

SRUTH_FLOWS = [
    "ciancheiltis",
    "cianchosaint",
    "ciandlithe",
    "tuatha",
    "gemini_hackathon",
]

AUDIT_SCHEMA = {
    "type": "object",
    "properties": {
        "flow": {"type": "string"},
        "gemini_md_exists": {"type": "boolean"},
        "gemini_md_bytes": {"type": "integer"},
        "cross_sruth_imports": {
            "type": "array",
            "items": {"type": "string"},
        },
        "retired_provider_hits": {
            "type": "array",
            "items": {"type": "string"},
        },
        "status": {"type": "string", "enum": ["pass", "warn", "fail"]},
        "summary": {"type": "string"},
    },
    "required": [
        "flow",
        "gemini_md_exists",
        "gemini_md_bytes",
        "cross_sruth_imports",
        "retired_provider_hits",
        "status",
        "summary",
    ],
}

phase("Discover sruth/* verticals")
root = Path(WORKSPACES[0]) if WORKSPACES else Path.cwd()
sruth_root = root / "sruth"
present_flows = [f for f in SRUTH_FLOWS if (sruth_root / f).is_dir()]
log(f"Found {len(present_flows)} sruth/* verticals under {sruth_root}: {present_flows}")

phase("Parallel read-only boundary & policy audit (Hydrogen / flash_lite)")


def make_audit_agent(flow: str):
    other_flows = [f for f in SRUTH_FLOWS if f != flow]
    prompt = f"""Audit `sruth/{flow}/` (read-only; do NOT modify any files):
1. Check whether `sruth/{flow}/GEMINI.md` exists and record its byte size (must be < 24000 bytes).
2. Search Python and TypeScript files under `sruth/{flow}/` for forbidden direct imports from any sibling vertical: {other_flows}.
3. Search for retired provider/config strings (`opencode.json`, `.opencode`, `openchamber`, `openclaw`, `hermes`, `minimax`, `deepseek`).
4. Return a concise verdict (`pass`, `warn`, or `fail`) using the required JSON schema.
"""
    return agent(
        prompt=prompt,
        schema=AUDIT_SCHEMA,
        role=f"Audit sruth/{flow}",
        type_name="research",
        model="flash_lite",
    )


results = await parallel(present_flows, make_audit_agent)

phase("Aggregate report")
failures = [r for r in results if r["status"] == "fail"]
warnings = [r for r in results if r["status"] == "warn"]
log(f"Completed {len(results)} audits: {len(failures)} fail, {len(warnings)} warn.")

for r in results:
    print(
        f"[{r['status'].upper()}] sruth/{r['flow']}: "
        f"GEMINI.md={r['gemini_md_exists']} ({r['gemini_md_bytes']} B), "
        f"cross_imports={len(r['cross_sruth_imports'])}, "
        f"retired_hits={len(r['retired_provider_hits'])} — {r['summary']}"
    )
