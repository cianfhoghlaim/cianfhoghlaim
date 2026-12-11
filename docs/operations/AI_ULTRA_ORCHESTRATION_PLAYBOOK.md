# AI Ultra Orchestration Playbook

> **Practical Guide for Replicating Cianfhoghlaim's Multi-Tier Google AI Ultra (`Gemini 4 Carbon / Neon / Hydrogen`) + Paseo (`agy acp`) + Local Unsloth Studio (`Gemma 4`) Workflow.**
> Companion references: [`../../GEMINI.md`](../../GEMINI.md) · [`../../AGENTS.md`](../../AGENTS.md) · [`../NEW-USER-ONBOARDING.md`](../NEW-USER-ONBOARDING.md) · [`../CHEATSHEET.md`](../CHEATSHEET.md)

---

## 1. Cognitive Tier Matrix & Credit Strategy

To maximize throughput, reasoning quality, and Google AI Ultra credit efficiency—while keeping sensitive local data strictly air-gapped—route every workload to the lightest model tier capable of solving it deterministically:

| Tier | `run_workflow` `model` | Registry / LiteLLM Key | Backing Model / Endpoint | Optimal Workload |
|:--|:--|:--|:--|:--|
| **Tier 1A — Gemini 4 Carbon** | `pro` | `gemini-4-carbon-aistudio` (`GoogleAIUltraCarbon`) | `gemini-2.5-pro` via AI Studio (`GEMINI_STRONG_MODEL`) | System architecture, OpenSpec v2.3 epic/spec design, security/RBAC/legal reasoning (`sruth/cianchosaint`, `sruth/ciandlithe`), cross-package refactors (`packages/*`), final code review, workflow planning |
| **Tier 1B — Gemini 4 Neon** | `flash` | `gemini-4-neon-aistudio` / `gemini-3.5-flash-aistudio` (`GoogleAIUltraNeon` / `Primary`) | `gemini-3.5-flash` via AI Studio (`GEMINI_PRIMARY_MODEL`) | Default multimodal & Vision/OCR, feature coding, TanStack Start + CopilotKit UI, BAML typed extraction, Dagster & DLT pipeline wiring |
| **Tier 1C — Gemini 4 Hydrogen** | `flash_lite` | `gemini-3.5-flash-lite` (`AIStudioGemini35FlashLite`) | `gemini-3.5-flash-lite` via AI Studio | High-fan-out `run_workflow` parallel sweeps, YAML/Compose migrations, Markdown link audits, inventory checks, fast classification |
| **Tier 2 — Vertex AI Fallback** | — | `gemini-3.5-flash` (`VertexGemini35Flash`) | `GOOGLE_CLOUD_PROJECT` + ADC (`us-central1`) | Automatic enterprise cloud fallback when Tier 1 AI Studio quotas saturate |
| **Tier 3 — Local Unsloth Studio** | — | `gemma-4-26b-a4b` / `gemma-4-e4b` (`UnslothGemma4`) | `http://localhost:8888/v1` (Metal GPU: `unsloth/gemma-4-26B-A4B-it-GGUF:UD-Q4_K_XL` & `E4B`) | **Zero-egress** private vault processing (`./stedding/`), clearance-scoped `sruth/cianchosaint` internal agents, offline HTR/OCR, air-gapped fallback |

> **Hard Zero-Egress Boundary:** Files under `./stedding/` (including `identity/`, `dlithe_vault/`, `chosaint_vault/`, local DuckLake caches, and GGUF weights) and private records in `../leabharlann/` **must never** be committed to Git or routed to cloud endpoints. Point private-vault runs exclusively at Tier 3 (`UNSLOTH_BASE_URL=http://localhost:8888/v1`).

---

## 2. Antigravity `run_workflow` Multi-Agent Patterns

Google Antigravity's `run_workflow` tool executes an async Python script exposing `phase()`, `agent()`, `parallel()`, `pipeline()`, `log()`, and `trajectory()`. Every `agent()` call must return a `finish` payload matching its JSON `schema`, and accepts `model` (`"pro"`, `"flash"`, `"flash_lite"`, `"inherit"`), `type_name` (`"research"` for read-only inspection, `"self"` for implementation), and `workspace` (`"inherit"`, `"branch"`, `"share"`).

> **Important Workspace Rule:** `workspace="branch"` and `workspace="share"` create ephemeral isolated copies that are deleted as soon as the agent exits. When fanning out edits in parallel, either assign **strictly disjoint directories** on `workspace="inherit"` (shown in Pattern B) or instruct `branch` agents to return patches/commit SHAs via `finish` before exit.

### Pattern A — Parallel Read-Only Multi-Pillar Audit (`type_name="research"`)

Use **Hydrogen (`flash_lite`)** read-only `research` agents in parallel across the four pillars, then synthesize with **Carbon (`pro`)**:

