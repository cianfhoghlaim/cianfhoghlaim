// BAML schema: Completed Bilingual Leaving Certificate & Academic Exam Script Extractor
//
// Extracts per-question student handwritten transcripts (Apple Pencil / GoodNotes /
// Notability / PDF Markup), step-by-step LaTeX workings, chemical equations,
// Python/CS code blocks, rubric mark awards, and bilingual English + Gaeilge
// formative feedback (preserving all Irish síneadh fadas: áéíóúÁÉÍÓÚ).
//
// Routed strictly through `OfflineLocalVision` (Tier-3 air-gapped Unsloth Gemma 4
// on `:8888/v1`) so private `stedding/` student scripts never egress to cloud APIs.

enum CompletedExamLanguage {
  Ga @alias("ga")
  En @alias("en")
}

class CompletedLCQuestionResponse {
  question_id string @description("Canonical question identifier, e.g. 'Q1(a)' or 'Ceist 1(a)'")
  language_code CompletedExamLanguage @description("Language of the student's handwritten response ('ga' or 'en')")
  printed_question_stem string @description("Born-digital printed question stem from Layer A")
  student_handwritten_transcript string @description("Verbatim transcription of student handwriting preserving Irish síneadh fadas (áéíóúÁÉÍÓÚ)")
  latex_steps string[] @description("Ordered mathematical derivation steps in LaTeX (empty list if non-mathematical)")
  chemical_equations string[] @description("Extracted chemical reaction equations, e.g. '2H2 + O2 -> 2H2O' (empty list if none)")
  code_blocks string[] @description("Extracted programming code blocks, e.g. Python functions for LC Computer Science (empty list if none)")
  awarded_marks float @description("Marks awarded according to the SEC/NCCA marking scheme rubric")
  max_marks float @description("Maximum marks available for this question part")
  detected_mistakes string[] @description("Specific conceptual, algebraic, stoichiometric, syntax, or grammatical mistakes detected")
  feedback_en string @description("Constructive formative feedback in English")
  feedback_ga string @description("Aiseolas foirmitheach i nGaeilge le gach síneadh fada caomhnaithe go cruinn")
}

class CompletedLCExamScript {
  subject_slug string @description("Canonical LC subject slug, e.g. 'mathematics', 'chemistry', 'computer_science', 'gaeilge'")
  language_code string @description("Script language code: 'ga', 'en', or 'bilingual'")
  responses CompletedLCQuestionResponse[] @description("Extracted per-question handwritten responses and rubric assessments on this page/script")
  total_awarded_marks float @description("Sum of awarded_marks across all responses")
  total_max_marks float @description("Sum of max_marks across all responses")
  overall_feedback_en string @description("Overall formative summary in English")
  overall_feedback_ga string @description("Achoimre fhoirmitheach i nGaeilge (caomhnaigh áéíóúÁÉÍÓÚ)")
}

function ExtractCompletedLCExamScript(
  page_image: image,
  isolated_ink_image: image?,
  subject_slug: string,
  language_code: string,
  printed_stem_text: string,
  marking_rubric_context: string
) -> CompletedLCExamScript {
  client OfflineLocalVision
  prompt #"
    {{ _.role("user") }}
    You are an expert Republic of Ireland State Examinations Commission (SEC) and
    NCCA bilingual examiner for Leaving Certificate `{{ subject_slug }}` (script language: `{{ language_code }}`).

    You are given:
    1. Full exam page image (printed stem + Apple Pencil student handwriting):
    {{ page_image }}
    {% if isolated_ink_image %}
    2. Isolated student handwriting ink layer (Layer B diff):
    {{ isolated_ink_image }}
    {% endif %}
    3. Born-digital printed question stem text (Layer A):
    {{ printed_stem_text }}
    4. Official SEC/NCCA marking rubric context:
    {{ marking_rubric_context }}

    Instructions:
    - Transcribe every handwritten student answer faithfully, preserving all Irish
      síneadh fadas (`á`, `é`, `í`, `ó`, `ú`, `Á`, `É`, `Í`, `Ó`, `Ú`) without ASCII folding.
    - Extract step-by-step mathematical workings into `latex_steps`, chemical equations
      into `chemical_equations`, and code snippets into `code_blocks`.
    - Score `awarded_marks` out of `max_marks` against the marking rubric, list concrete
      `detected_mistakes`, and provide bilingual feedback in both `feedback_en` and `feedback_ga`.

    {{ ctx.output_format }}
  "#
}
