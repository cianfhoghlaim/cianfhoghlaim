# Mirror: cianchosaint ADK + Gemini Deep Research Control Plane

## Purpose

Per the parent openspec change
`2026-09-06-adk-gemini-deep-research-control-plane-v1` (reconciled Dec 2026
with the 3-tier Gemini 4 chain and monorepo `sruth/cianchosaint/` layout),
the `sruth/cianchosaint/` vertical inherits the parent's
`adk-deep-research-control-plane` capability via a thin per-vertical adapter.
The capability lets an ADK agent invoke the current 3-tier model chain
(`gemini-4-carbon-aistudio` / `gemini-4-neon-aistudio` /
`gemini-4-hydrogen-aistudio` → Vertex AI → local Unsloth Studio Gemma 4 on
`:8888`) for multi-source **Zone A (`PUBLIC`)** research runs that fan out
across public British Isles sources and return a single synthesised report
with citations.

Per the `BUSL-1.1-v2-cianchosaint` licence (`sruth/cianchosaint/LICENSE.md`),
the `gemini_deep_research` tool is **OPT-IN** and **Zone A (`PUBLIC`) only**:

- Each invocation MUST be logged to the `gemini_deep_research_audit`
  Cognee dataset with the warrant-to-enforce token.
- The default is **OFF**; operators MUST explicitly enable the
  tool before any ADK agent can call it.
- Workloads under `ClearanceScope.INTERNAL` or `ClearanceScope.RESTRICTED`
  (including anything touching `stedding/chosaint_vault/`) are strictly
  zero-cloud-egress and MUST execute exclusively on local Tier-3 Unsloth
  Studio Gemma 4 (`:8888`), regardless of the opt-in flag.
- When OFF, ADK agents fall back to Firecrawl MCP (`firecrawl_mcp.research()`)
  with `USE_LOCAL_SCRAPES=true` offline fixture support.

This spec defines the cianchosaint-side guard rails on top of the
parent capability: opt-in flag, audit log, zero-cloud-egress RBAC, and the
fallback chain that preserves the licence posture when the opt-in flag is OFF.

## Requirements

### Requirement: Opt-in flag for Gemini Deep Research tool
The `sruth/cianchosaint/agents/cianchosaint/` persona root agents (governed by
`sruth/cianchosaint/agents/cianchosaint/security.py`, replacing legacy
`agents/adk/cian_root_agent.py`) SHALL register the `gemini_deep_research`
`FunctionTool` only when `config.gemini_deep_research_opted_in is True` AND
active clearance is `ClearanceScope.PUBLIC`. When `False`, the tool MUST be
omitted from the agent's `tools=` list and a warning MUST be logged via
structlog.

#### Scenario: Opt-in OFF
- **WHEN** `config.gemini_deep_research_opted_in = False`
- **THEN** the `gemini_deep_research` FunctionTool MUST NOT appear in any ADK agent's `tools=` list
- **AND** a structlog warning MUST be emitted: `"gemini_deep_research_opted_out"`

#### Scenario: Opt-in ON (Zone A PUBLIC only)
- **WHEN** `config.gemini_deep_research_opted_in = True` AND the user provides a warrant-to-enforce token AND `ClearanceScope.PUBLIC` is active
- **THEN** the `gemini_deep_research` FunctionTool MUST be registered
- **AND** every invocation MUST log to the `gemini_deep_research_audit` Cognee dataset

#### Scenario: Zone B zero-cloud-egress override
- **WHEN** `ClearanceScope.INTERNAL` or `ClearanceScope.RESTRICTED` is active
- **THEN** cloud Gemini Deep Research MUST be blocked with `ClearanceViolationError`
- **AND** execution MUST remain on local Tier-3 Unsloth Studio Gemma 4 (`:8888`)

### Requirement: Audit log to Cognee
Every invocation of the `gemini_deep_research` tool MUST emit a
Cognee dataset row with: `agent_name`, `query`, `warrant_token`,
`invoked_at`, `model`, `urls_visited`, `citations_count`.

#### Scenario: Audit row creation
- **WHEN** a `gemini_deep_research` invocation completes (success OR error)
- **THEN** a row MUST be added to `cognee.datasets["gemini_deep_research_audit"]`
- **AND** MUST include the `warrant_token` that authorised the invocation

### Requirement: Fallback to Firecrawl MCP (+ offline cache)
When `gemini_deep_research` is opted out, ADK research agents MUST
fall back to the existing `firecrawl_mcp.research()` chain (with
`USE_LOCAL_SCRAPES=true` offline fixtures and zero-egress Crawl4AI/local
fallback where configured). No cloud Deep Research backend is added when
opt-in is OFF.

#### Scenario: Fallback resolution
- **WHEN** the `research_agent` invokes the `RESEARCH` capability
- **THEN** the agent MUST use the existing `BACKEND_PRIORITY` resolution
- **AND** MUST NOT attempt to instantiate the Gemini Deep Research backend
