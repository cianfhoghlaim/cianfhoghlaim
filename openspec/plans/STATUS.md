---
title: 'OpenSpec Plans — Status Index'
domain: 'standards'
status: 'stable'
description: 'Status index for openspec/plans/ (research artefacts and deferred roadmaps). Each plan has a status: active | research | deferred. Fully absorbed plans are moved to plans/archive/2026-07-06-plans-refresh/.'
read_when:
  - looking for an existing plan before starting a change
  - reviewing what work was deferred or archived
updated: '2026-07-06'
ccc_query_hints:
  - openspec plans status index
  - research deferred roadmap
  - 2026-07-06-plans-refresh archive
---

# OpenSpec Plans — Status Index

> `openspec/plans/` holds **research artefacts and deferred roadmaps** —
> not active work. Active work is in `openspec/changes/`.
> See the root [`AGENTS.md`](../AGENTS.md) for the OpenSpec workflow.

**2026-07-06 refresh** (by `2026-07-06-drift-cleanup-and-v4-alignment`):
6 of the 12 historical plans in this directory were fully absorbed into
canonical specs and moved to `plans/archive/2026-07-06-plans-refresh/`.
The 6 plans kept here remain in `plans/` as live research / deferred
roadmaps.

## Status: research (kept for traceability)

| Plan | Last touched | Supersedes | Note |
|---|---|---|---|
| `education_audit_plan.md` | 2026-06-13 | **the live one** — points at the post-restructure placeholders we fix in Phase 1 | keep |
| `final_exponential_strategy.md` | 2026-06-13 | research; superseded by the LLM-stack-hierarchy doc | keep |
| `gcp_ai_optimization_strategy.md` | 2026-06-13 | research; never deployed (we run OCI Ampere A1, not GCP) | keep |
| `infrastructure_deep_dive.md` | 2026-06-13 | superseded by [`infrastructure-stacks` spec](../specs/infrastructure-stacks/spec.md) | keep |
| `package-updates.md` | 2026-06-13 | research (the only plan with substantive content; 277 lines) | keep |

## Status: active sagas + their umbrella changes (live work in flight)

Sagas are research artefacts that span multiple `openspec/changes/`
umbrellas. The active ones live in this directory; the
post-completion versions move to `archive/` once all their changes
archive.

