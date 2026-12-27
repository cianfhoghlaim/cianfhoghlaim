# `@cianfhoghlaim/cianfhoghlaim-nua`

Unified Cianfhoghlaim web workbench (`:3087`) built with React 19, Vite 7, TanStack Router, Tailwind CSS v4, CopilotKit, AG-UI, and `@cianfhoghlaim/a2ui`.

> **Public Demo:** [`https://demo.cianfhoghlaim.ie`](https://demo.cianfhoghlaim.ie) serves a sanitized, zero-vault Cloudflare Workers snapshot (`cianlyons.co.uk`, `ciandeacy.co.uk`, and `cianfhoghlaim.ie` all 301-redirect here). It is a **rough preview UI**—not an indication of future UI—published to share project architecture and data-pipeline information.

## Architecture & Routes

The application runs as a fast Vite SPA (`index.html` → `src/main.tsx` → explicit router in [`src/router.tsx`](src/router.tsx)) proxying `/api/*` to [`web/hono-api/`](../../hono-api/README.md) (`http://127.0.0.1:4010`) locally, or reading sanitized `public/edge-snapshots/showcase.v1.json` in Cloudflare Edge mode.

| Surface | Route(s) | Description |
|:--|:--|:--|
| **Showcase / Home** | `/` | Rough-UI disclaimer, README-aligned 4-pillar hub, specialty entrypoints, Instagram case study & Dagster/OCI cards |
| **Education** | `/education`, `/student`, `/lc/$subject/study-plan`, `/educator`, `/educators`, `/provenance`, `/ipad-exams` | All 8 British Isles subnations, NI/ROI study plans, equivalency graph, provenance & handwritten exam review |
| **Ciancheiltis** | `/ciancheiltis` | 8 British Isles & Celtic vernaculars, HTR & dialect TTS |
| **Cianchosaint** | `/cianchosaint`, `/cianchosaint-elections`, `/cianchosaint-workbench` | Tri-jurisdiction OSINT, 2027–2029 elections atlas, Zone-B workbench & sovereign `crypto_custody/` + `IE`/`EN`/`NI` crypto-forensics case studies |
| **Ciandlithe** | `/ciandlithe`, `/ciandlithe-workbench` | BLIG v1 statutory cross-walk, Deep Research & Zone-B case vault |
| **Túatha MMO** | `/mmo`, `/tuatha-atlas` | 2.5D formative assessment realms, dual-world historical Éire atlas & `FormativeAttestationVault` provenance drawer |
| **Research & Ops** | `/researcher`, `/researchers`, `/author`, `/media`, `/hitl`, `/ops`, `/control-panel`, `/admin` | DuckLake/LanceDB search, extraction/media/HITL studios, two-node Ops & Bonneagar fleet |

## Development & Verification

```bash
# Local development (Hono API :4010 + cianfhoghlaim-nua :3087)
mise run web:dev

# Typecheck, lint, and production build
bun run typecheck
bun run lint
bun run build

# Property-based UI verification with Antithesis Bombadil (LTL invariants)
mise run web:verify:bombadil          # 30s local headless run (:3087)
mise run web:verify:bombadil:soak     # 5-minute deep fuzzing soak
mise run web:verify:pangolin          # Verify live Pangolin-tunneled URL

# Replay or inspect a saved Bombadil binary trace
bunx bombadil trace ../../../stedding/verify-reports/bombadil/latest.bin
bunx bombadil browser test --reproduce ../../../stedding/verify-reports/bombadil/latest.bin http://127.0.0.1:3087

# Non-destructive Cloudflare Workers Static Assets dry-run
mise run web:verify:cloudflare-dry-run
```

## Related Docs

- [Web Monorepo Overview](../../README.md)
- [Bombadil LTL Suite](tests/bombadil/suite.ts) · [Bombadil Skill](../../../.agents/skills/bombadil-ui-testing/SKILL.md)
- [Verification Scripts](../../../scripts/verify/README.md)
