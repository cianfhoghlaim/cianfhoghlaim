# CIANCHOSAINT — Agent Routing (`sruth/cianchosaint/`)

> **Wordplay (canonical):** *Cianchosaint* = Irish Gaelic "cian" (long/far/longing) + "chosaint" (defence/protection) -> "distant defence" / "far protection". Bounded vertical inside `cianfhoghlaim` alongside education (*Cianfhoghlaim*) and litigation (*Ciandlíthe*).
>
> **Scope (per `LICENSE.md`):** OSINT-only British Isles defence / policing / intelligence-oversight vertical. **Strictly restricted** to public-sector bodies of the Republic of Ireland, the United Kingdom of Great Britain and Northern Ireland, the Crown Dependencies (Jersey, Guernsey, Isle of Man), and their respective defence, security, intelligence, and policing bodies. Foreign use requires satisfaction of the 3-step gate (Explain -> Do us a favour -> Maybe). The warrant-to-enforce is held by every licencee named in `LICENSE.md § Additional Use Grant`.

## Priority quick reference

### What cianchosaint IS

- A bounded vertical under `sruth/cianchosaint/` inside the `cianfhoghlaim` monorepo (sharing typed Pydantic v2 + HF Transformers contracts via `schemas_src/extractors/sruth.py_shared_sruth_types.py`, never cross-importing Python modules across `sruth/*`)
- A defensive OSINT pipeline: ingest public official-government sources (CSO Ireland, data.police.uk, gov.uk, MoD corporate reports, court judgments, NAO/C&AG reports, Public Inquiries, ISC/IPC/IPT reports) -> Pydantic v2 + HF Transformers extraction -> CocoIndex v1 embeddings (`google/embeddinggemma-2`) -> LanceDB + DuckLake + MotherDuck -> TanStack Start + Convex + AG-UI + CopilotKit dashboards for per-persona analysts
- Powered by the canonical 3-tier model chain: **Tier 1 Google AI Ultra** (`gemini-4-carbon-aistudio` / `gemini-4-neon-aistudio` / `gemini-4-hydrogen-aistudio`) -> **Tier 2 Vertex AI** -> **Tier 3 local Unsloth Studio Gemma 4** (`gemma-4-26b-a4b` / `gemma-4-e4b` on `:8888`)
- Air-gapped RBAC enforcement via `ClearanceScope` (`public` vs `internal` vs `restricted`): `internal` and `restricted` persona agents (`idf_root_agent`, `mod_root_agent`, `intel_root_agent`, `*_internal_root_agent`) strictly forbid external cloud egress and execute only on local Tier 3 Unsloth Studio Gemma 4 with ADK 2.16 HITL confirmation gates
- A defensible answer to the question: *"why are we behind organised criminals who can afford proprietary AI?"*

### What cianchosaint IS NOT

- A platform for classified data on cloud APIs. Public DLT sources are URL-allowlisted; any `internal` or `restricted` vault analysis (`stedding/chosaint_vault/`) MUST run exclusively on local Tier 3 Unsloth Studio Gemma 4 with zero cloud egress.
- A platform for foreign intelligence agencies. `LICENSE.md` explicitly bans them.
- A platform for academic / cultural / journalistic / research use outside British Isles public-sector OSINT governance.
- Allowed to import Python modules directly from sibling `sruth/*` verticals (always bridge via `schemas_src/extractors/sruth.py_shared_sruth_types.py`).

## Routing table — "where do I do X in `sruth/cianchosaint/`?"

| I want to... | Look at... |
|:--|:--|
| Add a new DLT source for a British Isles official source | `sruth/cianchosaint/dlt_sources/cianchosaint/<vertical>/<jurisdiction>/<source>.py` — enforce `osint_allowlist.yaml` |
| Add a new Pydantic v2 + HF Transformers extraction function | `schemas_src/extractors/sruth.pycianchosaint/processing/*.py` or shared cross-`sruth` contracts in `schemas_src/extractors/sruth.py_shared_sruth_types.py` |
| Inspect model & clearance routing | `meaisinfhoghlaim/models/model_registry.py` (`MODEL_REGISTRY`) + `sruth/cianchosaint/agents/cianchosaint/security.py` (`ClearanceScope` + HITL) |
| Wire persona root agents & ADK/Agno guards | `sruth/cianchosaint/agents/cianchosaint/{ga,psni,met,idf,mod,intel}_root_agent.py` + `_factory.py` |
| Add a new per-persona web surface | `web/apps/` consolidated surfaces + `sruth/cianchosaint/agents/integrations/` (TanStack Start + Convex + AG-UI + CopilotKit) |
| Run the RBAC & HITL security tests | `uv run --no-sync pytest sruth/cianchosaint/tests/agents/test_security_rbac_hitl.py -q` |
| Run the licence audit | `mise run lint:license` — verifies every DLT source URL is in the OSINT allowlist and British Isles scope |
| Run the provider health check | `mise run cianchosaint:provider:health-check` — checks Google AI Ultra / Vertex / local Unsloth Gemma 4 readiness |

## Bounded monorepo conventions (`sruth/cianchosaint/`)

`sruth/cianchosaint/` lives inside the `cianfhoghlaim` monorepo and shares:

- The unified OpenSpec workflow (`openspec/` specs + `openspec validate <change-id> --strict`)
- The knowledge sync loop across skills, MCP servers, CCC, Cognee, Pydantic v2 + HF Transformers, DLT, and Dagster
- The 3-tier AI Ultra orchestration policy (`pro` / Carbon for architecture & RBAC security; `flash` / Neon for multimodal/coding/Pydantic v2 + HF Transformers; `flash_lite` / Hydrogen for parallel sweeps; local Unsloth Gemma 4 on `:8888` for air-gapped vault work)
- The shared typed Pydantic v2 + HF Transformers contract at `schemas_src/extractors/sruth.py_shared_sruth_types.py` (linking BIPP v2 political accountability nodes and BLIG v1 civil/statutory nodes via `ExtractCompositePilotDossier` without Python cross-imports)
- The Infisical `dev-baile` vault (`infisical://dev-baile/cianchosaint/...`) and Locket sidecar injection
- MotherDuck + DuckLake (`md:cianchosaint`) and LanceDB (`google/embeddinggemma-2`, 768-d)

## Priority mise tasks (`cianchosaint` namespace)

```bash
# P1a — Policing Pipeline
mise run cianchosaint:bipp:v1:m1         # Ireland ROI (An Garda Síochána) — 14 cohorts
mise run cianchosaint:bipp:v1:m2         # UK-wide (data.police.uk + 43 forces) — 392 cohorts
mise run cianchosaint:bipp:v1:m3         # Crown Dependencies — 21 cohorts

# P1b — Defence Pipeline
mise run cianchosaint:bidp:v1:m1         # UK MoD + RAF + RN + Army — 32 cohorts
mise run cianchosaint:bidp:v1:m2         # Irish Defence Forces — 16 cohorts
mise run cianchosaint:bidp:v1:m3         # Doctrine series (JSP/JDP/AP/BR) — 16 cohorts

# P1c — Intelligence Oversight Pipeline
mise run cianchosaint:biip:v1:m1         # UK ISC + IPCO + IPT — 24 cohorts
mise run cianchosaint:biip:v1:m2         # ROI oversight bodies — 12 cohorts
mise run cianchosaint:biip:v1:m3         # NI Policing Board + Garda Inspectorate — 12 cohorts

# Cross-cutting
mise run cianchosaint:provider:health-check   # 3-tier Google AI Ultra / Vertex / Gemma 4 health
mise run lint:license                          # OSINT allowlist + British Isles body check
mise run openspec:validate                     # CI gate for all openspec changes
```

## Skill pointers

- `openspec` — spec-driven change workflow (`.agents/skills/openspec/SKILL.md`)
- `motherduck` — MotherDuck + DuckLake analytics (`.agents/skills/motherduck/SKILL.md`)
- `ccc` — semantic code search (`.agents/skills/ccc/SKILL.md`)
- `firecrawl` — live web scraping for OSINT refresh (`.agents/skills/firecrawl/SKILL.md`)
- `paseo` — Paseo agent orchestrator on `:6767` driving Antigravity (`agy acp`) with worktree isolation

## Antigravity & Paseo orchestration subagents

Work across `sruth/cianchosaint/` dispatches through **Google Antigravity (`agy`)** and **Paseo (`paseo.sh` on `:6767` via `agy acp`)** using explicit tier assignment:

| Workstream | Model tier | Scope inside `sruth/cianchosaint/` |
|:--|:--|:--|
| RBAC security, clearance & architecture | Gemini 4 Carbon (`pro`) | `agents/cianchosaint/{security,_factory,_base}.py`, `schemas_src/extractors/sruth.py_shared_sruth_types.py` |
| Persona agents, DLT, Dagster, Pydantic v2 + HF Transformers extraction | Gemini 4 Neon (`flash`) | `agents/cianchosaint/*_root_agent.py`, `dlt_sources/`, `orchestration/`, `cocoindex_flows/` |
| Parallel doc/test/YAML sweeps | Gemini 4 Hydrogen (`flash_lite`) | `docs/`, `tests/`, config validation |
| Air-gapped internal/restricted vault runtime | Unsloth Studio Gemma 4 (`:8888`) | `ClearanceScope.INTERNAL` / `ClearanceScope.RESTRICTED`, `stedding/chosaint_vault/` |
| Read-only exploration & browser verification | `research` / `browser` subagents | Codebase inspection and live UI checks |

## DO NOT

- Ingest a source URL outside `dlt_sources/cianchosaint/common/osint_allowlist.yaml`. The DLT source layer MUST refuse unallowlisted URLs.
- Route `internal` or `restricted` clearance workloads (`idf_root_agent`, `mod_root_agent`, `intel_root_agent`, `*_internal_root_agent`, `stedding/chosaint_vault/`) to cloud providers (`ClearanceViolationError` must fire fail-closed).
- Execute statutory form fills, FOIA drafts, CyberChef recipes, collaboration workspace writes, or Stroom queries without ADK 2.16 HITL operator confirmation.
- Cross-import Python modules from sibling `sruth/*` verticals; share types/functions strictly via `schemas_src/extractors/sruth.py_shared_sruth_types.py`.
- Bypass `openspec validate --strict`.

## The licence is the load-bearing constraint

Every architectural decision in `sruth/cianchosaint/` is subordinate to the
licence in `LICENSE.md`. If a decision would violate the licence, the
decision is wrong. If a decision would require a licence amendment,
the decision is wrong. The licence is the contract between the
Licensor and every British Isles public-sector body that depends on
this platform.
