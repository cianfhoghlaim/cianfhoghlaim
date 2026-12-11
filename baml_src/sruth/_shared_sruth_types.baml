// Shared non-colliding types from absorbed sruth/* flows

// Rescued from gemini_deep_research.baml
class ResearchCitation {
  url string
  title string?
  claim string?
}

// Rescued from gemini_deep_research.baml
class ResearchInteraction {
  interaction_id string
  action string
  target string?
  rationale string?
}

// Rescued from extract_reform_uk_dossier_v2.baml
class ReformUkAccountabilityDossier {
  dossier_id                    string
  target_entity                 string
  focus                         string
  jurisdiction                  "UK_HOC" | "ROI_DAIL" | "NI_ASSEMBLY" | "SENEDD" | "HOLYROOD"
  mentions_entities             string[]
  mentions_donors               string[]
  mentions_companies_house      string[]
  mentions_investigatory_powers string[]
  related_political_parties     string[]                  @description("Cross-reference to the BIPP v2 political parties pipeline (per cianchosaint-political-party-pipeline)")
  related_bipp_v1_parties      string[]                  @description("Cross-reference to the BIPP v1 political-party pipeline")
  evidence_citations            EvidenceCitation[]        @description("Citations to the 5 leabharlann PDFs (read-only context)")
  statutory_references          StatuteReference[]
  precedent_judgments           JudgmentReference[]
  osint_ceiling_enforced        bool                       @description("Always True")
  licence_posture               string                     @description("Always 'BUSL-1.1 (British-Isles-only)'")
  analyst_review_required       bool                       @description("Always True")
  source_pdf_urls               string[]
  extraction_confidence         float
  created_at                    string
  @@stream.done
}

// Rescued from extract_reform_uk_dossier_v2.baml
class EvidenceCitation {
  source_pdf_url                string                      @description("The leabharlann PDF URL (read-only context)")
  page_number                   int?
  excerpt                       string                      @description("Max 500 chars")
  relevance_score               float
}

// Rescued from extract_reform_uk_dossier_v2.baml
class JudgmentReference {
  jurisdiction                  Jurisdiction
  neutral_citation              string
  case_name                     string
  judges                        string[]
  judgment_date                 string?
  ratio                         string?
  precedential_value            "Binding" | "Persuasive" | "FirstInstance" | "Obiter"
  source_url                    string
}

// Rescued from reform_civil_suit_dossier.baml
class CaseParty {
  party_id           string
  display_name       string
  role               "Claimant" | "Defendant" | "Respondent" | "Applicant" | "InterestedParty" | "PublicOfficial"
  is_public_official bool                       @description("True if the party is a public official; False for private individuals (PoI clause applies if False)")
  jurisdiction       Jurisdiction
  source_pdf_url     string
  extraction_confidence float                   @description("0.0-1.0")
}

// Rescued from reform_civil_suit_dossier.baml
class DamagesEstimate {
  general_damages_eur float?
  special_damages_eur float?
  aggravated_damages_eur float?
  punitive_damages_eur float?
  costs_eur          float?
  notes              string?
  jurisdiction       Jurisdiction
  source_pdf_url     string
  extraction_confidence float
}

// Rescued from reform_civil_suit_dossier.baml
class CompositePilotDossier {
  case_id            string
  cohort             "MedicalMalpractice" | "EmployerBreach" | "GardaDiscrimination" | "EducationDiscrimination" | "AdmissionBreach" | "CivilActionOutline" | "TenancyHarassment"
  jurisdiction       Jurisdiction
  court_level        CourtLevel
  parties            CaseParty[]
  timeline           TimelineEvent[]
  statute_references StatuteReference[]
  precedent_judgments JudgmentReference[]
  damages_estimate   DamagesEstimate?
  burden_of_proof    "BalanceOfProbabilities" | "BeyondReasonableDoubt" | "BeyondReasonableDoubt_Criminal"
  limitation_period_years float?
  filing_form        string?                 @description("e.g. 'Form 1', 'Form 5A', 'HC1', 'CC1', 'DC1', 'ET1'")
  filing_fee_eur     float?
  next_steps         string[]
  osint_ceiling_enforced   bool               @description("Always True. Per LICENSE.md §5.1.")
  analyst_review_required  bool               @description("Always True. Per LICENSE.md §5.2 + §3.8.")
  source_pdf_urls    string[]
  extraction_confidence float
  @@stream.done
}

