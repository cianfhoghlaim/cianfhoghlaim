// Isle of Man (DESC & Bunscoill Ghaelgagh Manx-medium) canonical SubjectSpec extractor
// Consumed by `orchestration/defs/2_materials/_base/jurisdiction_baml_extractor.py`
// and `isle_of_man_education/isle_of_man_assets.py`.

class ManxOverlay {
  title_gv string @description("Official Gaelg (Manx Gaelic / Bunscoill Ghaelgagh) subject title")
  terminology_gv string[] @description("Key Gaelg curriculum vocabulary and Manx cultural competencies")
}

class IMSubjectSpec {
  subject_slug string @description("Canonical subject slug, e.g. 'mathematics', 'manx_gaelic', 'computer_science'")
  stage string @description("Qualification stage, e.g. 'GCSE', 'IGCSE', 'A_LEVEL', 'DESC_ESSENTIALS'")
  display_name string @description("Official English display title")
  display_name_ga string? @description("Optional Irish cross-reference title")
  display_name_local string? @description("Official Gaelg (Manx Gaelic) display title")
  award_descriptor string @description("Isle of Man DESC / Cambridge IGCSE / WJEC / AQA award descriptor")
  descriptor_vocabulary string[] @description("Grade descriptor and Isle of Man Essentials for Learning vocabulary")
  key_competencies string[] @description("6Rs / Isle of Man DESC key competencies and assessment objectives")
  strands string[] @description("Curriculum strands and unit modules")
  learning_outcomes string[] @description("Extracted learning outcomes and syllabus objectives")
  manx_overlay ManxOverlay? @description("Gaelg (Bunscoill Ghaelgagh) vernacular overlay when present")
  language string @description("Language code ('en' or 'gv')")
  year int @description("Specification publication year")
  page int @description("Total page count or primary specification page")
  source_url string @description("Canonical gov.im / DESC source URL")
}

function ExtractIsleOfManSubjectSpec(
  pdf_text: string,
  subject_slug: string,
  stage: string,
  source_url: string
) -> IMSubjectSpec {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert Isle of Man Department of Education, Sport and Culture (DESC) curriculum analyst.
    Extract a structured `IMSubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the official specification PDF text below.

    Source URL: {{ source_url }}

    Capture:
    - Exact `display_name`, Gaelg `display_name_local` (when Manx Gaelic content is present), `award_descriptor`, and `year`
    - `descriptor_vocabulary`, `key_competencies`, `strands`, `learning_outcomes`, and `manx_overlay` if Bunscoill Ghaelgagh / Gaelg terminology appears.

    {{ ctx.output_format }}

    PDF TEXT:
    {{ pdf_text }}
  "#
}
