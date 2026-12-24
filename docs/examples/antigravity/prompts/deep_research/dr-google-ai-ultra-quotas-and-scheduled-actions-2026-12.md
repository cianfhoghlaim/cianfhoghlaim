---
prompt_id: dr-google-ai-ultra-quotas-and-scheduled-actions-2026-12
title: "Google AI Ultra Deep Research Quotas, Scheduled Actions & API Parity"
gap_kind: KNOWLEDGE_GAP
target_surface: docs/ANTIGRAVITY-AND-ECOSYSTEM.md
egress_classification: PUBLIC_REPO_ONLY
prompt_sha256: e8ff32f6fd64230044a7291394b883897365417900b6b5dd6a171f80d326d660
confidence: 0.92
source_citations:
  - docs/ANTIGRAVITY-AND-ECOSYSTEM.md
  - packages/model-registry/src/cianfhoghlaim/model_registry/google_ai_primitives.py:72-180
domain_allowlist:
  - domain: support.google.com
    authority_tier: official_docs
  - domain: ai.google.dev
    authority_tier: official_docs
  - domain: gemini.google.com
    authority_tier: official_docs
  - domain: blog.google
    authority_tier: primary_source
---

# Google AI Ultra Deep Research Quotas, Scheduled Actions & API Parity

## Key Questions

1. What are the current exact daily/monthly Deep Research run quotas, reset windows, and file upload caps on Google AI Pro vs Google AI Ultra?
2. Are Scheduled Actions enabled on gemini.google.com for Deep Research prompts, and what are the documented limits and supported export destinations?
3. What are the documented Terms of Service boundaries around automated browser access vs official Gemini API / Interactions API usage?
4. How does the Interactions API `deep-research-preview-04-2026` agent compare to web UI Deep Research in cost, latency, citation density, Workspace grounding, and Audio Overview export?

## Prompt

Produce a primary-source technical report comparing **gemini.google.com Deep Research** (Google AI Pro & Google AI Ultra) against the programmatic **Gemini Interactions API** (`deep-research-preview-04-2026`).

Context: Our engineering repository (`docs/ANTIGRAVITY-AND-ECOSYSTEM.md`) currently records qualitative notes ("highest caps") rather than concrete numerical quotas, reset windows, or Scheduled Actions capabilities.

Deliver the report with these exact sections:
1. **Quota & Upload Caps Comparison Table** (Free / Google AI Pro / Google AI Ultra / Gemini API Interactions): daily/monthly Deep Research runs, reset window, max uploaded files/size, context window, export formats (Google Docs, Markdown, PDF, Audio Overview).
2. **Scheduled Actions on `gemini.google.com`**: availability by plan/region, max active schedules, whether Deep Research can be scheduled natively, and export behavior.
3. **Terms of Service & Automation Boundaries**: official Google policy on human-assisted vs unattended browser automation on `gemini.google.com`, and when workloads must route to the Gemini API / Vertex AI.
4. **Interactions API Parity & Cost Model**: pricing per run/token, background polling limits, `previous_interaction_id` TTL, Workspace (Drive/Docs/Gmail) grounding gaps vs web UI.
5. **Recommended Update Checklist** for `docs/ANTIGRAVITY-AND-ECOSYSTEM.md` with exact source URLs and verification dates.

## Output Rubric

- (0.35) **Official quota numbers with exact source URLs** — Each numeric cap cites support.google.com or ai.google.dev.
- (0.35) **Web UI vs Interactions API parity table** — Covers grounding, scheduling, export formats, pricing, and limits.
- (0.30) **Explicit ToS / automation compliance section** — Distinguishes permitted API automation from restricted web UI scraping.
