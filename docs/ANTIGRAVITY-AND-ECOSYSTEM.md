# Google Antigravity, AI Ultra Orchestration & Google AI Ecosystem Handbook

> Canonical operational handbook for running **Google Antigravity (`agy`)**, **3-tier Gemini 4 (`Carbon` / `Neon` / `Hydrogen`)** orchestration, **Paseo (`agy acp`)**, **ADK Web Studio**, custom subagents, lifecycle hooks, `/run-workflow` multi-agent scripts, **Gemini Deep Research → Google Drive → Lakehouse** sync, and the 3-site Google AI ecosystem (`antigravity.google`, `deepmind.google`, `gemini.google.com`) across `cianfhoghlaim`.
>
> Navigation: [docs/README.md](README.md) · [Root README](../README.md) · Companion Handbooks: [ONBOARDING-AND-CHEATSHEET.md](ONBOARDING-AND-CHEATSHEET.md) · [MODELS-SCHEMAS-AND-OCR.md](MODELS-SCHEMAS-AND-OCR.md) · [DATA-LAKEHOUSE-AND-PIPELINES.md](DATA-LAKEHOUSE-AND-PIPELINES.md) · [CURRICULUM-AND-BIEP.md](CURRICULUM-AND-BIEP.md) · [INFRASTRUCTURE-AND-DEPLOYMENT.md](INFRASTRUCTURE-AND-DEPLOYMENT.md) · [SECURITY-SECRETS-AND-EDGE.md](SECURITY-SECRETS-AND-EDGE.md) · [HISTORY-AND-AUDITS.md](HISTORY-AND-AUDITS.md) · [examples/README.md](examples/README.md)

---

## Table of Contents

