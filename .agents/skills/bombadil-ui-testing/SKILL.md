---
name: bombadil-ui-testing
description: Property-based UI testing for web apps using Antithesis Bombadil (@antithesishq/bombadil) with Linear Temporal Logic (LTL) invariants, autonomous Chromium exploration, binary trace replay, and Pangolin-first local/edge verification.
---

# Bombadil Property-Based UI Testing (`cianfhoghlaim`)

Use this skill whenever verifying `web/apps/cianfhoghlaim-nua/` (or adding UI invariants) via **Antithesis Bombadil** (`@antithesishq/bombadil`).

## 1. Core Paradigm

Instead of brittle happy-path Playwright/Cypress scripts, Bombadil autonomously explores the live browser state space over Chrome DevTools Protocol (CDP) and continuously evaluates **Linear Temporal Logic (LTL)** invariants (`always`, `eventually`, `now`, `next`, `implies`) against DOM/network/resource extractors (`extract(...)`).

When a violation is found, Bombadil writes a deterministic **binary trace** (with embedded screenshots) to `stedding/verify-reports/bombadil/` so an Antigravity agent can inspect, fix, and replay it with `--reproduce`.

## 2. Canonical Entrypoints

- **Suite entrypoint**: `web/apps/cianfhoghlaim-nua/tests/bombadil/suite.ts`
- **Core invariants**: `web/apps/cianfhoghlaim-nua/tests/bombadil/invariants/core.ts`
- **Routing & bilingual EN/GA invariants**: `web/apps/cianfhoghlaim-nua/tests/bombadil/invariants/routing-and-bilingual.ts`
- **Reproducible runner**: `scripts/verify/run_bombadil.sh`

## 3. Standard Commands

```bash
# Fast 30s local verification (auto-starts preview/dev server on 127.0.0.1:3087 if needed)
mise run web:verify:bombadil

# 5-minute deeper fuzzing soak
mise run web:verify:bombadil:soak

# Verify live Pangolin-tunneled URL from bunchloch
PANGOLIN_APP_URL=https://nua.cianfhoghlaim.ie mise run web:verify:pangolin

# Inspect a saved failure trace
cd web/apps/cianfhoghlaim-nua
bunx bombadil trace ../../../stedding/verify-reports/bombadil/latest.bin

# Replay a saved failure trace after applying a fix
bunx bombadil browser test --reproduce ../../../stedding/verify-reports/bombadil/latest.bin http://127.0.0.1:3087
```

## 4. Authoring New Invariants

- Prefer `always(...)` for safety properties (no uncaught exceptions, no HTTP 5xx, no React error boundary, no leaked i18n keys, bounded DOM nodes).
- Prefer `always(() => now(...).implies(eventually(...).within(N, "seconds")))` for liveness properties (spinners settle, modals close, streams connect).
- Pass `--cookie` or `--header` for Pocket ID / Pangolin authenticated routes — Bombadil automatically redacts credential values in printed reproduce commands.
- Pair Bombadil failures with the `chrome` MCP server (`take_snapshot`, console/network tools) when visual layout inspection is needed.
