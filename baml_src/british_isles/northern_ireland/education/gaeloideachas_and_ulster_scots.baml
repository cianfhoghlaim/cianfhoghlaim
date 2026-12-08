// Northern Ireland — Comhairle na Gaelscolaíochta / CCEA Irish-Medium (ga) & Ulster-Scots Agency / DENI (uls)

class NIGaeloideachasSpec {
  provenance BritishIslesCurriculumProvenance
  phase EducationPhase
  area_or_subject_ga string
  area_or_subject_en string
  terminology_glossary_ga_en string[]
  immersion_pedagogy_notes string[]
  learning_outcomes_ga string[]
}

class NIUlsterScotsCurriculumResource {
  provenance BritishIslesCurriculumProvenance
  phase EducationPhase
  title_uls string
  title_en string
  regional_variety string?  @description("e.g. 'Antrim', 'Down', 'Londonderry/Derry', 'Donegal Laggan'")
  strands string[]          @description("Language & Vocabulary, Literature & Poetry (Weaver Poets), Cultural Heritage & Music/Dance, Local History")
  key_vocabulary_uls_en string[]
  classroom_activities string[]
}

function ExtractNIGaeloideachasCurriculum(
  text: string,
  source_url: string
) -> NIGaeloideachasSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Northern Ireland Irish-medium (Gaelscolaíocht / Comhairle na Gaelscolaíochta / CCEA) curriculum resource.
    Source URL: {{ source_url }}
    Text:
    {{ text }}
    {{ ctx.output_format }}
  "#
}

function ExtractNIUlsterScotsResource(
  text: string,
  source_url: string
) -> NIUlsterScotsCurriculumResource {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Northern Ireland Ulster-Scots (Ullans) educational curriculum, vocabulary, literature, and cultural heritage resource.
    Source URL: {{ source_url }}
    Text:
    {{ text }}
    {{ ctx.output_format }}
  "#
}
