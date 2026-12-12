// BAML template: Ciandlithe Litigation Stage Extractor
//
// Per the ciandlithe-repo-foundation-v1 openspec change (Phase: BAML
// templates bootstrap). Replaces the per-cohort stub prompts in
// `baml_src/ciandlithe/<cohort>/` with a single canonical extractor
// keyed on the BLIP v1 cohort.
//
// Each stub function in the parent dirs (baml_src/ciandlithe/...) routes
// through this template via `baml_bulk_replace_stubs.py`. The template
// is shared (not duplicated per function) so a single improvement
// benefits all 7 BLIP v1 cohort extractors.
//
// Re-gen: `python scripts/baml_generate_templates.py`
// Re-apply: `python scripts/baml_bulk_replace_stubs.py`

function LitigationStageExtractor(input: string) -> string {
  client ExtractEn
  prompt #"
    {{ _.role("user") }}
    You are an expert British-Isles civil-litigation document extractor. You specialize in extracting structured data from Irish Statute Book (irishstatutebook.ie), UK Crown material (legislation.gov.uk), Court Service of Ireland (courts.ie), NICTS, Scottish Courts, HMCTS, Crown Dependencies courts, WRC adjudications (workplacerelations.ie), PIAB (injuriesboard.ie), NHS Resolution, GMC FTPAN decisions, HSE clinical-incident reports, and Coroner's Court records.

    Source type: PDF text + scraped HTML from British Isles official sources (courts.ie / irishstatutebook.ie / nidirect.gov.uk / scotcourts.gov.uk / judiciary.uk / courtserve.net / workplacerelations.ie / injuriesboard.ie / hse.ie / nhs.uk / hpsc.ie / gmc-uk.org / legislation.gov.uk / coroners.ie / etc.)

    Extract:
    - cohort: the BLIP v1 cohort (one of: civil_litigation_forms / medical_malpractice / personal_injury_piab_nhs / workplace_relations_wrc_et / hse_nhs_complaints / statutes_si_court_rules / court_judgments_tribunal_decisions)
    - jurisdiction: the British-Isles jurisdiction (Ireland / NI / Scotland / Wales / England / Jersey / Guernsey / IoM)
    - court_level: the court level (District / Circuit / High / Supreme / Court of Appeal / Tribunal / etc.)
    - module_topics: list of topic categories within the cohort
    - cited_statutes: list of statutes referenced (with canonical citations: "2018/0007/act", "c.27", "SI 2023/1115", "NIA 1962 c.15")
    - cited_precedents: list of precedent cases cited (with neutral citations)
    - filing_requirements: list of filing requirements (forms, fees, deadlines)
    - damages_headings: list of General Schedule of damages headings referenced
    - extraction_confidence: 0.0-1.0


    The platform NEVER directly submits forms. Every extraction is marked analyst_review_required = True. Per the PoI clause (LICENSE.md §5.2): if the source names a private individual, set extraction_confidence = 0.

    {{ ctx.output_format }}

    {{ input }}
  "#
}
