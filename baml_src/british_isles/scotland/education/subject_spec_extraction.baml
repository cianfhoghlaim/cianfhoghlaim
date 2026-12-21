// Scotland (Education Scotland CfE & SQA SCQF) canonical SubjectSpec extractor
// Consumed by `orchestration/defs/2_materials/_base/jurisdiction_baml_extractor.py`
// and `scotland_education/scotland_assets.py`.

class ScottishGaelicOverlay {
  title_gd string @description("Official Gàidhlig (Gaelic Medium Education / Foghlam tro Mheadhan na Gàidhlig) title")
  experiences_and_outcomes_gd string[] @description("Gàidhlig Experiences & Outcomes (E&Os) preserving grave accents (à, è, ì, ò, ù)")
  scots_terminology string[] @description("Scots language descriptors where applicable")
}

class SCSubjectSpec {
  subject_slug string @description("Canonical subject slug, e.g. 'mathematics', 'computing_science', 'gaidhlig'")
  stage string @description("SCQF / CfE stage, e.g. 'NATIONAL_5', 'HIGHER', 'ADVANCED_HIGHER', 'CFE_BGE'")
  display_name string @description("Official English display title")
  display_name_ga string? @description("Optional Irish cross-reference title")
  display_name_local string? @description("Official Gàidhlig or Scots display title")
  award_descriptor string @description("SQA / SCQF level and grading scale descriptor (e.g. 'SCQF Level 6 Higher A-D')")
  descriptor_vocabulary string[] @description("SQA grade band and coursework descriptor vocabulary")
  key_competencies string[] @description("CfE Four Capacities and SQA skills for learning, life, and work")
  strands string[] @description("Course units, areas of study, or CfE curriculum organizers")
  learning_outcomes string[] @description("Extracted SQA mandatory skills/knowledge or CfE Experiences & Outcomes")
  gaelic_overlay ScottishGaelicOverlay? @description("Gàidhlig / Scots vernacular overlay when present")
  language string @description("Language code ('en', 'gd', or 'sco')")
  year int @description("Specification publication or session year")
  page int @description("Total page count or primary specification page")
  source_url string @description("Canonical SQA or Education Scotland source URL")
}

function ExtractScotlandSubjectSpec(
  pdf_text: string,
  subject_slug: string,
  stage: string,
  source_url: string
) -> SCSubjectSpec {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert Scottish curriculum analyst (SQA National Qualifications & Education Scotland Curriculum for Excellence).
    Extract a structured `SCSubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the official specification PDF text below.

    Source URL: {{ source_url }}

    Capture:
    - Exact `display_name`, Gàidhlig/Scots `display_name_local` (preserving Gàidhlig grave accents àèìòù), `award_descriptor` (SCQF level), and `year`
    - `descriptor_vocabulary`, `key_competencies`, `strands`, `learning_outcomes`, and `gaelic_overlay` when Gàidhlig or Scots content is present.

    {{ ctx.output_format }}

    PDF TEXT:
    {{ pdf_text }}
  "#
}
