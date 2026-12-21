// Bilingual EN <-> GA cross-linguistic NCCA Learning Outcome & terminology aligner
// Consumed by `baml_src/british_isles/republic_of_ireland/education/_cross/bilingual_extraction.py`
// and `agents/adk/subjects/lc/mathematics.py`.

class BilingualSegmentPair {
  en_segment string @description("Verbatim English learning-outcome or syllabus segment")
  ga_segment string @description("Aligned Gaeilge segment preserving all síneadh fadas (áéíóúÁÉÍÓÚ)")
  terminology_notes string? @description("Notes on Téarma.ie / Stórchiste grammatical or domain alignment")
}

class BilingualLearningOutcomePair {
  en_lo_id string @description("Canonical English Learning Outcome identifier, e.g. 'LC-MATH-S5-LO-2.1'")
  ga_lo_id string @description("Canonical Gaeilge Learning Outcome identifier")
  en_outcome_text string @description("English learning outcome statement")
  ga_outcome_text string @description("Gaeilge learning outcome statement (An Caighdeán Oifigiúil, preserving áéíóúÁÉÍÓÚ)")
  confidence float @description("Bilingual alignment confidence in [0.0, 1.0]")
  source_pairs BilingualSegmentPair[] @description("Aligned sentence/clause pairs across EN and GA")
}

class CrossLinguisticGAConceptResult {
  concept_slug string @description("Canonical snake_case concept slug")
  term_ga string @description("Canonical Irish (Gaeilge) headword preserving síneadh fadas")
  term_en string @description("Aligned English equivalent term")
  part_of_speech string? @description("Grammatical category, e.g. 'ainmfhocal firinscneach', 'briathar'")
  definition_ga string @description("Concise pedagogical definition in Gaeilge")
  related_terms_ga string[] @description("Related Gaeilge curriculum terms from Téarma.ie / NCCA")
  confidence float @description("Extraction confidence in [0.0, 1.0]")
}

function ExtractBilingualLearningOutcome(
  en_text: string,
  ga_text: string
) -> BilingualLearningOutcomePair {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert bilingual Republic of Ireland NCCA curriculum terminologist fluent in English and An Caighdeán Oifigiúil Gaeilge.

    Align the parallel English and Irish syllabus text below into a structured `BilingualLearningOutcomePair`.
    If `ga_text` is empty, derive the canonical Téarma.ie / NCCA Gaeilge translation for `ga_outcome_text` while flagging the appropriate confidence score.
    Preserve every Irish síneadh fada (`á`, `é`, `í`, `ó`, `ú`, `Á`, `É`, `Í`, `Ó`, `Ú`) accurately.

    English text:
    {{ en_text }}

    Gaeilge text:
    {{ ga_text }}

    {{ ctx.output_format }}
  "#
}

function ExtractCrossLinguisticGA(
  ga_text: string
) -> CrossLinguisticGAConceptResult {
  client BIEPV3Extract
  prompt #"
    {{ _.role("user") }}
    You are an expert Irish-language (Gaeilge) curriculum and Téarma.ie lexicographer.
    Extract the primary academic concept, canonical Gaeilge headword (preserving all síneadh fadas áéíóúÁÉÍÓÚ), English equivalent, grammatical metadata, and related curriculum terms from the Gaeilge text snippet below.

    Gaeilge text:
    {{ ga_text }}

    {{ ctx.output_format }}
  "#
}