// Shared cross-sruth contract linking BIPP v2 (cianchosaint political accountability)
// and BLIG v1 (ciandlithe civil/statutory litigation) without cross-importing Python modules.
function ExtractCompositePilotDossier(source_text: string, jurisdiction: string) -> CompositePilotDossier {
  client Primary
  // resolver: langfuse
  // resolver_args: { prompt_name "extract_composite_pilot_dossier" }
  prompt #"
    {{ _.role("user") }}
    You are a British Isles public-sector legal and accountability analyst producing a shared cross-sruth `CompositePilotDossier` contract linking BIPP v2 political accountability nodes and BLIG v1 civil/statutory nodes.

    Jurisdiction context: {{ jurisdiction }}

    Extract all explicitly documented fields from the source text below:
    - case_id, cohort, jurisdiction, court_level
    - parties (set `is_public_official = true` for public officials; keep private individuals strictly protected per LICENSE.md PoI rules)
    - timeline events, statute_references, precedent_judgments
    - damages_estimate, burden_of_proof, limitation_period_years, filing_form, filing_fee_eur, next_steps
    - source_pdf_urls, extraction_confidence
    - Enforce `osint_ceiling_enforced = true` and `analyst_review_required = true`.

    Conservative posture:
    - Only extract facts explicitly grounded in the source text; never fabricate statutory citations or private personal data.

    {{ ctx.output_format }}

    Source text:
    ---
    {{ source_text }}
  "#
}

// Rescued from extract_equivalency.baml
class TopicMapping {
  source_topic        string                @description("Canonical topic name in the source jurisdiction")
  source_jurisdiction string                @description("ISO-style jurisdiction name")
  equivalents         map<string, string>   @description("target jurisdiction -> equivalent topic name (use empty string if no equivalent exists)")
  confidence          float                 @description("Confidence in [0.0, 1.0]")
  notes               string?               @description("Optional caveat (e.g. 'topics only partially overlap; AQA covers calculus more deeply')")
}

// Rescued from extract_equivalency.baml
enum PrioritySubject {
  COMPUTER_SCIENCE
  MATHEMATICS
  ENGLISH
  GAEILGE
  CHEMISTRY
  GEOGRAPHY
}

// Rescued from extract_equivalency.baml
class CellEquivalent {
  cell_id      string   @description("Target-cell id (matches the LearningGraphCell.id schema in baml_extracts/learning_graph.baml)")
  jurisdiction Jurisdiction      @description("Target jurisdiction the cell lives in")
  subject      PrioritySubject   @description("Target-jurisdiction subject the cell maps onto")
  year_level   int      @description("Year level within the target jurisdiction (7-13 typically)")
  confidence   float    @description("Mapping confidence in [0.0, 1.0] — see confidence rules below")
  notes        string?  @description("Optional caveat (e.g. 'partial overlap — IoM Y10 covers only the first 3 weeks')")
}

// Rescued from learning_graph.baml
enum ComputerScienceStrand {
  ALGORITHMS
  DATA_STRUCTURES
  NETWORKS
  PROGRAMMING
  SYSTEMS
  DATABASES
  COMPUTATIONAL_THINKING
}

// Rescued from learning_graph.baml
enum ComputerScienceBloomLevel {
  RECALL_DEFINITION
  TRACE_CODE
  WRITE_PSEUDOCODE
  ANALYSE_COMPLEXITY
  DESIGN_ALGORITHM
  DEBUG_CODE
  IMPLEMENT_SYSTEM
}

// Rescued from learning_graph.baml
enum MathsStrand {
  STATISTICS_AND_PROBABILITY
  GEOMETRY_AND_TRIGONOMETRY
  NUMBER
  ALGEBRA
  FUNCTIONS
}

// Rescued from learning_graph.baml
enum MathsBloomLevel {
  REMEMBER_DEFINITION
  RECALL_FORMULA
  APPLY_PROCEDURE
  APPLY_INTEGRAL
  APPLY_DERIVATIVE
  ANALYSE_FUNCTION
  CONSTRUCT_PROOF
}

