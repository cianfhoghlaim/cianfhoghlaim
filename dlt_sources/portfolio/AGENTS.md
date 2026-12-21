# `dlt_sources/portfolio/`

> `portfolio/`: consolidated Croílar portfolio DLT pipelines (CVs, split academic/teaching credentials, artwork, music labels, author codebase metadata, and teaching resources).

## Modules & Sub-packages

- `cv/` (`cv.py`, `split_credentials.py`) — PDF CV extraction (`cv_pdf_source`) and split credential/parchment verification (`croilar_split_credentials_source`); re-exported at legacy `dlt_sources/cv/`.
- `artwork/` (`artwork.py`) — Artwork perceptual hashing, HLS/palette analysis, and gallery metadata (`artwork_source`); re-exported at legacy `dlt_sources/artwork/`.
- `labels/` (`labels_base.py`, `labels_scraper.py`) — Electronic music label catalog ingestion (`label_source`) using `USE_LOCAL_SCRAPES=true` offline snapshots + Crawl4AI `0.9.6` primary `site_crawler`; re-exported at legacy `dlt_sources/labels/`.
- `source.py` — Local author repository metadata source (`@dlt.source(name="fs_author")`, `write_disposition="merge"`).
- `teaching.py` — Teaching portfolio PDF extraction (`teaching_pdf_source`).
