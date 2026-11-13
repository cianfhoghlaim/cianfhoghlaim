## ADDED Requirements

### Requirement: UK GCSE and Ireland Leaving Certificate Ukrainian Harmonization

The system MUST cross-reference and harmonize Ukrainian language curriculum standards between the Republic of Ireland (State Examinations Commission Subject 570) and the United Kingdom (AQA GCSE Ukrainian qualification):

1. The `UkraineEducationDocument` BAML schema MUST support cross-referencing UK GCSE Modern Foreign Language criteria (listening, speaking, reading, writing) and Irish Leaving Certificate Ordinary & Higher Level rubrics.
2. Ingestion pipelines MUST process both the SEC deferred exam paper (`LC570ALP000EV.pdf`) and upstream AQA/DfE specification releases.
3. Formative assessment items MUST be generated trilingually (`uk`, `en`, `ga`).

#### Scenario: Cross-nation Ukrainian language comparative query

- **WHEN** an educator requests a comparative overview of Ukrainian language expectations between the Irish Leaving Certificate and UK GCSE
- **THEN** the system retrieves aligned learning outcomes across both jurisdictions
- **AND** formats the comparison with native Ukrainian, English, and Irish descriptions.
