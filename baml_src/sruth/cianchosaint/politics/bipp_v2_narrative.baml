// BAML extraction schema for the BIOD v1 narrative deep-dive.
//
// Routes through the canonical 3-tier client chain (`Primary`: Google AI Ultra ->
// Vertex AI -> Unsloth Studio Gemma 4) declared in `baml_src/clients.baml`.

class NarrativeContext {
  subject_name string @description("Public-official or entity name under review")
  narrative_summary string @description("2-3 sentence objective synthesis grounded in the dossier")
  opening_question string @description("Primary analytical question framing the inquiry")
  constraints string[] @description("Durable operational or statutory constraints")
  closed_topics string[] @description("Out-of-scope or policy-excluded topics not persisted")
}

function ExtractNarrativeContext(input: string) -> NarrativeContext {
  client Primary
  // resolver: langfuse
  // resolver_args: { prompt_name "extract_narrative_context" }
  prompt #"
    {{ _.role("user") }}
    You are the canonical BIOD v1 public-sector narrative analyst.
    Given the input dossier text, extract a `NarrativeContext` record with:
    - subject_name: the public official or entity under review
    - narrative_summary: a 2-3 sentence neutral, fact-grounded synthesis
    - opening_question: the core research question framing the dossier
    - constraints: durable statutory/policy boundaries that apply
    - closed_topics: topics excluded by policy boundaries

    Be strictly conservative — only extract facts explicitly present in the input.

    {{ ctx.output_format }}

    Input dossier text:
    {{ input }}
  "#
}
