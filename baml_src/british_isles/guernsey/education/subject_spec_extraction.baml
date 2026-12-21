// Bailiwick of Guernsey (States of Guernsey Big Picture Curriculum & Guernésiais) canonical SubjectSpec extractor

class GGSubjectSpec {
  subject_slug string @description("Canonical subject slug, e.g. 'mathematics', 'guernesiais', 'chemistry'")
  stage string @description("Qualification stage, e.g. 'GCSE', 'A_LEVEL', 'IB_DIPLOMA', 'BAILIWICK_CURRICULUM'")
  display_name string @description("Official English display title")
  display_name_ga string? @description("Optional Irish cross-reference title")
  display_name_local string? @description("Guernésiais / French local title where applicable")
  award_descriptor string @description("Bailiwick of Guernsey / GCSE / A-Level / IB award descriptor")
  descriptor_vocabulary string[] @description("Assessment band and progression vocabulary")
  key_competencies string[] @description("Four Core Purposes of the Bailiwick of Guernsey Curriculum & AOs")
  strands string[] @description("Specification strands and unit topics")
  learning_outcomes string[] @description("Extracted learning outcomes")
  language string @description("Language code ('en', 'fr', or 'nrf')")
  year int @description("Specification publication year")
  page int @description("Total page count or primary specification page")
  source_url string @description("Canonical gov.gg source URL")
}

function ExtractGuernseySubjectSpec(
  pdf_text: string,
  subject_slug: string,
  stage: string,
  source_url: string
) -> GGSubjectSpec {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert Bailiwick of Guernsey curriculum analyst.
    Extract a structured `GGSubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the specification PDF text below.

    Source URL: {{ source_url }}

    Capture exact `display_name`, Guernésiais/French `display_name_local` if present, `award_descriptor`, `descriptor_vocabulary`, `key_competencies`, `strands`, and `learning_outcomes`.

    {{ ctx.output_format }}

    PDF TEXT:
    {{ pdf_text }}
  "#
}
