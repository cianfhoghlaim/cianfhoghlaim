// Scotland — Foghlam tro Mheadhan na Gàidhlig (GME, gd) & Education Scotland / SQA Scots Language (sco)

enum ScotsDialectVariety {
  INSULAR_SHETLAND_ORKNEY
  NORTHERN_DORIC_NORTH_EAST
  CENTRAL_SCOTS
  SOUTHERN_BORDERS_LALLANS
  ULSTER_SCOTS
}

class ScotlandGMECurriculumSpec {
  provenance BritishIslesCurriculumProvenance
  phase EducationPhase
  cfe_level ScotlandCfELevel?
  sqa_level SCQFLevel?
  title_gd string
  title_en string
  is_fluent_gme_track bool  @description("True for Gàidhlig (GME fluent), False for Gaelic (Learners)")
  e_and_o_codes string[]
  outcomes_gd string[]
  outcomes_en string[]
}

class ScotlandScotsLanguageSpec {
  provenance BritishIslesCurriculumProvenance
  scqf_level int            @description("SCQF Level 3, 4, 5, or 6 for SQA Scots Language Award, or CfE BGE")
  title_sco string
  title_en string
  dialect_varieties ScotsDialectVariety[]
  history_and_development_outcomes string[]
  understanding_and_communicating_outcomes string[]
  exemplar_texts_and_authors string[]
}

function ExtractScotlandGMECurriculum(
  text: string,
  source_url: string
) -> ScotlandGMECurriculumSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Scotland Gaelic Medium Education (Foghlam tro Mheadhan na Gàidhlig / Stòrlann / SQA Gàidhlig or Gaelic Learners) specification.
    Source URL: {{ source_url }}
    Text:
    {{ text }}
    {{ ctx.output_format }}
  "#
}

function ExtractScotlandScotsLanguageSpec(
  text: string,
  source_url: string
) -> ScotlandScotsLanguageSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Scotland CfE Scots Language or SQA Scots Language Award (SCQF Levels 3-6) specification,
    covering History & Development, Understanding & Communicating, and regional Scots varieties.
    Source URL: {{ source_url }}
    Text:
    {{ text }}
    {{ ctx.output_format }}
  "#
}
