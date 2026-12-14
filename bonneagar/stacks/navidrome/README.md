# `navidrome` — Sovereign Music Server Stack

Self-hosted OpenSubsonic/Navidrome music server on `bunchloch` (`:4533`, exposed privately via Pangolin at `https://music.cianfhoghlaim.ie`), paired with `dlt_sources/api_sources/music_screenshot_isrc_pipeline.py` and `baml_src/processing/music_curation.baml`.

- **Secrets**: Hydrated from Infisical via Locket `sidecar.yaml` (`secrets.env` → tmpfs).
- **Network**: `navidrome-net`, private Pangolin resource `music.cianfhoghlaim.ie:4533`.
