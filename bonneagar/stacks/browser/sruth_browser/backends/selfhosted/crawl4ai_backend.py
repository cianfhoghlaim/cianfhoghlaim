"""Crawl4AI v0.9.x backend for bulk extraction and URL mapping."""

import os
import time
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
import structlog

from ...config import BrowserConfig, get_config
from ...exceptions import BackendError, BackendTimeoutError
from ...browser_types import (
    BackendType,
    ExtractionFormat,
    ExtractionResult,
    InteractionResult,
    NavigationResult,
    ScreenshotResult,
)
from ..base import BrowserBackend

logger = structlog.get_logger()


def _extract_markdown(item: dict[str, Any]) -> str:
    """Extract markdown text from Crawl4AI v0.9.x result item."""
    md = item.get("markdown")
    if isinstance(md, dict):
        return str(md.get("fit_markdown") or md.get("raw_markdown") or "")
    if isinstance(md, str):
        return md
    return str(item.get("markdown_v2") or "")


def _extract_links(item: dict[str, Any]) -> list[str]:
    """Flatten Crawl4AI v0.9.x internal/external links dict to URL strings."""
    raw = item.get("links")
    urls: list[str] = []
    if isinstance(raw, dict):
        for group in ("internal", "external"):
            entries = raw.get(group, [])
            if isinstance(entries, list):
                for entry in entries:
                    if isinstance(entry, dict) and entry.get("href"):
                        urls.append(str(entry["href"]))
                    elif isinstance(entry, str):
                        urls.append(entry)
    elif isinstance(raw, list):
        for entry in raw:
            if isinstance(entry, dict) and entry.get("href"):
                urls.append(str(entry["href"]))
            elif isinstance(entry, str):
                urls.append(entry)
    return urls


def _parse_crawl_item(item: dict[str, Any]) -> dict[str, Any]:
    """Normalize a single Crawl4AI v0.9.x `/crawl` result entry."""
    content: dict[str, Any] = {}
    md = _extract_markdown(item)
    if md:
        content["markdown"] = md
    if item.get("html"):
        content["html"] = item["html"]
    if item.get("cleaned_html"):
        content["rawHtml"] = item.get("html") or item["cleaned_html"]
    if item.get("links"):
        content["links"] = _extract_links(item)
    if item.get("screenshot"):
        content["screenshot"] = item["screenshot"]
    if item.get("extracted_content") is not None:
        content["extracted"] = item["extracted_content"]
    return content


