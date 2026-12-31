# Pydantic v2 Schemas — 4 for the Politics Pipeline

**Location (after Phase A6):** `schemas_src/cianchosaint/political_parties/`

---

## 1. PoliticalParty

The core schema for ingesting the 98 Gemini Deep Research politics files.

```python
class PoliticalParty {
    party_id string
    party_name_english string
    party_name_irish string?
    party_name_welsh string?
    party_name_scots_gaelic string?
    jurisdiction string  // "uk_england" | "uk_scotland" | "uk_wales" | "uk_ni" | "ie_roi" | "bi_wide"
    party_ideology string  // "conservative" | "labour" | "liberal_democrat" | "green" | "reform_uk" | "sinn_fein" | "dup" | "uup" | "sdlp" | "alliance" | "plaid_cymru" | "snp" | "fine_gael" | "fianna_fail" | "sinn_fein_roi" | "other"
    party_ideology_subtype string?  // "centre_right" | "centre_left" | "left" | "right" | "social_democrat" | "conservative" | "nationalist" | "unionist" | "republican" | "libertarian"
    founded_date_iso string?
    current_leader string?
    leader_since_date_iso string?
    parent_party_id string?  // links to a parent party if merged/split
    international_affiliations string[]  // ["EPP", "S&D", "ALDE", "ECR", ...]
    seats_in_parliament int?  // most recent count
    vote_share_pct float?  // most recent election
    manifesto_url string?
    official_website string?
    source_url string
    source_path string
    confidence_score float
}
```

## 2. PoliticalEvent

```python
class PoliticalEvent {
    event_id string
    event_type string  // "election" | "conference" | "protest" | "boycott" | "hunger_strike" | "treaty_negotiation" | "legislative_vote" | "court_ruling" | "press_conference" | "memorial" | "parade" | "debate"
    event_name_english string
    event_name_irish string?
    event_date_iso string
    event_end_date_iso string?
    event_location string
    event_jurisdiction string  // "uk_england" | "uk_scotland" | "uk_wales" | "uk_ni" | "ie_roi" | "bi_wide"
    event_significance string  // "routine" | "significant" | "major_political_event" | "historic" | "constitutional_crisis" | "violence_related"
    participants_party_ids string[]  // links to PoliticalParty
    participants_person_ids string[]  // links to PoliticalFigure
    casualties int?  // for protests / violence
    outcomes string?  // what was decided
    source_url string
    source_path string
    confidence_score float
}
```

## 3. PoliticalFigure

```python
class PoliticalFigure {
    figure_id string
    figure_name_english string
    figure_name_irish string?
    figure_name_welsh string?
    figure_name_scots_gaelic string?
    figure_role_english string
    figure_role_irish string?
    figure_role_welsh string?
    figure_role_scots_gaelic string?
    party_id string  // links to PoliticalParty (most recent)
    previous_party_ids string[]  // party switches
    jurisdiction string  // current
    biography_summary string
    birth_date_iso string?
    death_date_iso string?
    constituency string?
    elected_dates string[]  // ["2016-05-05", "2017-06-03", ...]
    notable_achievements string[]
    notable_controversies string[]
    source_url string
    source_path string
    confidence_score float
}
```

## 4. PolicyDocument

```python
class PolicyDocument {
    document_id string
    document_type string  // "manifesto" | "white_paper" | "green_paper" | "manifesto_chapter" | "policy_brief" | "parliamentary_question" | "hansard_extract" | "dail_extract" | "westminster_extract"
    document_title string
    document_date_iso string
    document_jurisdiction string
    issuing_party_id string?  // links to PoliticalParty
    issuing_person_id string?  // links to PoliticalFigure
    policy_topics string[]  // ["brexit", "northern_ireland_protocol", "healthcare", "education", "climate", ...]
    content_summary string
    word_count int?
    source_url string
    source_path string
    confidence_score float
}
```

## The bilingual approach (ciancheiltis pattern)

The Pydantic v2 + HF Transformers extraction functions are bilingual (EN + GA + CY + GD per jurisdiction), per the ciancheiltis pattern:
- `ExtractPoliticalPartyBilingual(input_en, input_ga, input_cy, input_gd)` → `PoliticalParty`
- `ExtractPoliticalEventBilingual(...)` → `PoliticalEvent`
- `ExtractPoliticalFigureBilingual(...)` → `PoliticalFigure`
- `ExtractPolicyDocumentBilingual(...)` → `PolicyDocument`

## The Irish medical terminology (cross-references to ciancheiltis)

