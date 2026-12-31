"""Dynamic Workflow (/run-workflow): Parallel domain verification across Data, Web, and Infrastructure.

Run in Antigravity via:
    /run-workflow Run docs/examples/antigravity/workflows/verify_all_domains.py

Fans out across the 3 core cianfhoghlaim domains (Data Engineering, Web/Bombadil,
and Infrastructure/Pangolin) plus Codebase Indexing health using Gemini 4 Hydrogen
(`flash_lite`) for fast parallel execution and structured JSON reporting.
"""

from pathlib import Path

DOMAIN_TARGETS = [
    {
        "domain": "indexing",
        "command": "mise run core:index:health",
        "scope": "CocoIndex 1.4 codebase_indexing + ccc index freshness",
    },
    {
        "domain": "data_engineering",
        "command": "USE_LOCAL_SCRAPES=true mise run data:verify",
        "scope": "Pydantic v2 schemas_src.cli check/test, DLT hints/paths, Dagster AST & sensor coverage",
    },
    {
        "domain": "web_bombadil",
        "command": "mise run web:verify:bombadil",
        "scope": "cianfhoghlaim-nua local :3087 Bombadil LTL property-based UI suite",
    },
    {
        "domain": "infrastructure_pangolin",
        "command": "mise run devops:verify:local",
        "scope": "Antigravity validator, stack-doctor --strict, Pangolin blueprint preflight & doctor",
    },
]

VERIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "domain": {"type": "string"},
        "command": {"type": "string"},
        "exit_code": {"type": "integer"},
        "status": {"type": "string", "enum": ["pass", "warn", "fail"]},
        "failing_checks": {
            "type": "array",
            "items": {"type": "string"},
        },
        "remediation": {"type": "string"},
        "summary": {"type": "string"},
    },
    "required": [
        "domain",
        "command",
        "exit_code",
        "status",
        "failing_checks",
        "remediation",
        "summary",
    ],
}

phase("Discover workspace root")
root = Path(WORKSPACES[0]) if WORKSPACES else Path.cwd()
repo_root = root / "cianfhoghlaim" if (root / "cianfhoghlaim" / "mise.toml").is_file() else root
log(f"Running domain verification fan-out in {repo_root}")

phase("Parallel domain verification (Hydrogen / flash_lite)")


def make_verify_agent(target: dict[str, str]):
    prompt = f"""Run reproducible verification for the `{target['domain']}` domain in `{repo_root}` (read-only verification; do NOT edit repo files):
1. Scope: {target['scope']}
2. Execute: `{target['command']}`
3. Record the exact exit code, any failing or warning checks, and concise remediation steps if non-zero.
4. Never send files from `stedding/` to external APIs and never mutate `leabharlann/` or `.env`.
5. Return your result using the required JSON schema.
"""
    return agent(
        prompt=prompt,
        schema=VERIFY_SCHEMA,
        role=f"Verify {target['domain']}",
        type_name="self",
        model="flash_lite",
    )


results = await parallel(DOMAIN_TARGETS, make_verify_agent)

phase("Aggregate domain verification summary")
failures = [r for r in results if r["status"] == "fail"]
warnings = [r for r in results if r["status"] == "warn"]
log(f"Domain verification complete: {len(results)} domains, {len(failures)} fail, {len(warnings)} warn.")

for r in results:
    print(
        f"[{r['status'].upper()}] {r['domain']} (exit={r['exit_code']}): "
        f"{r['summary']}"
    )
    if r["failing_checks"]:
        print(f"  failing_checks: {r['failing_checks']}")
        print(f"  remediation: {r['remediation']}")
