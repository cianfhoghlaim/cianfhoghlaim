"""Opt-in MCPToolset builders for Google ADK infra & research agents.

All toolsets are **disabled by default** and gated by explicit env vars:
- ``ADK_ENABLE_CRAWL4AI_MCP=1`` -> local Crawl4AI 0.9.6 Streamable HTTP
  (``http://127.0.0.1:11235/mcp`` or ``CRAWL4AI_MCP_URL``)
- ``ADK_ENABLE_CODEOLAS_MCP=1`` -> local Códeolas stdio MCP server

``chrome-cdp`` (``:9222``) is intentionally **never** attached autonomously:
interactive SSO troubleshooting remains strictly HITL.
"""

from __future__ import annotations

import logging
import os
import sys
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_CRAWL4AI_MCP_URL = "http://127.0.0.1:11235/mcp"


def _is_enabled(env_name: str) -> bool:
    return os.getenv(env_name, "").strip().lower() in {"1", "true", "yes", "on"}


def build_infra_mcp_toolsets() -> list[Any]:
    """Return enabled read-only/research ADK ``MCPToolset`` instances.

    Returns ``[]`` safely whenever flags are unset or optional ADK MCP
    dependencies are unavailable.
    """
    want_crawl4ai = _is_enabled("ADK_ENABLE_CRAWL4AI_MCP")
    want_codeolas = _is_enabled("ADK_ENABLE_CODEOLAS_MCP")
    if not (want_crawl4ai or want_codeolas):
        return []

    try:
        from google.adk.tools.mcp_tool.mcp_session_manager import (
            StdioConnectionParams,
            StreamableHTTPConnectionParams,
        )
        from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset
        from mcp import StdioServerParameters
    except ImportError as exc:
        logger.warning("ADK MCPToolset dependencies unavailable: %s", exc)
        return []

    toolsets: list[Any] = []

    if want_crawl4ai:
        mcp_url = os.getenv("CRAWL4AI_MCP_URL", DEFAULT_CRAWL4AI_MCP_URL).strip()
        headers: dict[str, str] = {}
        token = os.getenv("CRAWL4AI_API_TOKEN", "").strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"
        toolsets.append(
            MCPToolset(
                connection_params=StreamableHTTPConnectionParams(
                    url=mcp_url,
                    headers=headers or None,
                )
            )
        )

    if want_codeolas:
        toolsets.append(
            MCPToolset(
                connection_params=StdioConnectionParams(
                    server_params=StdioServerParameters(
                        command=sys.executable,
                        args=["-m", "cianfhoghlaim.codeolas.mcp_server"],
                    )
                )
            )
        )

    return toolsets


__all__ = ["DEFAULT_CRAWL4AI_MCP_URL", "build_infra_mcp_toolsets"]
