// Shared Knowledge-Graph Entity & Relationship Extractor (`baml_src/processing/_shared/entity_graph.baml`)
// Consumed by `agents/meaisinfhoghlaim/media_intel/cognee_linker.py` (`b.ExtractEntities`)
// and Cognee asset knowledge-graph enrichment pipelines.

class CogneeEntity {
  entity_id string @description("Deterministic or slugified entity identifier")
  name string @description("Canonical entity name preserving Irish/Celtic diacritics")
  type string @description("Entity category, e.g. 'PERSON', 'CONCEPT', 'PLACE', 'THEOREM', 'INSTITUTION', 'WORK'")
  description string @description("Concise grounded description of the entity in context")
  subject string @description("Curriculum or domain subject slug")
  language string @description("ISO 639-1/3 language code, e.g. 'en', 'ga', 'cy', 'gd'")
}

class CogneeEntityRelationship {
  source_name string @description("Source entity name")
  target_name string @description("Target entity name")
  relation_type string @description("Predicate edge label, e.g. 'PREREQUISITE_OF', 'AUTHORED_BY', 'DEMONSTRATES', 'LOCATED_IN'")
  rationale string @description("Grounded evidence sentence from the briefing explaining the edge")
  confidence float @description("Confidence score in [0.0, 1.0]")
}

class CogneeEntityGraph {
  entities CogneeEntity[] @description("Extracted grounded entities")
  relationships CogneeEntityRelationship[] @description("Directed knowledge-graph relationships between extracted entities")
}

function ExtractEntities(
  briefing_headline: string,
  briefing_sections: string[],
  subject: string,
  language: string
) -> CogneeEntityGraph {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are a Cognee knowledge-graph entity and relationship extractor for the Cianfhoghlaim educational lakehouse.
    Extract all salient academic, historical, scientific, literary, or conceptual entities and directed relationships from the briefing below for subject `{{ subject }}` (language: `{{ language }}`).

    Briefing headline: {{ briefing_headline }}
    Briefing sections:
    {{ briefing_sections }}

    Rules:
    - Ground every entity and relationship strictly in the provided headline and sections.
    - Preserve exact Irish/Celtic orthography and diacritics (`áéíóú`, `àèìòù`, `âêîôûŵŷ`).

    {{ ctx.output_format }}
  "#
}