// Rescued from learning_graph.baml
enum ChemistryStrand {
  ATOMIC_STRUCTURE
  CHEMICAL_BONDING
  STOICHIOMETRY
  CHEMICAL_EQUILIBRIA
  ORGANIC_CHEMISTRY
  THERMODYNAMICS
  KINETICS
  ELECTROCHEMISTRY
}

// Rescued from learning_graph.baml
enum ChemistryBloomLevel {
  RECALL_FACT
  RECALL_FORMULA
  BALANCE_EQUATION
  CALCULATE_YIELD
  PREDICT_PRODUCT
  EXPLAIN_MECHANISM
  DESIGN_EXPERIMENT
}

// Rescued from learning_graph.baml
enum EnglishStrand {
  READING
  WRITING
  SPEAKING_LISTENING
  GRAMMAR
  VOCABULARY
  LITERATURE_ANALYSIS
  CRITICAL_THINKING
}

// Rescued from learning_graph.baml
enum EnglishBloomLevel {
  RECALL_QUOTE
  ANALYSE_TEXT
  COMPARE_TEXTS
  WRITE_NARRATIVE
  WRITE_ARGUMENTATIVE
  WRITE_TRANSACTIONAL
  EVALUATE_AUTHORIAL_CHOICE
}

// Rescued from learning_graph.baml
enum GaeilgeStrand {
  LITRIU            @description("LITRIÚ — spelling")
  URSCAL            @description("ÚRSCÉAL — novel")
  FILIOCHT          @description("FILÍOCHT — poetry")
  GEARRSCAL         @description("GEARRSCÉAL — short story")
  SCRIBHNEOIREACHT_CHRUTHAITHEACH @description("SCRÍBHNEoireacht CHRUTHAITHEACH — creative writing")
  LEAMH             @description("LÉAMH — reading")
  EISTEACT          @description("ÉISTEACT — listening")
  LABHAIRT          @description("LABHAIRt — speaking")
  GRAIMEAR          @description("GRAIMÉAR — grammar")
  STOR_FOCAL        @description("STÓR FOCAL — vocabulary")
  CULTUR            @description("CULTÚR — culture")
}

// Rescued from learning_graph.baml
enum GaeilgeBloomLevel {
  CUIMHNIGH         @description("CUIMHNIGH — remember")
  TUIG              @description("TUIG — understand")
  CUR_I_BHFEIDHM    @description("CUR I BHFÉIDHM — apply")
  ANAILISIGH        @description("ANAILÍSIGH — analyse")
  MEAS              @description("MEAS — evaluate")
  CRUTHAIGH         @description("CRUTHAIGH — create")
}

// Rescued from learning_graph.baml
enum GeographyStrand {
  PHYSICAL
  HUMAN
  ENVIRONMENTAL
  SKILLS
  PLACE_KNOWLEDGE
  CARTOGRAPHIC
  DATA_ANALYSIS
  FIELDWORK
}

// Rescued from learning_graph.baml
enum GeographyBloomLevel {
  RECALL_DEFINITION
  INTERPRET_MAP
  ANALYSE_PATTERN
  EXPLAIN_PROCESS
  EVALUATE_IMPACT
  SYNTHESISE_ARGUMENT
  PROPOSE_SOLUTION
}

// Rescued from learning_graph.baml
class PrerequisiteEdge {
  source_cell_id  string  @description("The cell id this edge starts from")
  target_cell_id  string  @description("The cell id this edge ends at (the cell that requires source_cell_id's skill)")
  kind            string  @description("Edge kind — 'requires', 'enables', 'extends', 'reviews'")
  confidence      float   @description("Detection confidence in [0.0, 1.0]")
}

// Rescued from learning_graph.baml
class PedagogyPrinciple {
  id           string  @description("Stable slug-style identifier (e.g. 'lead_with_concepts')")
  name         string  @description("Canonical principle name (e.g. 'Lead with concepts')")
  summary      string  @description("One-sentence plain-English summary of the principle")
  how_to_apply string  @description("Actionable guidance — how a teacher applies this principle in the classroom")
  icon_url     string? @description("Optional URL to the principle's icon (the canonical NCCE icons live at teachcomputing.org)")
  source_page  int?    @description("Page number in the source PDF where this principle is defined (1-indexed)")
}

