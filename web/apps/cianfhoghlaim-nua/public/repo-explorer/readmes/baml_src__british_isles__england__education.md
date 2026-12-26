# England BAML Extraction Schemas (BIEP v3)

This directory holds the England (DfE / Ofqual / AQA / OCR / Pearson Edexcel) curriculum, examination, and 4-path OCR ensemble schemas:

- [`subject_spec_extraction.baml`](subject_spec_extraction.baml) — `ENSubjectSpec` & `ExtractEnglandSubjectSpec` (canonical Phase 11 jurisdiction subject-spec extractor)
- [`primary_eyfs_ks1_ks2.baml`](primary_eyfs_ks1_ks2.baml) — `ExtractEnglandPrimaryCurriculum` (EYFS, Key Stage 1, Key Stage 2)
- [`secondary_ks3.baml`](secondary_ks3.baml) — `ExtractEnglandKS3Curriculum` (Key Stage 3 National Curriculum)
- [`gcse_a_level_canonical.baml`](gcse_a_level_canonical.baml) — `ExtractEnglandCanonicalQualSpec` (GCSE 9–1 & GCE A-Level)
- [`curriculum_syllabus.baml`](curriculum_syllabus.baml) — `ExtractAQAQualSpec`, `ExtractOCRQualSpec`, `ExtractEdexcelQualSpec`
- [`exam_paper_layout.baml`](exam_paper_layout.baml) — `ExtractAQAExamPaper` (multi-board exam paper layout dispatch)
- [`marking_scheme.baml`](marking_scheme.baml) — `ExtractAQAMarkingScheme` (9–1 GCSE & A*–E A-Level grade boundaries)
- [`subject_taxonomy.baml`](subject_taxonomy.baml), [`subject_taxonomy_edexcel.baml`](subject_taxonomy_edexcel.baml), [`subject_taxonomy_ocr.baml`](subject_taxonomy_ocr.baml) — `ExamBoard`, `QualificationLevel`, GCSE & A-Level subject enums
- [`ensembled_extraction.baml`](ensembled_extraction.baml) — `Run4PathEnsemble` & `ExtractEnglandEnsembleConsensus` (BAML + Unstract + Docling + Gemma 4 Vision 4-path ensemble)

All functions route through the canonical 3-tier fallback clients in [`../../../clients.baml`](../../../clients.baml) (`BIEPV3Extract`, `ExtractEn`, `ExtractEnStrong`, `BIEPV3Vision`: Google AI Ultra Gemini 4 → Vertex AI Gemini → local Unsloth Studio Gemma 4 on `:8888`).
