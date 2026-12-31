"""Pydantic v2 browser extraction schemas for `sruth_browser`."""
from __future__ import annotations

from pydantic import Field
from cianfhoghlaim.structured_output import StructuredModel


class WebPageContent(StructuredModel):
    url: str = Field(description="Source URL of the page")
    title: str = Field(description="Page title")
    description: str | None = Field(default=None, description="Meta description or summary")
    main_content: str = Field(description="Primary text content")
    author: str | None = Field(default=None, description="Content author if available")
    published_date: str | None = Field(default=None, description="Publication date if available")
    modified_date: str | None = Field(default=None, description="Last modified date if available")
    language: str = Field(default="en", description="Content language code (e.g., en, ga)")


class NavigationLink(StructuredModel):
    text: str = Field(description="Link text")
    href: str = Field(description="Link URL")
    is_internal: bool = Field(description="Whether link is internal to the site")
    category: str | None = Field(default=None, description="Navigation category")


class SiteStructure(StructuredModel):
    root_url: str = Field(description="Root URL of the site")
    pages: list[NavigationLink] = Field(default_factory=list, description="Discovered pages")
    sitemap_url: str | None = Field(default=None, description="URL to sitemap.xml if found")
    robots_txt: str | None = Field(default=None, description="Contents of robots.txt if found")
    total_pages: int = Field(default=0, description="Total pages discovered")
