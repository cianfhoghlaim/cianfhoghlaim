# Google Antigravity Operational Playbook for `cianfhoghlaim`

> **Canonical guide to choosing, composing, and governing Google Antigravity features across the `cianfhoghlaim` monorepo.**
> Companion ecosystem catalogs: [`ecosystem/README.md`](ecosystem/README.md) · Ready-to-run prompts & workflows: [`../examples/antigravity/README.md`](../examples/antigravity/README.md) · Quick commands: [`../CHEATSHEET.md`](../CHEATSHEET.md)

---

## 1. Feature Selection Decision Tree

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

---

## 2. Multi-Agent Orchestration Matrix (`cianfhoghlaim` Mapping)

| Feature | Best For in `cianfhoghlaim` | Horizon | Workspace / Isolation | Verification Gate | Model Tier |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Direct Chat** | Single-file edits, `mise` commands, quick `ccc:search` lookups | Seconds–mins | Active repo | Self + `mise run` | **Neon** (`flash`) |
| **`/plan /grill-me`** | Underspecified `openspec/changes/` proposals, new `sruth/*` verticals, schema design | Minutes | Active repo (read-only until approved) | Interactive 1-question-at-a-time interview + `implementation_plan.md` | **Carbon** (`pro`) |
| **Custom Subagents** (`.agents/agents/*.md`) | Focused specialist audits (`sruth-boundary-auditor`, `baml-schema-reviewer`, `benchmark-proxy-designer`) | Seconds–mins | `inherit`, `share`, or `branch` | Parent agent reviews structured report | Per-agent frontmatter |
| **`/boost`** | Hard bugs, DuckLake/LanceDB lock races, TanStack Start SSR/AG-UI desyncs, tricky refactors | Mins–hours | Isolated subagent contexts in current workspace | `DeepCoder`/`DeepInvestigator` + adversarial improvement rounds | **Carbon** (`pro`) |
| **`/run-workflow`** | Deterministic fan-out across 5 `sruth/*` flows, 108 `bonneagar/` stacks, 106 skills, or `baml_src/` files | Mins | Ephemeral `inherit`/`branch`/`share` per agent | Strict JSON Schema `finish` per agent + aggregated summary | **Hydrogen** (`flash_lite`) or **Neon** |
| **`/swarm`** | Broad tasks splitting cleanly across independent packages (e.g., `web/packages/*` + `web/hono-api` + tests) | Mins–hours | Shared board + optional per-worker `share` copies | Dedicated `@verifier` worker + `@monitor` stall detector | **Neon** workers + **Carbon** `@verifier` |
| **`/teamwork`** | Multi-milestone migrations, repository-scale refactors, and **benchmark-driven autonomous codebase optimization** | Hours–days | Dedicated `~/teamwork_projects/{PROJECT_NAME}` + exclusive file ownership | `Critic`, `Challenger`, `Auditor`, and `Success Auditor` gates | **Carbon** orchestrator + **Neon/Hydrogen** workers |
| **`/goal`** | Overnight single-agent runs with explicit objective completion criteria (`mise run core:ci`) | Mins–hours | Active repo / worktree | Self-verifies exit criteria before stopping | **Carbon** / **Neon** |
| **`/schedule` & Remote Agents** | Weekly drift sweeps (`sync:all`, `devops:validate-stacks:strict`, `openspec validate --strict`, upstream docs hash check) | Recurring | Isolated Git worktree (local) or Google-managed cloud (Remote Agents) | Automated report / PR / notification | **Hydrogen** / **Neon** |
| **Paseo (`agy acp`)** | Self-hosted `https://paseo.cianfhoghlaim.ie` (`:6767`) parallel worktree dashboard & mobile relay | Continuous | Per-session Git worktrees on `bunchloch` | Standard Antigravity CLI + `mise` gates | Configured via `agy` |

---

## 3. Model Tier Policy & Sovereign Data Boundaries

Follow `GEMINI.md` and `.gemini/settings.json` strictly when assigning models to agents, workflows, and swarms:

| Tier | Model | Use For |
| :--- | :--- | :--- |
| **Tier 1 — Carbon** | `gemini-4-carbon-aistudio` (`pro`) | Architecture, `/plan /grill-me`, `/boost`, `/teamwork` orchestrator & auditors, security/RBAC/legal reasoning, OpenSpec design |
| **Tier 1 — Neon** | `gemini-4-neon-aistudio` (`flash`) | Default coding workhorse, multimodal OCR/Vision, BAML extraction, UI/TanStack Start, `/swarm` workers |
| **Tier 1 — Hydrogen** | `gemini-4-hydrogen-aistudio` (`flash_lite`) | High-fan-out `/run-workflow` sweeps, YAML/stack audits, link checks, fast classification |
| **Tier 2 — Vertex AI** | `gemini-3.5-flash` (EU region + ADC) | Enterprise cloud fallback when AI Studio quota is exhausted (`bonneagar/stacks/gcp-gemini-vertex/`) |
| **Tier 3 — Local Gemma 4** | `unsloth/gemma-4-26B-A4B-it-GGUF` & `E4B` (`http://localhost:8888/v1`) | **Mandatory for `stedding/` private vaults** (`identity/`, `dlithe_vault/`, `chosaint_vault/`) and offline development |