1. [Runtime Surfaces, 3-Tier Cognitive Matrix & Hard Boundaries](#1-runtime-surfaces-3-tier-cognitive-matrix--hard-boundaries)
2. [Feature Selection Decision Tree & Multi-Agent Orchestration Matrix](#2-feature-selection-decision-tree--multi-agent-orchestration-matrix)
3. [Autonomous Codebase Optimization with `/teamwork`](#3-autonomous-codebase-optimization-with-teamwork)
4. [Antigravity `run_workflow` Multi-Agent Python Patterns](#4-antigravity-run_workflow-multi-agent-python-patterns)
5. [Background Worktree Fleet (`Paseo` + `agy acp`) & Runtime Tier Switching](#5-background-worktree-fleet-paseo--agy-acp--runtime-tier-switching)
6. [Workspace Customizations, Guardrails & The `/learn` Feedback Loop](#6-workspace-customizations-guardrails--the-learn-feedback-loop)
7. [Gemini Deep Research → Google Drive → CocoIndex 1.4 & ADK Sync Runbook](#7-gemini-deep-research--google-drive--cocoindex-14--adk-sync-runbook)
8. [Google AI Ecosystem Architecture & Machine-Readable Documentation Directory](#8-google-ai-ecosystem-architecture--machine-readable-documentation-directory)
9. [Catalog A: `antigravity.google` Platform, Docs & Engineering Blog](#9-catalog-a-antigravitygoogle-platform-docs--engineering-blog)
10. [Catalog B: `deepmind.google` & Google AI Developer Docs](#10-catalog-b-deepmindgoogle--google-ai-developer-docs)
11. [Catalog C: `gemini.google.com` & Google AI Ultra Workspace](#11-catalog-c-geminigooglecom--google-ai-ultra-workspace)

---

## 1. Runtime Surfaces, 3-Tier Cognitive Matrix & Hard Boundaries

> **Operational Scope Note:** Ongoing AI agent & fleet operational playbooks live here (`ANTIGRAVITY-AND-ECOSYSTEM.md`), local hardware/Pydantic v2 + HF Transformers/OCR registries live in [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md), host/control-plane bring-up & troubleshooting live in [`INFRASTRUCTURE-AND-DEPLOYMENT.md`](INFRASTRUCTURE-AND-DEPLOYMENT.md) and [`SECURITY-SECRETS-AND-EDGE.md`](SECURITY-SECRETS-AND-EDGE.md), and point-in-time historical reports live in [`HISTORY-AND-AUDITS.md`](HISTORY-AND-AUDITS.md).

### 1.1 Cognitive Tier Matrix & Credit Strategy

To maximize throughput, reasoning quality, and Google AI Ultra credit efficiency—while keeping sensitive local data strictly air-gapped—route every workload to the lightest model tier capable of solving it deterministically (per [`../GEMINI.md`](../GEMINI.md), [`../AGENTS.md`](../AGENTS.md), and `.gemini/settings.json`):

| Tier | `run_workflow` `model` | Registry / LiteLLM Key | Backing Model / Endpoint | Optimal Workload |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1A — Gemini 4 Carbon** | `pro` | `gemini-4-carbon-aistudio` (`GoogleAIUltraCarbon`) | `gemini-2.5-pro` via AI Studio (`GEMINI_STRONG_MODEL`) | System architecture, `/plan /grill-me`, `/boost`, `/teamwork` orchestrator & auditors, OpenSpec v2.3 epic/spec design, security/RBAC/legal reasoning (`sruth/cianchosaint`, `sruth/ciandlithe`), cross-package refactors (`packages/*`), final code review |
| **Tier 1B — Gemini 4 Neon** | `flash` | `gemini-4-neon-aistudio` / `gemini-3.5-flash-aistudio` (`GoogleAIUltraNeon` / `Primary`) | `gemini-3.5-flash` via AI Studio (`GEMINI_PRIMARY_MODEL`) | Default coding workhorse, multimodal & Vision/OCR, TanStack Start + CopilotKit UI, Pydantic v2 + HF Transformers typed extraction, Dagster & DLT pipeline wiring, `/swarm` workers |
| **Tier 1C — Gemini 4 Hydrogen** | `flash_lite` | `gemini-4-hydrogen-aistudio` / `gemini-3.5-flash-lite` (`AIStudioGemini35FlashLite`) | `gemini-3.5-flash-lite` via AI Studio | High-fan-out `/run-workflow` parallel sweeps, YAML/Compose/stack audits, Markdown link checks, inventory checks, fast classification |
| **Tier 2 — Vertex AI Fallback** | — | `gemini-3.5-flash` (`VertexGemini35Flash`) | `GOOGLE_CLOUD_PROJECT` + ADC (EU region / `us-central1`, `bonneagar/stacks/gcp-gemini-vertex/`) | Automatic enterprise cloud fallback when Tier 1 AI Studio quotas saturate |
| **Tier 3 — Local Unsloth Studio** | — | `gemma-4-26b-a4b` / `gemma-4-e4b` (`UnslothGemma4`) | `http://localhost:8888/v1` (Metal GPU: `unsloth/gemma-4-26B-A4B-it-GGUF:UD-Q4_K_XL` & `E4B`) | **Mandatory zero-egress** private vault processing (`./stedding/`), clearance-scoped `sruth/cianchosaint` internal agents, offline HTR/OCR, air-gapped development fallback |

### 1.2 Orchestration Services & Sovereign Data Boundaries

- **Orchestration Endpoints:**
  - **Paseo**: `paseo.sh` on `:6767` (`https://paseo.cianfhoghlaim.ie`), driving `agy acp` across isolated Git worktrees (`bonneagar/stacks/paseo/`).
  - **ADK Web Studio**: `:8020` (`https://adk.cianfhoghlaim.ie`, `bonneagar/stacks/adk-web/`).
  - **LiteLLM / Pangolin AI Gateway**: `:4000` (`https://ai.cianfhoghlaim.ie/v1`).
- **Ready-to-Run Examples:** Copy-paste prompt recipes and 6 reusable `/run-workflow` Python scripts live in [`examples/antigravity/README.md`](examples/antigravity/README.md).

> [!CAUTION]
> **Hard Sovereign Workspace Boundaries:**
> 1. **Zero-Egress Vault Rule (`./stedding/`)**: Files under `./stedding/` (including `identity/`, `dlithe_vault/`, `chosaint_vault/`, `deep_research/`, local DuckLake caches, and GGUF weights) **must never** be committed to Git or routed to cloud `/teamwork`, Remote Agents, cloud `/swarm`, or external cloud APIs. Route vault inference exclusively to Tier 3 local Unsloth Studio Gemma 4 (`UNSLOTH_BASE_URL=http://localhost:8888/v1`).
> 2. **Read-Only Corpus Rule (`../leabharlann/`)**: `/Users/cianmacandeisigh/dev/leabharlann` is a strictly read-only research corpus worktree — never mutate or delete files there (and never egress private records inside it to cloud endpoints).

---

## 2. Feature Selection Decision Tree & Multi-Agent Orchestration Matrix

### 2.1 Feature Selection Decision Tree

```mermaid
flowchart TD
    Start["Task in cianfhoghlaim"] --> Q1{"Requirements clear?"}
    Q1 -- "No / Ambiguous" --> Grill["/plan /grill-me<br/>(Align OpenSpec / design 1 question at a time)"]
    Grill --> Q2
    Q1 -- "Yes" --> Q2{"Scope & Horizon?"}

    Q2 -- "Quick edit / lookup" --> Direct["Direct Chat + @mentions<br/>(Neon / Hydrogen)"]
    Q2 -- "Focused side task<br/>(audit, research, UI QA)" --> Subagent["Custom Subagent (.agents/agents/*.md)<br/>or /browser"]
    Q2 -- "Hard bug, race condition,<br/>tricky refactor" --> Boost["/boost<br/>(DeepCoder / DeepInvestigator + challenge rounds)"]
    Q2 -- "Deterministic fan-out<br/>across N files/stacks/schemas" --> Workflow["/run-workflow<br/>(Python parallel()/pipeline() + JSON Schema)"]
    Q2 -- "Broad multi-package work<br/>needing live steering" --> Swarm["/swarm<br/>(Named workers + @verifier on shared board)"]
    Q2 -- "Multi-milestone epic OR<br/>benchmark-driven optimization" --> Teamwork["/teamwork<br/>(Sentinel + Orchestrator + Dynamic Proxy + Auditors)"]
    Q2 -- "Recurring repo hygiene<br/>or drift checks" --> Schedule["/schedule or Remote Agents<br/>(Isolated Git worktree cron)"]

    Direct --> Learn["/learn<br/>(Promote corrections to .agents/rules/ or skills/)"]
    Boost --> Learn
    Swarm --> Learn
    Teamwork --> Learn
```

### 2.2 Multi-Agent Orchestration Matrix (`cianfhoghlaim` Mapping)

| Feature | Best For in `cianfhoghlaim` | Horizon | Workspace / Isolation | Verification Gate | Model Tier |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Direct Chat** | Single-file edits, `mise` commands, quick `ccc:search` lookups | Seconds–mins | Active repo | Self + `mise run` | **Neon** (`flash`) |
| **`/plan /grill-me`** | Underspecified `openspec/changes/` proposals, new `sruth/*` verticals, schema design | Minutes | Active repo (read-only until approved) | Interactive 1-question-at-a-time interview + `implementation_plan.md` | **Carbon** (`pro`) |
| **Custom Subagents** (`.agents/agents/*.md`) | Focused specialist audits (`sruth-boundary-auditor`, `structured-output-schema-reviewer`, `benchmark-proxy-designer`) | Seconds–mins | `inherit`, `share`, or `branch` | Parent agent reviews structured report | Per-agent frontmatter |
| **`/boost`** | Hard bugs, DuckLake/LanceDB lock races, TanStack Start SSR/AG-UI desyncs, tricky refactors | Mins–hours | Isolated subagent contexts in current workspace | `DeepCoder`/`DeepInvestigator` + adversarial improvement rounds | **Carbon** (`pro`) |
| **`/run-workflow`** | Deterministic fan-out across 5 `sruth/*` flows, 108 `bonneagar/` stacks, 110 skills, or `schemas_src/` files | Mins | Ephemeral `inherit`/`branch`/`share` per agent | Strict JSON Schema `finish` per agent + aggregated summary | **Hydrogen** (`flash_lite`) or **Neon** |
| **`/swarm`** | Broad tasks splitting cleanly across independent packages (e.g., `web/packages/*` + `web/hono-api` + tests) | Mins–hours | Shared board + optional per-worker `share` copies | Dedicated `@verifier` worker + `@monitor` stall detector | **Neon** workers + **Carbon** `@verifier` |
| **`/teamwork`** | Multi-milestone migrations, repository-scale refactors, and **benchmark-driven autonomous codebase optimization** | Hours–days | Dedicated `~/teamwork_projects/{PROJECT_NAME}` + exclusive file ownership | `Critic`, `Challenger`, `Auditor`, and `Success Auditor` gates | **Carbon** orchestrator + **Neon/Hydrogen** workers |
| **`/goal`** | Overnight single-agent runs with explicit objective completion criteria (`mise run core:ci`) | Mins–hours | Active repo / worktree | Self-verifies exit criteria before stopping | **Carbon** / **Neon** |
| **`/schedule` & Remote Agents** | Weekly drift sweeps (`sync:all`, `devops:validate-stacks:strict`, `openspec validate --strict`, upstream docs hash check) | Recurring | Isolated Git worktree (local) or Google-managed cloud (Remote Agents) | Automated report / PR / notification | **Hydrogen** / **Neon** |
| **Paseo (`agy acp`)** | Self-hosted `https://paseo.cianfhoghlaim.ie` (`:6767`) parallel worktree dashboard & mobile relay | Continuous | Per-session Git worktrees on `bunchloch` | Standard Antigravity CLI + `mise` gates | Configured via `agy` |

---

## 3. Autonomous Codebase Optimization with `/teamwork`

Based on Google Antigravity's [Autonomous codebase optimization with Antigravity and Gemini](https://antigravity.google/blog/autonomous-codebase-optimization-with-teamwork/) methodology (Dec 3, 2026), `/teamwork` excels when a codebase optimization is governed by a quantitative benchmark that is **too slow** for a standard single-agent edit-test loop.

### Why Standard Agent Loops Fail on Slow Benchmarks
- Running a full OCR/HTR evaluation corpus in `meaisinfhoghlaim/`, a full CocoIndex + DuckLake rebuild across all 6 LC subjects, or a full RAGAS legal eval suite takes tens of minutes to hours.
- Hand-crafted static microbenchmarks suffer from **Goodhart's Law**: an agent optimizes the proxy while true end-to-end performance stagnates or regresses.
- Uncoordinated parallel agents crowd onto the same hotspots and duplicate work.

### How `/teamwork` Solves It
1. **Jointly discovers *what* to optimize and *how* to measure cheaply**: Explorers profile the codebase and construct fast, faithful proxy benchmarks.
2. **Periodic proxy re-validation against the True Benchmark**: Expensive true evaluations are reserved to confirm genuine gains and recalibrate proxies so Goodhart's Law cannot creep in.
3. **Adversarial verification gates**:
   - **Sentinel** records your approved brief and spawns the final **Success Auditor**.
   - **Project Orchestrator** decomposes work into milestones with **exclusive file ownership** per Worker, handing off to a fresh successor between milestones to avoid context rot.
   - **Critic** reviews correctness, interfaces, and style.
   - **Challenger** builds adversarial edge-case, accuracy-regression, and worst-case stress tests.
   - **Auditor** verifies real command output against the chosen integrity mode (`development`, `demo`, or `benchmark`).

### 5-Step Recipe for Running `/teamwork` in `cianfhoghlaim`
1. **Define the True Benchmark & Accuracy Floor first**: Use `@benchmark-proxy-designer` (`.agents/agents/benchmark-proxy-designer.md`) to lock down an authoritative, deterministic benchmark command and a non-negotiable correctness/accuracy floor (e.g., WER/CER, Pydantic v2 + HF Transformers schema pass rate, Recall@10, or `mise run core:ci`).
2. **Select Integrity Mode**: Use `benchmark` mode for performance optimization campaigns so the Auditor strictly rejects mocked timings, skipped tests, or dataset leakage.
3. **Complete the Phase 1 Scoping Interview**: Provide `cianfhoghlaim`'s invariants explicitly (`sruth/*` isolation, 3-tier model routing, `USE_LOCAL_SCRAPES=true`, no `.env` hand-edits).
4. **Monitor in `~/teamwork_projects/{PROJECT_NAME}`**: Let the team run autonomously through milestones; inspect the live subagent panel or CLI status bar.
5. **Land & Verify in `cianfhoghlaim`**: Cherry-pick or merge the verified diff back into a feature branch and run `mise run core:ci` before committing.

See copy-pasteable briefs in [`examples/antigravity/prompts/teamwork-codebase-optimization.md`](examples/antigravity/prompts/teamwork-codebase-optimization.md).

---

## 4. Antigravity `run_workflow` Multi-Agent Python Patterns

Google Antigravity's `run_workflow` tool executes an async Python script exposing `phase()`, `agent()`, `parallel()`, `pipeline()`, `call_tool()`, `log()`, and `trajectory()`. Every `agent()` call must return a `finish` payload matching its JSON `schema`, and accepts `model` (`"pro"`, `"flash"`, `"flash_lite"`, `"inherit"`), `type_name` (`"research"` for read-only inspection, `"self"` for implementation), and `workspace` (`"inherit"`, `"branch"`, `"share"`).

> [!IMPORTANT]
> **Ephemeral Workspace Rule:** `workspace="branch"` and `workspace="share"` inside `run_workflow` create ephemeral isolated copies that are deleted as soon as the agent exits. When fanning out edits in parallel, either assign **strictly disjoint directories** on `workspace="inherit"` (Pattern B) or instruct `branch` agents to return patches/commit SHAs via `finish` before exit.

### Pattern A — Parallel Read-Only Multi-Pillar Audit (`type_name="research"`)

Use **Hydrogen (`flash_lite`)** read-only `research` agents in parallel across the four pillars, then synthesize with **Carbon (`pro`)**:

```python
PILLARS = [
    ("Pillar 1 — Infrastructure", "bonneagar/stacks/ and bonneagar/komodo/"),
    ("Pillar 2 — Data & ML Core", "meaisinfhoghlaim/, dlt_sources/, schemas_src/, cocoindex_flows/, orchestration/"),
    ("Pillar 3 — Bounded Verticals", "sruth/cianchosaint, sruth/ciandlithe, sruth/ciancheiltis, sruth/tuatha, sruth/gemini_hackathon"),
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
        "disjoint workstreams. Assign 'flash' for Python/Pydantic v2 + HF Transformers/TypeScript feature code "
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
        "mise run schemas_src.cli check) and report final status."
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

## 5. Background Worktree Fleet (`Paseo` + `agy acp`) & Runtime Tier Switching

### 5.1 Dispatching Worktrees via Paseo (`:6767`)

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

Programmatic Python orchestration lives in [`../agents/antigravity_sdk/paseo_client.py`](../agents/antigravity_sdk/paseo_client.py) and [`../agents/antigravity_sdk/sdk_bridge.py`](../agents/antigravity_sdk/sdk_bridge.py):

```python
from agents.antigravity_sdk import AntigravityBridge, PaseoClient

bridge = AntigravityBridge.from_registry(role="strong")  # resolves Gemini 4 Carbon
client = PaseoClient()                                  # http://127.0.0.1:6767
status = client.daemon_status()
if status.healthy:
    session = client.run_task(
        "Validate schemas_src/sruth/ciandlithe schemas.",
        worktree="ciandlithe-structured-check",
        role="default",
    )
    print(session.session_id, session.model)
```

Merge verified worktree branches cleanly back on the coordinator host; never leave unmerged `.paseo/worktrees` branches drifting behind `main`.

### 5.2 Pydantic v2 + HF Transformers & LiteLLM Runtime Tier Switching

Runtime callers across `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py`, `bonneagar/stacks/litellm/config/config.yaml`, and `cianfhoghlaim.model_registry.MODEL_REGISTRY` switch tiers cleanly via environment variables without editing application code:

1. **Profile Gate (`MODEL_PROFILE=ultra`):**
   - `MODEL_PROFILE=ultra` (default in `.env.example` and `MODEL_REGISTRY`) exposes the full Google AI Ultra + Vertex AI + Unsloth Gemma 4 chain (`hackathon` restricts to public demo routes; `dev` exposes comparison baselines).
2. **Tier Mapping Variables (`GEMINI_CARBON_MODEL`, `GEMINI_NEON_MODEL`, `GEMINI_HYDROGEN_MODEL`):**
   - In `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` and `bonneagar/stacks/litellm/compose.yaml`, **Carbon** reads `GEMINI_STRONG_MODEL` (default `gemini-2.5-pro`, backing `gemini-4-carbon-aistudio`) and **Neon** reads `GEMINI_PRIMARY_MODEL` (default `gemini-3.5-flash`, backing `gemini-4-neon-aistudio`), while **Hydrogen** uses `gemini-3.5-flash-lite` (`AIStudioGemini35FlashLite`) and **Vertex** uses `GEMINI_MODEL` (`VertexGemini35Flash`).
   - When adopting explicit tier-override env vars in `.env` or per-process shells, export both the tier alias and the underlying runtime binding:

```bash
# Canonical Google AI Ultra profile
export MODEL_PROFILE=ultra
export GEMINI_CARBON_MODEL="${GEMINI_CARBON_MODEL:-gemini-4-carbon-aistudio}"
export GEMINI_NEON_MODEL="${GEMINI_NEON_MODEL:-gemini-4-neon-aistudio}"
export GEMINI_HYDROGEN_MODEL="${GEMINI_HYDROGEN_MODEL:-gemini-3.5-flash-lite}"

# Map tier overrides onto live Pydantic v2 + HF Transformers / LiteLLM / Antigravity SDK runtime vars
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
4. **Verify Registry, Pydantic v2 + HF Transformers & LiteLLM Alignment:**
   ```bash
   mise run ml:registry:audit
   mise run schemas_src.cli check
   uv run python scripts/validate_litellm_config.py
   ```

---

## 6. Workspace Customizations, Guardrails & The `/learn` Feedback Loop

Antigravity discovers workspace customizations automatically from `.agents/` and root rule files:

| Layer | Location in `cianfhoghlaim` | Purpose & Key Inventory | Validation |
| :--- | :--- | :--- | :--- |
| **Root Rules** | [`../GEMINI.md`](../GEMINI.md), [`../AGENTS.md`](../AGENTS.md), `sruth/*/GEMINI.md` | Always-on workspace architecture & invariants (`< 24 KB` per file; aggregate budget `20,000` tokens) | `python3 scripts/_antigravity_validate.py` |
| **Scoped Rules** | [`.agents/rules/sruth-boundaries.md`](../.agents/rules/sruth-boundaries.md) | Always-on or `model_decision` guardrails enforcing `sruth/*` isolation | `python3 scripts/_antigravity_validate.py` |
| **Skills** | [`.agents/skills/`](../.agents/skills/) (110 skills) | Progressive-disclosure procedures loaded on demand (e.g., [`antigravity-workflows`](../.agents/skills/antigravity-workflows/SKILL.md), [`antigravity-sdk`](../.agents/skills/antigravity-sdk/SKILL.md), [`paseo`](../.agents/skills/paseo/SKILL.md), [`google-adk`](../.agents/skills/google-adk/SKILL.md)) | `mise run core:lint:skills` |
| **Custom Subagents** | `.agents/agents/<name>.md` | `structured-output-schema-reviewer`, `benchmark-proxy-designer`, `data-pipeline-troubleshooter`, `deep-research-architect`, `infra-pangolin-verifier`, `sruth-boundary-auditor`, `web-ui-verifier` | `python3 scripts/_antigravity_validate.py` |
| **Lifecycle Hooks** | [`.agents/hooks.json`](../.agents/hooks.json) + [`../scripts/hooks/antigravity_guard.py`](../scripts/hooks/antigravity_guard.py) | Deterministic `PreToolUse` guards (blocks `leabharlann/` writes, `.env` direct edits, `stedding/` cloud egress, retired configs, destructive `pulumi destroy`/`docker system prune`) | `python3 scripts/_antigravity_validate.py` + `uv run pytest tests/test_antigravity_guard.py -v` |
| **MCP Config** | [`.gemini/mcp_config.template.json`](../.gemini/mcp_config.template.json) | Streamable HTTP (`/mcp`) & stdio MCP servers (`cognee`, `motherduck`, `crawl4ai` primary, `chrome`, `infisical`; `firecrawl` optional/legacy) | `mise run sync:mcp-config` + `mise run mcp:doctor` |

### Continuous Improvement with `/learn`

Whenever you correct an agent twice or solve a tricky setup (e.g., a `mise` flag, a Dagster `dg` quirk, or a Pydantic v2 + HF Transformers codegen edge case), run `/learn`. Antigravity drafts a `learning_proposal.md` classifying the lesson as either a **Rule** (short invariant in `.agents/rules/`) or a **Skill** (multi-step procedure in `.agents/skills/`), preferring updates to existing files over duplicates, and writes only after your approval.

```bash
# Full Antigravity customization & guardrail validation suite
python3 scripts/_antigravity_validate.py
uv run pytest tests/test_antigravity_guard.py -v
mise run mcp:doctor
mise run core:lint:skills
```

---

## 7. Gemini Deep Research → Google Drive → CocoIndex 1.4 & ADK Sync Runbook

End-to-end automated pipeline for turning **Gemini Deep Research** reports generated on `gemini.google.com` (mobile or web, Google AI Pro / Ultra) into searchable local context for **CocoIndex `>=1.4.0`** (LanceDB + `google/embeddinggemma-2`), **DuckDB/DuckLake**, and the **Google ADK `>=2.16.0`** Plan Compiler — without taking screenshots, AirDropping, or manually downloading `.docx`/`.pdf` files.

### 7.1 Architecture & `.gdoc` Pointer Bridge

```mermaid
flowchart LR
    Phone["Gemini App / gemini.google.com<br/>Tap 'Export to Docs'"] --> GDrive["Google Drive (My Drive)<br/>Native Google Docs"]
    API["Programmatic Path<br/>mise run research:run-api<br/>(Interactions API)"] --> Vault

    GDrive -->|"scripts/deep_research/gdrive_sync.py<br/>Drive API export -> .md (+ frontmatter)<br/>+ (1)/(2) dedupe + manifest"| Vault["stedding/deep_research/gdrive_exports/<br/>(gitignored, zero-egress)"]

    Vault -->|"dlt: deep_research_lakehouse_source"| DuckDB["DuckDB / DuckLake<br/>4 normalized tables"]
    Vault -->|"CocoIndex 1.4 live_walk<br/>debounce + EmbeddingGemma-2"| LanceDB["LanceDB<br/>deep_research_chunks<br/>(Vector + BM25 FTS)"]
    DuckDB --> ADK["Google ADK 2.16+ Workflow<br/>Normalize -> Parallel Intel -> Plan Compiler"]
    ADK --> Plans["stedding/deep_research/compiled_plans/<br/>Antigravity /plan & OpenSpec drafts"]
```

- **Why `.gdoc` stubs need this bridge:** Tapping **Export to Docs** in `gemini.google.com` creates a native Google Doc in `My Drive/`. On macOS Google Drive for Desktop (`~/Library/CloudStorage/GoogleDrive-*/My Drive/`), `.gdoc` files are **178-byte JSON pointer stubs** (`{"doc_id": "..."}`) rather than readable text. `scripts/deep_research/gdrive_sync.py` resolves them via the Drive API (`files.export` to `text/markdown`), collapses `(1)`/`(2)`/`(3)` duplicate exports to the newest revision, prepends YAML provenance frontmatter (`gdrive_doc_id`, `gdrive_title`, `gdrive_modified_time`, `gdrive_url`), and writes incrementally into `stedding/deep_research/gdrive_exports/`.

### 7.2 Step-by-Step Setup & Workflow

#### Step 1: Authenticate Google Drive (Option A or B)
- **Option A — Interactive Antigravity `gdrive` Plugin (Fastest):** Open the **Antigravity Plugins Manager**, locate the **`gdrive`** plugin (`provider: google`, scopes `drive` + `userinfo.email`), and click **Reconnect / Sign In**. `gdrive_sync.py` detects `gdrive` on `PATH` (`--transport auto`).
- **Option B — Headless OAuth2 (Recommended for Unattended / Scheduled Sync):** Enable the **Google Drive API** in Google Cloud Console, create an **OAuth 2.0 Client ID (Desktop app)**, and store it in the gitignored vault:
  ```bash
  mkdir -p stedding/credentials
  mv ~/Downloads/client_secret_*.json stedding/credentials/gdrive_oauth_client.json
  chmod 600 stedding/credentials/gdrive_oauth_client.json
  uv add google-api-python-client google-auth-oauthlib
  ```
  The first run completes browser consent and caches `stedding/credentials/gdrive_deep_research_token.json` (`0o600`, gitignored).

#### Step 2: Optional Dedicated Drive Folder
Create `My Drive/Gemini Deep Research/` in `drive.google.com` (override via `export GEMINI_GDRIVE_FOLDER_NAME="Gemini Deep Research"` or `GEMINI_GDRIVE_FOLDER_ID="<drive_folder_id>"`).

#### Step 3: One-Time Backfill of Existing `My Drive/` Root `.gdoc` Files
```bash
# Preview exports without writing
mise run research:sync-gdrive --scan-root --only-deep-research --dry-run

# Full backfill + DLT DuckLake ingestion + CocoIndex/LanceDB EmbeddingGemma-2 indexing + /plan compiler
mise run research:sync-and-index --scan-root --only-deep-research
```
This exports unique Deep Research Docs with YAML frontmatter to `stedding/deep_research/gdrive_exports/`, tracks revisions in `.gdrive_manifest.json`, skips non-research scratchpads (`--only-deep-research`), loads `deep_research_lakehouse_source` into `stedding/lakehouse/cianfhoghlaim_research.duckdb` (`deep_research_documents`, `deep_research_sections`, `deep_research_citations`, `deep_research_work_items`, backfilling `.docx`-fallback provenance from `.gdrive_manifest.json`), upserts `DeepResearchChunk/v2` records into LanceDB `deep_research_chunks` via `merge_insert("chunk_id")` with BM25 FTS + `google/embeddinggemma-2` (768-d) vectors (pass `--rebuild-lance` only when migrating legacy v1 `vector` columns), materializes `deep_research.deep_research_graph_edges` SQL triples with optional live Graphiti (`--live-graphiti`, metadata-only zero-egress guard unless `CIANFHOGHLAIM_GRAPH_LOCAL_ONLY=true`) and Cognee (`--live-cognee`) episodes, and compiles `/plan` drafts and `openspec_draft/{proposal.md,tasks.md,spec_delta.md}` bundles into `stedding/deep_research/compiled_plans/`.

#### Step 4: Ongoing Phone-to-Repo Workflow & Promotion Gate
```bash
# 1. Incremental sync after tapping 'Export to Docs' on phone
mise run research:sync-and-index

# 2. Hybrid search across indexed Deep Research corpus
mise run research:search "CocoIndex 1.4 incremental indexing"

# 3. Optional live CocoIndex 1.4 watcher (debounce=250ms, debounce_max_wait=5s, rescan_interval=3600s)
uv run cocoindex update -L cocoindex_flows/local/deep_research.py:deep_research_flow_app

# 4. Programmatic alternative via Gemini Interactions API (deep-research-preview-04-2026)
mise run research:run-api --prompt "Compare CocoIndex 1.4 partial updates with Dagster asset sensors" --output stedding/deep_research/cocoindex_vs_dagster.md
mise run research:ingest --embed
```
- **Dagster Layer 1 Component (`STOPPED` by default):** [`../orchestration/defs/1_ingestion/deep_research/__init__.py`](../orchestration/defs/1_ingestion/deep_research/__init__.py) wires `gdrive_deep_research_exports` → `deep_research_lakehouse` → `deep_research_chunks` → `deep_research_graph_edges`, `deep_research_manifest_sensor`, and `deep_research_daily_sync_schedule` (`15 6 * * * Europe/Dublin`). Legacy `orchestration/pipelines/raw_files/gemini_deep_research/defs.yaml` stays scoped strictly to read-only `../leabharlann/gemini_deep_research/`.
- **Fail-Closed Promotion to Tracked Repo:** [`../scripts/deep_research/promote.py`](../scripts/deep_research/promote.py) (`zone="public"`, `dry_run=True` by default) audits secrets, PII, hardcoded `/Users/.../` paths, and vault markers before promoting cleared reports to `docs/research/deep_research/` (`research/README.md`) or `target_kind="openspec_draft"` to `openspec/changes/<date>-<slug>/`.

### 7.3 Implemented Components & Verification

| Component | Path | Responsibility |
| :--- | :--- | :--- |
| Google Drive sync bridge | [`../scripts/deep_research/gdrive_sync.py`](../scripts/deep_research/gdrive_sync.py) | Incremental Drive API / `gdrive` CLI exporter, `.gdoc` stub discovery, `(1)`/`(2)` dedupe, YAML frontmatter, `.gdrive_manifest.json` |
| Fail-closed promotion gate | [`../scripts/deep_research/promote.py`](../scripts/deep_research/promote.py) | `--zone public\|private` PII/secret/vault audit; promotes `openspec_draft` to `openspec/changes/<date>-<slug>/` |
| Unified CLI | [`../scripts/deep_research/cli.py`](../scripts/deep_research/cli.py) | `auth-doctor`, `sync-gdrive`, `ingest` (`--rebuild-lance`, `--live-graphiti`, `--live-cognee`), `compile-plan`, `search`, `ground-context`, `run-api` |
| CocoIndex 1.4 App | [`../cocoindex_flows/local/deep_research.py`](../cocoindex_flows/local/deep_research.py) | Unified `DeepResearchChunk/v2` schema (`embedding`, `gdrive_doc_id`), `live_walk()`, `merge_insert` upsert |
| DLT 4-table source | [`../dlt_sources/local/gemini_deep_research.py`](../dlt_sources/local/gemini_deep_research.py) | Parses YAML frontmatter & backfills `.docx`-fallback provenance from `.gdrive_manifest.json` |
| Graphiti / Cognee sync | [`../agents/meaisinfhoghlaim/firecrawl_mcp/memory/deep_research_graph_sync.py`](../agents/meaisinfhoghlaim/firecrawl_mcp/memory/deep_research_graph_sync.py) | SQL `deep_research_graph_edges` + async Graphiti `add_episode()` (`FALKORDB_URI`, zero-egress guard) + Cognee `cognify()` *(Crawl4AI-first scraping; legacy package path)* |
| Dagster Layer 1 component | [`../orchestration/defs/1_ingestion/deep_research/__init__.py`](../orchestration/defs/1_ingestion/deep_research/__init__.py) | 4 chained assets, `deep_research_manifest_sensor`, `deep_research_daily_sync_schedule` (`STOPPED` by default) |
| Google ADK 2.16+ workflow | [`../agents/adk/workflows/deep_research_workflow.py`](../agents/adk/workflows/deep_research_workflow.py) | `tool_sync_gdrive_deep_research` FunctionTool & `sync_gdrive_deep_research` A2A skill |
| `mise` tasks & tests | [`../mise.toml`](../mise.toml) · [`../tests/deep_research/`](../tests/deep_research/) | `research:sync-gdrive`, `research:sync-and-index`, `research:ingest-doc`, `research:auth-doctor`; 18 unit/integration tests |

```bash
uv run pytest tests/deep_research/ tests/test_deep_research_and_case_studies.py -v
mise run core:cocoindex:scan
uv run python3 scripts/deep_research/cli.py sync-gdrive --help
```

---

## 8. Google AI Ecosystem Architecture & Machine-Readable Documentation Directory

### 8.1 How the Three Google AI Sites Fit Together in `cianfhoghlaim`

| Site / Ecosystem | Primary Role | Associated Official Docs & Feeds | Primary `cianfhoghlaim` Surfaces |
| :--- | :--- | :--- | :--- |
| **[`antigravity.google`](#9-catalog-a-antigravitygoogle-platform-docs--engineering-blog)** | **Agentic Development & Multi-Agent Orchestration Platform** (App, CLI `agy`, IDE, IDE Extensions, Python SDK, Remote Agents, `/teamwork`, `/swarm`, `/run-workflow`, `/boost`, Hooks, Sidecars, MCP Apps) | `antigravity.google/docs/`, `antigravity.google/blog/`, `antigravity.google/llms.txt`, `antigravity.google/api/learning-index.json`, `antigravity.google/api/releases.json` | Root `GEMINI.md` / `AGENTS.md`, `.agents/{rules,skills,agents,hooks.json}`, `agents/antigravity_sdk/`, `bonneagar/stacks/paseo/` (`agy acp`), `scripts/_antigravity_validate.py` |
| **[`deepmind.google`](#10-catalog-b-deepmindgoogle--google-ai-developer-docs)** | **Frontier Models, Open Weights, Generative Media, Science AI & Developer APIs** (Gemini 4 family, Decisions API, Interactions & Live APIs, Gemma 4, Veo, Imagen/Nano Banana, Genie 4, Lyria, AlphaFold, AlphaGenome, Google ADK, Vertex AI) | `deepmind.google/models/`, `ai.google.dev/gemini-api/docs/`, `aistudio.google.com/llms.txt`, `gemini-docs.dev/mcp`, `ai.google.dev/gemma/docs/`, `google.github.io/adk-docs/`, `cloud.google.com/vertex-ai/docs/` | `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py`, `packages/model-registry/`, `meaisinfhoghlaim/`, `agents/adk/`, `bonneagar/stacks/{adk-web,gcp-gemini-vertex,gcp-gemma-unsloth}/`, `sruth/tuatha`, `sruth/gemini_hackathon` |
| **[`gemini.google.com`](#11-catalog-c-geminigooglecom--google-ai-ultra-workspace)** | **Consumer & Ultra Productivity Workspace** (Deep Research, Canvas, Gems, Gemini Live, Guided Learning, Audio Overviews, Google Workspace & NotebookLM integration, Google AI Pro / Ultra entitlements) | `gemini.google.com`, `support.google.com/gemini`, `one.google.com/about/google-ai-plans/`, `notebooklm.google.com` | Upstream curriculum & policy research (`gov.ie`, NCCA, NCCE), rapid pedagogy/UI prototyping in Canvas, custom Gems for non-CLI review, Google AI Ultra quota pool (`MODEL_PROFILE=ultra`) |

```mermaid
flowchart LR
    subgraph Consumer["gemini.google.com (Google AI Ultra)"]
        DR["Deep Research + Workspace"]
        Canvas["Canvas Prototypes"]
        Gems["Custom Gems + Live"]
    end

    subgraph DevPlatform["antigravity.google (Agentic Dev Platform)"]
        App["Antigravity App / CLI (agy)"]
        Orch["/teamwork · /swarm · /run-workflow · /boost"]
        Cust[".agents/ (Rules, Skills, Subagents, Hooks)"]
        Remote["Remote Agents & /schedule · Paseo (agy acp)"]
    end

    subgraph Models["deepmind.google + ai.google.dev + Vertex + Local"]
        G4["Gemini 4 (Carbon / Neon / Hydrogen / Argon)"]
        APIs["Interactions API · Live API · Decisions API · ADK"]
        Media["Nano Banana 3 / Imagen · Veo · Genie 4 · Lyria"]
        Open["Gemma 4 (Unsloth :8888) · EmbeddingGemma-2"]
    end

    Consumer -- "Research briefs & prototypes" --> DevPlatform
    DevPlatform -- "Executes & verifies code" --> Repo["cianfhoghlaim Monorepo"]
    DevPlatform -- "3-Tier Routing" --> Models
    Repo -- "Runtime Agents & Pipelines" --> Models
```

### 8.2 Machine-Readable Documentation & Live Drift-Tracking Directory

Always prefer official machine-readable Markdown mirrors (`.md`) and JSON indexes over scraping HTML (ingested via [`../dlt_sources/google_ai_ecosystem_docs.py`](../dlt_sources/google_ai_ecosystem_docs.py)):

| Source | Machine-Readable Endpoint | Notes |
| :--- | :--- | :--- |
| **Antigravity Full Sitemap** | `https://antigravity.google/llms.txt` | Lists every published docs page; append `.md` to any `/docs/...` URL for clean Markdown |
| **Antigravity Learning Index** | `https://antigravity.google/api/learning-index.json` | 146+ docs with `contentHash`, `section`, `readingTime`, and `useCases` — ideal for automated drift detection |
| **Antigravity Releases Feed** | `https://antigravity.google/api/releases.json` | Structured release history for App, CLI, IDE, IDE Extensions, and SDK |
| **Antigravity Changelog (MD)** | `https://antigravity.google/docs/changelog.md` | Full Markdown release notes (newest first per surface) |
| **Antigravity Blog RSS** | `https://antigravity.google/blog/rss.xml` | Syndicated feed of engineering deep dives & launches |
| **Google AI Studio / Gemini API Index** | `https://aistudio.google.com/llms.txt` | Complete LLM-optimized index for Gemini API & AI Studio docs; append `.md` to `ai.google.dev/gemini-api/docs/...` pages |
| **Gemini API Live Docs MCP** | `https://gemini-docs.dev/mcp` | Official Streamable HTTP MCP server for real-time Gemini API doc lookup |
| **Google ADK Docs** | `https://google.github.io/adk-docs/` | Official Agent Development Kit documentation (`google-adk>=2.16`) |
| **Gemma Open Models Docs** | `https://ai.google.dev/gemma/docs` | Architecture, quantization, and fine-tuning docs for Gemma 4 & EmbeddingGemma |

---

## 9. Catalog A: `antigravity.google` Platform, Docs & Engineering Blog

### 9.1 Product Surfaces

| Surface | URL / Entrypoint | Capabilities | Role in `cianfhoghlaim` |
| :--- | :--- | :--- | :--- |
| **Antigravity App (2.0)** | `https://antigravity.google/product/antigravity-2/` | Parallel desktop command center (macOS/Windows/Linux/Googlebook), left-hand sidebar (Projects, Scheduled Tasks, Skills & Customizations, Settings), Chat Canvas, Auxiliary Pane (Subagents, Background Tasks, Artifacts, Files Changed, Terminals, Swarm UI) | Primary interactive control center on `bunchloch` |
| **Antigravity CLI (`agy`)** | `https://antigravity.google/product/antigravity-cli/` | Terminal-first TUI (`agy`), headless `agy chat`, `agy --remote-agent`, and **Agent Client Protocol (`agy acp`)** | Driven directly in terminal and remotely by **Paseo** (`bonneagar/stacks/paseo/`, `:6767`) across isolated Git worktrees |
| **Antigravity IDE** | `https://antigravity.google/product/antigravity-ide/` | Standalone AI-first editor with inline code lenses, sidebar chat, artifact review, and integrated browser | Optional all-in-one IDE surface |
| **IDE Extensions** | `https://antigravity.google/docs/ide/extensions/` | Official extensions for VS Code, JetBrains, Visual Studio, Zed, Xcode, and Eclipse | Native agent integration inside existing editors |
| **Antigravity Python SDK** | `https://antigravity.google/product/antigravity-sdk/` | `google-antigravity` (`Agent`, `LocalAgentConfig`, `CapabilitiesConfig`) for programmatic agent leasing and custom tool exposure | Wrapped in [`../agents/antigravity_sdk/sdk_bridge.py`](../agents/antigravity_sdk/sdk_bridge.py) with `MODEL_REGISTRY` resolution |

### 9.2 Remote Execution, Automation & Background Surfaces

| Feature | Docs Mirror (`.md`) | How It Works | `cianfhoghlaim` Usage |
| :--- | :--- | :--- | :--- |
| **Remote Agents** | `https://antigravity.google/docs/remote-agents.md` | Runs sessions, `/swarm`, and automations in an isolated Google-managed cloud sandbox with attached GitHub repos, Drive files, setup scripts (`/env-setup`), and Network secrets (Google AI Pro & Ultra personal accounts) | Cloud-only repo tasks, mobile workflows, and background audits on public/non-vault code (never `stedding/`) |
| **Remote Control** | `https://antigravity.google/docs/remote-control.md` | Connects `antigravity.google.com` (web/mobile) to your local workstation (`bunchloch`) | Steer local Metal GPU Unsloth Studio / Docker lakehouse tasks remotely |
| **Connect over SSH** | `https://antigravity.google/docs/ssh.md` | Direct OpenSSH workspace connection from Antigravity App to remote Linux hosts | Inspecting `arm1-oci` (`ssh oci.arm1`) control-plane stacks after running `bun run preflight:arm-oci` |
| **Scheduled Tasks (`/schedule`, `/automation`)** | `https://antigravity.google/docs/commands/schedule.md`, `.../automation.md` | Cron expressions or one-shot timers; spawns isolated Git worktrees so background tasks never dirty your active branch | Weekly `core:ci`, `sync:all`, `devops:validate-stacks:strict`, and upstream docs drift checks |
| **Sidecars (`sidecar.json`)** | `https://antigravity.google/docs/sidecars.md` | Antigravity-managed persistent background processes in `~/.gemini/config/sidecars/` or plugin `sidecars/` with `restart_policy` and `builtin: "schedule"` | Persistent local watchers and `agentapi` event triggers |

### 9.3 Complete Slash Commands & Orchestrators Reference

| Command | Docs Mirror (`.md`) | Purpose & Mechanics |
| :--- | :--- | :--- |
| **`/plan`** | `https://antigravity.google/docs/plan.md` | Researches codebase, drafts `implementation_plan.md` artifact with `RequestFeedback`, waits for approval, then executes and writes `walkthrough.md` |
| **`/grill-me`** | `https://antigravity.google/docs/commands/grill-me.md` | Interactive alignment interview (one question at a time) to resolve design trade-offs and edge cases; stack with `/plan /grill-me` |
| **`/teamwork`** | `https://antigravity.google/docs/teamwork.md` | Long-horizon multi-milestone autonomous team (`Sentinel`, `Project Orchestrator`, `Explorers`, `Workers`, plus adversarial `Critic`, `Challenger`, `Auditor`, `Success Auditor`) in `~/teamwork_projects/{PROJECT_NAME}` with **autonomous benchmark-driven codebase optimization** (paid plans) |
| **`/swarm`** | `https://antigravity.google/docs/swarm.md` | Coordinator + named workers + `@verifier` + `@monitor` collaborating on a live shared message board (`@name`, `@all`) with optional per-worker `share` workspaces (all plans) |
| **`/run-workflow`** | `https://antigravity.google/docs/dynamic-workflows.md` | Agent writes and runs a Python orchestration script (`phase()`, `parallel()`, `pipeline()`, `agent()` with JSON Schema `finish`, `call_tool()`, `trajectory()`) for deterministic fan-out (all plans) |
| **`/boost`** | `https://antigravity.google/docs/boost.md` | On-demand deep-reasoning pipeline (`DeepCoder` / `DeepInvestigator`) with iterative implementation, adversarial challenge/fix rounds, and independent verification (paid plans) |
| **`/goal`** | `https://antigravity.google/docs/commands/goal.md` | Long-horizon single-agent autonomous run that does not stop until objective verification criteria pass |
| **`/learn`** | `https://antigravity.google/docs/commands/learn.md` | Reflects on session corrections/setups, drafts `learning_proposal.md`, and persists approved lessons to `.agents/rules/` or `.agents/skills/` |
| **`/schedule` & `/automation`** | `https://antigravity.google/docs/commands/schedule.md` | Designs, schedules, and troubleshoots cron/timer background automations |
| **`/browser`** | `https://antigravity.google/docs/commands/browser.md` | Launches browser subagent via Chrome DevTools for live web interaction, visual QA, screenshots, and console/network debugging |
| **`/btw`** | `https://antigravity.google/docs/commands/btw.md` | Quick side-question without polluting the main task trajectory |
| **`/compact`** | `https://antigravity.google/docs/commands/compact.md` | Compacts/summarizes long conversation context to free context window |
| **`/generative_ui`** | `https://antigravity.google/docs/commands/generative-ui.md` | Renders rich interactive HTML/SVG/chart widgets inline in chat or as artifacts |
| **`/mcp-app-development`** | `https://antigravity.google/docs/commands/mcp-app-development.md` | Builds, packages, and debugs MCP Apps (MCP tool results rendering interactive UI in chat, side pane, or full page) |
| **`/agy-customizations`** | `https://antigravity.google/docs/commands/agy-customizations.md` | Explains discovery, loading precedence, and authoring of Rules, Skills, Hooks, Plugins, and MCP servers |
| **`/antigravity-guide`** | `https://antigravity.google/docs/commands/antigravity-guide.md` | Built-in sitemap & hybrid live-docs guide across all Antigravity surfaces |

### 9.4 Customization, Extensibility & Security Architecture

| Primitive | Discovery Path | Docs Mirror (`.md`) | Key Constraints & Best Practices |
| :--- | :--- | :--- | :--- |
| **Rules** | `GEMINI.md`, `AGENTS.md`, `.agents/rules/*.md` | `https://antigravity.google/docs/rules.md` | Per-file cap: **24,000 bytes** (`24 KB`); aggregate always-on budget: **20,000 tokens**. Deduplicated by resolved path. |
| **Skills** | `.agents/skills/<name>/SKILL.md` | `https://antigravity.google/docs/skills.md` | Progressive disclosure: only `name` + `description` injected by default; full body loaded on demand or via `/<skill-name>`. |
| **Custom Subagents** | `.agents/agents/<name>.md` | `https://antigravity.google/docs/subagents.md` | YAML frontmatter (`name`, `description`, `tools`, `model`, `subagent`, `mainAgent`, `commandExecutionPolicy`, `skills`). **Always verify exact tool names** to prevent subagent hangs. |
| **Lifecycle Hooks** | `.agents/hooks.json` | `https://antigravity.google/docs/hooks.md` | Events: `SessionStart`, `PreToolUse`, `PostToolUse`, `PreInvocation`, `PostInvocation`, `Stop`. Strict **camelCase protojson** stdin/stdout (`{"decision": "allow" \| "deny" \| "ask" \| "force_ask", "reason": "..."}`). |
| **Plugins & Marketplace** | `plugins/<name>/plugin.json`, Marketplace UI | `https://antigravity.google/docs/plugins.md`, `.../marketplace.md`, `.../build-plugins.md` | Bundles skills, rules, agents, hooks, sidecars, and MCP servers into one installable unit (e.g., `antigravity-plugins-official/plugin/gemini-api`, `chrome-devtools-plugin`, `cloudflare`, `figma`). |
| **MCP & MCP Apps** | `.gemini/mcp_config.template.json` → `~/.gemini/config/mcp_config.json` | `https://antigravity.google/docs/mcp.md`, `.../mcp-apps.md` | Use Stdio or Streamable HTTP (`/mcp`), never legacy `/sse`. MCP Apps add interactive HTML UI panes to MCP tool responses. |
| **Permissions & Sandbox** | App Settings / Project Overrides | `https://antigravity.google/docs/permissions.md`, `.../sandbox.md` | Controls tool execution policy (`always-proceed`, `request-review`, `strict`, `proceed-in-sandbox`), terminal sandbox, non-workspace file access, internet access, and browser allowlist. |
| **Artifacts & Review** | `<appDataDir>/brain/<conversation-id>/` | `https://antigravity.google/docs/artifacts.md`, `.../artifact-review.md`, `.../review-changes.md` | Supports inline user comments on plans (`implementation_plan.md`), walkthroughs (`walkthrough.md`), screenshots, and git diff review. |

### 9.5 Key `antigravity.google/blog/` Engineering Posts & Takeaways

| Blog Post (`antigravity.google/blog/...`) | Core Innovation | Direct Application in `cianfhoghlaim` |
| :--- | :--- | :--- |
| **`autonomous-codebase-optimization-with-teamwork/`** (Dec 3, 2026) | Jointly discovers *what* to optimize and *how* to measure cheaply via dynamic fast proxies, re-validating against slow true benchmarks to defeat Goodhart's Law (2.69× DeepSeek-V4 TPU kernels, 55.1% Borg interruption drop, +5.0% DPC4 prefetcher) | Optimizing `meaisinfhoghlaim/` OCR/HTR/Pydantic v2 + HF Transformers throughput, `cocoindex_flows/` + DuckLake latency, and `sruth/tuatha` Rust/`wgpu` benchmarks |
| **`teamwork-when-ai-becomes-a-research-partner/`** | Multi-day `/teamwork` collaboration with adversarial `Critic`/`Challenger`/`Auditor` verification gates | Multi-epic migrations (`epic-01`..`epic-10`) and formal curriculum/legal research synthesis |
| **`gemini-4-carbon-in-google-antigravity/`**, **`gemini-4-neon-...`**, **`gemini-4-hydrogen-...`**, **`gemini-4-argon-...`** | Tiered Gemini 4 lineup: **Carbon** (deep architecture/reasoning), **Neon** (balanced multimodal/coding workhorse), **Hydrogen** (ultra-fast high-fan-out sweeps), **Argon** (extreme-scale scientific/systems optimization) | Directly mirrors `cianfhoghlaim`'s `.gemini/settings.json` `modelTierPolicy` |
| **`introducing-custom-agents/`** & **`custom-agents-in-google-plugins/`** | Declarative `.agents/agents/*.md` subagents with scoped tools, models, and plugin packaging | Specialist `sruth-boundary-auditor`, `structured-output-schema-reviewer`, and `benchmark-proxy-designer` subagents |
| **`mcp-apps-in-antigravity/`** & **`visualizing-with-the-help-of-antigravity/`** | Interactive UI panels rendered directly from MCP tools and generative UI widgets | Interactive DuckLake/BIEP explorers, Dagster asset dashboards, and live Marimo previews |
| **`remote-control-for-antigravity/`** | Steering local workstation agents from web/mobile | Operating `bunchloch` agents alongside Paseo (`paseo.cianfhoghlaim.ie`) |
| **`plugin-marketplace-in-antigravity/`** & **`plugin-ecosystem-momentum/`** | One-click official & partner plugins (Gemini API, Cloudflare, Chrome DevTools, Google Workspace, Science) | Extending workspace capabilities without hand-maintaining bespoke MCP glue |
| **`nano-banana-3/`** & **`nano-banana-pro/`** | High-fidelity image generation/editing integrated into Antigravity | Diagram/asset prototyping for `sruth/tuatha` and Leaving Cert visual materials |
| **`antigravity-voice-mode/`** & **`vcs-and-terminal/`** | Hands-free voice prompting & integrated VCS diff/terminal review | Faster architecture discussions and PR diff verification |

---

## 10. Catalog B: `deepmind.google` & Google AI Developer Docs

### 10.1 Core Multimodal, Reasoning & Decision Models

| Model Family | Key Variants / IDs | Core Capabilities | `cianfhoghlaim` Integration |
| :--- | :--- | :--- | :--- |
| **Gemini 4 Family** | `gemini-4-carbon`, `gemini-4-neon`, `gemini-4-hydrogen`, `gemini-4-argon` | Native multimodal (text, code, images, audio, video, PDFs), 1M+ token shared context window, built-in thinking/reasoning, tool calling, structured outputs | **Tier 1** in `packages/structured-output/src/cianfhoghlaim/structured_output/registry_and_runner.py` (`Primary`) & `packages/model-registry/` (`MODEL_REGISTRY`) |
| **Gemini Decisions API** | `gemini-decision-2` | Ultra-fast, single-pass calibrated probability scoring across up to **1,000 closed-set / multiple-choice questions** over multimodal inputs | Leaving Cert & NCCE formative assessment grading, marking-scheme rubric scoring, RAGAS binary/ordinal faithfulness checks, and `sruth/cianchosaint` OSINT triage |
| **Gemma 4 Open Models** | `gemma-4-31b-it`, `gemma-4-26b-a4b-it` (MoE: 26B total / 4B active), `gemma-4-e4b-it` (multimodal vision+audio+text) | Open-weight models built from Gemini research with native multi-step thinking; available both **locally** (Unsloth Studio GGUF/MLX) and **hosted** on the Gemini API | **Tier 3 Zero-Egress Local Primary** on `bunchloch` (`http://localhost:8888/v1`) for `stedding/` vaults, offline OCR/VQA, and `bonneagar/stacks/gcp-gemma-unsloth/` |
| **EmbeddingGemma-2** | `google/embeddinggemma-2` | Matryoshka embeddings (`768`, `512`, `256`, `128` dims) with strong multilingual/Celtic retrieval quality | Canonical CocoIndex embedder (`CIANFHOGHLAIM_EMBED_MODEL=google/embeddinggemma-2`, `CIANFHOGHLAIM_EMBED_DIM=768`) |

### 10.2 Generative Media, World Models & Scientific ("Alpha") Systems

| Model / System | Domain / Modality | Capabilities | `cianfhoghlaim` Integration |
| :--- | :--- | :--- | :--- |
| **Imagen / Nano Banana 3 & Pro** | Image Generation & Editing | Photorealistic & technical illustration generation, targeted editing, upscaling, editable layered/SVG output | `sruth/tuatha` 2.5D/3D sprite & concept art pipelines ([`../.agents/skills/tuatha-asset-generation/SKILL.md`](../.agents/skills/tuatha-asset-generation/SKILL.md)), Leaving Cert syllabus diagrams |
| **Veo** | Video Generation | High-definition, physics-aware cinematic video from text, image, or video prompts | Educational explainers & visual demonstrations in `sruth/gemini_hackathon` |
| **Genie 4** | Interactive World Models | Generates playable, interactive 3D/2D simulated environments from text or image prompts | Prototyping interactive curriculum scenarios and formative assessment levels in `sruth/tuatha` |
| **Lyria** | Music & Audio Generation | High-fidelity musical tracks, ambient soundscapes, and stem-level audio generation | Ambient game audio in `sruth/tuatha` and cultural/oral media demos in `sruth/ciancheiltis` |
| **AlphaFold (2 / 3)** | Structural Biology | Predicts 3D structures and biomolecular interactions (proteins, DNA, RNA, ligands) | Leaving Cert Biology/Chemistry enrichment notebooks (`notebooks/`) and interactive science demos |
| **AlphaGenome & AlphaGenome 2** | Regulatory Genomics | Decodes DNA sequences up to 1M base pairs at single-base resolution to predict gene regulation and non-coding variant effects | Advanced STEM curriculum research & science plugin workflows |
| **AlphaGenome Atlas** | Open Genomics Dataset | 1-petabyte dataset & interactive explorer mapping predicted AlphaGenome Variant Impact (AVI) scores across all 9 billion single-letter human genome changes | Reference dataset for science/data-engineering examples |

### 10.3 Developer APIs, SDKs & Official Doc Surfaces

- **Gemini API & Google AI Studio (`ai.google.dev/gemini-api/docs/`):**
  - Context manifest: `https://aistudio.google.com/llms.txt` (append `.md` to any `ai.google.dev/gemini-api/docs/...` URL).
  - Live Docs MCP server: `https://gemini-docs.dev/mcp` (Streamable HTTP).
  - Canonical SDKs: `google-genai` (`from google import genai`) and `@google/genai` (TypeScript/Bun).
  - Core primitives: **Interactions API** (`client.interactions.create` with stateful `previous_interaction_id`), **Live API** (`client.aio.live.connect` bidirectional WebSocket voice/video + `BidiGenerateContentSetup`), **Structured Outputs & JSON Schema** (`schemas_src/`), **Context Caching & Batch API**, and **Grounding with Google Search & Code Execution**.
  - Official Marketplace plugin: `antigravity-plugins-official/plugin/gemini-api`.
- **Google Agent Development Kit (`google-adk` 2.16+ — `google.github.io/adk-docs/`):**
  - Deterministic `SequentialAgent`, `ParallelAgent`, and `LoopAgent` workflow graphs + dynamic LLM routing.
  - **A2A Protocol (`/.well-known/agent.json`)** across `agents/adk/` (`google-adk[a2a]>=2.16`).
  - **ADK Web Studio (`adk web` / `adk api_server`)** self-hosted at `bonneagar/stacks/adk-web/` (`:8020`, `https://adk.cianfhoghlaim.ie`).
- **Vertex AI (`cloud.google.com/vertex-ai/docs/`):** Tier 2 Enterprise Cloud Fallback (`bonneagar/stacks/gcp-gemini-vertex/`) with EU data residency (`GOOGLE_CLOUD_PROJECT` + ADC) and Cloud Run + OTLP telemetry profiles.
- **Gemma Developer Docs (`ai.google.dev/gemma/docs/`):** `UD-Q4_K_XL` Dynamic 4-bit quantization, Unsloth QLoRA fine-tuning ([`../.agents/skills/unsloth/SKILL.md`](../.agents/skills/unsloth/SKILL.md)), `gemma-4-e4b` vision/audio prompting, and Apple Silicon Metal (`bunchloch`) / GCP L4/A100 (`bonneagar/stacks/gcp-gemma-unsloth/`) serving (detailed in [`MODELS-SCHEMAS-AND-OCR.md`](MODELS-SCHEMAS-AND-OCR.md)).

---

## 11. Catalog C: `gemini.google.com` & Google AI Ultra Workspace

### 11.1 Core `gemini.google.com` Surfaces & Capabilities

| Feature | What It Does | Best Use in `cianfhoghlaim` |
| :--- | :--- | :--- |
| **Deep Research** | Autonomous multi-step research agent that drafts a plan, browses hundreds of web pages (plus connected Gmail/Drive/Docs if enabled), shows its live scratchpad, and outputs a cited multi-page report + optional podcast-style **Audio Overview** | Upstream curriculum & policy discovery (`gov.ie` circulars, NCCA/SEC Leaving Cert changes, UK NCCE/Ofqual updates, legal/rights background) *before* writing `dlt_sources/` scrapers; synced via [Section 7](#7-gemini-deep-research--google-drive--cocoindex-14--adk-sync-runbook) and [`DATA-LAKEHOUSE-AND-PIPELINES.md`](DATA-LAKEHOUSE-AND-PIPELINES.md) |
| **Canvas** | Split-screen interactive workspace for long-form writing, live code editing, granular highlight-to-edit revisions, and one-click transformation of notes/docs into interactive web apps, quizzes, or flashcards | Rapidly prototyping Leaving Cert interactive study widgets, Pedagogy Overlay mockups, or `sruth/gemini_hackathon` demos before porting production code into `web/apps/cianfhoghlaim-nua/` |
| **Gems** | Reusable custom AI assistants saved with standing instructions and attached reference files, synced across `gemini.google.com` web & mobile | Human-in-the-loop review personas outside the IDE (see Section 11.3 blueprints) |
| **Gemini Live** | Real-time, interruptible voice (and mobile camera/screen-share) conversational mode | Hands-free architecture brainstorming, oral exam tutoring tests, and live walkthroughs |
| **Guided Learning & Study Tools** | Step-by-step Socratic tutoring, auto-generated quizzes, flashcards, and study guides grounded in uploaded PDFs/notes | Pedagogical UX benchmarking for `cianfhoghlaim`'s formative assessment & tutor surfaces |
| **Media Generation (Imagen / Nano Banana / Veo)** | Direct in-app generation and iterative editing of images and short videos | Quick visual storyboarding and educational illustration drafts |
| **Google Workspace & NotebookLM Integration** | Native grounding across Google Docs, Drive, Sheets, Gmail, and Calendar, plus deep multi-source synthesis & Audio Overviews in [`notebooklm.google.com`](https://notebooklm.google.com/) | Synthesizing large collections of PDFs/syllabus specs and exporting structured briefs into [`research/README.md`](research/README.md) |

### 11.2 Surface Boundary Rule: `gemini.google.com` vs. `antigravity.google`

| Activity | Use `gemini.google.com` | Use `antigravity.google` |
| :--- | :--- | :--- |
| Broad literature / policy synthesis across 50+ live web pages | **Yes — Deep Research** (sync via `mise run research:sync-and-index` or promote to `docs/research/`) | Use `/browser` or self-hosted **Crawl4AI `0.9.6` MCP** (`oss-browser`; Firecrawl optional/legacy) when extracting directly into repo files |
| Quick throwaway interactive quiz / UI mockup from a PDF | **Yes — Canvas** | Port validated design into `web/apps/cianfhoghlaim-nua/` with TanStack Start + CopilotKit + AG-UI |
| Reusable non-coding persona on phone/browser | **Yes — Gems** | Use `.agents/agents/*.md` **Custom Subagents** + `.agents/skills/` for repo-aware execution |
| Writing, refactoring, testing, or optimizing code in `cianfhoghlaim` | No | **Yes** — Direct Chat, `/plan /grill-me`, `/boost`, `/run-workflow`, `/swarm`, `/teamwork` |
| Private `stedding/` vaults (`identity/`, `dlithe_vault/`, `chosaint_vault/`) | **Never** (cloud egress) | **Local Unsloth Studio Gemma 4 (`:8888`) only** |

### 11.3 Recommended `cianfhoghlaim` Gem Blueprints & AI Ultra Entitlements

1. **NCCA / British Isles Curriculum Comparator Gem**: Given two syllabus excerpts (Irish Leaving Cert vs. UK A-Level / Scottish Higher / Welsh WJEC), outputs a structured learning-outcome equivalency matrix ready for `schemas_src/british_isles/`.
2. **Gaeilge & Celtic Vernacular Proofreader Gem**: Reviews bilingual EN/GA UI copy and exam rubrics for natural idiomatic Irish (Caighdeán Oifigiúil + dialect notes for Connacht/Munster/Ulster) before committing to `sruth/ciancheiltis` or `web/`.
3. **OpenSpec RFC Critic Gem**: Stress-tests a rough feature idea on mobile/web for edge cases, `sruth/*` isolation violations, and cost implications before running `/plan /grill-me` in Antigravity.

**Google AI Pro vs. Google AI Ultra Entitlements (`MODEL_PROFILE=ultra`):**
- **`gemini.google.com`** (`https://gemini.google.com/`, `https://support.google.com/gemini/`, `https://one.google.com/about/google-ai-plans/`): Highest caps on frontier reasoning models, Deep Research runs, Canvas, Veo/Imagen generation, Audio Overviews, Google Workspace integration, NotebookLM (`https://notebooklm.google.com/`), and expanded Google One storage.
- **`antigravity.google`** & **AI Studio** (`https://aistudio.google.com/`): Unlocks paid-tier orchestrators (**`/teamwork`**, **`/boost`**, **Remote Agents** on personal Google accounts) and highest quotas for **Gemini 4 Carbon**, **Gemini 4 Neon**, and **Gemini 4 Hydrogen** — backed cleanly by Tier 2 Vertex AI ADC and Tier 3 local Unsloth Studio Gemma 4 (`:8888`).
