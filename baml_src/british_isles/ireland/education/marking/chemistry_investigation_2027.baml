// BAML schema: Chemistry Investigation 2027 Additional Assessment Component (AAC)
//
// Republic of Ireland Leaving Certificate Chemistry (2025/2027 specification).
// Governs the 60% written exam + 40% practical coursework investigation model.
// Evaluates candidate Investigation Reports across inquiry, data, error analysis,
// and societal context.
//
// Reference:
//   NCCA Leaving Certificate Chemistry Specification (Introduced 2025, First Exam 2027)
//   SEC Candidate Practical Coursework Investigation Briefs

enum ChemistryInvestigationCriterion {
  INQUIRY_AND_HYPOTHESIS @description("Formulating testable scientific hypothesis and experimental plan")
  METHODOLOGY_AND_SAFETY @description("Experimental design, hazard evaluation, chemical safety, and control variables")
  DATA_COLLECTION_ANALYSIS @description("Raw quantitative/qualitative data, graphical representation, and stoichiometry calculations")
  ERROR_AND_EVALUATION @description("Uncertainty estimation, procedural limitations, and sources of experimental error")
  CONCLUSION_AND_SOCIETAL @description("Chemical validity, theoretical alignment, and industrial/environmental context")
}

enum ChemistryInvestigationStrand {
  ANALYTICAL_AND_SPECTROSCOPY @description("Quantitative chromatography, colorimetry, or titration analysis")
  THERMOCHEMISTRY_AND_KINETICS @description("Enthalpy of reaction, activation energy, or rate law determination")
  ORGANIC_SYNTHESIS_AND_GREEN @description("Organic preparation, green chemistry principles, or percentage yield optimization")
  EQUILIBRIUM_AND_ACID_BASE @description("Equilibrium constant Kc, buffer systems, or pH titration curve modeling")
  ENVIRONMENTAL_AND_MATERIALS @description("Water quality parameters, electrochemical cells, or polymer properties")
}

class InvestigationSectionMark {
  criterion ChemistryInvestigationCriterion
  marks_allocated int @description("Maximum marks available for section")
  marks_awarded int @description("Candidate awarded marks")
  marker_rationale string @description("SEC examiner feedback justifying the mark")
  key_evidence_found string[] @description("Verified candidate experimental evidence points")
}

class ChemistryInvestigationReport {
  candidate_id string @description("Anonymized candidate or sample script identifier")
  examination_year int @description("Examination year (2027 onwards)")
  level string @description("Higher Level (HL) or Ordinary Level (OL)")
  investigation_title string @description("Title of candidate experimental coursework")
  strand ChemistryInvestigationStrand
  hypothesis string @description("Candidate testable scientific hypothesis")
  total_coursework_marks int @description("Total marks scored out of 160 (representing 40% of 400 total)")
  written_component_weighting int @description("Percentage weighting of written terminal exam (60)")
  coursework_component_weighting int @description("Percentage weighting of investigation report (40)")
  criteria_marks InvestigationSectionMark[]
  error_margin_percentage float @description("Reported experimental error or uncertainty percentage")
  authentication_verified bool @description("Signed authentication by candidate and science teacher")
}

function ExtractChemistryInvestigationReport(
  report_text: string,
  level: string,
  examination_year: int
) -> ChemistryInvestigationReport {
  client Primary
  prompt #"
    {{ _.role("user") }}
    You are an expert Senior Cycle Chemistry examiner for the State Examinations Commission (SEC).
    Extract the candidate's Chemistry Investigation Report (the 40% Additional Assessment Component
    introduced in the 2025/2027 specification).
    Analyze the inquiry question, strand, methodology, quantitative data, error margins,
    and criteria-based marking allocations.

    Examination Year: {{ examination_year }}
    Level: {{ level }}

    Report text:
    {{ report_text }}

    {{ ctx.output_format }}
  "#
}

test chemistry_investigation_2027_sanity {
  functions [ExtractChemistryInvestigationReport]
  args {
    report_text "Investigation Title: Determining Activation Energy of Thiosulfate-Acid Reaction. Strand: Thermochemistry & Kinetics. Hypothesis: Rate constant doubles with 10K temperature rise. Candidate recorded absorbance and times across 5 temperatures. Calculated Ea = 52.4 kJ/mol with 4.8% experimental error margin. Section Marks: Inquiry 28/30, Methodology 30/30, Data 36/40, Error 26/30, Conclusion 28/30. Total: 148/160. Authentication verified by teacher."
    level "HL"
    examination_year 2027
  }
}
