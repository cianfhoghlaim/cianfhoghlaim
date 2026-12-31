# Antigravity Orchestration Prompt Recipes (`cianfhoghlaim`)

> Copy-pasteable prompts for `/plan /grill-me`, `/boost`, `/swarm`, `/goal`, `/learn`, `/browser`, and `/schedule` tailored to `cianfhoghlaim`.

---

## 1. `/plan /grill-me` — Align an OpenSpec Proposal Before Coding

Use when scoping a new feature, `sruth/*` capability, or `openspec/changes/` epic:

```prompt
/plan /grill-me I want to add a new Leaving Cert formative assessment rubric scorer using the Gemini Decisions API (`gemini-decision-1`) inside `agents/adk/` with a Pydantic v2 + HF Transformers schema in `schemas_src/` and a Convex/TanStack Start UI surface in `web/apps/cianfhoghlaim-nua/`. Interview me one question at a time on design trade-offs, fallback behavior to Tier-3 Unsloth Gemma 4, and OpenSpec boundaries before drafting the implementation plan.
```

---

## 2. `/boost` — Deep-Reasoning Root-Cause Debugging

Use for stubborn concurrency bugs, subtle regressions, or tightly coupled refactors:

```prompt
/boost Investigate why concurrent Dagster asset materializations in `orchestration/` intermittently hit DuckLake catalog lock errors when reading `stedding/` local state. Trace the exact lock acquisition path, implement a minimal thread/process-safe fix, and verify with a stress test that reproduces the failure before the fix and passes cleanly after.
```

---

## 3. `/swarm` — Parallel Multi-Package Feature or Refactor with `@verifier`

Use when work divides cleanly across independent packages and benefits from live steering on the Swarm board:

```prompt
/swarm Standardize error handling and oRPC/AG-UI event typing across three independent tracks:
1. `web/packages/` shared `@cianfhoghlaim/*` types
2. `web/hono-api/` route error middleware
3. `packages/agui-bridge/` Python event serialization

Assign one worker per track (using isolated `share` workspaces if builds overlap), and assign a `@verifier` worker on Gemini 4 Carbon to review diffs and run `mise run web` + Python unit tests before reporting done.
```

---

## 4. `/goal` — Overnight Self-Verifying Run

Use for well-defined, high-effort single-agent objectives with a clear verification gate:

```prompt
/goal Bring all active OpenSpec epics (`epic-01`..`epic-10`) and `.agents/skills/` into 100% strict compliance. Do not stop until `python3 scripts/_antigravity_validate.py`, `mise run core:lint:skills`, and `mise run openspec:validate-all` all exit 0 with zero warnings.
```

---

## 5. `/learn` — Persist a Hard-Won Fix into `.agents/rules/` or `.agents/skills/`

Run right after correcting the agent or solving a tricky repo setup:

```prompt
/learn Capture the exact `mise run schema:generate` + `schemas_src.cli check` sequence and the three files that break if `@cianfhoghlaim/contracts` drifts, updating the existing `structured-output` or `structured-schema-sync` skill rather than creating a duplicate.
```

---

## 6. `/browser` — Live Visual QA of Deployed or Local Web Surfaces

Use to verify `web/apps/cianfhoghlaim-nua/`, ADK Web Studio (`:8020`), or Marimo dashboards:

```prompt
/browser Open http://localhost:3000, navigate to the Leaving Cert study planner, check console errors and failed network requests, verify responsive layout at mobile and desktop viewports, and capture screenshots of any visual regressions.
```

---

## 7. `/schedule` — Weekly Repo Hygiene & Upstream Antigravity Docs Drift Check

Use to configure a recurring cron automation in an isolated Git worktree:

```prompt
/schedule Every Monday at 07:00, run a read-only drift and hygiene report in an isolated worktree:
1. Run `python3 scripts/_antigravity_validate.py`, `mise run core:lint:skills`, `mise run openspec:validate-all`, and `mise run devops:validate-stacks`.
2. Fetch `https://antigravity.google/api/learning-index.json` (`contentHash` and doc count) and `https://antigravity.google/api/releases.json` (latest CLI/App/SDK versions), and compare against `docs/ANTIGRAVITY-AND-ECOSYSTEM.md`.
3. Summarize any failing checks or newly published Antigravity features/blog posts that `cianfhoghlaim` should adopt.
```
