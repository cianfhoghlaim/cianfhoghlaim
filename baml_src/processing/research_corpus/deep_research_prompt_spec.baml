// BAML Schema: Infrastructure-as-Code Deep Research Prompt Specification
//
// Generates structured, egress-gated Deep Research prompts from public
// repository analysis (CocoIndex hybrid search / ccc / Códeolas diffs).
// Routes through `Primary`; callers MUST run `is_zone_b_private()` from
// `cianfhoghlaim.model_registry.offline_registry` on every cited path before
// calling `GenerateDeepResearchPrompt(...)` and reject any output where
// `egress_classification != PUBLIC_REPO_ONLY` or `excluded_markers_found` is
// non-empty.

enum PromptGapKind {
  VERSION_DRIFT @description("Upstream package, model ID, or API version mismatch between docs/skills and code")
  KNOWLEDGE_GAP @description("Missing authoritative specification, quota, or architecture reference")
  STALE_DOC_OR_PATH @description("Broken/retired file path or superseded framework name referenced in docs or specs")
  TODO_OR_DEBT @description("Unresolved engineering TODO or repeated workaround warranting external research")
  ARCHITECTURE_DECISION @description("Open design trade-off requiring primary-source comparison")
}

enum EgressClassification {
  PUBLIC_REPO_ONLY @description("Safe for external gemini.google.com or Interactions API Deep Research; zero Zone-B markers/paths")
  ZONE_B_BLOCKED @description("References stedding/dlithe_vault/chosaint_vault/identity or private data; MUST NOT egress")
}

class DomainAllowlistRule {
  domain string @description("Authoritative hostname, e.g. cocoindex.io, boundaryml.com, ai.google.dev")
  authority_tier string @description("official_docs | primary_source | peer_reviewed | repo_upstream")
}

class OutputRubricCriterion {
  criterion string @description("Specific verifiable quality requirement for the returned Deep Research report")
  weight float @description("Relative weight; criteria weights should sum to ~1.0")
  verification_hint string @description("Concrete check to confirm the report satisfied this criterion")
}

class DeepResearchPromptSpec {
  prompt_id string @description("Stable kebab-case slug, e.g. dr-cocoindex-1-4-drift-2026-12")
  title string @description("Concise report title")
  gap_kind PromptGapKind
  target_surface string @description("Canonical repo path or subsystem, e.g. cocoindex_flows/local/")
  egress_classification EgressClassification
  source_citations string[] @description("Exact public repo file:line anchors from CocoIndex or ccc")
  excluded_markers_found string[] @description("Any Zone-B markers detected (stedding, dlithe_vault, chosaint_vault, identity); MUST be empty for PUBLIC_REPO_ONLY")
  domain_allowlist DomainAllowlistRule[]
  key_questions string[] @description("3-7 focused questions the Deep Research agent must answer with citations")
  output_rubric OutputRubricCriterion[]
  prompt_markdown string @description("Self-contained Markdown prompt ready for gemini.google.com Deep Research or Interactions API")
  confidence float @description("Generator confidence 0.0-1.0")
}

function GenerateDeepResearchPrompt(
  gap_evidence_markdown: string,
  target_surface: string,
  stale_refs_hint: string
) -> DeepResearchPromptSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are the Deep Research Prompt Architect for the Cianfhoghlaim monorepo.
    Given public repository gap evidence below, emit a structured `DeepResearchPromptSpec`
    that maximizes research depth, primary-source grounding, and downstream extraction
    quality for `ExtractDeepResearchIntelligence`.

    Safety & Egress Rules (non-negotiable):
    - If `gap_evidence_markdown` or `target_surface` references any Zone-B / private marker
      (`stedding`, `dlithe_vault`, `chosaint_vault`, `identity`), list each matched marker in
      `excluded_markers_found` and set `egress_classification` to `ZONE_B_BLOCKED`.
    - Otherwise set `egress_classification` to `PUBLIC_REPO_ONLY` and leave
      `excluded_markers_found` empty.
    - Prefer official documentation, specs, and upstream repositories in `domain_allowlist`.
    - Never include secrets, API keys, tokens, or personal/case data in `prompt_markdown`.
    - Make `prompt_markdown` self-contained: state the exact version/context, numbered research
      questions, required citation format, and explicit output sections (summary table,
      breaking changes / drift, concrete recommended actions).

    {{ ctx.output_format }}

    target_surface: {{ target_surface }}
    stale_refs_hint: {{ stale_refs_hint }}

    --- GAP EVIDENCE ---
    {{ gap_evidence_markdown }}
  "#
}

test public_cocoindex_drift_prompt {
  functions [GenerateDeepResearchPrompt]
  args {
    gap_evidence_markdown #"
      - cocoindex_flows/_shared/_lifespan.py:139 defaults to google/embeddinggemma-2 (768-d)
      - .agents/skills/ccc/SKILL.md still cites BAAI/bge-m3 (1024-d) as primary v1 embedder
      - cocoindex_flows/local/codebase_indexing.py is the live path; skills still cite cocoindex_flows/infrastructure/
    "#
    target_surface "cocoindex_flows/local/"
    stale_refs_hint "cocoindex_flows/infrastructure/, BAAI/bge-m3"
  }
  @@assert(egress_public, {{ this.egress_classification == "PUBLIC_REPO_ONLY" }})
  @@assert(no_zone_b_markers, {{ this.excluded_markers_found|length == 0 }})
}
