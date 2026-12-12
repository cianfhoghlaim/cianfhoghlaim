# `antigravity.google` Platform, Docs & Blog Catalog

> Exhaustive reference of surfaces, commands, extensibility primitives, and key engineering blog posts from [`antigravity.google`](https://antigravity.google/), [`antigravity.google/docs/`](https://antigravity.google/docs/), and [`antigravity.google/blog/`](https://antigravity.google/blog/).
> Append `.md` to any `antigravity.google/docs/<path>` URL to retrieve its clean Markdown mirror, or query `https://antigravity.google/llms.txt` and `https://antigravity.google/api/learning-index.json`.

---

## 1. Product Surfaces

| Surface | URL / Entrypoint | Capabilities | Role in `cianfhoghlaim` |
| :--- | :--- | :--- | :--- |
| **Antigravity App (2.0)** | `https://antigravity.google/product/antigravity-2/` | Parallel desktop command center (macOS/Windows/Linux/Googlebook), left-hand sidebar (Projects, Scheduled Tasks, Skills & Customizations, Settings), Chat Canvas, Auxiliary Pane (Subagents, Background Tasks, Artifacts, Files Changed, Terminals, Swarm UI) | Primary interactive control center on `bunchloch` |
| **Antigravity CLI (`agy`)** | `https://antigravity.google/product/antigravity-cli/` | Terminal-first TUI (`agy`), headless `agy chat`, `agy --remote-agent`, and **Agent Client Protocol (`agy acp`)** | Driven directly in terminal and remotely by **Paseo** (`bonneagar/stacks/paseo/`, `:6767`) across isolated Git worktrees |
| **Antigravity IDE** | `https://antigravity.google/product/antigravity-ide/` | Standalone AI-first editor with inline code lenses, sidebar chat, artifact review, and integrated browser | Optional all-in-one IDE surface |
| **IDE Extensions** | `https://antigravity.google/docs/ide/extensions/` | Official extensions for VS Code, JetBrains, Visual Studio, Zed, Xcode, and Eclipse | Native agent integration inside existing editors |
| **Antigravity Python SDK** | `https://antigravity.google/product/antigravity-sdk/` | `google-antigravity` (`Agent`, `LocalAgentConfig`, `CapabilitiesConfig`) for programmatic agent leasing and custom tool exposure | Wrapped in `agents/antigravity_sdk/sdk_bridge.py` with `MODEL_REGISTRY` resolution |

---

## 2. Remote Execution, Automation & Background Surfaces

| Feature | Docs Mirror (`.md`) | How It Works | `cianfhoghlaim` Usage |
| :--- | :--- | :--- | :--- |
| **Remote Agents** | `https://antigravity.google/docs/remote-agents.md` | Runs sessions, `/swarm`, and automations in an isolated Google-managed cloud sandbox with attached GitHub repos, Drive files, setup scripts (`/env-setup`), and Network secrets (Google AI Pro & Ultra personal accounts) | Cloud-only repo tasks, mobile workflows, and background audits on public/non-vault code (never `stedding/`) |
| **Remote Control** | `https://antigravity.google/docs/remote-control.md` | Connects `antigravity.google.com` (web/mobile) to your local workstation (`bunchloch`) | Steer local Metal GPU Unsloth Studio / Docker lakehouse tasks remotely |
| **Connect over SSH** | `https://antigravity.google/docs/ssh.md` | Direct OpenSSH workspace connection from Antigravity App to remote Linux hosts | Inspecting `arm1-oci` (`ssh oci.arm1`) control-plane stacks after running `bun run preflight:arm-oci` |
| **Scheduled Tasks (`/schedule`, `/automation`)** | `https://antigravity.google/docs/commands/schedule.md`, `.../automation.md` | Cron expressions or one-shot timers; spawns isolated Git worktrees so background tasks never dirty your active branch | Weekly `core:ci`, `sync:all`, `devops:validate-stacks:strict`, and upstream docs drift checks |
| **Sidecars (`sidecar.json`)** | `https://antigravity.google/docs/sidecars.md` | Antigravity-managed persistent background processes in `~/.gemini/config/sidecars/` or plugin `sidecars/` with `restart_policy` and `builtin: "schedule"` | Persistent local watchers and `agentapi` event triggers |

---

## 3. Complete Slash Commands & Orchestrators Reference

| Command | Docs Mirror (`.md`) | Purpose & Mechanics |
| :--- | :--- | :--- |
| **`/plan`** | `.../docs/plan.md` | Researches codebase, drafts `implementation_plan.md` artifact with `RequestFeedback`, waits for approval, then executes and writes `walkthrough.md` |
| **`/grill-me`** | `.../docs/commands/grill-me.md` | Interactive alignment interview (one question at a time) to resolve design trade-offs and edge cases; stack with `/plan /grill-me` |
| **`/teamwork`** | `.../docs/teamwork.md` | Long-horizon multi-milestone autonomous team (`Sentinel`, `Project Orchestrator`, `Explorers`, `Workers`, plus adversarial `Critic`, `Challenger`, `Auditor`, `Success Auditor`) in `~/teamwork_projects/{PROJECT_NAME}` with **autonomous benchmark-driven codebase optimization** (paid plans) |
| **`/swarm`** | `.../docs/swarm.md` | Coordinator + named workers + `@verifier` + `@monitor` collaborating on a live shared message board (`@name`, `@all`) with optional per-worker `share` workspaces (all plans) |
| **`/run-workflow`** | `.../docs/dynamic-workflows.md` | Agent writes and runs a Python orchestration script (`phase()`, `parallel()`, `pipeline()`, `agent()` with JSON Schema `finish`, `call_tool()`, `trajectory()`) for deterministic fan-out (all plans) |
| **`/boost`** | `.../docs/boost.md` | On-demand deep-reasoning pipeline (`DeepCoder` / `DeepInvestigator`) with iterative implementation, adversarial challenge/fix rounds, and independent verification (paid plans) |
| **`/goal`** | `.../docs/commands/goal.md` | Long-horizon single-agent autonomous run that does not stop until objective verification criteria pass |
| **`/learn`** | `.../docs/commands/learn.md` | Reflects on session corrections/setups, drafts `learning_proposal.md`, and persists approved lessons to `.agents/rules/` or `.agents/skills/` |
| **`/schedule` & `/automation`** | `.../docs/commands/schedule.md` | Designs, schedules, and troubleshoots cron/timer background automations |
| **`/browser`** | `.../docs/commands/browser.md` | Launches browser subagent via Chrome DevTools for live web interaction, visual QA, screenshots, and console/network debugging |
| **`/btw`** | `.../docs/commands/btw.md` | Quick side-question without polluting the main task trajectory |
| **`/compact`** | `.../docs/commands/compact.md` | Compacts/summarizes long conversation context to free context window |
| **`/generative_ui`** | `.../docs/commands/generative-ui.md` | Renders rich interactive HTML/SVG/chart widgets inline in chat or as artifacts |
| **`/mcp-app-development`** | `.../docs/commands/mcp-app-development.md` | Builds, packages, and debugs MCP Apps (MCP tool results rendering interactive UI in chat, side pane, or full page) |
| **`/agy-customizations`** | `.../docs/commands/agy-customizations.md` | Explains discovery, loading precedence, and authoring of Rules, Skills, Hooks, Plugins, and MCP servers |
| **`/antigravity-guide`** | `.../docs/commands/antigravity-guide.md` | Built-in sitemap & hybrid live-docs guide across all Antigravity surfaces |

---

## 4. Customization, Extensibility & Security Architecture

| Primitive | Discovery Path | Docs Mirror (`.md`) | Key Constraints & Best Practices |
| :--- | :--- | :--- | :--- |
| **Rules** | `GEMINI.md`, `AGENTS.md`, `.agents/rules/*.md` | `.../docs/rules.md` | Per-file cap: **24,000 bytes** (`24 KB`); aggregate always-on budget: **20,000 tokens**. Deduplicated by resolved path. |
| **Skills** | `.agents/skills/<name>/SKILL.md` | `.../docs/skills.md` | Progressive disclosure: only `name` + `description` injected by default; full body loaded on demand or via `/<skill-name>`. |
| **Custom Subagents** | `.agents/agents/<name>.md` | `.../docs/subagents.md` | YAML frontmatter (`name`, `description`, `tools`, `model`, `subagent`, `mainAgent`, `commandExecutionPolicy`, `skills`). **Always verify exact tool names** to prevent subagent hangs. |
| **Lifecycle Hooks** | `.agents/hooks.json` | `.../docs/hooks.md` | Events: `SessionStart`, `PreToolUse`, `PostToolUse`, `PreInvocation`, `PostInvocation`, `Stop`. Strict **camelCase protojson** stdin/stdout (`{"decision": "allow" \| "deny" \| "ask" \| "force_ask", "reason": "..."}`). |
| **Plugins & Marketplace** | `plugins/<name>/plugin.json`, Marketplace UI | `.../docs/plugins.md`, `.../docs/marketplace.md`, `.../docs/build-plugins.md` | Bundles skills, rules, agents, hooks, sidecars, and MCP servers into one installable unit (e.g., `antigravity-plugins-official/plugin/gemini-api`, `chrome-devtools-plugin`, `cloudflare`, `figma`). |
| **MCP & MCP Apps** | `.gemini/mcp_config.template.json` → `~/.gemini/config/mcp_config.json` | `.../docs/mcp.md`, `.../docs/mcp-apps.md` | Use Stdio or Streamable HTTP (`/mcp`), never legacy `/sse`. MCP Apps add interactive HTML UI panes to MCP tool responses. |
| **Permissions & Sandbox** | App Settings / Project Overrides | `.../docs/permissions.md`, `.../docs/sandbox.md` | Controls tool execution policy (`always-proceed`, `request-review`, `strict`, `proceed-in-sandbox`), terminal sandbox, non-workspace file access, internet access, and browser allowlist. |
| **Artifacts & Review** | `<appDataDir>/brain/<conversation-id>/` | `.../docs/artifacts.md`, `.../docs/artifact-review.md`, `.../docs/review-changes.md` | Supports inline user comments on plans (`implementation_plan.md`), walkthroughs (`walkthrough.md`), screenshots, and git diff review. |

---

## 5. Key `antigravity.google/blog/` Engineering Posts & Takeaways

| Blog Post (`antigravity.google/blog/...`) | Core Innovation | Direct Application in `cianfhoghlaim` |
| :--- | :--- | :--- |
| **`autonomous-codebase-optimization-with-teamwork/`** (Dec 3, 2026) | Jointly discovers *what* to optimize and *how* to measure cheaply via dynamic fast proxies, re-validating against slow true benchmarks to defeat Goodhart's Law (2.69× DeepSeek-V4 TPU kernels, 55.1% Borg interruption drop, +5.0% DPC4 prefetcher) | Optimizing `meaisinfhoghlaim/` OCR/HTR/BAML throughput, `cocoindex_flows/` + DuckLake latency, and `sruth/tuatha/` Rust/`wgpu` benchmarks |
| **`teamwork-when-ai-becomes-a-research-partner/`** | Multi-day `/teamwork` collaboration with adversarial `Critic`/`Challenger`/`Auditor` verification gates | Multi-epic migrations (`epic-01`..`epic-10`) and formal curriculum/legal research synthesis |
| **`gemini-4-carbon-in-google-antigravity/`**, **`gemini-4-neon-...`**, **`gemini-4-hydrogen-...`**, **`gemini-4-argon-...`** | Tiered Gemini 4 lineup: **Carbon** (deep architecture/reasoning), **Neon** (balanced multimodal/coding workhorse), **Hydrogen** (ultra-fast high-fan-out sweeps), **Argon** (extreme-scale scientific/systems optimization) | Directly mirrors `cianfhoghlaim`'s `.gemini/settings.json` `modelTierPolicy` |
| **`introducing-custom-agents/`** & **`custom-agents-in-google-plugins/`** | Declarative `.agents/agents/*.md` subagents with scoped tools, models, and plugin packaging | Specialist `sruth-boundary-auditor`, `baml-schema-reviewer`, and `benchmark-proxy-designer` subagents |
| **`mcp-apps-in-antigravity/`** & **`visualizing-with-the-help-of-antigravity/`** | Interactive UI panels rendered directly from MCP tools and generative UI widgets | Interactive DuckLake/BIEP explorers, Dagster asset dashboards, and live Marimo previews |
| **`remote-control-for-antigravity/`** | Steering local workstation agents from web/mobile | Operating `bunchloch` agents alongside Paseo (`paseo.cianfhoghlaim.ie`) |
| **`plugin-marketplace-in-antigravity/`** & **`plugin-ecosystem-momentum/`** | One-click official & partner plugins (Gemini API, Cloudflare, Chrome DevTools, Google Workspace, Science) | Extending workspace capabilities without hand-maintaining bespoke MCP glue |
| **`nano-banana-3/`** & **`nano-banana-pro/`** | High-fidelity image generation/editing integrated into Antigravity | Diagram/asset prototyping for `sruth/tuatha/` and Leaving Cert visual materials |
| **`antigravity-voice-mode/`** & **`vcs-and-terminal/`** | Hands-free voice prompting & integrated VCS diff/terminal review | Faster architecture discussions and PR diff verification |