```python
PILLARS = [
    ("Pillar 1 — Infrastructure", "bonneagar/stacks/ and bonneagar/komodo/"),
    ("Pillar 2 — Data & ML Core", "meaisinfhoghlaim/, dlt_sources/, baml_src/, cocoindex_flows/, orchestration/"),
    ("Pillar 3 — Bounded Verticals", "sruth/cianchosaint/, sruth/ciandlithe/, sruth/ciancheiltis/, sruth/tuatha/, sruth/gemini_hackathon/"),
    ("Pillar 4 — Agents & Web", "agents/, packages/, web/apps/cianfhoghlaim-nua/, web/hono-api/"),
]

AUDIT_SCHEMA = {
    "type": "object",
    "properties": {
        "pillar": {"type": "string"},
        "critical_findings": {"type": "array", "items": {"type": "string"}},
        "stale_refs": {"type": "array", "items": {"type": "string"}},
        "risk_level": {"type": "string", "enum": ["low", "medium", "high"]},
    },
    "required": ["pillar", "critical_findings", "stale_refs", "risk_level"],
}

phase("1. Parallel Hydrogen Pillar Sweep (Read-Only)")
reports = await parallel(
    PILLARS,
    lambda item: agent(
        prompt=(
            f"Read-only audit for {item[0]} covering {item[1]}.\n"
            "Check for broken relative paths, hardcoded retired model defaults, or "
            "cross-sruth imports. Do not modify files. Return concise findings via finish."
        ),
        schema=AUDIT_SCHEMA,
        role=f"Audit {item[0]}",
        type_name="research",
        workspace="inherit",
        model="flash_lite",
    ),
)

phase("2. Carbon Synthesis")
summary = await agent(
    prompt=(
        "Synthesize these four read-only pillar audit reports into a prioritized, "
        f"non-overlapping remediation checklist:\n\n{reports}"
    ),
    schema={"type": "string"},
    role="Carbon Architect",
    type_name="research",
    workspace="inherit",
    model="pro",
)
log(summary)
```

### Pattern B — Disjoint-Directory Multi-Tier Implementation Fan-Out

Use **Carbon (`pro`)** to define interfaces and assign non-overlapping paths, **Neon (`flash`)** to implement features in parallel, **Hydrogen (`flash_lite`)** to run bulk YAML/config sweeps, and **Carbon (`pro`)** to run final verification:

```python
import json

WORKSTREAM_SCHEMA = {
    "type": "array",
    "items": {
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "tier": {"type": "string", "enum": ["flash", "flash_lite"]},
            "owned_paths": {"type": "array", "items": {"type": "string"}},
            "task": {"type": "string"},
        },
        "required": ["id", "tier", "owned_paths", "task"],
    },
}

phase("1. Carbon Architecture & Ownership Partitioning")
workstreams = await agent(
    prompt=(
        "Inspect the target OpenSpec epic and partition the implementation into "
        "disjoint workstreams. Assign 'flash' for Python/BAML/TypeScript feature code "
        "and 'flash_lite' for repetitive YAML/config/link sweeps. Every workstream's "
        "owned_paths MUST be strictly disjoint and MUST exclude shared root files "
        "(pyproject.toml, mise.toml, package.json)."
    ),
    schema=WORKSTREAM_SCHEMA,
    role="Carbon Planner",
    type_name="self",
    workspace="inherit",
    model="pro",
)

neon_items = [w for w in workstreams if w["tier"] == "flash"]
hydrogen_items = [w for w in workstreams if w["tier"] == "flash_lite"]

phase("2. Neon Feature Builders + Hydrogen Config Sweepers (Parallel, Disjoint)")
async def run_worker(ws):
    owned = ", ".join(ws["owned_paths"])
    return await agent(
        prompt=(
            f"STRICT FILE OWNERSHIP: Only modify/create files under: {owned}.\n"
            "Do NOT touch files outside your owned paths and do NOT run git commit.\n\n"
            f"Task ({ws['id']}):\n{ws['task']}"
        ),
        schema={"type": "string"},
        role=f"{ws['tier']} {ws['id']}",
        type_name="self",
        workspace="inherit",
        model=ws["tier"],
    )

results = await parallel(neon_items + hydrogen_items, run_worker)

phase("3. Carbon Integration & Verification Gate")
verdict = await agent(
    prompt=(
        "All disjoint workers finished with:\n"
        f"{json.dumps(results, indent=2)}\n\n"
        "Run targeted checks (e.g. scripts/_antigravity_validate.py, pytest, "
        "mise run core:lint:baml) and report final status."
    ),
    schema={"type": "string"},
    role="Carbon Verifier",
    type_name="self",
    workspace="inherit",
    model="pro",
)
log(verdict)
```

---

## 3. Background Worktree Fleet (`Paseo` + `agy acp`)

For long-running background tasks that need isolated Git branches and mobile/web monitoring, dispatch work through self-hosted **Paseo** (`https://paseo.cianfhoghlaim.ie`, local `:6767`, `@getpaseo/cli@0.20.1`), which drives Antigravity CLI over the Agent Client Protocol (`agy acp`) inside `.paseo/worktrees`:

