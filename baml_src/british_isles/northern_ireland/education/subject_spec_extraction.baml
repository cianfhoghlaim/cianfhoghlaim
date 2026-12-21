// Northern Ireland (CCEA GCSE / GCE & Irish-medium Gaeloideachas / Ulster-Scots) canonical SubjectSpec extractor
// Consumed by `orchestration/defs/2_materials/_base/jurisdiction_baml_extractor.py`
// and `northern_ireland_education/northern_ireland_assets.py`.

class GaeltachtOverlay {
  title_ga string @description("Official Irish-medium (Gaeloideachas / Gaelcholáiste) title preserving síneadh fadas (áéíóúÁÉÍÓÚ)")
  learning_outcomes_ga string[] @description("Irish-medium learning outcomes")
  ulster_scots_notes string[] @description("Ulster-Scots linguistic/cultural strand notes where applicable")
}

class NISubjectSpec {
  subject_slug string @description("Canonical subject slug, e.g. 'mathematics', 'digital_technology', 'irish'")
  stage string @description("CCEA stage, e.g. 'GCSE', 'AS_LEVEL', 'A_LEVEL', 'KS3'")
  display_name string @description("Official English display title")
  display_name_ga string? @description("Official Gaeilge display title for Irish-medium provision")
  display_name_local string? @description("Local CCEA / Ulster-Scots display title")
  award_descriptor string @description("CCEA qualification award descriptor (including GCSE C* grade scale or GCE A*-E)")
  descriptor_vocabulary string[] @description("CCEA grade band and controlled-assessment vocabulary")
  key_competencies string[] @description("Northern Ireland Cross-Curricular Skills & Thinking Skills and Personal Capabilities")
  strands string[] @description("CCEA unit modules and specification strands")
  learning_outcomes string[] @description("Extracted CCEA learning outcomes and assessment objectives")
  gaeltacht_overlay GaeltachtOverlay? @description("Irish-medium Gaeloideachas / Ulster-Scots overlay when present")
  language string @description("Language code ('en', 'ga', or 'uls')")
  year int @description("Specification publication or first-teaching year")
  page int @description("Total page count or primary specification page")
  source_url string @description("Canonical CCEA source URL")
}

function ExtractNorthernIrelandSubjectSpec(
  pdf_text: string,
  subject_slug: string,
  stage: string,
  source_url: string
) -> NISubjectSpec {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert Northern Ireland CCEA curriculum analyst (covering English-medium, Irish-medium Gaeloideachas, and Ulster-Scots heritage strands).
    Extract a structured `NISubjectSpec` for subject `{{ subject_slug }}` at stage `{{ stage }}` from the official CCEA specification PDF text below.

    Source URL: {{ source_url }}

    Capture:
    - Exact `display_name`, Irish `display_name_ga` (preserving síneadh fadas áéíóúÁÉÍÓÚ), `award_descriptor`, and `year`
    - `descriptor_vocabulary`, `key_competencies`, `strands`, `learning_outcomes`, and `gaeltacht_overlay` when Irish-medium or Ulster-Scots content is present.

    {{ ctx.output_format }}

    PDF TEXT:
    {{ pdf_text }}
  "#
}
