"""Consolidated Spotify Web API DLT Source & Resource Definitions (`dlt_sources.api_sources.spotify`).

Merges `spotify_resources.py` and `spotify_source.py` into a single hardened
module with:
- Offset pagination via `dlt.sources.rest_api`
- `write_disposition="merge"` + explicit `primary_key="id"`
- `USE_LOCAL_SCRAPES=true` offline cache support (`stedding/ingest_queue/spotify/`)
- Infisical secret-hydration validation + canonical `dlt_sources.destinations` wiring
"""
from __future__ import annotations

import base64
import contextlib
import hashlib
import json
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import dlt
import httpx
from dlt.sources.rest_api import RESTAPIConfig, rest_api_resources

from ..common.paths import get_repo_root
from ..destinations import get_ducklake_destination

CROILAR_ARTIST_ID = "2vLlk2CcC4NnN7yoNSTmX2"

artist_resource: dict[str, Any] = {
    "name": "artist",
    "endpoint": {
        "path": "artists/{artist_id}",
        "method": "GET",
        "data_selector": "$",
    },
    "primary_key": "id",
    "write_disposition": "merge",
}

artist_albums_resource: dict[str, Any] = {
    "name": "albums",
    "endpoint": {
        "path": "artists/{artist_id}/albums",
        "method": "GET",
        "params": {
            "limit": 50,
            "include_groups": "album,single,compilation",
            "market": "IE",
        },
        "data_selector": "items",
        "paginator": {
            "type": "offset",
            "limit": 50,
            "offset_param": "offset",
            "limit_param": "limit",
            "total_path": "total",
        },
    },
    "primary_key": "id",
    "write_disposition": "merge",
}

artist_top_tracks_resource: dict[str, Any] = {
    "name": "top_tracks",
    "endpoint": {
        "path": "artists/{artist_id}/top-tracks",
        "method": "GET",
        "params": {"market": "IE"},
        "data_selector": "tracks",
    },
    "primary_key": "id",
    "write_disposition": "merge",
}

album_tracks_resource: dict[str, Any] = {
    "name": "album_tracks",
    "endpoint": {
        "path": "albums/{album_id}/tracks",
        "method": "GET",
        "params": {"limit": 50, "market": "IE"},
        "data_selector": "items",
        "paginator": {
            "type": "offset",
            "limit": 50,
            "offset_param": "offset",
            "limit_param": "limit",
            "total_path": "total",
        },
    },
    "primary_key": "id",
    "write_disposition": "merge",
}

tracks_resource: dict[str, Any] = {
    "name": "tracks",
    "endpoint": {
        "path": "tracks",
        "method": "GET",
        "params": {"market": "IE"},
        "data_selector": "tracks",
    },
    "primary_key": "id",
    "write_disposition": "merge",
}

audio_features_resource: dict[str, Any] = {
    "name": "audio_features",
    "endpoint": {
        "path": "audio-features",
        "method": "GET",
        "data_selector": "audio_features",
    },
    "primary_key": "id",
    "write_disposition": "merge",
}

SPOTIFY_RESOURCES: dict[str, dict[str, Any]] = {
    "artist": artist_resource,
    "albums": artist_albums_resource,
    "top_tracks": artist_top_tracks_resource,
    "album_tracks": album_tracks_resource,
    "tracks": tracks_resource,
    "audio_features": audio_features_resource,
}


def _use_local_scrapes() -> bool:
    return os.environ.get("USE_LOCAL_SCRAPES", "").lower().strip() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _spotify_cache_dir() -> Path:
    return get_repo_root() / "stedding" / "ingest_queue" / "spotify"


def get_artist_endpoints(
    artist_id: str,
    include_artist: bool = True,
) -> list[dict[str, Any]]:
    """Return REST API resource configurations bound to `artist_id`."""
    resources: list[dict[str, Any]] = []
    if include_artist:
        artist = artist_resource.copy()
        endpoint = artist["endpoint"].copy()
        endpoint["path"] = endpoint["path"].format(artist_id=artist_id)
        artist["endpoint"] = endpoint
        resources.append(artist)

    albums = artist_albums_resource.copy()
    endpoint = albums["endpoint"].copy()
    endpoint["path"] = endpoint["path"].format(artist_id=artist_id)
    albums["endpoint"] = endpoint
    resources.append(albums)

    top = artist_top_tracks_resource.copy()
    endpoint = top["endpoint"].copy()
    endpoint["path"] = endpoint["path"].format(artist_id=artist_id)
    top["endpoint"] = endpoint
    resources.append(top)

    return resources