```bash
# 1. Start the local Paseo stack or CLI daemon
mise run devops:paseo:up                # or: bun run paseo
mise run devops:paseo:status

# 2. Launch parallel background worktree sessions via CLI
paseo run --agent agy --worktree epic-07-cianchosaint --detach \
  "Implement ClearanceScope validation tests inside sruth/cianchosaint/tests/ only."
paseo run --agent agy --worktree epic-08-ciandlithe --detach \
  "Verify RAGAS evaluation metrics inside sruth/ciandlithe/scripts/ only."

# 3. Inspect active sessions & worktrees
paseo daemon status
paseo ls
```

Programmatic Python orchestration lives in [`agents/antigravity_sdk/paseo_client.py`](../../agents/antigravity_sdk/paseo_client.py) and [`agents/antigravity_sdk/sdk_bridge.py`](../../agents/antigravity_sdk/sdk_bridge.py):

```python
from agents.antigravity_sdk import AntigravityBridge, PaseoClient

bridge = AntigravityBridge.from_registry(role="strong")  # resolves Gemini 4 Carbon
client = PaseoClient()                                  # http://127.0.0.1:6767
status = client.daemon_status()
if status.healthy:
    session = client.run_task(
        "Validate baml_src/sruth/ciandlithe schemas.",
        worktree="ciandlithe-baml-check",
        role="default",
    )
    print(session.session_id, session.model)
```

Merge verified worktree branches cleanly back on the coordinator host; never leave unmerged `.paseo/worktrees` branches drifting behind `main`.

---

## 4. BAML & LiteLLM Runtime Tier Switching

Runtime callers across `baml_src/clients.baml`, `bonneagar/stacks/litellm/config/config.yaml`, and `cianfhoghlaim.model_registry.MODEL_REGISTRY` switch tiers cleanly via environment variables without editing application code:

1. **Profile Gate (`MODEL_PROFILE=ultra`):**
   - `MODEL_PROFILE=ultra` (default in `.env.example` and `MODEL_REGISTRY`) exposes the full Google AI Ultra + Vertex AI + Unsloth Gemma 4 chain (`hackathon` restricts to public demo routes; `dev` exposes comparison baselines).
2. **Tier Mapping Variables (`GEMINI_CARBON_MODEL`, `GEMINI_NEON_MODEL`, `GEMINI_HYDROGEN_MODEL`):**
   - In `baml_src/clients.baml` and `bonneagar/stacks/litellm/compose.yaml`, **Carbon** reads `GEMINI_STRONG_MODEL` (default `gemini-2.5-pro`, backing `gemini-4-carbon-aistudio`) and **Neon** reads `GEMINI_PRIMARY_MODEL` (default `gemini-3.5-flash`, backing `gemini-4-neon-aistudio`), while **Hydrogen** uses `gemini-3.5-flash-lite` (`AIStudioGemini35FlashLite`) and **Vertex** uses `GEMINI_MODEL` (`VertexGemini35Flash`).
   - When adopting explicit tier-override env vars (`GEMINI_CARBON_MODEL`, `GEMINI_NEON_MODEL`, `GEMINI_HYDROGEN_MODEL`) in `.env` or per-process shells, export both the tier alias and the underlying runtime binding:

```bash
# Canonical Google AI Ultra profile
export MODEL_PROFILE=ultra
export GEMINI_CARBON_MODEL="${GEMINI_CARBON_MODEL:-gemini-4-carbon-aistudio}"
export GEMINI_NEON_MODEL="${GEMINI_NEON_MODEL:-gemini-4-neon-aistudio}"
export GEMINI_HYDROGEN_MODEL="${GEMINI_HYDROGEN_MODEL:-gemini-3.5-flash-lite}"

# Map tier overrides onto live BAML / LiteLLM / Antigravity SDK runtime vars
export GEMINI_STRONG_MODEL="${GEMINI_STRONG_MODEL:-gemini-2.5-pro}"
export GEMINI_PRIMARY_MODEL="${GEMINI_PRIMARY_MODEL:-gemini-3.5-flash}"
export GEMINI_MODEL="${GEMINI_MODEL:-gemini-3.5-flash}"
export ANTIGRAVITY_MODEL="$GEMINI_NEON_MODEL"

# Tier 3 local Metal GPU fallback / zero-egress override
export UNSLOTH_BASE_URL="http://localhost:8888/v1"
export UNSLOTH_MODEL="unsloth/gemma-4-26B-A4B-it-GGUF:UD-Q4_K_XL"
```

3. **Zero-Egress Switch for Private Vaults (`stedding/`):**
   ```bash
   # Default execution routes to Tier 3 local Unsloth Gemma 4 (pass --cloud-first only for non-private public corpora)
   ANTIGRAVITY_MODEL="gemma-4-26b-a4b" uv run python sruth/ciandlithe/scripts/run_leabharlann_corpus_extract.py --dry-run
   ```
4. **Verify Registry, BAML & LiteLLM Alignment:**
   ```bash
   mise run ml:registry:audit
   mise run core:lint:baml
   uv run python scripts/validate_litellm_config.py
   ```
