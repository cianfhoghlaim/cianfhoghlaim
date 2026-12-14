"""Shallow-clone / refresh upstream GitHub repositories marked ``clone: true``.

Clones live under ``stedding/codeolas/repos/<source.id>/`` (gitignored, local
only) and are indexed incrementally by CocoIndex ``UpstreamCodeIndex``.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from .models import Source, SourceKind
from .paths import repos_dir


def repo_path(source: Source) -> Path:
    return repos_dir() / source.id


def sync_repo(source: Source) -> Path | None:
    """Shallow-clone (depth 1) or fast-forward fetch an upstream repo.

    Returns the repo directory if cloned or updated, or ``None`` if not a
    ``clone: true`` GitHub source.
    """
    if source.kind != SourceKind.GITHUB_REPO or not source.clone:
        return None
    dest = repo_path(source)
    url = f"https://github.com/{source.locator}.git"
    if not (dest / ".git").is_dir():
        dest.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["git", "clone", "--depth", "1", "--single-branch", url, str(dest)],
            check=True,
            capture_output=True,
            text=True,
            timeout=300,
        )
        return dest
    subprocess.run(
        ["git", "-C", str(dest), "fetch", "--depth", "1", "origin"],
        check=True,
        capture_output=True,
        text=True,
        timeout=300,
    )
    subprocess.run(
        ["git", "-C", str(dest), "reset", "--hard", "FETCH_HEAD"],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return dest