// Rescued from learning_graph.baml
class CurriculumJourney {
  id                  string     @description("Stable slug-style identifier (e.g. 'uk_ncce_computing_y7_y11')")
  jurisdiction        string     @description("Canonical jurisdiction name (e.g. 'United Kingdom (NCCE)')")
  subject             string     @description("Canonical subject slug (e.g. 'computer_science')")
  year_levels         int[]      @description("Year levels the journey spans (e.g. [7, 8, 9, 10, 11])")
  units_per_year      int[]      @description("Number of units per year_level (same length as year_levels)")
  attainment_targets  string[]   @description("Free-form attainment target statements (e.g. 'All pupils can write a function')")
}

// Rescued from learning_graph.baml
class SkillRibbon {
  id                    string   @description("Stable slug-style identifier (e.g. 'ribbon_decomposition')")
  label                 string   @description("Short human-readable label (e.g. 'Decomposition')")
  applies_to_column_ids string[] @description("Foreign keys into LearningGraph.columns[].id — every column this ribbon overlays")
  cross_cutting         bool     @description("True when the ribbon applies to every column (applies_to_column_ids is then redundant but still populated for indexing)")
}

// Rescued from learning_graph.baml
class CSLearningGraph {
  base             LearningGraph             @description("The composed LearningGraph (rows, columns, cells, edges, …)")
  cs_strand        ComputerScienceStrand     @description("The primary CS strand this graph teaches (e.g. PROGRAMMING)")
  cs_bloom_levels  ComputerScienceBloomLevel[] @description("Each unique BloomLevel across the graph's cells")
}

// Rescued from learning_graph.baml
class MathsLearningGraph {
  base               LearningGraph           @description("The composed LearningGraph (rows, columns, cells, edges, …)")
  maths_strand       MathsStrand             @description("The primary Maths strand this graph teaches (e.g. ALGEBRA)")
  maths_bloom_levels MathsBloomLevel[]       @description("Each unique BloomLevel across the graph's cells")
}

// Rescued from learning_graph.baml
class EnglishLearningGraph {
  base                LearningGraph          @description("The composed LearningGraph (rows, columns, cells, edges, …)")
  english_strand      EnglishStrand          @description("The primary English strand this graph teaches")
  english_bloom_levels EnglishBloomLevel[]   @description("Each unique BloomLevel across the graph's cells")
}

// Rescued from learning_graph.baml
class GaeilgeLearningGraph {
  base                LearningGraph          @description("The composed LearningGraph (rows, columns, cells, edges, …)")
  gaeilge_strand      GaeilgeStrand          @description("The primary Gaeilge strand this graph teaches")
  gaeilge_bloom_levels GaeilgeBloomLevel[]   @description("Each unique BloomLevel across the graph's cells")
  language            string                 @description("Working language — 'GA' (Gaeilge) or 'EN' (English bilingual surface)")
}

// Rescued from learning_graph.baml
class ChemistryLearningGraph {
  base                  LearningGraph          @description("The composed LearningGraph (rows, columns, cells, edges, …)")
  chemistry_strand      ChemistryStrand        @description("The primary Chemistry strand this graph teaches")
  chemistry_bloom_levels ChemistryBloomLevel[] @description("Each unique BloomLevel across the graph's cells")
}

// Rescued from learning_graph.baml
class GeographyLearningGraph {
  base                  LearningGraph          @description("The composed LearningGraph (rows, columns, cells, edges, …)")
  geography_strand      GeographyStrand        @description("The primary Geography strand this graph teaches")
  geography_bloom_levels GeographyBloomLevel[] @description("Each unique BloomLevel across the graph's cells")
}

// Rescued from learning_graph.baml
enum PedagogySource {
  CACHE     @alias("cache")
  COGNEE    @alias("cognee")
  LIVE_PDF  @alias("live_pdf")
}

// Rescued from learning_graph.baml
class AnnotatedLearningGraph {
  graph            LearningGraph                @description("The underlying structured learning graph (rows, columns, cells, prerequisite edges)")
  cell_annotations map<string, string[]>        @description("Map of cell_id -> ordered list of pedagogy principle IDs that apply (every cell in the graph has at least 1 entry)")
  pedagogy_source  PedagogySource               @description("Provenance of the pedagogy overlay (`cache` / `cognee` / `live_pdf`)")
  generated_at     string                       @description("UTC ISO-8601 timestamp the overlay was applied")
}

