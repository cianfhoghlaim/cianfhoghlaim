# `dlt_sources/british_isles/crown_dependencies/isle_of_man/`

> **Isle of Man (Ellan Vannin) DLT ingestion sources** covering education, Manx (`gv` / Gaelg) vernacular corpora, statute law, health & social care, and Tynwald official-media discovery.

## Modules & Entrypoints

| Path | DLT Entrypoints | Purpose |
|---|---|---|
| `education/isle_of_man.py` | `@dlt.source isle_of_man_source` (`pages`) | General Isle of Man education portal scrape |
| `education/isle_of_man_education.py` | `@dlt.source isle_of_man_education_source` (`isle_of_man_education`) | Per-island education source for Isle of Man Government |
| `education/isle_of_man_jurisdiction_pipeline.py` | `JurisdictionPipelineBase` subclass | Generic BIEP v3 Isle of Man jurisdiction pipeline |
| `education/manx_vernacular.py` | `@dlt.source manx_vernacular_source` (`pages`, `specs`) | Manx (Gaelg) vernacular corpus source |
| `law/legislation.py` | `@dlt.source iom_legislation_source` (`acts`) | Isle of Man Statute Books |
| `medicine/health_social_care.py` | `@dlt.source iom_health_social_care_source` (`pages`) | Isle of Man Health & Social Care pages |
| `sources.py` | Helper | Tynwald / Isle of Man official-media sub-asset helper |

## Upstream Public Sources

- **Government & Education:** Isle of Man Government (`gov.im`), Department of Education, Sport and Culture (DESC)
- **Parliament & Law:** Tynwald, Isle of Man Statute Books
- **Health:** Isle of Man Health & Social Care
- **Vernacular:** Manx (Gaelg) public educational & language resources

## Downstream Wiring

- **Orchestration:** `orchestration/` Dagster BIEP v3 Crown Dependencies & official-media asset groups (`write_disposition="merge"`, offline-first `USE_LOCAL_SCRAPES=true`).
- **Storage & Search:** DuckLake / DuckDB (`cianfhoghlaim` lakehouse) and LanceDB vector tables.
- **Public Demo:** Summarised inside `/demo#education` (British Isles 8-subnation coverage) and browsable via `/repo?path=dlt_sources/british_isles/crown_dependencies/isle_of_man`.
