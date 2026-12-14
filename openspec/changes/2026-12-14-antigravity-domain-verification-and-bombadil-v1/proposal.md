# Antigravity Domain Verification, Bombadil PBT & Pangolin-First IaC

- **Realm / Flow:** `shared` (cross-cutting across Data Engineering, Web, and Infrastructure)
- **Created:** 2026-12-14

## Why

The Google Antigravity ecosystem now provides mature primitives for codebase indexing (CocoIndex 1.4 live incremental + `ccc`), structured troubleshooting (scoped custom subagents in `.agents/agents/*.md`, deterministic `PreToolUse` lifecycle hooks, and `/run-workflow` parallel fan-out), and browser automation (`chrome-devtools-mcp` + `/browser`). Simultaneously, property-based UI testing with **Antithesis Bombadil** (`@antithesishq/bombadil`, featured in Boundary's *100x Faster UI Testing?* session) replaces brittle happy-path E2E scripts with Linear Temporal Logic (LTL) invariants and autonomous state-space exploration whose counterexamples feed directly back to AI coding agents.

While `cianfhoghlaim` already has individual linters and `pangolin-doctor.sh`, it lacks a unified, Infrastructure-as-Code, reproducible verification contract per domain (**Data Engineering**, **Web**, **Infrastructure**) that prioritizes local laptop development (`bunchloch`) and **Pangolin** remote deployment first, while keeping **Cloudflare** deployability guarded without prematurely coupling to full Cloudflare production provisioning.

## What Changes

- **NEW** OpenSpec capability `domain-verification` governing reproducible, domain-aligned verification across Data Engineering, Web, and Infrastructure.
- **NEW** 3 domain-scoped Antigravity custom subagents in `.agents/agents/`:
  - `data-pipeline-troubleshooter.md`
  - `web-ui-verifier.md`
  - `infra-pangolin-verifier.md`
- **MODIFIED** `.agents/hooks.json` + `scripts/hooks/antigravity_guard.py` (with unit tests in `tests/test_antigravity_guard.py`) to guard `run_command` against `stedding/` cloud-egress and destructive infrastructure mutations, and `scripts/_antigravity_validate.py` to recognize `call_mcp_tool`.
- **NEW** `/run-workflow` parallel domain verification script `docs/examples/antigravity/workflows/verify_all_domains.py`.
- **NEW** Antithesis Bombadil property-based UI test suite under `web/apps/cianfhoghlaim-nua/tests/bombadil/` (`invariants/core.ts`, `invariants/routing-and-bilingual.ts`, `suite.ts`) + reproducible runner `scripts/verify/run_bombadil.sh` + `.agents/skills/bombadil-ui-testing/SKILL.md`.
- **NEW** Reproducible `mise` verification tasks: `core:index:health`, `data:verify`, `web:verify:bombadil`, `web:verify:bombadil:soak`, `web:verify:pangolin`, `web:verify:cloudflare-dry-run`, `devops:verify:local`, and the omnibus `core:verify`.

## Deferred to Phase 4 (Cloudflare Final Deployment)

Full Cloudflare IaC expansion in `bonneagar/iac/pulumi/cloudflare/index.ts` (Workers custom domains, R2 lakehouse buckets, Cloudflare Access/Zero Trust federation with Pocket ID/Pangolin, and Bombadil CI gates against Cloudflare preview URLs) is intentionally deferred until Phases 1–3 local + Pangolin verification is fully automated and green.
