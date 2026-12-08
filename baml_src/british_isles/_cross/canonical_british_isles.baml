// Canonical 8-Subnation British Isles Jurisdiction, Language & Education Phase Contracts
// Single source of truth across dlt_sources, baml_src, cocoindex_flows, orchestration, and web.

enum BritishIslesSubnation {
  IE  @description("Republic of Ireland (republic_of_ireland)")
  ENG @description("England (england)")
  NI  @description("Northern Ireland (northern_ireland)")
  SCT @description("Scotland (scotland)")
  WLS @description("Wales (wales)")
  IM  @description("Isle of Man (isle_of_man)")
  JE  @description("Jersey (jersey)")
  GG  @description("Guernsey (guernsey)")
}

enum BritishIslesLanguage {
  EN  @description("English")
  GA  @description("Irish / Gaeilge (Republic of Ireland & Northern Ireland)")
  GD  @description("Scottish Gaelic / Gàidhlig (Scotland)")
  SCO @description("Scots / Lallans / Doric (Scotland)")
  ULS @description("Ulster-Scots / Ullans (Northern Ireland & Ulster border)")
  CY  @description("Welsh / Cymraeg (Wales)")
  GV  @description("Manx / Gaelg (Isle of Man)")
  KW  @description("Cornish / Kernewek (Cornwall, England)")
  NRF @description("Jèrriais / Guernésiais (Channel Islands)")
}

enum EducationPhase {
  EARLY_YEARS       @description("Aistear (IE), EYFS (ENG), Foundation Stage (NI), CfE Early Level pre-school (SCT)")
  PRIMARY           @description("Primary JI-6th (IE), KS1-KS2 Y1-Y6 (ENG), Foundation/KS1-KS2 Y1-Y7 (NI), CfE Early-Second P1-P7 (SCT)")
  LOWER_SECONDARY   @description("Junior Cycle Y1-Y3 (IE), KS3 Y7-Y9 (ENG), KS3 Y8-Y10 (NI), CfE Third/Fourth S1-S3 (SCT)")
  UPPER_SECONDARY   @description("Senior Cycle / Leaving Cert (IE), KS4 GCSE & KS5 A-Level (ENG/NI), Senior Phase SQA N3-AH (SCT)")
  FURTHER_TERTIARY  @description("Further & Higher Education (NFQ/FHEQ/SCQF)")
}

enum MediumOfInstruction {
  ENGLISH_MEDIUM              @description("T2 / English-medium school setting")
  IRISH_MEDIUM_T1             @description("Gaelscoil / Gaelcholáiste / Bunscoil Lán-Ghaeilge (T1 immersion)")
  SCOTTISH_GAELIC_MEDIUM_GME  @description("Foghlam tro Mheadhan na Gàidhlig (GME immersion)")
  WELSH_MEDIUM                @description("Ysgol Gymraeg (Welsh-medium immersion)")
  BILINGUAL_DUAL              @description("Dual-language or bilingual delivery")
}

class BritishIslesCurriculumProvenance {
  subnation BritishIslesSubnation
  language BritishIslesLanguage
  phase EducationPhase
  medium MediumOfInstruction
  authority_code string @description("e.g. NCCA, SEC, DFE_GOV_UK, UK_NCCE, AQA, OCR, EDEXCEL, CCEA, EDUCATION_SCOTLAND, SQA")
  source_url string
  publication_year int?
  content_sha256 string?
}
