"""Shared runtime helpers for the Cianfhoghlaim Jupyter & Colab notebook fleet.

Replaces `marimo_patterns.py` for `.ipynb` and Jupytext `# %%` notebooks while
keeping full compatibility with `notebooks/_shared/db.py`,
`notebooks/_shared/schema.py`, `notebooks/_shared/duckdb_modern.py`, and
`notebooks/_shared/ragas_gauge.py` (`anywidget.AnyWidget`).
"""

from __future__ import annotations

import hmac
import hashlib
import json
import os
import urllib.request
from typing import Any

from IPython.display import Markdown, display

from notebooks._shared.marimo_patterns import (
    LITELLM_BASE_URL,
    RAGAS_PASS_THRESHOLD,
    cli_argparser_biep,
    cli_payload_to_output,
    ragas_color,
    ragas_status_emoji,
    setup_biep_registry_header,
)

__all__ = [
    "LITELLM_BASE_URL",
    "RAGAS_PASS_THRESHOLD",
    "cli_argparser_biep",
    "cli_payload_to_output",
    "display_arrow_df",
    "display_md",
    "publish_run_to_convex",
    "ragas_color",
    "ragas_gauge_widget",
    "ragas_status_emoji",
    "setup_biep_registry_header",
    "tabbed_jupyter_console",
]


def display_md(text: str) -> None:
    """Render Markdown inside JupyterLab, VS Code/Antigravity, or Colab."""
    display(Markdown(text))


def display_arrow_df(obj: Any, max_rows: int = 50) -> None:
    """Display a PyArrow Table, Ibis expression, or pandas DataFrame cleanly."""
    if hasattr(obj, "to_pandas"):
        df = obj.to_pandas()
    elif hasattr(obj, "execute"):
        df = obj.limit(max_rows).execute()
    else:
        df = obj
    if hasattr(df, "head"):
        display(df.head(max_rows))
    else:
        display(df)


def tabbed_jupyter_console(tabs: dict[str, Any], label: str = "Cianfhoghlaim Workbench") -> Any:
    """Render interactive tabs using ipywidgets when available, else Markdown sections."""
    try:
        import ipywidgets as widgets

        children = []
        titles = []
        for title, content in tabs.items():
            out = widgets.Output()
            with out:
                if isinstance(content, str):
                    display(Markdown(content))
                else:
                    display(content)
            children.append(out)
            titles.append(title)
        tab = widgets.Tab(children=children)
        for idx, title in enumerate(titles):
            tab.set_title(idx, title)
        return tab
    except ImportError:
        for title, content in tabs.items():
            display(Markdown(f"### {title}"))
            display(Markdown(content) if isinstance(content, str) else content)
        return None


def ragas_gauge_widget(score: float, history: list[float] | None = None) -> Any:
    """Return the shared `anywidget` RAGAS gauge (works identically in Jupyter & Colab)."""
    from notebooks._shared.ragas_gauge import RAGASGaugeWidget

    return RAGASGaugeWidget(score=float(score), history=list(history or [float(score)]))


def publish_run_to_convex(
    notebook_slug: str,
    status: str,
    cell_outputs: list[dict[str, Any]] | None = None,
    params: dict[str, Any] | None = None,
    adk_run_id: str | None = None,
) -> bool:
    """Push notebook execution telemetry to self-hosted Convex `/api/notebooks/ingest`.

    Silently returns `False` when `CONVEX_SITE_URL` is unset (e.g. offline/Colab).
    """
    site_url = os.getenv("CONVEX_SITE_URL", "").rstrip("/")
    secret = os.getenv("CONVEX_INGEST_SECRET", "")
    if not site_url:
        return False

    payload = json.dumps(
        {
            "notebook_slug": notebook_slug,
            "status": status,
            "params": params or {},
            "adk_run_id": adk_run_id,
            "cell_outputs": (cell_outputs or [])[:64],
        }
    ).encode("utf-8")

    headers = {"Content-Type": "application/json"}
    if secret:
        sig = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
        headers["X-Convex-Ingest-Signature"] = f"sha256={sig}"

    req = urllib.request.Request(
        f"{site_url}/api/notebooks/ingest",
        data=payload,
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return 200 <= resp.status < 300
    except Exception:
        return False
