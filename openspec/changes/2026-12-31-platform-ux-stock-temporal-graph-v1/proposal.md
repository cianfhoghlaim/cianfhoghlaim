# Change: Bi-Temporal Graph of Corporate Stock, Software-Update Docs & Captive UX Dark Patterns

> **Change ID:** `2026-12-31-platform-ux-stock-temporal-graph-v1`  
> **Scope:** Open `cianfhoghlaim` backend (`dlt_sources/`, `packages/codeolas/`, `schemas_src/`, `cocoindex_flows/`, `agents/meaisinfhoghlaim/memory/`, `meaisinfhoghlaim/nlp/`, `notebooks/`, `docs/`)  
> **Status:** In Progress

## Why

While `dlt_sources/platform_policies.py` and `meaisinfhoghlaim/nlp/radicalisation_case_studies.py` cover law-enforcement disclosure boundaries and radicalisation funnels across seven messaging platforms, researchers, educators, clinicians, regulators, and citizens lacked a unified **bi-temporal knowledge graph** joining three public evidentiary streams across **Tinder (`MTCH`)**, **Grindr (`GRND`)**, **Snapchat (`SNAP`)**, and industry comparators (**Hinge**, **OkCupid**, **Bumble (`BMBL`)**) from 2011 to 2026:

1. **Public Market, Stock Drawdown & SEC Filing Pressure (`10-K` / `10-Q` / `S-4` / ARPU & Payer Churn)**: How share-price drawdowns, slowing active-payer growth, or ad-targeting shocks (e.g. `MTCH` 2021–2026 payer declines, `GRND` Nov 2022 SPAC listing & direct-revenue ARPU guidance hikes, `SNAP` 2021 Apple ATT ad shock, `BMBL` post-IPO drawdown) precede aggressive monetization pivots.
2. **Official Software-Update Documentation & Changelog Framing (`SoftwareUpdateDoc`)**: How public release notes, Help Center articles, and product blogs euphemistically frame user-hostile changes as *"convenience"*, *"global discovery"*, or *"celebrating friendships"* — and supersede or rewrite older documentation over time (e.g. Tinder retiring 2016 "Elo desirability score" wording in 2019 docs while retaining collaborative-filtering desirability ranking).
3. **Malicious / Captive / Profit-Extracting UX Mechanics, User Trauma (`WHO ICD-11 6B41` c-PTSD `DSO`), Safeguarding Risks & Regulatory / Defensive Countermeasures**: How concrete product degradations — Grindr replacing a bounded local proximity grid with an infinite vertical cascade diluted by distant/Explore/Boosted tiles and XTRA/Unlimited gating; Tinder & Hinge withholding highest-predicted mutual-attraction candidates behind Gold/Platinum/Select/Roses paywalls on variable-ratio horizontal swipe loops; Snapchat manufacturing synthetic friendship obligation via Snapstreaks, paid Streak Restore, Quick Add, and `Snapchat+` Solar System rankings alongside ephemeral evidence deletion — inflict psychological, generational (Millennial vs Gen Z), and technology-facilitated sexual abuse harms, and how UK, Republic of Ireland, EU, and US law plus defensive/open-source UX practices counter user entrapment.

## What Changes

- **Declarative Deep Research IaC Prompt**: Add `docs/examples/antigravity/prompts/deep_research/dr-dating-ephemeral-stock-changelog-ux-temporal-graph-2026-12.md` (`PUBLIC_REPO_ONLY`, fail-closed `prompt_gate.py` verified).
- **Códeolas Catalog**: Add `packages/codeolas/catalog/dating_and_attention_economy.yaml` tracking official Terms, Privacy, Pricing/Subscription disclosures, Investor/SEC hubs, and UK/ROI/EU online-safety regulator portals across Match Group (Tinder/Hinge/OkCupid), Grindr, Snapchat, Bumble, Ofcom, Coimisiún na Meán, ICO, DPC Ireland, and EC DSA.
- **Offline-First Bi-Temporal DLT Source**: Add `dlt_sources/platform_ux_temporal_graph.py` (`USE_LOCAL_SCRAPES=true`, `write_disposition="merge"`) materializing `stock_and_arpu_regimes`, `software_update_docs`, `captive_ux_changes`, `regulatory_and_defensive_countermeasures`, `temporal_graph_nodes`, and `temporal_graph_edges`, registered as `platform_ux_temporal_graph` in `dlt_sources/common/cli.py`.
- **Graphiti (`graphiti-core 0.32.1`) & DuckDB Bi-Temporal Graph Sync**: Add `agents/meaisinfhoghlaim/memory/platform_ux_temporal_graph_sync.py` supporting point-in-time `query_temporal_graph_as_of()`, stock-drawdown-to-UX-rollout `lead_lag_days` computation, update-doc euphemism-divergence scoring, and live FalkorDB / Graphiti `EpisodeType.json` synchronization with graceful offline fallback.
- **Pure Pydantic v2 Schemas & `@structured_extractor` Callables**: Add `AuditedAttentionPlatformSlug`, `PlatformTemporalGraphNode`, `PlatformTemporalGraphEdge`, and `CaptiveUxVsStockTemporalFinding` to `schemas_src/types.py` and `@structured_extractor` callables (`ExtractSoftwareUpdateEuphemismVsImpact`, `ExtractPlatformTemporalGraphEpisode`) to `schemas_src/extractors/processing.py`.
- **CocoIndex 1.4 Hybrid Search Flow**: Add R1–R4 + R6 conformant `cocoindex_flows/local/platform_ux_temporal_indexing.py` (`platform_ux_temporal_chunks`) and register in `cocoindex_flows/_shared/dlt_coverage.py`.
- **Deterministic Temporal Audit & Trauma De-Entrapment Engine**: Add `meaisinfhoghlaim/nlp/dating_and_ephemeral_ux_audit.py` analysing stock-vs-changelog-vs-captive-UX causal chains, `ICD-11 6B41` c-PTSD `DSO` & Millennial/Gen Z cohort impacts, safeguarding/sexual-abuse evidentiary gaps, and UK/ROI/EU defensive remedies.
- **Canonical Handbook & Interactive Marimo Workbench**: Add `docs/PLATFORM-UX-STOCK-AND-CHANGELOG-TEMPORAL-GRAPH.md` and `notebooks/47_platform_ux_stock_temporal_graph.py` (plus synced Jupyter `.ipynb`).

## Dependencies

`Blocked by (soft): 2026-12-30-platform-policies-and-radicalisation-tangents-v1`
`Affected repos: cianfhoghlaim`

## Impact

- Affected specs: `platform-ux-stock-temporal-graph`
- Preserves `dlt_sources/platform_policies.py` 7-platform contract untouched (100% backward-compatible).
- Zero cross-`sruth` imports, zero mutations to `/Users/cianmacandeisigh/dev/leabharlann/`, and zero PII or `./stedding/` egress.