// Rescued from biep_subject.baml
enum Language {
  EN  // English
  GA  // Irish (Gaeilge)
  CY  // Welsh (Cymraeg)
  GD  // Scottish Gaelic
  GV  // Manx
}

// Rescued from celtic_curriculum.baml
class Example {
  text string  @description("The text in the active language")
  english_translation string
  pronunciation string?  @description("IPA or pronunciation guide")
  grammatical_notes string?
}

// Rescued from celtic_curriculum.baml
class Word {
  word string
  pronunciation string?
  translations string[]  @description("English meanings")
  part_of_speech string  @description("noun | verb | adjective | adverb | preposition | conjunction | pronoun | determiner | interjection")
  gender string?  @description("Grammatical gender if applicable")
  plural string?
  mutations string[]  @description("Initial mutations (Irish / Welsh)")
  example_sentence Example?
}

// Rescued from player_assessment.baml
enum EducationStage {
  AISTEAR          @description("Early Years 0-6")
  BUNSCOIL         @description("Primary 4-12")
  MEANSCOIL        @description("Junior Cycle 12-15")
  SCOIL_SINSEARACH  @description("Senior Cycle / Leaving Certificate 15-19")
  OLLSCOIL         @description("Tertiary (Phase 2)")
}

// Rescued from player_assessment.baml
enum Subnation {
  IRELAND            @description("NCCA + SEC + DES — primary")
  ENGLAND            @description("DfE + AQA + OCR + Pearson")
  NORTHERN_IRELAND   @description("CCEA")
  WALES              @description("WJEC / CBAC")
  SCOTLAND           @description("SQA")
  ISLE_OF_MAN        @description("IoM Government Education Service")
}

// Rescued from player_assessment.baml
enum LCSubject {
  MATHEMATICS
  APPLIED_MATHEMATICS
  CHEMISTRY
  GEOGRAPHY
  HISTORY
  ENGLISH
  GAEILGE
  COMPUTER_SCIENCE
  ACCOUNTING       @description("NCCA-adjacent")
  BIOLOGY           @description("NCCA-adjacent")
  BUSINESS          @description("NCCA-adjacent")
  FRENCH            @description("NCCA-adjacent")
  IRISH_T2          @description("NCCA-adjacent, non-Gaeltacht learner pathway")
  PHYSICS           @description("NCCA-adjacent")
}

// Rescued from player_assessment.baml
enum ActiveLanguage {
  EN
  GA @description("Gaeilge / Irish — the official language of Ireland")
  CY @description("Cymraeg / Welsh")
  GD @description("Gàidhlig / Scottish Gaelic")
  GV @description("Gaelg / Manx")
  KW @description("Kernewek / Cornish (TODO)")
  BR @description("Brezhoneg / Breton (TODO)")
}

// Rescued from player_assessment.baml
enum KeyCompetency {
  COMMUNICATING
  BEING_CREATIVE
  WORKING_WITH_OTHERS
  MANAGING_INFORMATION_AND_THINKING
  MANAGING_MYSELF
  STAYING_WELL  @description("Wellbeing — added in the SCR advisory")
}

// Rescued from player_assessment.baml
class PlayerResponseAnalysis {
  player_response string
  expected_response string?
  language ActiveLanguage
  subject LCSubject
  learning_outcome_code string  @description("e.g. MA-LC-CH-1.2")

  is_correct bool
  partial_credit float  @description("0.0-1.0 partial correctness")

  spelling_errors SpellingError[]
  grammar_errors GrammarError[]
  vocabulary_notes VocabularyNote[]

  feedback string  @description("Constructive feedback in EN")
  feedback_ga string?  @description("Feedback in Gaeilge (if applicable)")

  improvement_suggestion string
  next_outcome_to_practice string?  @description("Outcome code for the skill-progression ledger")
}

