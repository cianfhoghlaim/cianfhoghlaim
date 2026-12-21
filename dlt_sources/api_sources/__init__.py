"""Cross-corpus REST & web API DLT sources (`dlt_sources.api_sources`).

Includes TG4 Player, Foghlaim, YouTube, Spotify (merged), SoundCloud (merged),
GitHub, LinkedIn, ResearchGate, Google AI Ecosystem Docs, Music ISRC,
Upstream Blog Monitor, Leabharlann Education Notes, and Crypteolas (`crypteolas/`).
"""
from __future__ import annotations

from . import crypteolas
from .crypteolas import (
    beaconchain_source,
    binance_source,
    bybit_source,
    coingecko_source,
    defillama_source,
    okx_source,
    protocol_docs_source,
    the_graph_source,
)
from .foghlaim_lessons import foghlaim_lessons_source
from .github import DEFAULT_GITHUB_USERNAME, github_repos_source, run_github_pipeline
from .leabharlann_education_notes import (
    leabharlann_education_notes,
    leabharlann_education_notes_source,
)
from .linkedin import linkedin_profile_resource, linkedin_profiles_source, run_linkedin_pipeline
from .researchgate import (
    researchgate_profile_resource,
    researchgate_profiles_source,
    run_researchgate_pipeline,
)
from .soundcloud import run_download_pipeline, run_soundcloud_pipeline, soundcloud_source
from .spotify import CROILAR_ARTIST_ID, run_spotify_pipeline, spotify_source
from .tg4_player_shows import tg4_player_shows_source
from .upstream_blog import upstream_blog_posts, upstream_blog_source
from .youtube_videos import youtube_videos_source

__all__ = [
    "CROILAR_ARTIST_ID",
    "DEFAULT_GITHUB_USERNAME",
    "beaconchain_source",
    "binance_source",
    "bybit_source",
    "coingecko_source",
    "crypteolas",
    "defillama_source",
    "foghlaim_lessons_source",
    "github_repos_source",
    "leabharlann_education_notes",
    "leabharlann_education_notes_source",
    "linkedin_profile_resource",
    "linkedin_profiles_source",
    "okx_source",
    "protocol_docs_source",
    "researchgate_profile_resource",
    "researchgate_profiles_source",
    "run_download_pipeline",
    "run_github_pipeline",
    "run_linkedin_pipeline",
    "run_researchgate_pipeline",
    "run_soundcloud_pipeline",
    "run_spotify_pipeline",
    "soundcloud_source",
    "spotify_source",
    "tg4_player_shows_source",
    "the_graph_source",
    "upstream_blog_posts",
    "upstream_blog_source",
    "youtube_videos_source",
]