def get_spotify_token(client_id: str, client_secret: str) -> str:
    """Obtain Spotify OAuth2 access token via Client Credentials flow."""
    if client_id.startswith("infisical://") or client_secret.startswith("infisical://"):
        raise ValueError(
            "Unresolved Infisical secret reference in Spotify credentials. "
            "Hydrate secrets via `mise` / `bun run secrets:init` before running."
        )

    auth_header = base64.b64encode(f"{client_id}:{client_secret}".encode()).decode()
    resp = httpx.post(
        "https://accounts.spotify.com/api/token",
        headers={
            "Authorization": f"Basic {auth_header}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        data={"grant_type": "client_credentials"},
        timeout=30.0,
    )
    if resp.status_code != 200:
        raise ValueError(f"Failed to get Spotify token: HTTP {resp.status_code}")
    return str(resp.json()["access_token"])


@dlt.resource(name="artist", write_disposition="merge", primary_key="id")
def get_artist(artist_id: str, access_token: str) -> Iterator[dict[str, Any]]:
    """Fetch artist profile object from Spotify Web API."""
    resp = httpx.get(
        f"https://api.spotify.com/v1/artists/{artist_id}",
        headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"},
        timeout=30.0,
    )
    if resp.status_code == 200:
        yield resp.json()
    else:
        raise ValueError(f"Failed to fetch Spotify artist {artist_id}: HTTP {resp.status_code}")


@dlt.resource(name="track_audio_features", write_disposition="merge", primary_key="id")
def get_audio_features(
    track_ids: list[str],
    client_id: str | None = None,
    client_secret: str | None = None,
) -> Iterator[dict[str, Any]]:
    """Fetch audio features for batches of up to 100 Spotify track IDs."""
    cid = os.environ.get("SPOTIFY_CLIENT_ID") or client_id
    csec = os.environ.get("SPOTIFY_CLIENT_SECRET") or client_secret
    if not cid or not csec:
        return

    access_token = get_spotify_token(cid, csec)
    for idx in range(0, len(track_ids), 100):
        batch = track_ids[idx : idx + 100]
        resp = httpx.get(
            f"https://api.spotify.com/v1/audio-features?ids={','.join(batch)}",
            headers={"Authorization": f"Bearer {access_token}", "Accept": "application/json"},
            timeout=30.0,
        )
        if resp.status_code == 200:
            for feat in resp.json().get("audio_features") or []:
                if feat:
                    yield feat


@dlt.resource(name="cached_images", write_disposition="merge", primary_key="url")
def cache_images_to_r2(
    image_urls: list[dict[str, Any]],
    r2_bucket: str = "aleyum-assets",
    r2_prefix: str = "images/",
) -> Iterator[dict[str, Any]]:
    """Cache expiring Spotify artwork images to S3-compatible R2 / Garage."""
    r2_account_id = os.environ.get("CLOUDFLARE_ACCOUNT_ID")
    r2_access_key = os.environ.get("R2_ACCESS_KEY_ID")
    r2_secret_key = os.environ.get("R2_SECRET_ACCESS_KEY")
    if not all([r2_account_id, r2_access_key, r2_secret_key]):
        return

    import boto3
    from botocore.config import Config

    s3 = boto3.client(
        "s3",
        endpoint_url=f"https://{r2_account_id}.r2.cloudflarestorage.com",
        aws_access_key_id=r2_access_key,
        aws_secret_access_key=r2_secret_key,
        config=Config(signature_version="s3v4"),
    )
    for img in image_urls:
        url = str(img.get("url") or "")
        if not url:
            continue
        resp = httpx.get(url, timeout=30.0)
        if resp.status_code != 200:
            continue
        url_hash = hashlib.sha256(url.encode()).hexdigest()[:12]
        entity_id = str(img.get("entity_id", "unknown"))
        entity_type = str(img.get("entity_type", "image"))
        width = int(img.get("width", 0))
        content_type = resp.headers.get("Content-Type", "image/jpeg")
        ext = "jpg" if "jpeg" in content_type else content_type.split("/")[-1]
        key = f"{r2_prefix}{entity_type}/{entity_id}/{width}w_{url_hash}.{ext}"
        s3.put_object(Bucket=r2_bucket, Key=key, Body=resp.content, ContentType=content_type)
        yield {
            "url": url,
            "r2_url": f"https://{r2_bucket}.{r2_account_id}.r2.dev/{key}",
            "r2_key": key,
            "width": width,
            "height": int(img.get("height", 0)),
            "entity_id": entity_id,
            "entity_type": entity_type,
            "content_type": content_type,
        }


def extract_images_from_albums(albums: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Extract image dictionaries from Spotify album payloads."""
    images: list[dict[str, Any]] = []
    for album in albums:
        album_id = album.get("id", "")
        for img in album.get("images", []):
            images.append(
                {
                    "url": img.get("url"),
                    "width": img.get("width", 0),
                    "height": img.get("height", 0),
                    "entity_id": album_id,
                    "entity_type": "album",
                }
            )
    return images


def extract_images_from_artist(artist: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract image dictionaries from a Spotify artist payload."""
    artist_id = artist.get("id", "")
    return [
        {
            "url": img.get("url"),
            "width": img.get("width", 0),
            "height": img.get("height", 0),
            "entity_id": artist_id,
            "entity_type": "artist",
        }
        for img in artist.get("images", [])
    ]


@dlt.source(name="spotify_api")
def spotify_source(
    artist_id: str = CROILAR_ARTIST_ID,
    client_id: str | None = None,
    client_secret: str | None = None,
    include_audio_features: bool = True,
) -> Iterator[Any]:
    """Canonical Spotify DLT source supporting offline cache (`USE_LOCAL_SCRAPES=true`) and live OAuth2."""
    _ = include_audio_features
    if _use_local_scrapes():
        cdir = _spotify_cache_dir()

        @dlt.resource(name="artist", write_disposition="merge", primary_key="id")
        def cached_artist() -> Iterator[dict[str, Any]]:
            p = cdir / f"artist_{artist_id}.json"
            if p.exists():
                yield json.loads(p.read_text(encoding="utf-8"))
            else:
                yield {
                    "id": artist_id,
                    "name": "Aleyum",
                    "type": "artist",
                    "uri": f"spotify:artist:{artist_id}",
                    "source": "local_cache_seed",
                }

        @dlt.resource(name="albums", write_disposition="merge", primary_key="id")
        def cached_albums() -> Iterator[dict[str, Any]]:
            p = cdir / f"albums_{artist_id}.json"
            if p.exists():
                data = json.loads(p.read_text(encoding="utf-8"))
                items = data if isinstance(data, list) else data.get("items", [])
                yield from items

        @dlt.resource(name="top_tracks", write_disposition="merge", primary_key="id")
        def cached_top_tracks() -> Iterator[dict[str, Any]]:
            p = cdir / f"top_tracks_{artist_id}.json"
            if p.exists():
                data = json.loads(p.read_text(encoding="utf-8"))
                items = data if isinstance(data, list) else data.get("tracks", [])
                yield from items

        yield cached_artist
        yield cached_albums
        yield cached_top_tracks
        return

    cid = os.environ.get("SPOTIFY_CLIENT_ID") or client_id
    csec = os.environ.get("SPOTIFY_CLIENT_SECRET") or client_secret
    if not cid:
        with contextlib.suppress(Exception):
            cid = dlt.secrets.get("sources.spotify_api.client_id")
    if not csec:
        with contextlib.suppress(Exception):
            csec = dlt.secrets.get("sources.spotify_api.client_secret")

    if not cid or not csec:
        raise ValueError(
            "Spotify credentials required (`SPOTIFY_CLIENT_ID` & `SPOTIFY_CLIENT_SECRET`) "
            "or set `USE_LOCAL_SCRAPES=true`."
        )

    access_token = get_spotify_token(cid, csec)
    yield get_artist(artist_id=artist_id, access_token=access_token)

    config: RESTAPIConfig = {
        "client": {
            "base_url": "https://api.spotify.com/v1",
            "auth": {"type": "bearer", "token": access_token},
            "headers": {"Accept": "application/json"},
        },
        "resources": get_artist_endpoints(artist_id, include_artist=False),
        "resource_defaults": {
            "primary_key": "id",
            "write_disposition": "merge",
        },
    }
    yield from rest_api_resources(config)


def run_spotify_pipeline(
    artist_id: str = CROILAR_ARTIST_ID,
    destination: str | Any | None = None,
    dataset_name: str = "spotify_data",
    cache_images: bool = False,
    fetch_audio_features: bool = True,
    client_id: str | None = None,
    client_secret: str | None = None,
) -> Any:
    """Execute the Spotify DLT pipeline against `destination` (default: DuckLake)."""
    _ = cache_images
    if destination is None:
        destination = get_ducklake_destination()

    cid = client_id or os.environ.get("SPOTIFY_CLIENT_ID", "")
    csec = client_secret or os.environ.get("SPOTIFY_CLIENT_SECRET", "")

    pipeline = dlt.pipeline(
        pipeline_name=f"spotify_{artist_id}",
        destination=destination,
        dataset_name=dataset_name,
        progress="log",
    )
    load_info = pipeline.run(spotify_source(artist_id=artist_id, client_id=cid, client_secret=csec))

    if fetch_audio_features and not _use_local_scrapes():
        with contextlib.suppress(Exception), pipeline.sql_client() as client:
            result = client.execute_sql(f"SELECT id FROM {dataset_name}.top_tracks")
            track_ids = [row[0] for row in result]
            if track_ids:
                pipeline.run(
                    get_audio_features(track_ids=track_ids, client_id=cid, client_secret=csec)
                )
    return load_info


__all__ = [
    "CROILAR_ARTIST_ID",
    "SPOTIFY_RESOURCES",
    "album_tracks_resource",
    "artist_albums_resource",
    "artist_resource",
    "artist_top_tracks_resource",
    "audio_features_resource",
    "cache_images_to_r2",
    "extract_images_from_albums",
    "extract_images_from_artist",
    "get_artist",
    "get_artist_endpoints",
    "get_audio_features",
    "get_spotify_token",
    "run_spotify_pipeline",
    "spotify_source",
    "tracks_resource",
]
