// BAML Schema: Gemini Deep Research Intelligence & Codebase Plan Extraction
//
// Canonical structured extraction for Google Docs (.docx / .pdf) exports from
// gemini.google.com Deep Research and Gemini Interactions API Markdown reports.
// Routes through `Primary` (automatically overridden to Tier-3 Local Unsloth
// Gemma 4 on :8888 via `build_baml_client_registry(source_path=...)` for files
// inside `stedding/`).

enum DeepResearchIntent {
  CODEBASE_IMPLEMENTATION_PLAN @description("Directly proposes pipelines, stacks, schemas, or code refactors to compile into a plan")
  EXTERNAL_CHALLENGE_BLUEPRINT @description("External co-creation challenge or R&D hardware/edge architecture blueprint (e.g. HMGCC)")
  OPERATIONAL_PLAYBOOK_AND_POLICY @description("Agency deployment playbook, statutory guardrails, or policy operating procedure")
  CORPUS_AND_CONTEXT_SYNTHESIS @description("Contextual political, legal, historical, or domain intelligence for RAG/graph memory without requiring code changes")
  HYBRID_CONTEXT_AND_ARCHITECTURE @description("Combines rich domain context with concrete repository pipeline upgrades")
}

enum DeepResearchComponentLayer {
  DLT_SOURCE
  BAML_SCHEMA
  COCOINDEX_FLOW
  DAGSTER_ASSET
  BONNEAGAR_STACK
  AGENT_ADK_OR_ANTIGRAVITY
  WEB_SURFACE
  POLICY_OR_CONTEXT_ONLY
}

class TemporalAnchor {
  label string @description("Short label of the dated milestone or policy event, e.g. 'GTA VI Console Launch'")
  iso_date_or_window string @description("ISO-8601 date (YYYY-MM-DD) or period (YYYY-MM) if present")
  significance string @description("Why this date matters for bi-temporal Graphiti tracking")
}

class StaleReferenceMapping {
  stale_term string @description("Retired repo term found in the report, e.g. 'opencode.json' or 'llama-swap'")
  canonical_replacement string @description("Current GEMINI.md canonical replacement")
}

class ProposedWorkItem {
  title string @description("Concise imperative title of the proposed work item")
  requires_code_change bool @description("True if this requires repository code/IaC changes; false for pure context/policy notes")
  component_layer DeepResearchComponentLayer
  target_paths string[] @description("Canonical repository paths affected (e.g. 'dlt_sources/official_media/')")
  open_source_packages string[] @description("Key open-source packages or stacks leveraged")
  rationale string @description("One-sentence engineering or operational rationale")
}

class KnowledgeGraphTriple {
  subject string
  predicate string
  object string
}

class DeepResearchIntelligence {
  title string @description("Canonical report title")
  executive_summary string @description("2-4 sentence synthesis of the report")
  research_intent DeepResearchIntent
  primary_quadrant string @description("Primary quadrant or sruth/* vertical (e.g. 'cianfhoghlaim', 'bonneagar', 'sruth/cianchosaint', 'sruth/tuatha')")
  target_verticals string[] @description("All relevant quadrants or sruth/* verticals")
  assigned_teams string[] @description("Relevant team tags (data_engineering, infra_devops, policing_defence_osint, curriculum_pedagogy, etc.)")
  jurisdictions string[] @description("ISO / British Isles jurisdiction codes (IE, NI, SC, WL, EN, GB, EU)")
  taxonomy_tags string[] @description("5-12 normalized topic tags")
  report_as_of_date string? @description("ISO-8601 date the report was authored or anchored to, if discernible")
  temporal_anchors TemporalAnchor[]
  stale_references StaleReferenceMapping[]
  proposed_work_items ProposedWorkItem[]
  graph_triples KnowledgeGraphTriple[]
  confidence float @description("Extraction confidence 0.0-1.0")
}

function ExtractDeepResearchIntelligence(
  markdown_text: string,
  file_name: string,
  citation_summary: string
) -> DeepResearchIntelligence {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are the Deep Research Intelligence Extractor for the Cianfhoghlaim monorepo.
    Analyse the normalized Gemini Deep Research report below and populate every field of
    `DeepResearchIntelligence`.

    Guidelines:
    - Distinguish actionable engineering plans (`CODEBASE_IMPLEMENTATION_PLAN`, `HYBRID_CONTEXT_AND_ARCHITECTURE`,
      `EXTERNAL_CHALLENGE_BLUEPRINT`) from pure contextual intelligence (`CORPUS_AND_CONTEXT_SYNTHESIS`).
    - Flag any retired repository concepts (`opencode.json`, `llama-swap`, `ollama`, `op://`, `oideachais-web`)
      in `stale_references` with their modern Cianfhoghlaim replacements (Antigravity `agy`/Paseo, Unsloth Studio
      Gemma 4 `:8888`, `infisical://dev-baile/...`, `web/apps/cianfhoghlaim-nua/`).
    - Capture dated external milestones in `temporal_anchors` for Graphiti bi-temporal memory.
    - Keep `sruth/*` isolation strictly intact when listing `target_paths`.

    {{ ctx.output_format }}

    file_name: {{ file_name }}
    citation_summary: {{ citation_summary }}

    --- REPORT MARKDOWN ---
    {{ markdown_text }}
  "#
}
