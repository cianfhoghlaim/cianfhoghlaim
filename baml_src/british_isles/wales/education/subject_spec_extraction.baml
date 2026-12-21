// Wales (Curriculum for Wales / WJEC CBAC) canonical SubjectSpec extractor
// Consumed by `orchestration/defs/2_materials/_base/jurisdiction_baml_extractor.py`
// and `wales_education/wales_assets.py`.

class WelshOverlay {
  title_cy string @description("Official Cymraeg (Welsh-medium) qualification title")
  what_matters_statements_cy string[] @description("Cymraeg 'Statements of What Matters' (Datganiadau o'r Hyn sy'n Bwysig)")
  terminology_cy string[] @description("Key bilingual Cymraeg curriculum terms preserved with exact diacritics (â, ê, î, ô, û, ŵ, ŷ)")
}

class WLSubjectSpec {
  subject_slug string @description("Canonical subject slug, e.g. 'mathematics', 'welsh_language', 'chemistry'")
  stage string @description("Qualification stage, e.g. 'GCSE', 'A_LEVEL', 'CFW_PROGRESSION_STEP_4'")
  display_name string @description("Official English display title")
  display_name_ga string? @description("Optional Irish cross-reference title")
  display_name_local string? @description("Official Cymraeg (Welsh) display title")
  award_descriptor string @description("WJEC / Qualifications Wales award descriptor")
  descriptor_vocabulary string[] @description("Assessment band and progression step descriptors")
  key_competencies string[] @description("Four Purposes & cross-curricular responsibilities (literacy, numeracy, DCF)")
  strands string[] @description("Areas of Learning and Experience (AoLE) or WJEC unit strands")
  learning_outcomes string[] @description("Extracted learning outcomes and progression statements")
  welsh_overlay WelshOverlay? @description("Cymraeg Welsh-medium overlay when present")
  language string @description("ISO 639-1 language code ('en' or 'cy')")
  year int @description("Specification publication or first-teaching year")
  page int @description("Total page count or primary specification page")
  source_url string @description("Canonical Hwb / WJEC CBAC source URL")
}

function ExtractWalesSubjectSpec(
  pdf_text: string,
  subject_slug: string,
  stage: string,
  source_url: string
) -> WLSubjectSpec {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert Wales curriculum analyst (Curriculum for Wales / Hwb / WJEC CBAC / Qualifications Wales).
    Extract a structured `WLSubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the official specification PDF text below.

    Source URL: {{ source_url }}

    Capture:
    - Exact `display_name`, Cymraeg `display_name_local` (preserving Welsh circumflexes âêîôûŵŷ), `award_descriptor`, and `year`
    - `descriptor_vocabulary`, `key_competencies` (Four Purposes / Assessment Objectives), `strands`, `learning_outcomes`, and `welsh_overlay` if Cymraeg terminology is present.

    {{ ctx.output_format }}

    PDF TEXT:
    {{ pdf_text }}
  "#
}
