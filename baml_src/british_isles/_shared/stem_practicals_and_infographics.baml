enum ApparatusItemApparatusCategory {
  Glassware @alias("glassware")
  Heating @alias("heating")
  Measurement @alias("measurement")
  Filtration @alias("filtration")
  Electrochemistry @alias("electrochemistry")
  DigitalSensor @alias("digital_sensor")
  SafetyPpe @alias("safety_ppe")
  Other @alias("other")
}

enum ExperimentQuestionSeedInteractionMode {
  MultipleChoice @alias("multiple_choice")
  DiagramHotspotLabel @alias("diagram_hotspot_label")
  HandwritingCalculation @alias("handwriting_calculation")
  ShortExplanation @alias("short_explanation")
}

enum ComputerScienceInfographicSpecInfographicLayoutKind {
  ArchitectureFlow
  StateMachine
  DataStructure
  TruthTable
  TaxonomyDataCard
}

// stem_practicals_and_infographics.baml
// Canonical British Isles STEM Practicals, Equipment Diagrams & Infographics
// contract across the 8 sub-nations (IE, EN, SC, WL, NI, IM, JE, GG).
//
// Grounds every Chemistry experiment apparatus diagram, Mathematics worked-step
// visual, and Computer Science architecture/ALT infographic in an official
// syllabus PDF page with verifiable 5-rung provenance ("Vis History") and
// school safeguarding compliance.

enum BritishIslesJurisdiction {
  IE  // Republic of Ireland (NCCA / SEC)
  EN  // England (DfE / NCCE / AQA / OCR / Edexcel)
  SC  // Scotland (Education Scotland / SQA)
  WL  // Wales (Curriculum for Wales / WJEC)
  NI  // Northern Ireland (CCEA)
  IM  // Isle of Man (DESC)
  JE  // Jersey
  GG  // Guernsey
}

enum EducationStageTier {
  Primary
  JuniorSecondary
  SeniorSecondary
}

class SyllabusPageProvenance {
  source_url string @description("Official awarding-body / ministry PDF URL")
  source_pdf_path string @description("Local path or registry key")
  source_pdf_sha256 string @description("SHA-256 digest of the official PDF")
  awarding_body string @description("e.g. 'NCCA / SEC', 'AQA', 'SQA', 'WJEC', 'CCEA', 'NCCE'")
  page_number int @description("1-based PDF page where the experiment/LO appears")
  bbox_norm float[]? @description("Optional normalized [x0, y0, x1, y1] bounding box on page")
  verbatim_quote string @description("Exact verbatim syllabus text anchoring this item")
  safeguarding_policy_id string @description("Applicable school safeguarding policy ID, e.g. 'ie-gov-child-safeguarding-2023'")
}

class ApparatusItem {
  name_en string @description("e.g. 'Burette (50 cm³)', 'Liebig Condenser', 'Pipette Filler'")
  name_vernacular string? @description("Native Celtic/insular translation, e.g. 'Biúiréad (50 cm³)'")
  quantity int
  apparatus_category ApparatusItemApparatusCategory
  svg_primitive_id string @description("Deterministic vector primitive key, e.g. 'burette_50ml', 'conical_flask_250ml', 'retort_stand', 'liebig_condenser'")
}

class ExperimentSafetyNote {
  substance_or_step string
  hazard_label string @description("e.g. 'Corrosive', 'Flammable', 'Irritant', 'Thermal'")
  school_control_measure string @description("Classroom safeguarding precaution, e.g. 'Wear safety goggles; dilute acid into water'")
}

class ExperimentQuestionSeed {
  question_id string
  question_en string
  question_vernacular string? @description("Translated prompt in Gaeilge / Cymraeg / Gàidhlig / Gaelg / Kernewek")
  vernacular_lang_code string? @description("ga | cy | gd | gv | kw | sco")
  interaction_mode ExperimentQuestionSeedInteractionMode
  marking_key_points string[]
  base_anam_reward int @description("Base ANAM spirit earned for verified mastery")
  celtic_bonus_multiplier float @description("Default 1.5 when completed accurately in native Celtic vernacular")
}

class ChemistryMandatoryExperiment {
  experiment_id string @description("Deterministic: '<jurisdiction>-chem-exp-<number>'")
  jurisdiction BritishIslesJurisdiction
  stage EducationStageTier
  experiment_number string @description("Official syllabus practical code/number, e.g. 'LC-CHEM-EXP-1.1' or 'AQA-RP-1'")
  title_en string
  title_vernacular string?
  linked_lo_codes string[] @description("Official syllabus Learning Outcome codes")
  apparatus ApparatusItem[]
  reagents_and_hazards ExperimentSafetyNote[]
  procedure_steps string[]
  diagram_blueprint_spec string @description("Structured layout instruction for rendering the labeled apparatus diagram")
  formative_question_seeds ExperimentQuestionSeed[]
  provenance SyllabusPageProvenance
}

class WorkedMathStep {
  step_number int
   algebraic_or_geometric_form string
  explanation_en string
  explanation_vernacular string?
  marks_allocated int
}