// Rescued from player_assessment.baml
class PolicyCitation {
  source_pdf string  @description("filename from gemini_hackathon/data/ireland/ncca_policy/")
  page int
  quote string  @description("verbatim text that informed the claim")
  relevance string  @description("1-sentence explanation of how this page informed the claim")
}

// Rescued from player_assessment.baml
class LearnerMasteryRecord {
  learner_id string
  subject LCSubject
  learning_outcome_code string
  mastery_score float  @description("0.0-1.0; 1.0 = fully mastered")
  formative_evidence_ids string[]
  next_review_date string  @description("ISO string for spaced repetition")
  last_updated string  @description("ISO datetime")
}

// Rescued from biology.baml
enum BiologyUnit {

  STUDY_OF_LIFE
  THE_CELL
  THE_ORGANISM
}

// Rescued from biology.baml
enum BiologyBloomLevel {

  RECALL_TERM
  RECALL_PROCESS
  DESCRIBE_PROCESS
  EXPLAIN_PROCESS
  ANALYSE_EXPERIMENT
  EVALUATE_HYPOTHESIS
  DESIGN_INVESTIGATION
}

// Rescued from biology.baml
class BioProcess {
  process_type string @description("e.g. 'mitosis', 'meiosis', 'osmosis', 'photosynthesis', 'transpiration', 'DNA_replication'")
  diagram_type string @description("e.g. 'cell_cycle', 'cross_section', 'flow_chart', 'labelled_photo'")
  key_terms string[] @description("e.g. ['prophase', 'metaphase', 'anaphase', 'telophase']")
  requires_microscope bool @description("True if the process requires microscopy")
}

// Rescued from biology.baml
class BiologyLearningOutcome {
  base LCLearningOutcome
  unit BiologyUnit @description("The NCCA Biology unit this LO belongs to")
  blooms_level BiologyBloomLevel
  bio_processes BioProcess[] @description("Bio-processes relevant to this LO")
  has_practical bool @description("True if the LO requires a mandatory practical (30% of LC Biology)")
  practical_duration_minutes int? @description("Typical practical duration")
  kingdom_taxa string[] @description("Taxa covered (e.g. ['Animalia', 'Plantae', 'Fungi', 'Monera', 'Protista'])")
}

// Rescued from biology.baml
class BiologySyllabus {
  base LCSyllabusDocument
  subject LCSubjectSlug @description("Always biology")
  unit_3_topics BiologyLearningOutcome[] @description("The 3 units, each with its LOs")
}

// Rescued from chemistry.baml
class MoleculeDiagram {
  smiles string @description("SMILES notation (e.g. 'CCO' for ethanol)")
  iupac_name string @description("IUPAC name (e.g. 'ethanol')")
  common_name string? @description("Common name (e.g. 'alcohol')")
  functional_groups string[] @description("Functional groups (e.g. ['hydroxyl', 'alkyl'])")
  cpk_colour_map string[] @description("CPK-coloured atom labels (e.g. ['C:#000000', 'O:#FF0000'])")
  common_reactions string[] @description("Common reactions (e.g. ['combustion', 'esterification'])")
}

// Rescued from chemistry.baml
class ChemistryLearningOutcome {
  base LCLearningOutcome
  strand ChemistryStrand @description("The NCCA Chemistry strand this LO belongs to")
  blooms_level ChemistryBloomLevel
  equation_required bool @description("True if the LO requires balancing a chemical equation")
  molecule_diagrams MoleculeDiagram[] @description("Molecule diagrams relevant to this LO")
  has_practical bool @description("True if the LO requires a mandatory practical activity (30% of LC Chemistry)")
  practical_duration_minutes int? @description("Typical practical duration (often 30-90 min)")
}

// Rescued from chemistry.baml
class ChemistrySyllabus {
  base LCSyllabusDocument
  subject LCSubjectSlug @description("Always chemistry")
  strand_8_topics ChemistryLearningOutcome[] @description("The 8 strands, each with its LOs")
}

// Rescued from computer_science.baml
class AlgorithmComplexity {
  algorithm_name string @description("e.g. 'binary_search', 'quicksort', 'dijkstra'")
  best_case string @description("e.g. 'O(1)', 'O(n log n)'")
  average_case string @description("e.g. 'O(log n)', 'O(n log n)'")
  worst_case string @description("e.g. 'O(n)', 'O(n²)'")
  space_complexity string @description("e.g. 'O(1)', 'O(n)'")
  language_implementation string? @description("e.g. 'Python 3', 'Java 17'")
}

