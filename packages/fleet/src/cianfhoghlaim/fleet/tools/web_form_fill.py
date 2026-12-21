"""web_form_fill — Auto-fill forms online via Playwright MCP.

Routes through Playwright MCP for browser automation. Allows Google DeepMind ADK
and Paseo agents to fill out web forms in controlled workflows.
"""
from __future__ import annotations

import os
from typing import Any

import httpx

PLAYWRIGHT_MCP_URL = os.environ.get("PLAYWRIGHT_MCP_URL", "http://playwright-mcp:8080")
TIMEOUT_SECONDS = int(os.environ.get("PLAYWRIGHT_TIMEOUT_SECONDS", "60"))


async def web_form_fill(url: str, fields: dict[str, str]) -> dict[str, Any]:
    """Fill out a web form using Playwright browser automation."""
    payload = {
        "action": "fill_form",
        "url": url,
        "fields": fields,
        "wait_for": "networkidle",
        "screenshot": True,
    }

    async with httpx.AsyncClient(timeout=TIMEOUT_SECONDS) as client:
        resp = await client.post(
            f"{PLAYWRIGHT_MCP_URL}/v1/browser/fill_form",
            json=payload,
        )
        resp.raise_for_status()
        result = resp.json()

    return {
        "screenshot": result.get("screenshot", ""),
        "submitted": result.get("submitted", True),
    }


__all__ = ["PLAYWRIGHT_MCP_URL", "TIMEOUT_SECONDS", "web_form_fill"]