Pull political terminology in Irish + Welsh + Scots Gaelic from:
- `sruth/oideachais/samplaí/gaeilge/teanglann.ie/` (Irish)
- `sruth/oideachais/samplaí/welsh/` (Welsh)
- `sruth/oideachais/samplaí/sga/` (Scots Gaelic)

## The reuses from existing cianchosaint

The cianchosaint sister has:
- `schemas_src/cianchosaint/political_parties/` (the Pydantic v2 schemas (`schemas_src/`) — the source of these)
- `dlt_sources/cianchosaint/political_parties/` (the DLT sources)

This politics pipeline extends cianchosaint's work to include the 98 Gemini Deep Research politics files.

## The reuses from the medical pipeline

The medical pipeline (per `../../2026-medical-sodium-valproate-case-study/structured-schemas.md`) has 3 Pydantic v2 schemas (`schemas_src/`) (SodiumValproateDocument + MedicalCannabisAccessRightsCase + FOIDataRequest). Some of those entities (Person, Organization, Event) overlap with the politics entities. The graft database joins them.

## The 5 Pydantic v2 + HF Transformers functions (extractors)

```python
function ExtractPoliticalParty(input: string) -> PoliticalParty {
    client "openai/gpt-4o-mini"
    prompt #"
    Extract a PoliticalParty from the following Gemini Deep Research
    politics document. Identify the party name, ideology, jurisdiction,
    and any international affiliations.
    
    {{ input }}
    
    {{ ctx.output_format }}
    "#
}

function ExtractPoliticalEvent(input: string) -> PoliticalEvent {
    client "openai/gpt-4o-mini"
    prompt #"
    Extract a PoliticalEvent from the following Gemini Deep Research
    politics document. Identify the event type, date, location, and
    participants.
    
    {{ input }}
    
    {{ ctx.output_format }}
    "#
}

function ExtractPoliticalFigure(input: string) -> PoliticalFigure {
    client "openai/gpt-4o-mini"
    prompt #"
    Extract a PoliticalFigure from the following Gemini Deep Research
    politics document. Identify the figure's name, role, party, and
    jurisdiction.
    
    {{ input }}
    
    {{ ctx.output_format }}
    "#
}

function ExtractPolicyDocument(input: string) -> PolicyDocument {
    client "openai/gpt-4o-mini"
    prompt #"
    Extract a PolicyDocument from the following Gemini Deep Research
    politics document. Identify the document type, jurisdiction, and
    policy topics.
    
    {{ input }}
    
    {{ ctx.output_format }}
    "#
}
```

## The pattern (adapted from ciandlithe SU ADK agents + medical pipeline)

The politics pipeline uses the EXACT same pattern:
1. **Pure-Python tool** — the deterministic politics rules
2. **Pydantic v2 + HF Transformers FunctionTool** — wraps the tool
3. **LLM agent** — uses the tool + synthesizes the response
4. **Marimo notebook** — demonstrates the use case
5. **Smoke test** — verifies everything works

The 5 pure-Python tools in the politics pipeline:
- `classify_ideology.py` — wraps the Pydantic v2 + HF Transformers function + applies the 4-quadrant political compass
- `join_parties_to_events.py` — pure-Python join (party_id ↔ event_id)
- `build_person_timeline.py` — chronological ordering of figure biographies
- `extract_manifesto_topics.py` — NER on the manifesto PDF
- `correlate_jurisdictions.py` — joins NI / Scotland / Wales / England / ROI

## The graft database (FalkorDB) — the unified view

The graft database at `falkordb:6379` (per `file_graph.py` defaults) will host:
- **Node types:** Person, Party, Event, PolicyDocument, Organization
- **Edge types:** MEMBER_OF, LEADS, OPPOSES, GOVERNED_BY, CITES, REFERENCES, MENTIONS
- **Cross-pipeline joins:** The politics graft joins to:
  - The medical graft (per `../../2026-medical-sodium-valproate-case-study/brain-injury-context.md`)
  - The educational MMO graft (per `../../2026-09-13-cross-repo-reintegration/sub-projects/SU-adk-agents.md`)

## See also

- `openspec-change.md` — the openspec change
- `../../2026-medical-sodium-valproate-case-study/structured-schemas.md` — the medical Pydantic v2 schemas (`schemas_src/`) (similar pattern)
- `../../2026-09-13-cross-repo-reintegration/sister-repos/01-cianchosaint-pushed.md` — cianchosaint details
- `../../2026-09-13-cross-repo-reintegration/openspec/12-pending-changes.md` — the active umbrellas
