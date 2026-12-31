# `navidrome` — Sovereign Music Server Stack

## Purpose

Self-hosted OpenSubsonic/Navidrome music server on `bunchloch` (`:4533`, exposed privately via Pangolin at `https://music.cianfhoghlaim.ie`), paired with the `dlt_sources/api_sources/music_screenshot_isrc_pipeline.py` ISRC/MusicBrainz + Gemma 4 Vision tracklist pipeline.

## Why GitOps

Managed under the 6-file `GOLD_STANDARD` contract (`compose.yaml`, `sidecar.yaml`, `secrets.env`, `pangolin.yaml`, `blueprint.yaml`, `.env.example`) so music metadata keys hydrate exclusively from Infisical via Locket tmpfs with zero plaintext secrets in Git.

## Cross-references

- Stack: `bonneagar/stacks/navidrome/`
- Pipeline: `dlt_sources/api_sources/music_screenshot_isrc_pipeline.py`
- Pydantic v2 + HF Transformers Schema: `schemas_src/processing/music_curation.py`

## Tags

`media`, `music`, `navidrome`, `beets`, `bunchloch`, `pangolin-private`