class MathematicsConceptVisual {
  concept_id string
  jurisdiction BritishIslesJurisdiction
  stage EducationStageTier
  strand string @description("e.g. 'Calculus', 'Coordinate Geometry', 'Trigonometry', 'Statistics & Probability'")
  lo_or_theorem_code string
  title_en string
  title_vernacular string?
  formula_booklet_ref string? @description("Official Formulae & Tables page reference")
  worked_step_rubric WorkedMathStep[] @description("Step-by-step rubric used by local Gemma 4 HTR handwriting evaluation")
  visual_plot_spec string @description("Deterministic SVG geometric/function plot specification")
  formative_question_seeds ExperimentQuestionSeed[]
  provenance SyllabusPageProvenance
}

class ComputerScienceInfographicSpec {
  topic_id string
  jurisdiction BritishIslesJurisdiction
  stage EducationStageTier
  strand_or_alt string @description("e.g. 'NCCA Strand 3 / ALT 2: Analytics', 'NCCE KS4 Algorithms'")
  lo_codes string[]
  title_en string
  title_vernacular string?
  pedagogy_principles string[] @description("e.g. ['PRIMM', 'Dual Coding', 'Semantic Waves']")
  infographic_layout_kind ComputerScienceInfographicSpecInfographicLayoutKind
  nodes_and_edges_spec string @description("Structured node/edge diagram specification for SVG/FIBO infographic rendering")
  formative_question_seeds ExperimentQuestionSeed[]
  provenance SyllabusPageProvenance
}

function ExtractChemistryMandatoryExperiments(
  syllabus_text: string,
  jurisdiction: BritishIslesJurisdiction,
  stage: EducationStageTier,
  source_url: string,
  source_pdf_path: string,
  source_pdf_sha256: string,
  awarding_body: string,
  vernacular_lang: string
) -> ChemistryMandatoryExperiment[] {
  client Primary
  prompt #"
    You are extracting official mandatory Chemistry practical experiments from an
    authentic {{ awarding_body }} ({{ jurisdiction }}, {{ stage }}) syllabus document.

    Source URL: {{ source_url }}
    Source PDF: {{ source_pdf_path }} (SHA-256: {{ source_pdf_sha256 }})
    Target native Celtic/insular vernacular for bilingual fields: {{ vernacular_lang }}

    Syllabus text (with page markers):
    {{ syllabus_text }}

    Extract EVERY mandatory/prescribed experiment present in the provided text.
    For each experiment:
      1. Record exact `linked_lo_codes`, `apparatus` (with `svg_primitive_id` from
         standard school glassware/instruments), `reagents_and_hazards` aligned
         with classroom safeguarding, and concise `procedure_steps`.
      2. Provide `title_vernacular`, `apparatus[*].name_vernacular`, and at least
         one `formative_question_seeds` entry with bilingual prompt and
         `celtic_bonus_multiplier: 1.5`.
      3. Ground `provenance` strictly in the verbatim text and exact page number.
         NEVER invent experiments not present in the official syllabus text.

    {{ ctx.output_format }}
  "#
}

function ExtractMathematicsConceptVisuals(
  syllabus_text: string,
  jurisdiction: BritishIslesJurisdiction,
  stage: EducationStageTier,
  source_url: string,
  source_pdf_path: string,
  source_pdf_sha256: string,
  awarding_body: string,
  vernacular_lang: string
) -> MathematicsConceptVisual[] {
  client Primary
  prompt #"
    Extract structured Mathematics syllabus concepts, theorems, worked-step
    handwriting rubrics, and deterministic SVG visual plot specifications from
    this official {{ awarding_body }} ({{ jurisdiction }}, {{ stage }}) syllabus excerpt.
    Include bilingual {{ vernacular_lang }} translations and verbatim page provenance.

    Source URL: {{ source_url }} | PDF: {{ source_pdf_path }} ({{ source_pdf_sha256 }})
    Syllabus text:
    {{ syllabus_text }}

    {{ ctx.output_format }}
  "#
}

function ExtractComputerScienceInfographics(
  syllabus_text: string,
  jurisdiction: BritishIslesJurisdiction,
  stage: EducationStageTier,
  source_url: string,
  source_pdf_path: string,
  source_pdf_sha256: string,
  awarding_body: string,
  vernacular_lang: string
) -> ComputerScienceInfographicSpec[] {
  client Primary
  prompt #"
    Extract structured Computer Science syllabus concepts / Applied Learning Tasks
    and clean typographic infographic specifications from this official
    {{ awarding_body }} ({{ jurisdiction }}, {{ stage }}) syllabus excerpt.
    Include NCCE/NCCA pedagogy principles (e.g. PRIMM, Dual Coding, Semantic Waves),
    bilingual {{ vernacular_lang }} terms, and verbatim page provenance.

    Source URL: {{ source_url }} | PDF: {{ source_pdf_path }} ({{ source_pdf_sha256 }})
    Syllabus text:
    {{ syllabus_text }}

    {{ ctx.output_format }}
  "#
}
