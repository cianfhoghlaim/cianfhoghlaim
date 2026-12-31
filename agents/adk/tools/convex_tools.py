"""Google ADK 2.16+ tools for querying and publishing to self-hosted Convex."""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

from notebooks._shared.jupyter_patterns import publish_run_to_convex


def get_convex_health() -> dict[str, Any]:
    """Check self-hosted Convex backend `/version` health endpoint."""
    url = os.getenv("CONVEX_URL", "https://convex.cianfhoghlaim.ie").rstrip("/")
    try:
        with urllib.request.urlopen(f"{url}/version", timeout=5) as resp:
            return {"ok": resp.status == 200, "url": url, "body": resp.read().decode("utf-8", "ignore")[:200]}
    except Exception as exc:
        return {"ok": False, "url": url, "error": str(exc)}


def publish_notebook_run_to_convex(
    notebook_slug: str,
    status: str,
    adk_run_id: str = "",
    summary: str = "",
) -> dict[str, Any]:
    """Publish a notebook run status event to self-hosted Convex `notebook_runs`."""
    ok = publish_run_to_convex(
        notebook_slug=notebook_slug,
        status=status,
        adk_run_id=adk_run_id or None,
        cell_outputs=[{"cell_type": "markdown", "source": summary}] if summary else [],
    )
    return {"ok": ok, "notebook_slug": notebook_slug, "status": status}


def list_convex_notebooks_catalog() -> dict[str, Any]:
    """Query self-hosted Convex HTTP endpoint for the notebook catalog summary."""
    site_url = os.getenv("CONVEX_SITE_URL", "https://convex-site.cianfhoghlaim.ie").rstrip("/")
    try:
        with urllib.request.urlopen(f"{site_url}/api/notebooks/catalog", timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return {"ok": False, "error": str(exc)}
