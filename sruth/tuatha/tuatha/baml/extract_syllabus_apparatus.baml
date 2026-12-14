// =============================================================================
// Tuatha Syllabus Apparatus & 3D Experiment Extractor (BAML)
// Extracts official NCCA / WJEC / SQA / CCEA mandatory experiments & 3D
// apparatus specifications anchored by Evidence Ladder Gate G7 provenance.
// =============================================================================

class SyllabusUnitSpec {
  unit_code string
  subject_slug string
  jurisdiction string
  level string
  title_en string
  title_celtic string
  source_pdf string
  page_number int
  provenance_sha256 string
}

class ApparatusSpec {
  apparatus_slug string
  subject_slug string
  name_en string
  name_celtic string
  model_asset_key string
  pbr_material_key string
  icon_asset_key string
  capacity_ml float
  interactive_role string @description("One of: burette, conical_flask, pipette, clamp_stand, white_tile, optics_bench, terrain_table")
  provenance_sha256 string
}

class ExperimentStepSpec {
  step_order int
  instruction_en string
  instruction_celtic string
  required_action string
  target_apparatus_slug string
}

class ExperimentRecipeSpec {
  recipe_slug string
  title_en string
  title_celtic string
  analyte_formula string
  analyte_volume_ml float
  analyte_molarity float
  titrant_formula string
  titrant_molarity float
  indicator_name string
  equivalence_ml float
  tolerance_ml float
  provenance_sha256 string
  steps ExperimentStepSpec[]
}

class SyllabusExperimentBundle {
  unit SyllabusUnitSpec
  apparatus ApparatusSpec[]
  recipe ExperimentRecipeSpec
}

function ExtractSyllabusApparatus(
  syllabus_excerpt: string,
  subject_slug: string,
  jurisdiction: string,
  source_pdf: string,
  page_number: int,
  provenance_sha256: string
) -> SyllabusExperimentBundle {
  client Primary
  prompt #"
    You are an expert British Isles curriculum & scientific apparatus designer for the TUATHA educational MMO.
    Extract a structured 3D interactive experiment specification strictly grounded in the official syllabus excerpt below.

    Rules:
    1. Preserve the exact provenance_sha256, source_pdf, and page_number on every extracted unit, apparatus, and recipe.
    2. Provide bilingual titles & instructions in English and the jurisdiction's native Celtic vernacular (e.g. Gaeilge for IE, Cymraeg for WL, Gaidhlig for SC).
    3. Use renderer-agnostic asset keys like `chem.burette_50ml`, `chem.conical_flask_250ml`, `chem.pipette_25ml`, `chem.clamp_stand`, `chem.white_tile`.
    4. Never fabricate syllabus facts outside the excerpt.

    Subject: {{ subject_slug }}
    Jurisdiction: {{ jurisdiction }}
    Source PDF: {{ source_pdf }} (page {{ page_number }})
    Provenance SHA-256: {{ provenance_sha256 }}

    Official Syllabus Excerpt:
    ---
    {{ syllabus_excerpt }}
    ---

    {{ ctx.output_format }}
  "#
}
