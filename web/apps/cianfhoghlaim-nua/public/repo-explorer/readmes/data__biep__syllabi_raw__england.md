# England — Canonical Official Education PDF Sources (per Step 3)

Per the 2026-09-01-firecrawl-england-source-discovery-v1 change
(Step 3 of the cianfhoghlaim-nua v6 era plan). The 7 official
England education sources (per the Firecrawl MCP investigation):

## Government departments

1. **Department for Education (DfE)** — https://www.gov.uk/government/organisations/department-for-education
   - National curriculum (EYFS, KS1-5)
   - Programmes of study for all subjects
2. **Office of Qualifications and Examinations Regulation (Ofqual)** — https://www.gov.uk/government/organisations/ofqual
   - Grade descriptors + subject content references

## Awarding bodies (GCSE + A-Level)

3. **AQA** — https://www.aqa.org.uk/subjects
   - 43 GCSE subjects × 1 spec each = 43 PDFs (per `gemini_hackathon` lift)
   - ~49 A-Level subjects × 1 spec each = 49 PDFs
4. **OCR** — https://www.ocr.org.uk/qualifications
   - 43 GCSE + ~49 A-Level PDFs
5. **Pearson Edexcel** — https://qualifications.pearson.com/en/qualifications/edexcel
   - 43 GCSE + ~49 A-Level PDFs
6. **Cambridge Assessment** — https://www.cambridgeinternational.org/programmes-and-qualifications
   - IGCSE + International A-Level

## Tertiary

7. **UCAS** — https://www.ucas.com/explore/subjects
   - Subject guides for university applications

## Total estimated PDFs to scrape (England)

- DfE programmes of study: ~15 (one per subject × stage)
- Ofqual grade descriptors: ~5
- AQA + OCR + Pearson × 2 levels (GCSE + A-Level) × 43 subjects = ~258
- Cambridge: ~30
- UCAS subject guides: ~30
- **Total: ~340 PDFs**

## Existing DLT coverage

England already has:
- 6 Pydantic v2 + HF Transformers functions (`curriculum_syllabus` + `exam_paper_layout` + `marking_scheme` + 3 board-specific)
- 3 CocoIndex Apps (aqa + ocr + edexcel)
- 6 DLT sources (`education/england/british_isles/{gcse,a_level}/england_*_sources.py`)
- 9 Dagster assets (`england_assets.py` + `generic_england_assets.py` + 3 aqa/ocr/edexcel/comparators subdirs)
- 29 Convex subject tables (18 A-Level + 11 GCSE)
