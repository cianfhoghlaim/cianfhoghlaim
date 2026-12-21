"""Backward-compatible Crawl4AI-first corpus builder (`agents.meaisinfhoghlaim.firecrawl_mcp.corpus`)."""
from __future__ import annotations

from agents.meaisinfhoghlaim.oss_browser_mcp.corpus import (
    BuildResult,
    build_education_corpus,
    build_package_corpus,
)

__all__ = ["BuildResult", "build_education_corpus", "build_package_corpus"]
