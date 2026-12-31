---
name: antigravity-workflows
description: Canonical cianfhoghlaim guide for selecting and running Google Antigravity features (/teamwork autonomous codebase optimization, /swarm, /run-workflow, /boost, /plan /grill-me, /goal, /learn, /schedule, custom subagents, lifecycle hooks) and navigating the antigravity.google, deepmind.google, and gemini.google.com ecosystems.
---

# Antigravity Workflows & Google AI Ecosystem Guide (`cianfhoghlaim`)

Use this skill whenever an operator asks **which Antigravity feature to use**, wants to run a **multi-agent optimization or refactor** (`/teamwork`, `/swarm`, `/run-workflow`, `/boost`), wants to add or debug **custom subagents or lifecycle hooks**, or asks **what is available across `antigravity.google`, `deepmind.google`, and `gemini.google.com`**.

## 1. Quick Feature Router

| Need | Command / Surface | Reference |
| :--- | :--- | :--- |
| Clarify ambiguous scope or OpenSpec design | `/plan /grill-me` | [`docs/examples/antigravity/prompts/orchestration-recipes.md`](../../../docs/examples/antigravity/prompts/orchestration-recipes.md) |
| Focused specialist audit (`sruth/*`, Pydantic v2 + HF Transformers, benchmark proxy) | Custom subagent in `.agents/agents/*.md` | `.agents/agents/{sruth-boundary-auditor,structured-output-schema-reviewer,benchmark-proxy-designer}.md` |
| Hard bug, race condition, tricky refactor | `/boost` | [`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`](../../../docs/ANTIGRAVITY-AND-ECOSYSTEM.md) |
| Deterministic fan-out across N files / stacks / `sruth/*` | `/run-workflow` | [`docs/examples/antigravity/workflows/`](../../../docs/examples/antigravity/workflows/) |
| Broad multi-package work with live steering + `@verifier` | `/swarm` | [`docs/examples/antigravity/prompts/orchestration-recipes.md`](../../../docs/examples/antigravity/prompts/orchestration-recipes.md) |
| Multi-milestone epic or slow-benchmark codebase optimization | `/teamwork` | [`docs/examples/antigravity/prompts/teamwork-codebase-optimization.md`](../../../docs/examples/antigravity/prompts/teamwork-codebase-optimization.md) |
| Overnight self-verifying single-agent objective | `/goal` | [`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`](../../../docs/ANTIGRAVITY-AND-ECOSYSTEM.md) |
| Capture a session fix into `.agents/rules/` or `.agents/skills/` | `/learn` | [`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`](../../../docs/ANTIGRAVITY-AND-ECOSYSTEM.md) |
| Recurring repo hygiene / upstream docs drift check | `/schedule` or Remote Agents | [`docs/examples/antigravity/prompts/orchestration-recipes.md`](../../../docs/examples/antigravity/prompts/orchestration-recipes.md) |

## 2. Canonical Documentation Map

- **Operational Playbook**: `docs/ANTIGRAVITY-AND-ECOSYSTEM.md`
- **3-Site Google AI Ecosystem Index**: `docs/ANTIGRAVITY-AND-ECOSYSTEM.md`
  - `docs/ANTIGRAVITY-AND-ECOSYSTEM.md` (`antigravity.google` + `/docs` + `/blog` + `llms.txt`)
  - `docs/ANTIGRAVITY-AND-ECOSYSTEM.md` (`deepmind.google` + `ai.google.dev` + `aistudio.google.com` + ADK + Gemma 4 + Decisions/Interactions/Live APIs)
  - `docs/ANTIGRAVITY-AND-ECOSYSTEM.md` (`gemini.google.com` + Deep Research + Canvas + Gems + Live + Google AI Ultra)
- **Copy-Paste Prompt Templates**: `docs/examples/antigravity/prompts/`
- **Reusable `/run-workflow` Python Scripts**: `docs/examples/antigravity/workflows/`

## 3. Workspace Guardrails & Validation

- **Lifecycle Hooks**: `.agents/hooks.json` runs `scripts/hooks/antigravity_guard.py` on `PreToolUse` (`write_file|edit_file`) to block mutations in `leabharlann/`, direct `.env` edits, and retired configs (`opencode.json`, `.opencode/`, `CLAUDE.md`).
- **Validate Everything**:
  ```bash
  python3 scripts/_antigravity_validate.py
  mise run core:lint:skills
  python3 -m pytest tests/test_antigravity_guard.py -v
  ```
- **Model Tier Policy**: Always respect `GEMINI.md` (`Carbon` for planning/audits/boost, `Neon` for default coding/OCR/Pydantic v2 + HF Transformers, `Hydrogen` for `/run-workflow` sweeps, local Unsloth Gemma 4 on `:8888` for zero-egress `stedding/` vaults).