> [!CAUTION]
> **Zero-Egress Vault Rule**: Never run cloud `/teamwork`, Remote Agents, or cloud `/swarm` sessions against files inside `stedding/` private vaults. Always keep `stedding/` gitignored and route vault inference exclusively to local Unsloth Studio Gemma 4 on `:8888`.
> **Read-Only Corpus Rule**: Never mutate or delete files inside `/Users/cianmacandeisigh/dev/leabharlann/`.

---

## 4. Autonomous Codebase Optimization with `/teamwork`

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
1. **Define the True Benchmark & Accuracy Floor first**: Use `@benchmark-proxy-designer` (`.agents/agents/benchmark-proxy-designer.md`) to lock down an authoritative, deterministic benchmark command and a non-negotiable correctness/accuracy floor (e.g., WER/CER, BAML schema pass rate, Recall@10, or `mise run core:ci`).
2. **Select Integrity Mode**: Use `benchmark` mode for performance optimization campaigns so the Auditor strictly rejects mocked timings, skipped tests, or dataset leakage.
3. **Complete the Phase 1 Scoping Interview**: Provide `cianfhoghlaim`'s invariants explicitly (`sruth/*` isolation, 3-tier model routing, `USE_LOCAL_SCRAPES=true`, no `.env` hand-edits).
4. **Monitor in `~/teamwork_projects/{PROJECT_NAME}`**: Let the team run autonomously through milestones; inspect the live subagent panel or CLI status bar.
5. **Land & Verify in `cianfhoghlaim`**: Cherry-pick or merge the verified diff back into a feature branch and run `mise run core:ci` before committing.

See copy-pasteable briefs in [`../examples/antigravity/prompts/teamwork-codebase-optimization.md`](../examples/antigravity/prompts/teamwork-codebase-optimization.md).

---

## 5. Customizations, Guardrails & The `/learn` Feedback Loop

Antigravity discovers workspace customizations automatically from `.agents/` and root rule files:

| Layer | Location in `cianfhoghlaim` | Purpose | Validation |
| :--- | :--- | :--- | :--- |
| **Root Rules** | `GEMINI.md`, `AGENTS.md`, `sruth/*/GEMINI.md` | Always-on workspace architecture & invariants (`< 24 KB` per file) | `python3 scripts/_antigravity_validate.py` |
| **Scoped Rules** | `.agents/rules/*.md` | Always-on or `model_decision` guardrails (e.g., `sruth-boundaries.md`) | `python3 scripts/_antigravity_validate.py` |
| **Skills** | `.agents/skills/<name>/SKILL.md` | Progressive-disclosure procedures loaded on demand | `mise run core:lint:skills` |
| **Custom Subagents** | `.agents/agents/<name>.md` | Reusable specialist personas with explicit `tools` & `model` frontmatter | `python3 scripts/_antigravity_validate.py` |
| **Lifecycle Hooks** | `.agents/hooks.json` + `scripts/hooks/antigravity_guard.py` | Deterministic `PreToolUse` guards (blocks `leabharlann/` writes, `.env` edits, retired configs) | `python3 scripts/_antigravity_validate.py` + `pytest tests/test_antigravity_guard.py` |
| **MCP Config** | `.gemini/mcp_config.template.json` | Streamable HTTP (`/mcp`) & stdio MCP servers (`cognee`, `motherduck`, `firecrawl`, `chrome`, `infisical`) | `mise run sync:mcp-config` |

### Continuous Improvement with `/learn`
Whenever you correct an agent twice or solve a tricky setup (e.g., a `mise` flag, a Dagster `dg` quirk, or a BAML codegen edge case), run:
```text
/learn
```
Antigravity drafts a `learning_proposal.md` classifying the lesson as either a **Rule** (short invariant in `.agents/rules/`) or a **Skill** (multi-step procedure in `.agents/skills/`), preferring updates to existing files over duplicates, and writes only after your approval.

---

## 6. Official Live Documentation & Drift Tracking

Always prefer machine-readable Markdown mirrors (`.md`) and JSON indexes over scraping HTML:

- **Antigravity Sitemap**: `https://antigravity.google/llms.txt`
- **Antigravity Learning Index (with content hashes)**: `https://antigravity.google/api/learning-index.json`
- **Antigravity Releases JSON**: `https://antigravity.google/api/releases.json`
- **Google AI Studio / Gemini API Index**: `https://aistudio.google.com/llms.txt`
- **Gemini API Live Docs MCP**: `https://gemini-docs.dev/mcp`

For full details on all three Google AI ecosystems (`antigravity.google`, `deepmind.google`, `gemini.google.com`), see [`ecosystem/README.md`](ecosystem/README.md).
