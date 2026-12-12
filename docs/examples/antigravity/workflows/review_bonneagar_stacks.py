"""Dynamic Workflow (/run-workflow): 2-phase review of changed bonneagar/stacks/.

Run in Antigravity via:
    /run-workflow Run docs/examples/antigravity/workflows/review_bonneagar_stacks.py

Phase 1 discovers stacks touched on the current branch (or falls back to a
configured sample). Phase 2 reviews each stack in parallel against the 6-file
GOLD_STANDARD pattern and `infisical://dev-baile/...` secret hygiene.
"""

import subprocess
from pathlib import Path

STACK_REVIEW_SCHEMA = {
    "type": "object",
    "properties": {
        "stack": {"type": "string"},
        "missing_gold_standard_files": {
            "type": "array",
            "items": {"type": "string"},
        },
        "secret_hygiene_issues": {
            "type": "array",
            "items": {"type": "string"},
        },
        "verdict": {"type": "string", "enum": ["pass", "needs_fix"]},
        "notes": {"type": "string"},
    },
    "required": [
        "stack",
        "missing_gold_standard_files",
        "secret_hygiene_issues",
        "verdict",
        "notes",
    ],
}

phase("Discover changed bonneagar stacks")
root = Path(WORKSPACES[0]) if WORKSPACES else Path.cwd()
proc = subprocess.run(
    ["git", "diff", "--name-only", "HEAD~1..HEAD", "--", "bonneagar/stacks/"],
    cwd=root,
    capture_output=True,
    text=True,
    check=False,
)
changed_stacks = sorted(
    {
        Path(line).parts[2]
        for line in proc.stdout.splitlines()
        if len(Path(line).parts) >= 3 and (root / "bonneagar" / "stacks" / Path(line).parts[2]).is_dir()
    }
)

if not changed_stacks:
    # Safe default showcase set when HEAD has no stack diffs
    changed_stacks = [
        s
        for s in ("paseo", "adk-web", "litellm")
        if (root / "bonneagar" / "stacks" / s).is_dir()
    ]
    log(f"No stacks changed in HEAD~1..HEAD; auditing canonical showcase stacks: {changed_stacks}")
else:
    log(f"Discovered {len(changed_stacks)} changed stack(s): {changed_stacks}")

phase("Parallel GOLD_STANDARD & secret-hygiene review")


def make_stack_reviewer(stack_name: str):
    prompt = f"""Review `bonneagar/stacks/{stack_name}/` (read-only; do NOT modify any files):
1. Check for the 6-file GOLD_STANDARD surface (`compose.yaml`, `sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, `.env.example`) and list any missing files.
2. Inspect `compose.yaml`, `secrets.env`, and `.env.example` for secret hygiene:
   - Secrets must use `infisical://dev-baile/...` or Locket tmpfs mounts, never plaintext tokens or committed `.env` files.
   - No retired providers (`opencode`, `openchamber`, `openclaw`, `hermes`, `DEEPSEEK_API_KEY`).
3. Return a structured verdict (`pass` or `needs_fix`) via the required JSON schema.
"""
    return agent(
        prompt=prompt,
        schema=STACK_REVIEW_SCHEMA,
        role=f"Review stack {stack_name}",
        type_name="research",
        model="flash_lite",
    )


reviews = await parallel(changed_stacks, make_stack_reviewer)

phase("Summarize stack reviews")
for r in reviews:
    print(
        f"[{r['verdict'].upper()}] bonneagar/stacks/{r['stack']}: "
        f"missing={r['missing_gold_standard_files']}, "
        f"secret_issues={len(r['secret_hygiene_issues'])} — {r['notes']}"
    )