| Saga plan | Stage | Umbrella change | Change status |
|:--|:--|:--|:--|
| `2026-12-28-duck-triad-and-cian-verticals-convergence-saga-v1.md` | **ACTIVE** — Unifies `cianfhoghlaim`, `cianchosaint` & `ciandlithe` on DuckDB 2.0 + DuckLake 1.0 + MotherDuck + Frozen WASM + self-healing checks | [`2026-12-28-duck-triad-self-healing-cian-convergence-v1`](../changes/2026-12-28-duck-triad-self-healing-cian-convergence-v1/) | Executing (anchors `epic-02`, `epic-03`, `epic-04`) |
| `2026-10-10-tuatha-curriculum-media-saga-v1.md` | Plans 1–2.5 done; Plan 3.5 partial; Plan 5 (skills + docs tie-off) in progress | [`2026-10-10-media-intel-and-curriculum-hydration-v1`](../changes/2026-10-10-media-intel-and-curriculum-hydration-v1/) | 22/33 tasks checked. 7 unchecked: `A5` (Pydantic v2 Structured Output test cases), `E1`–`E4` (skills + docs tie-off — this round), `F4` (`mypy` clean on the new Python), `F5` (operator-gated commit) |
| `2026-10-30-platform-reset-saga-v1.md` | ✓ **CLOSED (4 PRs merged: #209, #210, #211, #212 + this saga-closure change)** — Umbrella 0 (meta-plan) done; Umbrellas 1–4 shipped | [`2026-10-30-housekeeping-sprawl-cleanup-v1`](../changes/2026-10-30-housekeeping-sprawl-cleanup-v1/) | ✓ **MERGED (#209)** — Umbrella 1 of 4 |
| | | [`2026-10-30-biep-tertiary-structured-repair-v1`](../changes/2026-10-30-biep-tertiary-structured-repair-v1/) | ✓ **MERGED (#210)** — Umbrella 2 of 4 |
| | | [`2026-10-30-lakehouse-bridge-bring-up-v1`](../changes/2026-10-30-lakehouse-bridge-bring-up-v1/) | ✓ **MERGED (#212)** — Umbrella 3 of 4 (artifacts shipped; runtime bridge-verify deferred to operator) |
| | | [`2026-10-30-openspec-backlog-triage-v1`](../changes/2026-10-30-openspec-backlog-triage-v1/) | ✓ **MERGED (#211)** — Umbrella 4 of 4 |
| | | [`2026-10-30-saga-closure-and-structured-repair-v1`](../changes/2026-10-30-saga-closure-and-structured-repair-v1/) | **(this change)** — closes the saga: fixes the 4 follow-on issues (duplicate `core:lint:skills` in `mise.toml`, bash syntax error in `scripts/lint_skills.sh`, lakehouse Umbrella 3 task reconciliation, saga-deferred STATUS.md + AGENTS.md + CHEATSHEET.md updates) |

## Status: completed sagas

Sagas in this section are **closed** — all umbrella changes shipped, all
follow-on issues addressed. The plan files are kept here for traceability
but no new umbrella changes are expected.

| Saga plan | Closed | Umbrella changes | Follow-on issues fixed |
|:--|:--|:--|:--|
| `2026-10-30-platform-reset-saga-v1.md` | 2026-10-30 (this change) | #209 housekeeping + #210 structured-output-repair + #211 openspec-triage + #212 lakehouse-bridge | 4 issues addressed in PR for `2026-10-30-saga-closure-and-structured-repair-v1`: (1) duplicate `core:lint:skills` in `mise.toml`; (2) bash syntax error in `scripts/lint_skills.sh`; (3) lakehouse Umbrella 3 task reconciliation (7 done / 14 deferred / 21 total); (4) saga-deferred STATUS.md + AGENTS.md + CHEATSHEET.md updates |

## Status: archived (fully absorbed; moved 2026-07-06)

These 6 plans were fully absorbed into canonical specs and moved to
[`archive/2026-07-06-plans-refresh/`](archive/2026-07-06-plans-refresh/)
by the `2026-07-06-drift-cleanup-and-v4-alignment` change.

| Original plan (now archived) | Absorbed into |
|---|---|
| `archive/2026-07-06-plans-refresh/data_engineering_deep_dive.md` | [`oideachais-pipeline` spec](../specs/oideachais-pipeline/spec.md) + [`oideachais-cognify-knowledge-graph` spec](../specs/oideachais-cognify-knowledge-graph/spec.md) |
| `archive/2026-07-06-plans-refresh/deployment_and_ai_strategy.md` | [`infrastructure-stacks` spec](../specs/infrastructure-stacks/spec.md) + [`agent-platform-cluster` spec](../specs/agent-platform-cluster/spec.md) |
| `archive/2026-07-06-plans-refresh/deployment_stack_strategy.md` | [`infrastructure-stacks` spec](../specs/infrastructure-stacks/spec.md) |
| `archive/2026-07-06-plans-refresh/exponential_improvement_roadmap.md` | [`oideachais-pipeline` spec](../specs/oideachais-pipeline/spec.md) (research only; insights distributed) |
| `archive/2026-07-06-plans-refresh/machine_learning_deep_dive.md` | [`british-isles-education-pipeline` spec](../specs/british-isles-education-pipeline/spec.md) |
| `archive/2026-07-06-plans-refresh/web_and_dashboards_deep_dive.md` | [`agentic-frontend-frameworks` spec](../specs/agentic-frontend-frameworks/spec.md) |

## Status: deferred → moved to `docs/00-deploy-plans/`

The 5 tangent roadmaps become concrete deploy plans in
[`docs/00-deploy-plans/`](../../docs/00-deploy-plans/) (Phase 5 of the
docs-consolidation plan, completed 2026-06-13). The originals are
archived at `openspec/plans/archive/` for traceability.

| Original plan (now archived) | New deploy plan | Quadrants |
|---|---|---|
| `archive/tangent_1_micro_credentials.md` | `docs/00-deploy-plans/01-micro-credentials.md` | oideachais + meaisinfhoghlaim |
| `archive/tangent_2_generative_tutoring.md` | `docs/00-deploy-plans/02-generative-tutoring.md` | oideachais + meaisinfhoghlaim + croilar |
| `archive/tangent_3_automated_assessment.md` | `docs/00-deploy-plans/03-automated-assessment.md` | oideachais + meaisinfhoghlaim |
| `archive/tangent_4_immersive_content.md` | `docs/00-deploy-plans/04-immersive-content.md` | tuatha + oideachais + meaisinfhoghlaim |
| `archive/tangent_5_policy_simulator.md` | `docs/00-deploy-plans/05-policy-simulator.md` | oideachais only |

The deploy plans are the **canonical** work; the archived tangents are
provenance. New code MUST reference `docs/00-deploy-plans/*.md`, not
`openspec/plans/archive/tangent_*.md`.

## Status: complete (changes that were archived)

The plan-md files for the *complete* changes were archived already
(see `openspec/changes/archive/`).

## How to use this index

1. **Before starting a change**, scan the table above to see if there's
   a plan that already covers the work.
2. If the plan is `research`, it may contain useful architectural
   insights — read it for context.
3. If the plan is `deferred`, check `docs/00-deploy-plans/STATUS.md` to
   see if the deploy plan is now ready to pick up.
4. If the plan is `complete`, ignore (the change is already shipped).

## See also

- [`docs/00-deploy-plans/STATUS.md`](../../docs/00-deploy-plans/STATUS.md) — the deploy-plans index
- [`openspec/specs/`](../specs/) — the 32 canonical capability specs
- [`openspec/changes/`](../changes/) — the 13 active change proposals
- [`openspec/changes/2026-10-10-media-intel-and-curriculum-hydration-v1/`](../changes/2026-10-10-media-intel-and-curriculum-hydration-v1/) — the umbrella change for `2026-10-10-tuatha-curriculum-media-saga-v1.md` (media-intel + curriculum hydration)
