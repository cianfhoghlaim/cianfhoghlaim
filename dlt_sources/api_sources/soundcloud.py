"""Consolidated SoundCloud Scraper & Audio Archive DLT Source (`dlt_sources.api_sources.soundcloud`).

Merges `soundcloud_scraper.py` and `soundcloud_downloader.py` into a single
hardened module with:
- Self-hosted Crawl4AI `0.9.6` scraping + JSON hydration parsing
- `USE_LOCAL_SCRAPES=true` offline cache support (`stedding/ingest_queue/soundcloud/`)
- Optional `yt-dlp` audio archiving to S3-compatible Garage / Cloudflare R2
- Canonical `dlt_sources.destinations` wiring (`write_disposition="merge"`, `primary_key`)
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import subprocess
import tempfile
from collections.abc import Iterator
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import dlt

from ..common.paths import get_repo_root
from ..destinations import get_ducklake_destination

ALEYUM_SOUNDCLOUD_URL = "https://soundcloud.com/aleyummusic"


@dataclass
class SoundCloudTrack:
    """Extracted SoundCloud track metadata."""

    id: str
    title: str
    permalink_url: str
    duration_ms: int = 0
    playback_count: int = 0
    likes_count: int = 0
    reposts_count: int = 0
    comment_count: int = 0
    genre: str = ""
    tag_list: str = ""
    description: str = ""
    artwork_url: str = ""
    waveform_url: str = ""
    stream_url: str = ""
    created_at: str = ""
    user_id: str = ""


@dataclass
class SoundCloudProfile:
    """Extracted SoundCloud user profile metadata."""

    id: str
    username: str
    permalink_url: str
    full_name: str = ""
    description: str = ""
    avatar_url: str = ""
    followers_count: int = 0
    followings_count: int = 0
    track_count: int = 0
    playlist_count: int = 0
    likes_count: int = 0
    city: str = ""
    country: str = ""
    tracks: list[SoundCloudTrack] = field(default_factory=list)


@dataclass
class DownloadedTrack:
    """Metadata for an archived SoundCloud audio track."""

    track_id: str
    title: str
    soundcloud_url: str
    r2_url: str
    r2_key: str
    file_size: int
    duration_ms: int
    format: str
    bitrate: int


def _use_local_scrapes() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "").lower().strip() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _soundcloud_cache_dir() -> Path:
    return get_repo_root() / "stedding" / "ingest_queue" / "soundcloud"


class SoundCloudScraper:
    """Crawl4AI-backed SoundCloud profile and track scraper."""

    def __init__(self, headless: bool = True) -> None:
        self.headless = headless
        self._crawler: Any = None

    async def _get_crawler(self) -> Any:
        if self._crawler is None:
            from crawl4ai import AsyncWebCrawler, BrowserConfig

            browser_config = BrowserConfig(
                headless=self.headless,
                extra_args=["--disable-blink-features=AutomationControlled"],
            )
            self._crawler = AsyncWebCrawler(config=browser_config)
            await self._crawler.start()
        return self._crawler

    async def close(self) -> None:
        if self._crawler:
            await self._crawler.close()
            self._crawler = None

    async def scrape_profile(self, username: str) -> SoundCloudProfile:
        """Scrape a SoundCloud profile page."""
        from crawl4ai import CrawlerRunConfig

        crawler = await self._get_crawler()
        url = f"https://soundcloud.com/{username}"
        run_config = CrawlerRunConfig(
            wait_for="css:.userMain",
            js_code="window.scrollTo(0, document.body.scrollHeight);",
            delay_before_return_html=2.0,
        )
        result = await crawler.arun(url=url, config=run_config)
        if not result.success:
            raise RuntimeError(f"Failed to scrape SoundCloud profile: {result.error_message}")

        profile = self._parse_profile_html(result.html, username)
        if result.html:
            json_data = self._extract_hydration_data(result.html)
            if json_data:
                profile = self._merge_json_data(profile, json_data)
        if not profile.id:
            profile.id = username
        return profile

    async def scrape_tracks(self, username: str, limit: int = 50) -> list[SoundCloudTrack]:
        """Scrape tracks from a SoundCloud profile."""
        from crawl4ai import CrawlerRunConfig

        crawler = await self._get_crawler()
        url = f"https://soundcloud.com/{username}/tracks"
        scroll_count = max(1, limit // 10)
        run_config = CrawlerRunConfig(
            wait_for="css:.soundList__item",
            js_code="window.scrollTo(0, document.body.scrollHeight);",
            delay_before_return_html=2.0 * scroll_count,
        )
        result = await crawler.arun(url=url, config=run_config)
        if not result.success:
            raise RuntimeError(f"Failed to scrape SoundCloud tracks: {result.error_message}")

        tracks = self._parse_tracks_html(result.html)
        json_data = self._extract_hydration_data(result.html)
        if json_data:
            tracks = self._enrich_tracks_from_json(tracks, json_data)
        for idx, track in enumerate(tracks):
            if not track.id:
                slug = hashlib.sha256(f"{username}:{track.title}:{idx}".encode()).hexdigest()[:12]
                track.id = f"{username}_{slug}"
        return tracks[:limit]

    @staticmethod
    def _extract_hydration_data(html: str) -> dict[str, Any] | None:
        match = re.search(
            r"<script>window\.__sc_hydration\s*=\s*(\[.*?\]);</script>",
            html,
            re.DOTALL,
        )
        if match:
            with contextlib.suppress(json.JSONDecodeError):
                return {"hydration": json.loads(match.group(1))}
        ld_match = re.search(
            r'<script type="application/ld\+json">(.*?)</script>',
            html,
            re.DOTALL,
        )
        if ld_match:
            with contextlib.suppress(json.JSONDecodeError):
                return {"ld_json": json.loads(ld_match.group(1))}
        return None

    def _parse_profile_html(self, html: str, username: str) -> SoundCloudProfile:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, "html.parser")
        profile = SoundCloudProfile(
            id=username,
            username=username,
            permalink_url=f"https://soundcloud.com/{username}",
        )
        name_elem = soup.select_one(".profileHeaderInfo__userName")
        if name_elem:
            profile.full_name = name_elem.get_text(strip=True)
        bio_elem = soup.select_one(".truncatedUserDescription__content")
        if bio_elem:
            profile.description = bio_elem.get_text(strip=True)
        avatar_elem = soup.select_one(".profileHeaderInfo__avatar span")
        if avatar_elem and avatar_elem.get("style"):
            url_match = re.search(r'url\("([^"]+)"\)', str(avatar_elem.get("style", "")))
            if url_match:
                profile.avatar_url = url_match.group(1)
        followers_elem = soup.select_one('.infoStats__statLink[href*="followers"]')
        if followers_elem:
            profile.followers_count = self._parse_count(followers_elem.get_text(strip=True))
        return profile

    def _parse_tracks_html(self, html: str) -> list[SoundCloudTrack]:
        from bs4 import BeautifulSoup

        soup = BeautifulSoup(html, "html.parser")
        tracks: list[SoundCloudTrack] = []
        for item in soup.select(".soundList__item"):
            track = SoundCloudTrack(id="", title="", permalink_url="")
            title_elem = item.select_one(".soundTitle__title")
            if title_elem:
                track.title = title_elem.get_text(strip=True)
                href = str(title_elem.get("href", ""))
                if href:
                    track.permalink_url = f"https://soundcloud.com{href}"
            plays_elem = item.select_one(".sc-ministats-item[title*='plays']")
            if plays_elem:
                track.playback_count = self._parse_count(plays_elem.get_text(strip=True))
            likes_elem = item.select_one(".sc-ministats-item[title*='likes']")
            if likes_elem:
                track.likes_count = self._parse_count(likes_elem.get_text(strip=True))
            artwork_elem = item.select_one(".sound__coverArt span")
            if artwork_elem and artwork_elem.get("style"):
                url_match = re.search(r'url\("([^"]+)"\)', str(artwork_elem.get("style", "")))
                if url_match:
                    track.artwork_url = url_match.group(1)
            if track.title:
                tracks.append(track)
        return tracks

    @staticmethod
    def _merge_json_data(
        profile: SoundCloudProfile,
        json_data: dict[str, Any],
    ) -> SoundCloudProfile:
        for item in json_data.get("hydration", []):
            if item.get("hydratable") == "user":
                user_data = item.get("data", {})
                profile.id = str(user_data.get("id") or profile.id)
                profile.full_name = user_data.get("full_name", profile.full_name)
                profile.description = user_data.get("description", profile.description)
                profile.avatar_url = user_data.get("avatar_url", profile.avatar_url)
                profile.followers_count = user_data.get("followers_count", profile.followers_count)
                profile.track_count = user_data.get("track_count", 0)
                profile.city = user_data.get("city", "")
                profile.country = user_data.get("country_code", "")
        return profile

    @staticmethod
    def _enrich_tracks_from_json(
        tracks: list[SoundCloudTrack],
        json_data: dict[str, Any],
    ) -> list[SoundCloudTrack]:
        track_lookup = {t.title.lower(): t for t in tracks}
        for item in json_data.get("hydration", []):
            if item.get("hydratable") == "sound":
                sound_data = item.get("data", {})
                title = str(sound_data.get("title", "")).lower()
                if title in track_lookup:
                    track = track_lookup[title]
                    track.id = str(sound_data.get("id") or track.id)
                    track.duration_ms = int(sound_data.get("duration") or 0)
                    track.playback_count = int(
                        sound_data.get("playback_count", track.playback_count) or 0
                    )
                    track.likes_count = int(sound_data.get("likes_count", track.likes_count) or 0)
                    track.reposts_count = int(sound_data.get("reposts_count") or 0)
                    track.comment_count = int(sound_data.get("comment_count") or 0)
                    track.genre = str(sound_data.get("genre") or "")
                    track.tag_list = str(sound_data.get("tag_list") or "")
                    track.description = str(sound_data.get("description") or "")
                    track.artwork_url = str(sound_data.get("artwork_url") or track.artwork_url)
                    track.waveform_url = str(sound_data.get("waveform_url") or "")
                    track.created_at = str(sound_data.get("created_at") or "")
        return tracks

    @staticmethod
    def _parse_count(text: str) -> int:
        cleaned = text.strip().upper().replace(",", "")
        if not cleaned:
            return 0
        multiplier = 1
        if cleaned.endswith("K"):
            multiplier = 1000
            cleaned = cleaned[:-1]
        elif cleaned.endswith("M"):
            multiplier = 1_000_000
            cleaned = cleaned[:-1]
        try:
            return int(float(cleaned) * multiplier)
        except ValueError:
            return 0


import contextlib  # noqa: E402


def download_track(url: str, output_dir: Path) -> Path | None:
    """Download a single SoundCloud track via `yt-dlp`."""
    info_cmd = ["yt-dlp", "--dump-json", "--no-download", url]
    try:
        result = subprocess.run(
            info_cmd, capture_output=True, text=True, timeout=60, check=False
        )
        if result.returncode != 0:
            return None
        info = json.loads(result.stdout)
        track_id = str(info.get("id") or hashlib.sha256(url.encode()).hexdigest()[:12])
        ext = str(info.get("ext") or "mp3")
        output_file = output_dir / f"{track_id}.{ext}"
    except (subprocess.TimeoutExpired, json.JSONDecodeError, FileNotFoundError):
        return None

    download_cmd = [
        "yt-dlp",
        "-x",
        "--audio-format",
        "mp3",
        "--audio-quality",
        "0",
        "-o",
        str(output_file.with_suffix(".%(ext)s")),
        url,
    ]
    try:
        dl_res = subprocess.run(
            download_cmd, capture_output=True, text=True, timeout=300, check=False
        )
        if dl_res.returncode != 0:
            return None
        for f in output_dir.iterdir():
            if f.stem == track_id:
                return f
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return None
    return None


def _upload_audio_to_s3(
    file_path: Path,
    track_id: str,
    r2_bucket: str = "aleyum-assets",
    prefix: str = "audio/soundcloud/",
) -> tuple[str, str]:
    """Upload downloaded audio to S3-compatible Garage / Cloudflare R2."""
    key = f"{prefix}{track_id}{file_path.suffix}"
    endpoint = os.environ.get("MOTHERDUCK_S3_ENDPOINT") or (
        f"https://{os.environ['CLOUDFLARE_ACCOUNT_ID']}.r2.cloudflarestorage.com"
        if os.environ.get("CLOUDFLARE_ACCOUNT_ID")
        else ""
    )
    access_key = os.environ.get("R2_ACCESS_KEY_ID") or os.environ.get("AWS_ACCESS_KEY_ID", "")
    secret_key = os.environ.get("R2_SECRET_ACCESS_KEY") or os.environ.get(
        "AWS_SECRET_ACCESS_KEY", ""
    )
    if not (endpoint and access_key and secret_key):
        return f"file://{file_path}", key

    import boto3
    from botocore.config import Config

    s3 = boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        config=Config(signature_version="s3v4"),
    )
    content_type = {
        ".ogg": "audio/ogg",
        ".wav": "audio/wav",
        ".flac": "audio/flac",
    }.get(file_path.suffix.lower(), "audio/mpeg")
    with file_path.open("rb") as fh:
        s3.put_object(Bucket=r2_bucket, Key=key, Body=fh.read(), ContentType=content_type)
    return f"{endpoint.rstrip('/')}/{r2_bucket}/{key}", key


@dlt.resource(name="downloaded_tracks", write_disposition="merge", primary_key="track_id")
def download_tracks_to_r2(
    tracks: list[dict[str, Any]],
    r2_bucket: str = "aleyum-assets",
) -> Iterator[dict[str, Any]]:
    """Download SoundCloud tracks via `yt-dlp` and archive to S3/R2."""
    if _use_local_scrapes():
        return
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        for track in tracks:
            url = str(track.get("permalink_url") or "")
            track_id = str(track.get("id") or "")
            title = str(track.get("title") or "")
            if not url or not track_id:
                continue
            downloaded_file = download_track(url, temp_path)
            if not downloaded_file:
                continue
            try:
                file_size = downloaded_file.stat().st_size
                r2_url, r2_key = _upload_audio_to_s3(
                    downloaded_file, track_id, r2_bucket=r2_bucket
                )
                yield {
                    "track_id": track_id,
                    "title": title,
                    "soundcloud_url": url,
                    "r2_url": r2_url,
                    "r2_key": r2_key,
                    "file_size": file_size,
                    "duration_ms": int(track.get("duration_ms") or 0),
                    "format": downloaded_file.suffix.lstrip("."),
                    "bitrate": 320,
                }
            finally:
                if downloaded_file.exists():
                    downloaded_file.unlink()


@dlt.source(name="soundcloud_scraper")
def soundcloud_source(
    username: str = "aleyummusic",
    limit: int = 50,
):
    """Canonical SoundCloud DLT source supporting `USE_LOCAL_SCRAPES=true` and Crawl4AI."""
    cdir = _soundcloud_cache_dir()

    @dlt.resource(name="profile", write_disposition="merge", primary_key="id")
    def get_profile() -> Iterator[dict[str, Any]]:
        if _use_local_scrapes():
            p = cdir / f"profile_{username}.json"
            if p.exists():
                yield json.loads(p.read_text(encoding="utf-8"))
            else:
                yield {
                    "id": username,
                    "username": username,
                    "permalink_url": f"https://soundcloud.com/{username}",
                    "full_name": username.title(),
                    "description": "",
                    "avatar_url": "",
                    "followers_count": 0,
                    "followings_count": 0,
                    "track_count": 0,
                    "city": "",
                    "country": "IE",
                }
            return

        async def _fetch() -> SoundCloudProfile:
            scraper = SoundCloudScraper()
            try:
                return await scraper.scrape_profile(username)
            finally:
                await scraper.close()

        prof = asyncio.run(_fetch())
        row = asdict(prof)
        row.pop("tracks", None)
        yield row

    @dlt.resource(name="tracks", write_disposition="merge", primary_key="id")
    def get_tracks() -> Iterator[dict[str, Any]]:
        if _use_local_scrapes():
            p = cdir / f"tracks_{username}.json"
            if p.exists():
                items = json.loads(p.read_text(encoding="utf-8"))
                if isinstance(items, list):
                    yield from items[:limit]
            return

        async def _fetch() -> list[SoundCloudTrack]:
            scraper = SoundCloudScraper()
            try:
                return await scraper.scrape_tracks(username, limit=limit)
            finally:
                await scraper.close()

        for track in asyncio.run(_fetch()):
            yield asdict(track)

    return get_profile, get_tracks


async def scrape_soundcloud_profile(username: str = "aleyummusic") -> SoundCloudProfile:
    """Convenience coroutine to scrape a SoundCloud profile and tracks."""
    scraper = SoundCloudScraper()
    try:
        profile = await scraper.scrape_profile(username)
        profile.tracks = await scraper.scrape_tracks(username)
        return profile
    finally:
        await scraper.close()


def run_soundcloud_pipeline(
    username: str = "aleyummusic",
    destination: Any = None,
    dataset_name: str = "soundcloud_data",
) -> Any:
    """Run the SoundCloud profile & tracks DLT pipeline."""
    if destination is None:
        destination = get_ducklake_destination()
    pipeline = dlt.pipeline(
        pipeline_name=f"soundcloud_{username}",
        destination=destination,
        dataset_name=dataset_name,
        progress="log",
    )
    return pipeline.run(soundcloud_source(username=username))


def run_download_pipeline(
    username: str = "aleyummusic",
    destination: Any = "duckdb",
    dataset_name: str = "soundcloud_data",
    limit: int = 20,
) -> Any:
    """Scrape SoundCloud tracks and download/archive audio to S3/R2."""
    scraper = SoundCloudScraper()
    try:
        tracks = asyncio.run(scraper.scrape_tracks(username, limit=limit))
    finally:
        asyncio.run(scraper.close())

    track_dicts = [
        {
            "id": t.id,
            "title": t.title,
            "permalink_url": t.permalink_url,
            "duration_ms": t.duration_ms,
        }
        for t in tracks
        if t.permalink_url
    ]
    pipeline = dlt.pipeline(
        pipeline_name=f"soundcloud_downloads_{username}",
        destination=destination,
        dataset_name=dataset_name,
        progress="log",
    )
    return pipeline.run(download_tracks_to_r2(tracks=track_dicts))


__all__ = [
    "ALEYUM_SOUNDCLOUD_URL",
    "DownloadedTrack",
    "SoundCloudProfile",
    "SoundCloudScraper",
    "SoundCloudTrack",
    "download_track",
    "download_tracks_to_r2",
    "run_download_pipeline",
    "run_soundcloud_pipeline",
    "scrape_soundcloud_profile",
    "soundcloud_source",
]
