"""GitHub repos: latest release / tag and recent commits on the default branch."""

from __future__ import annotations

import functools
import os
import shutil
import subprocess

import httpx

from ..models import Snapshot, Source
from . import FetchError, now

API = "https://api.github.com"
DEFAULT_TRACK = ("releases", "commits")


@functools.cache
def _token() -> str | None:
    """GITHUB_TOKEN / GH_TOKEN, else the user's existing `gh` CLI login."""
    tok = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if tok:
        return tok
    if shutil.which("gh"):
        try:
            out = subprocess.run(
                ["gh", "auth", "token"], capture_output=True, text=True, timeout=10, check=False
            )
            return out.stdout.strip() or None
        except (OSError, subprocess.SubprocessError):
            return None
    return None


def _get(client: httpx.Client, path: str, **params: object) -> httpx.Response:
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    tok = _token()
    if tok:
        headers["Authorization"] = f"Bearer {tok}"
    resp = client.get(f"{API}{path}", headers=headers, params=params)
    if resp.status_code == 403 and resp.headers.get("x-ratelimit-remaining") == "0":
        raise FetchError("GitHub API rate limit exhausted (set GITHUB_TOKEN or `gh auth login`)")
    return resp


def fetch(source: Source, client: httpx.Client) -> Snapshot:
    repo = source.locator
    track = tuple(source.track) or DEFAULT_TRACK
    r = _get(client, f"/repos/{repo}")
    if r.status_code == 404:
        raise FetchError(f"repo not found: {repo}")
    r.raise_for_status()
    meta = r.json()
    branch = meta.get("default_branch", "main")

    summary: dict[str, object] = {
        "default_branch": branch,
        "pushed_at": meta.get("pushed_at"),
        "stars": meta.get("stargazers_count"),
        "archived": meta.get("archived"),
    }
    parts: list[str] = []
    version_label: str | None = None
    lines: list[str] = []

    if "releases" in track:
        rr = _get(client, f"/repos/{repo}/releases/latest")
        if rr.status_code == 200:
            rel = rr.json()
            version_label = rel.get("tag_name")
            summary["latest_release"] = {
                "tag": rel.get("tag_name"),
                "name": rel.get("name"),
                "published_at": rel.get("published_at"),
                "url": rel.get("html_url"),
            }
            parts.append(f"rel={version_label}")
            lines.append(f"release {version_label} ({rel.get('published_at')})")
            body = (rel.get("body") or "").strip()
            if body:
                summary["release_notes_preview"] = body[:2000]
        elif rr.status_code != 404:
            rr.raise_for_status()

    if "tags" in track or ("releases" in track and version_label is None):
        rt = _get(client, f"/repos/{repo}/tags", per_page=1)
        if rt.status_code == 200 and rt.json():
            tag = rt.json()[0]["name"]
            version_label = version_label or tag
            summary["latest_tag"] = tag
            parts.append(f"tag={tag}")
            lines.append(f"tag {tag}")

    if "commits" in track:
        rc = _get(client, f"/repos/{repo}/commits", sha=branch, per_page=10)
        rc.raise_for_status()
        commits = [
            {
                "sha": c["sha"][:12],
                "date": c["commit"]["committer"]["date"],
                "message": c["commit"]["message"].splitlines()[0][:160],
            }
            for c in rc.json()
        ]
        summary["recent_commits"] = commits
        if commits:
            parts.append(f"head={commits[0]['sha']}")
            lines.extend(f"{c['sha']} {c['date']} {c['message']}" for c in commits)

    if not parts:
        parts.append(f"pushed={meta.get('pushed_at')}")
    return Snapshot(
        source_id=source.id,
        taken_at=now(),
        fingerprint="|".join(parts),
        version_label=version_label,
        url=meta.get("html_url"),
        summary=summary,
        content="\n".join(lines),
    )
