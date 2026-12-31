# `dlt_sources/british_isles/`

> `british_isles/`: flagship BIEP v3 pipelines across all 8 British Isles subnations, 7 in-jurisdiction regional vernaculars, tertiary universities, and the cross-jurisdiction registry.

## Structure

- `_cross/` — `JurisdictionPipelineBase` (`jurisdiction_pipeline_base.py`), `registry_loader.py` (all 8 subnation subject loaders), `registry_api.py`, `connection.py`, and `biep_4_path_ensemble_runner.py` (`biep_ensemble_manifest_source`).
- `republic_of_ireland/` — Flagship ROI `education/` (`ireland_jurisdiction_pipeline.py`, `gov_ie_circulars.py`, `ncca*.py`, `curriculum.py`, `subjects/` 8 Pydantic v2 + HF Transformers-typed LC pipelines, `junior_cycle_*/`, `university/` UoG/NUI/CAO/QQI), `government/`, `law/`, `medicine/`, and `statistics/`.
- `england/` — `england_jurisdiction_pipeline.py`, `subjects/_factory.py` (27 AQA/OCR/Edexcel GCSE & A-Level pipelines with PyMuPDF + `ExtractEnglandSubjectSpec`), `ncce_cs.py`, and `cornish_vernacular.py` (`kw`).
- `scotland/` — `scotland_jurisdiction_pipeline.py` (CfE & SQA) and `scottish_gaelic_vernacular.py` (`gd`).
- `wales/` — `wales_jurisdiction_pipeline.py` (Hwb CfW & WJEC) and `welsh_vernacular.py` (`cy`).
- `northern_ireland/` — `northern_ireland_jurisdiction_pipeline.py` (CCEA/DENI) and `ulster_scots_vernacular.py` (`uls`).
- `isle_of_man/` — `isle_of_man_jurisdiction_pipeline.py` (DESC) and `manx_vernacular.py` (`gv`).
- `jersey/` — `jersey_jurisdiction_pipeline.py` and `jersey_french_vernacular.py` (`fr-je`).
- `guernsey/` — `guernsey_jurisdiction_pipeline.py` and `guernsey_french_vernacular.py` (`fr-gg`).
- `sct_wls_ni/` & `crown_dependencies/` — Multi-jurisdiction composite pipelines (shimmed from `dlt_sources/education/{sct_wls_ni,crown_dependencies}/british_isles/`).
- `university/` — `british_isles_tertiary_factory.py` (9 British Isles universities).