// Rescued from computer_science.baml
class ComputerScienceLearningOutcome {
  base LCLearningOutcome
  strand ComputerScienceStrand @description("The NCCA CS strand this LO belongs to")
  blooms_level ComputerScienceBloomLevel
  algorithms AlgorithmComplexity[] @description("Algorithms relevant to this LO")
  languages_used string[] @description("Programming languages (e.g. ['Python', 'Java', 'SQL'])")
  has_coding_practical bool @description("True if the LO requires a coding practical")
  pseudocode_required bool @description("True if the LO requires pseudocode")
}

// Rescued from computer_science.baml
class ComputerScienceSyllabus {
  base LCSyllabusDocument
  subject LCSubjectSlug @description("Always computer_science")
  strand_topics ComputerScienceLearningOutcome[] @description("All strand LOs")
}

// Rescued from english.baml
enum EnglishGenre {

  POETRY
  PROSE
  DRAMA
  FILM
  NON_FICTION
  ORATORY
}

// Rescued from english.baml
class EnglishLearningOutcome {
  base LCLearningOutcome
  genre EnglishGenre @description("The literary genre the LO focuses on")
  blooms_level EnglishBloomLevel
  prescribed_text_ref string? @description("e.g. 'Hamlet Act 3 Scene 1' or 'Yeats: The Second Coming'")
  comparative_mode bool @description("True if the LO requires comparative analysis (unseen + prescribed)")
}

// Rescued from english.baml
class EnglishSyllabus {
  base LCSyllabusDocument
  subject LCSubjectSlug @description("Always english")
  prescribed_texts_en LCBilingualText[] @description("English-language prescribed texts")
  comparative_study EnglishLearningOutcome[] @description("The comparative-study LOs (prescribed + unseen)")
}

// Rescued from gaeilge.baml
enum GaeilgeGenre {

  FILIOCHT @alias("FILÍOCHT") @description("Poetry")
  PROS @alias("PRÓS") @description("Prose")
  DRAMAIOCHT @alias("DRÁMAÍOCHT") @description("Drama")
  SCEAL @alias("SCÉAL") @description("Folk tale / short story")
  FILIOCHT_BHEO @alias("FILÍOCHT_BHEO") @description("Contemporary poetry / slam poetry")
  SCANNAN @alias("SCANNÁN") @description("Verse / ballad")
}

// Rescued from gaeilge.baml
enum GaeilgeSeimhiu {

  // Séimhiú (Irish initial mutations) — dot-above forms
  S_NIMH @description("ṡ — séimhiú on s")
  F_NIMH @description("ḟ — séimhiú on f")
  B_NIMH @description("ḃ — séimhiú on b")
  D_NIMH @description("ḋ — séimhiú on d")
  G_NIMH @description("ġ — séimhiú on g")
  P_NIMH @description("ṗ — séimhiú on p")
  T_NIMH @description("ṫ — séimhiú on t")
  C_NIMH @description("ċ — séimhiú on c")
  M_NIMH @description("ṁ — séimhiú on m")
}

// Rescued from gaeilge.baml
class GaeilgeLearningOutcome {
  base LCLearningOutcome
  genre GaeilgeGenre @description("The literary genre the LO focuses on (bilingual labels)")
  blooms_level GaeilgeBloomLevel
  prescribed_text_ref_ga string? @description("e.g. 'An Triail — Máiréad Ní Ghráda'")
  prescribed_text_ref_en string? @description("e.g. 'An Triail — Máiréad Ní Ghráda'")
  requires_seimhiu GaeilgeSeimhiu[] @description("Séimhiú mutations required to understand this LO")
  aural_required bool @description("True if this LO has an aural/listening component (25% of the LC Gaeilge mark)")
}

// Rescued from gaeilge.baml
class GaeilgeSyllabus {
  base LCSyllabusDocument
  subject LCSubjectSlug @description("Always gaeilge")
  prescribed_texts_ga LCBilingualText[] @description("Irish-language prescribed texts")
  prescribed_texts_en LCBilingualText[] @description("English-language prescribed texts (bilingual surface)")
  aural_topics GaeilgeLearningOutcome[] @description("The aural/listening LOs (25% of marks)")
}

