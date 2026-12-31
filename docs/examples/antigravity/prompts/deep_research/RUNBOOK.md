# Tier-1 Weekly Batch Runbook — `gemini.google.com` Deep Research (HITL)

Use this runbook to consume **Google AI Ultra** subscription Deep Research quota safely on **public-only IaC prompts** generated from CocoIndex + Pydantic v2 + HF Transformers.

> **Hard Safety Rules**
> - **NO Zone-B / `stedding/` content** — every prompt must pass `scripts/deep_research/prompt_gate.py` (`PUBLIC_REPO_ONLY`).
> - **NO unattended stealth, `Patchright`, or `turnstile-solver`** against `gemini.google.com`.
> - **NO inline credentials** — always sign in manually in your desktop Chrome profile.

## Step 1 — Confirm Pending Public Prompts

```bash
ls -la docs/examples/antigravity/prompts/deep_research/*.md
```

Verify each prompt's frontmatter shows `egress_classification: PUBLIC_REPO_ONLY` and a `prompt_sha256`.

## Step 2 — Launch Signed-In Chrome with CDP (Optional Assist)

For Chrome DevTools MCP or Playwright CDP (`:9222`) assist against your already-signed-in profile:

```bash
open -a "Google Chrome" --args --remote-debugging-port=9222
```

When driving CDP programmatically, construct `CDPBackend(allow_domains={"gemini.google.com", "docs.google.com"})` so navigation cannot wander off-domain.

## Step 3 — Run & Export to Google Docs

1. Open `https://gemini.google.com/` and select **Deep Research**.
2. Paste the `## Prompt` section from the IaC Markdown file.
3. Review the research plan and click **Start research**.
4. When complete, click **Export to Docs**.

## Step 4 — Harvest into the Closed-Loop Lakehouse

```bash
# Sync exported Google Docs -> stedding/deep_research/gdrive_exports/ (.md/.docx + .gdrive_manifest.json)
mise run research:sync-gdrive

# Ingest -> DuckDB/DuckLake -> LanceDB v2 -> Graph edges -> Plan Compiler
mise run research:ingest
mise run research:compile-plan
```

Optional: enable `deep_research_manifest_sensor` (`300s` poll) and `deep_research_trigger_sensor` (`STOPPED` by default) in the Dagster UI to automate detection and TTL-deduplicated dispatch checks.

## Step 5 — Check Tier Budget & Quality

Materialize `deep_research_budget_asset` (flags any tier `> 150%` over monthly allocation) and inspect `deep_research_quality_check` on `deep_research_lakehouse`.
