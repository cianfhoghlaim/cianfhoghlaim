# Tasks: Antigravity Domain Verification, Bombadil PBT & Pangolin-First IaC

## Phase 0 — OpenSpec Governance
- [x] Author `proposal.md`, `tasks.md`, and `specs/domain-verification/spec.md`
- [x] Validate strictly with `mise run openspec:validate -- 2026-12-14-antigravity-domain-verification-and-bombadil-v1`

## Phase 1 — Antigravity Indexing, Guardrails & Troubleshooting Substrate
- [x] Add `.agents/agents/data-pipeline-troubleshooter.md`
- [x] Add `.agents/agents/web-ui-verifier.md`
- [x] Add `.agents/agents/infra-pangolin-verifier.md`
- [x] Extend `scripts/hooks/antigravity_guard.py` and `.agents/hooks.json` to guard `run_command` (`stedding/` cloud-egress + destructive infra commands)
- [x] Update `tests/test_antigravity_guard.py` and `scripts/_antigravity_validate.py` (`call_mcp_tool`)
- [x] Add `docs/examples/antigravity/workflows/verify_all_domains.py`
- [x] Add `scripts/verify/index_health.sh` and wire `mise run core:index:health`

## Phase 2 — Web Domain: Bombadil Property-Based UI Verification
- [x] Add `@antithesishq/bombadil` devDependency and npm scripts to `web/apps/cianfhoghlaim-nua/package.json`
- [x] Author LTL invariants in `web/apps/cianfhoghlaim-nua/tests/bombadil/invariants/core.ts`
- [x] Author routing & EN/GA invariants in `web/apps/cianfhoghlaim-nua/tests/bombadil/invariants/routing-and-bilingual.ts`
- [x] Author entrypoint `web/apps/cianfhoghlaim-nua/tests/bombadil/suite.ts`
- [x] Add reproducible runner `scripts/verify/run_bombadil.sh` (deterministic seed, auto-boot local server, trace output to `stedding/verify-reports/bombadil/`)
- [x] Add `.agents/skills/bombadil-ui-testing/SKILL.md`

## Phase 3 — Domain Verification Tasks & Local/Pangolin Priority
- [x] Add `scripts/verify/infra_local_pangolin.sh` prioritizing `bunchloch` laptop dev + Pangolin remote tunnel
- [x] Wire `core:index:health`, `data:verify`, `web:verify:bombadil`, `web:verify:bombadil:soak`, `web:verify:pangolin`, `web:verify:cloudflare-dry-run`, `devops:verify:local`, and `core:verify` in `mise.toml`
- [x] Verify automated tests (`_antigravity_validate.py`, `pytest tests/test_antigravity_guard.py`, `core:lint:skills`, `openspec:validate`, `core:index:health`, `web:verify:bombadil`, `devops:verify:local`, `web:verify:cloudflare-dry-run`)

## Phase 4 — Deferred: Cloudflare Final Deployment IaC (Post-Verification)
- [ ] Expand `bonneagar/iac/pulumi/cloudflare/index.ts` beyond WAF geo-restriction to manage Workers custom domains, R2 buckets, and Access/Zero Trust federation with Pocket ID/Pangolin
- [ ] Add Bombadil post-deploy verification gate against Cloudflare preview URLs
