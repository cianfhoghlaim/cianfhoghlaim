// England (DfE / Ofqual / AQA / OCR / Pearson Edexcel) canonical SubjectSpec extractor
// Consumed by `orchestration/defs/2_materials/_base/jurisdiction_baml_extractor.py`
// and `england_education/england_assets.py`.

class ENSubjectSpec {
  subject_slug string @description("Canonical subject slug, e.g. 'mathematics', 'chemistry', 'computer_science'")
  stage string @description("Education stage, e.g. 'GCSE', 'A_LEVEL', 'KS3', 'KS2'")
  display_name string @description("Official English subject display title")
  display_name_ga string? @description("Optional Irish cross-reference title")
  display_name_local string? @description("Local awarding-body display title")
  award_descriptor string @description("Qualification award descriptor, e.g. 'GCSE (9-1)' or 'GCE A-Level (A*-E)'")
  descriptor_vocabulary string[] @description("Grade/band descriptor terms")
  key_competencies string[] @description("Core subject skills and assessment objectives (AO1-AO4)")
  strands string[] @description("Top-level specification strands or topic areas")
  learning_outcomes string[] @description("Extracted learning outcomes and specification statements")
  language string @description("ISO 639-1 language code ('en')")
  year int @description("Specification publication or first-teaching year")
  page int @description("Total page count or primary specification start page")
  source_url string @description("Canonical awarding-body or GOV.UK source URL")
}

function ExtractEnglandSubjectSpec(
  pdf_text: string,
  subject_slug: string,
  stage: string,
  source_url: string
) -> ENSubjectSpec {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert UK/England curriculum specification analyst (DfE, Ofqual, AQA, OCR, Pearson Edexcel).
    Extract a structured `ENSubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the official specification PDF text below.

    Source URL: {{ source_url }}

    Capture:
    - Exact qualification `display_name`, `award_descriptor` (e.g. GCSE 9-1 or A-Level A*-E), and `year`
    - Official `descriptor_vocabulary`, `key_competencies` (Assessment Objectives AO1..AOn), `strands`, and `learning_outcomes`
    - Only facts grounded directly in the specification text.

    {{ ctx.output_format }}

    PDF TEXT:
    {{ pdf_text }}
  "#
}