// Rescued from geography.baml
enum GeographyUnit {

  PHYSICAL_GEOGRAPHY
  REGIONAL_GEOGRAPHY
  HUMAN_ENVIRONMENT
}

// Rescued from geography.baml
enum GeographyFeature {

  TOPOGRAPHICAL_MAP
  CLIMATE_DIAGRAM
  DEMOGRAPHIC_PYRAMID
  GEOLOGICAL_CROSS_SECTION
  WEATHER_CHART
  POPULATION_DENSITY_MAP
  ECONOMIC_ACTIVITY_MAP
  RIVER_SYSTEM_MAP
  COASTAL_LANDFORM_MAP
}

// Rescued from geography.baml
class GeographyLearningOutcome {
  base LCLearningOutcome
  unit GeographyUnit @description("The NCCA Geography unit this LO belongs to")
  blooms_level GeographyBloomLevel
  features GeographyFeature[] @description("The topographical / data features required to study this LO")
  has_fieldwork bool @description("True if this LO requires fieldwork (20% of LC Geography)")
  has_graphic_organiser bool @description("True if this LO requires a GIS / map / chart artefact")
}

// Rescued from geography.baml
class GeographySyllabus {
  base LCSyllabusDocument
  subject LCSubjectSlug @description("Always geography")
  unit_3_topics GeographyLearningOutcome[] @description("The 3 units, each with its LOs")
}

// Rescued from mathematics.baml
class MathsLearningOutcome {
  base LCLearningOutcome
  strand MathsStrand @description("The NCCA Maths strand this LO belongs to")
  blooms_level MathsBloomLevel
  requires_graph bool @description("True if the LO requires a graph / function plot")
  requires_calculation bool @description("True if the LO requires explicit calculation")
  formula_refs string[] @description("NCCA formula references (e.g. 'a^2 + b^2 = c^2')")
}

// Rescued from mathematics.baml
class MathsSyllabus {
  base LCSyllabusDocument
  subject LCSubjectSlug @description("Always mathematics")
  strand_5_topics MathsLearningOutcome[] @description("The 5 strands, each with its LOs")
}

// Rescued from physics.baml
enum PhysicsStrand {

  MECHANICS
  WAVES
  LIGHT
  ELECTRICITY_AND_MAGNETISM
  MODERN_PHYSICS
}

// Rescued from physics.baml
enum PhysicsBloomLevel {

  RECALL_LAW
  RECALL_UNIT
  APPLY_EQUATION
  DRAW_FORCE_DIAGRAM
  ANALYSE_CIRCUIT
  EXPLAIN_PHENOMENON
  DESIGN_EXPERIMENT
}

// Rescued from physics.baml
class ForceDiagram {
  diagram_type string @description("e.g. 'free_body', 'projectile_motion', 'circuit', 'wave_superposition'")
  axes_labels string[] @description("e.g. ['x (m)', 'y (m)', 't (s)']")
  vector_components string[] @description("e.g. ['F_gravity = -mg ĵ', 'F_drag = -kv']")
  equations string[] @description("The governing equations (e.g. ['F = ma', 'x(t) = x0 + v0t + ½at²'])")
}

// Rescued from physics.baml
class PhysicsLearningOutcome {
  base LCLearningOutcome
  strand PhysicsStrand @description("The NCCA Physics strand this LO belongs to")
  blooms_level PhysicsBloomLevel
  force_diagrams ForceDiagram[] @description("Force / circuit / wave diagrams relevant to this LO")
  formula_refs string[] @description("Physics formula references (e.g. ['F = ma', 'V = IR', 'c = fλ'])")
  has_practical bool @description("True if the LO requires a mandatory practical (30% of LC Physics)")
  si_units string[] @description("SI units used (e.g. ['m/s²', 'N', 'J', 'W', 'T'])")
}

// Rescued from physics.baml
class PhysicsSyllabus {
  base LCSyllabusDocument
  subject LCSubjectSlug @description("Always physics")
  strand_5_topics PhysicsLearningOutcome[] @description("The 5 strands, each with its LOs")
}
