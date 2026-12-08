// England — Department for Education (DfE) EYFS & Primary National Curriculum (KS1 & KS2)

enum EnglandPrimaryStage {
  EYFS @description("Early Years Foundation Stage (Birth to Age 5, Reception, 17 Early Learning Goals)")
  KS1  @description("Key Stage 1 (Years 1-2, Ages 5-7, incl. Year 1 Phonics Screening Check)")
  KS2  @description("Key Stage 2 (Years 3-6, Ages 7-11, incl. End-of-KS2 National Curriculum SATs)")
}

enum EnglandNationalCurriculumSubject {
  ENGLISH
  MATHEMATICS
  SCIENCE
  COMPUTING
  HISTORY
  GEOGRAPHY
  ART_AND_DESIGN
  DESIGN_AND_TECHNOLOGY
  MUSIC
  PHYSICAL_EDUCATION
  LANGUAGES_KS2
  PSHE_RSHE
}

class EnglandProgrammeOfStudyDomain {
  domain_code string        @description("e.g. 'EN-Y34-READING-COMP', 'MA-Y5-FRACTIONS', 'SC-Y6-EVOLUTION'")
  stage EnglandPrimaryStage
  year_groups string[]      @description("e.g. ['Year 1'], ['Year 3', 'Year 4'], ['Year 6']")
  domain_title string
  statutory_requirements string[]
  non_statutory_guidance string[]
}

class EnglandPrimaryCurriculumSpec {
  provenance BritishIslesCurriculumProvenance
  subject EnglandNationalCurriculumSubject
  stages EnglandPrimaryStage[]
  aims string[]
  attainment_targets string[]
  domains EnglandProgrammeOfStudyDomain[]
}

class EnglandKS2SATsAssessmentPaper {
  exam_year int
  paper_code string         @description("e.g. 'KS2-EN-GPAS-P1', 'KS2-EN-READING', 'KS2-MA-ARITHMETIC-P1', 'KS2-MA-REASONING-P2'")
  subject EnglandNationalCurriculumSubject
  total_marks int
  content_domain_codes string[] @description("e.g. ['2a', '2b', '2d'] for Reading or ['6F4', '5N2'] for Maths")
  questions string[]
}

function ExtractEnglandPrimaryCurriculum(
  text: string,
  source_url: string
) -> EnglandPrimaryCurriculumSpec {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the England DfE EYFS / Key Stage 1 / Key Stage 2 statutory National Curriculum Programme of Study,
    preserving year-group statutory requirements and non-statutory notes.

    Source URL: {{ source_url }}
    Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}

function ExtractEnglandKS2SATsPaper(
  text: string,
  exam_year: int
) -> EnglandKS2SATsAssessmentPaper {
  client Primary
  prompt #"
    {{ _.role("user") }}
    Extract the Standards and Testing Agency (STA) England Key Stage 2 SATs test paper metadata and content domain codes ({{ exam_year }}).

    Text:
    {{ text }}

    {{ ctx.output_format }}
  "#
}
