# Change: 7-Platform Official Policy Pipeline & Deep-Research Radicalisation Case-Study Tangents

> **Change ID:** `2026-12-30-platform-policies-and-radicalisation-tangents-v1`  
> **Scope:** Open `cianfhoghlaim` backend (`dlt_sources/`, `packages/codeolas/`, `schemas_src/`, `cocoindex_flows/`, `meaisinfhoghlaim/nlp/`, `notebooks/`, `docs/`) + `sruth/cianchosaint/` statutory controller parity  
> **Status:** In Progress

## Why

While `sruth/cianchosaint` recently introduced statutory social-media production dossier drafting (`platform_production_and_spo.py`), two major gaps remained across the monorepo:

1. **Missing Open 7-Platform Official Policy Corpus**: Researchers, educators, Trust & Safety analysts, civil-rights practitioners, and citizens lacked a unified, offline-first (`USE_LOCAL_SCRAPES=true`) data-engineering pipeline in the open `cianfhoghlaim` backend covering official public Terms, Community Standards/Guidelines, Privacy Policies, E2EE & Cloud-Backup whitepapers, EU DSA / UK OSA reporting flows, and Law-Enforcement Operational Guidelines across **Discord, Meta (Facebook), Instagram, Telegram, Signal, WhatsApp, and Apple iMessage**. Furthermore, `PLATFORM_CONTROLLERS` in `sruth/cianchosaint` lacked explicit profiles for `instagram`, `signal`, `whatsapp`, and `imessage` (including E2EE wire-impossibility vs non-ADP iCloud Backup / WhatsApp backup nuances).
2. **Reproducible Deep-Research Case-Study Tangents on the Open Backend**: Grounded in read-only `leabharlann/gemini_deep_research/` corpora, users need runnable, zero-PII hypothetical case studies from the perspective of a paid researcher demonstrating how anyone can combine `dlt`, `DuckLake`/`DuckDB`, `Pydantic v2 + @structured_extractor`, `CocoIndex 1.4` (`LanceDB` hybrid RRF), `Códeolas`, and `Marimo` across four distinct radicalisation and platform-abuse archetypes:
   - Coercive / radical parenting networks, unauthorised covert shared-router DNS/search filtering, and conversion-therapy coercion (explicitly distinguished from transparent OS parental controls like Apple Screen Time and sensationalised AI panics).
   - Cryptocurrency "two-server" statistical exit-liquidity manipulation (`r/WallStreetBets`-style public retail front vs hidden inner-circle Discord/Telegram server with dated buy/sell quotas) and keyword-sanitized extremist propaganda.
   - Manosphere tiered-role high-control funnels and digital-to-physical leisure-venue spillover.
   - Northern Ireland vigilante "child predator hunter" Facebook false-accusation and immediate victim-blocking (evidentiary blindness, reporting dark patterns, urgent 90-day preservation holds, and NI statutory remedies).

## What Changes

- **Códeolas Catalog**: Add `packages/codeolas/catalog/platform_policies.yaml` tracking official policy, privacy, transparency, E2EE, and law-enforcement guideline pages across all 7 platforms.
- **Canonical Handbook & Tangents Guide**: Author `docs/PLATFORM-POLICIES-AND-RADICALISATION-CASE-STUDIES.md` as both the public reference guide and the deterministic offline baseline corpus.
- **Offline-First DLT Source**: Add `dlt_sources/platform_policies.py` (`platform_policy_documents` + `platform_disclosure_matrix`, `write_disposition="merge"`) and register `platform_official_policies` in `dlt_sources/common/cli.py`.
- **Typed Pydantic v2 Schemas & Extractors**: Add `MessagingPlatformSlug`, `PlatformPolicyCapabilityMatrix`, and `RadicalisationTangentAssessment` to `schemas_src/types.py` and `@structured_extractor` callables (`ExtractPlatformPolicyCapabilities`, `ExtractRadicalisationTangentDossier`) to `schemas_src/extractors/processing.py`.
- **CocoIndex 1.4 Flow**: Add R1–R4 + R6 conformant `cocoindex_flows/local/platform_policy_indexing.py` (`platform_policy_chunks`) and register in `cocoindex_flows/_shared/dlt_coverage.py`.
- **Open Case-Study Analytics Engine**: Add `meaisinfhoghlaim/nlp/radicalisation_case_studies.py` implementing deterministic paid-researcher analyses for all 4 hypothetical case-study tangents.
- **CIANCHOSAINT 7-Platform Controller Parity**: Expand `PLATFORM_CONTROLLERS` in `sruth/cianchosaint/meaisinfhoghlaim/investigator_workbench/platform_production_and_spo.py` to include `instagram`, `signal`, `whatsapp`, and `imessage` with E2EE content-impossibility warnings and cloud-backup / device-seizure guidance (zero cross-`sruth` imports, zero `@dlt.source` commercial URLs).
- **Interactive Marimo Workbench**: Add `notebooks/27_platform_policies_and_radicalisation_tangents.py`.

## Impact

- Affected specs: `platform-policies-and-radicalisation-case-studies`
- Zero mutations to `/Users/cianmacandeisigh/dev/leabharlann/` (read-only).
- Zero private identifiers or `./stedding/` leakage; all case studies are synthetic/anonymized (`"Subject A"`).
- Passes `uv run codeolas validate`, `scripts/lint_dlt_paths.py`, `schemas_src.cli lint`, `cocoindex_v1_conformance`, `sruth/cianchosaint/scripts/lint_license.py`, and `openspec validate --strict`.
