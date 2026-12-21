# `dlt_sources/api_sources/`

> `api_sources/`: consolidated REST, Crawl4AI, media, cross-repo research, and Crypteolas DLT sources.

## Sources & Sub-packages

- `youtube_videos.py` — `yt-dlp` + WhisperX video metadata & transcript pipeline (`youtube_videos_source`).
- `spotify.py` — Unified Spotify Web API OAuth + paginated tracks/artists/albums/audio-features pipeline (`spotify_source`, `USE_LOCAL_SCRAPES=true` cache-aware; shimmed at `spotify_source.py` and `spotify_resources.py`).
- `soundcloud.py` — Unified SoundCloud Crawl4AI `0.9.6` metadata + `yt-dlp` / S3 audio archive pipeline (`soundcloud_source`; shimmed at `soundcloud_scraper.py` and `soundcloud_downloader.py`).
- `github.py` / `linkedin.py` / `researchgate.py` — Developer & researcher profile/repository ingestion (`github_repos_source`, `linkedin_profiles_source`, `researchgate_profiles_source`).
- `tg4_player_shows.py` / `foghlaim_lessons.py` — Irish-language broadcast & lesson ingestion (`tg4_player_shows_source`, `foghlaim_lessons_source`).
- `upstream_blog.py` — Incremental RSS/Atom/JSONFeed & Crawl4AI changelog tracker (`upstream_blog_source`).
- `leabharlann_education_notes.py` — Read-only cross-repo bridge indexing sibling `../leabharlann/` education notes with `dlt.sources.incremental("modified_at")`.
- `crypteolas/{chain,defi,docs}/` — Consolidated Crypteolas on-chain/GitHub, DeFi (`defillama_source`, `coingecko_source`, `the_graph_source`), and Web3 documentation pipelines (shimmed at `dlt_sources/crypteolas_{chain,defi,docs}/`).