class Crawl4AIBackend(BrowserBackend):
    """Crawl4AI v0.9.x REST API backend for high-throughput extraction."""

    backend_type = BackendType.CRAWL4AI_LOCAL

    def __init__(self, config: BrowserConfig | None = None):
        self.config = config or get_config()
        self._client: httpx.AsyncClient | None = None

    def _auth_headers(self) -> dict[str, str]:
        """Build bearer auth header from CRAWL4AI_API_TOKEN (or CRAWL4AI_JWT_SECRET)."""
        token = (
            os.environ.get("CRAWL4AI_API_TOKEN")
            or os.environ.get("CRAWL4AI_JWT_SECRET")
            or ""
        ).strip()
        if token:
            return {"Authorization": f"Bearer {token}"}
        return {}

    async def initialize(self) -> None:
        """Initialize HTTP client for Crawl4AI v0.9.x API."""
        self._client = httpx.AsyncClient(
            base_url=self.config.crawl4ai_url,
            headers=self._auth_headers(),
            timeout=httpx.Timeout(self.config.extraction_timeout),
        )
        logger.info("crawl4ai_initialized", url=self.config.crawl4ai_url)

    async def close(self) -> None:
        """Close HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None

    async def health_check(self) -> bool:
        """Check Crawl4AI health endpoint."""
        try:
            if not self._client:
                return False
            response = await self._client.get("/health")
            return response.status_code == 200
        except Exception:
            return False

    async def navigate(
        self,
        url: str,
        *,
        wait_until: str = "load",
        timeout: float | None = None,
    ) -> NavigationResult:
        """Crawl4AI doesn't support stateful navigation. Use extract instead."""
        raise BackendError(
            "Crawl4AI is stateless. Use extract() for page content.",
            self.backend_type,
            retryable=False,
        )

    async def extract(
        self,
        url: str,
        *,
        formats: list[ExtractionFormat] | None = None,
        schema: dict[str, Any] | None = None,
        prompt: str | None = None,
        timeout: float | None = None,
    ) -> ExtractionResult:
        """Extract content using Crawl4AI v0.9.x `POST /crawl`."""
        if not self._client:
            raise BackendError("Crawl4AI not initialized", self.backend_type)

        formats = formats or [ExtractionFormat.MARKDOWN]
        start_time = time.perf_counter()

        try:
            crawler_params: dict[str, Any] = {
                "cache_mode": "enabled",
                "word_count_threshold": 0,
            }
            if ExtractionFormat.SCREENSHOT in formats:
                crawler_params["screenshot"] = True
            if schema or prompt:
                crawler_params["extraction_strategy"] = {
                    "type": "LLMExtractionStrategy",
                    "params": {
                        "schema": schema,
                        "instruction": prompt or "Extract structured data according to the schema.",
                    },
                }

            payload: dict[str, Any] = {
                "urls": [url],
                "crawler_config": {
                    "type": "CrawlerRunConfig",
                    "params": crawler_params,
                },
            }

            response = await self._client.post(
                "/crawl",
                json=payload,
                timeout=timeout or self.config.extraction_timeout,
            )
            response.raise_for_status()
            data = response.json()

            latency_ms = (time.perf_counter() - start_time) * 1000
            results = data.get("results") or []
            if not results:
                return ExtractionResult(
                    success=False,
                    url=url,
                    content={},
                    format=formats[0],
                    backend_used=self.backend_type,
                    latency_ms=latency_ms,
                    error="Empty results from Crawl4AI /crawl",
                )

            item = results[0]
            if not item.get("success", True):
                return ExtractionResult(
                    success=False,
                    url=url,
                    content={},
                    format=formats[0],
                    backend_used=self.backend_type,
                    latency_ms=latency_ms,
                    error=str(item.get("error_message") or "Crawl4AI extraction failed"),
                )

            content = _parse_crawl_item(item)
            return ExtractionResult(
                success=True,
                url=url,
                content=content,
                format=formats[0],
                backend_used=self.backend_type,
                latency_ms=latency_ms,
                metadata=item.get("metadata") or {},
            )

        except httpx.TimeoutException as e:
            raise BackendTimeoutError(
                self.backend_type,
                timeout or self.config.extraction_timeout,
            ) from e

        except httpx.HTTPStatusError as e:
            latency_ms = (time.perf_counter() - start_time) * 1000
            return ExtractionResult(
                success=False,
                url=url,
                content={},
                format=formats[0] if formats else ExtractionFormat.MARKDOWN,
                backend_used=self.backend_type,
                latency_ms=latency_ms,
                error=f"HTTP {e.response.status_code}: {e.response.text[:200]}",
            )

        except Exception as e:
            latency_ms = (time.perf_counter() - start_time) * 1000
            return ExtractionResult(
                success=False,
                url=url,
                content={},
                format=formats[0] if formats else ExtractionFormat.MARKDOWN,
                backend_used=self.backend_type,
                latency_ms=latency_ms,
                error=str(e),
            )

    async def map_site(
        self,
        url: str,
        *,
        search: str | None = None,
        limit: int = 100,
    ) -> list[str]:
        """Discover same-host URLs on a website using Crawl4AI `/crawl` links."""
        if not self._client:
            raise BackendError("Crawl4AI not initialized", self.backend_type)

        result = await self.extract(url, formats=[ExtractionFormat.LINKS])
        if not result.success:
            return []

        base_host = urlparse(url).netloc
        search_lower = search.lower() if search else None
        seen: set[str] = set()
        discovered: list[str] = []
        for raw_link in result.content.get("links", []):
            full = urljoin(url, raw_link)
            parsed = urlparse(full)
            if parsed.netloc and base_host and parsed.netloc != base_host:
                continue
            if search_lower and search_lower not in full.lower():
                continue
            if full not in seen:
                seen.add(full)
                discovered.append(full)
            if len(discovered) >= limit:
                break
        return discovered

    async def interact(
        self,
        action: str,
        *,
        selector: str | None = None,
        value: str | None = None,
        timeout: float | None = None,
    ) -> InteractionResult:
        """Crawl4AI doesn't support interactive operations."""
        raise BackendError(
            "Crawl4AI doesn't support interactions. Use CDP or Stagehand.",
            self.backend_type,
            retryable=False,
        )

    async def screenshot(
        self,
        *,
        url: str | None = None,
        full_page: bool = False,
        selector: str | None = None,
        timeout: float | None = None,
    ) -> ScreenshotResult:
        """Capture screenshot via Crawl4AI extraction."""
        if not url:
            raise BackendError(
                "URL required for Crawl4AI screenshot",
                self.backend_type,
                retryable=False,
            )

        result = await self.extract(
            url,
            formats=[ExtractionFormat.SCREENSHOT],
            timeout=timeout,
        )

        if not result.success or "screenshot" not in result.content:
            return ScreenshotResult(
                success=False,
                url=url,
                image_data="",
                width=0,
                height=0,
                backend_used=self.backend_type,
                latency_ms=result.latency_ms,
                error=result.error or "No screenshot in response",
            )

        return ScreenshotResult(
            success=True,
            url=url,
            image_data=result.content["screenshot"],
            format="png",
            width=1920,
            height=1080,
            backend_used=self.backend_type,
            latency_ms=result.latency_ms,
        )

    async def batch_extract(
        self,
        urls: list[str],
        *,
        formats: list[ExtractionFormat] | None = None,
        schema: dict[str, Any] | None = None,
        prompt: str | None = None,
        max_concurrent: int = 4,
    ) -> list[ExtractionResult]:
        """Extract from multiple URLs via Crawl4AI v0.9.x multi-URL `POST /crawl`."""
        if not self._client:
            raise BackendError("Crawl4AI not initialized", self.backend_type)

        if not urls:
            return []

        formats = formats or [ExtractionFormat.MARKDOWN]
        start_time = time.perf_counter()

        try:
            crawler_params: dict[str, Any] = {
                "cache_mode": "enabled",
                "word_count_threshold": 0,
            }
            if ExtractionFormat.SCREENSHOT in formats:
                crawler_params["screenshot"] = True
            if schema or prompt:
                crawler_params["extraction_strategy"] = {
                    "type": "LLMExtractionStrategy",
                    "params": {
                        "schema": schema,
                        "instruction": prompt or "Extract structured data according to the schema.",
                    },
                }

            payload: dict[str, Any] = {
                "urls": urls,
                "crawler_config": {
                    "type": "CrawlerRunConfig",
                    "params": crawler_params,
                },
            }

            concurrency = max(1, max_concurrent)
            response = await self._client.post(
                "/crawl",
                json=payload,
                timeout=max(self.config.extraction_timeout, self.config.extraction_timeout * len(urls) / concurrency),
            )
            response.raise_for_status()
            data = response.json()

            latency_ms = (time.perf_counter() - start_time) * 1000
            per_url_ms = latency_ms / len(urls)

            results: list[ExtractionResult] = []
            for item in data.get("results", []):
                ok = bool(item.get("success", False))
                results.append(
                    ExtractionResult(
                        success=ok,
                        url=str(item.get("url", "")),
                        content=_parse_crawl_item(item) if ok else {},
                        format=formats[0],
                        backend_used=self.backend_type,
                        latency_ms=per_url_ms,
                        metadata=item.get("metadata") or {},
                        error=item.get("error_message") or item.get("error"),
                    )
                )

            return results

        except Exception as e:
            latency_ms = (time.perf_counter() - start_time) * 1000
            return [
                ExtractionResult(
                    success=False,
                    url=url,
                    content={},
                    format=formats[0] if formats else ExtractionFormat.MARKDOWN,
                    backend_used=self.backend_type,
                    latency_ms=latency_ms,
                    error=str(e),
                )
                for url in urls
            ]
