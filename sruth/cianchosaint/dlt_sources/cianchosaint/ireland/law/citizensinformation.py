# CIANCHOSAINT wholesale-copy of cianfhoghlaim/cianfhoghlaim @ main branch.
#
# Original: cianfhoghlaim/cianfhoghlaim (per the openspec/changes/cianchosaint-repo-bootstrap-v2/specs/cianchosaint-bootstrap-v2/spec.md).
# Migrated to cianchosaint: 2026-08-23
# Licence: BUSL-1.1 (per LICENSE.md)
#
# This file is part of the cianchosaint DLT Irish law source family.
# It is a wholesale-copy of the corresponding Cianfhoghlaim file at
# dlt_sources/cianchosaint/ireland/law/<X>.py, with the destination
# path renamed to dlt_sources/cianchosaint/ireland/law/<X>.py.
#
# Source URLs (e.g. irishstatutebook.ie/eli/<year>/act/<number>/enacted/en/xml)
# are verbatim from the Cianfhoghlaim version. The Irish Statute
# Book / Courts.ie / Department of Justice / Citizens Information /
# Law Reform Commission / Workplace Relations / Injuries Board / GOV.IE
# legal content is public-sector OSINT and falls within the cianchosaint
# OSINT allowlist (per the cianchosaint-repo-foundation-v1 openspec
# change, Requirement: OSINT source URL allowlist).
#
# The wholesale-copy preserves the original implementation including
# the @dlt.source + @dlt.resource decorators + the SOURCE_BASE URLs +
# the content-hash + metadata extraction patterns.

"""
cianfhoghlaim.cianfhoghlaim.dlt.british_isles.ireland.law.citizensinformation
— Citizens Information Board (CIB) of Ireland.

Source: `https://www.citizensinformation.ie/en/` — the plain-English
rights / entitlements / appeals articles that the public uses to navigate
Irish law. Covers categories:

- Justice (criminal, civil, family, immigration, asylum)
- Employment (rights at work, contracts, dismissals, equality)
- Social welfare (entitlements, appeals)
- Housing (tenancies, evictions, homelessness)
- Health (medical cards, hospital charges, complaints)
- Consumer (rights, returns, warranties)
- Money and tax (entitlements, PRSI, USC)

Covers 1 DLT resource:

- `articles` — CIB articles merged on `url`

Honours `USE_LOCAL_SCRAPES=true` falling back to
`stedding/ingest_queue/citizensinformation.ie/`.
"""
from __future__ import annotations
import dlt


from collections.abc import Iterator
from typing import Any

import structlog

import dlt_sources

logger = structlog.get_logger(__name__)

from dlt_sources.british_isles.ireland.education.curriculum import (  # type: ignore[import-not-found]
    _crawl_source,
)

CIB_BASE = "https://www.citizensinformation.ie/en"

# The 7 canonical CIB categories (en/ paths only — Irish GA deferred to v2)
CIB_ARTICLE_PATHS = [
    "/justice/*",
    "/employment/*",
    "/social-welfare/*",
    "/housing/*",
    "/health/*",
    "/consumer/*",
    "/money-and-tax/*",
    "/births-deaths-marriages/*",
    "/moving-country/*",
    "/government-in-ireland/*",
    "/environmental-information/*",
]


def _crawl_citizensinfo_articles(max_pages: int = 400) -> Iterator[dict[str, Any]]:
    """Crawl CIB articles across all 7+ categories.

    Each article URL maps to one row with `nation`, `domain`,
    `entity`, `entity_type`, and the Pydantic v2 fn `b.ExtractCitizensInfoArticle`
    extracts the structured fields in L2.
    """
    for page in _crawl_source(
        source_name="citizensinfo.articles",
        base_url=CIB_BASE,
        include_paths=CIB_ARTICLE_PATHS,
        max_pages=max_pages,
        max_depth=4,
    ):
        page["nation"] = "ie"
        page["domain"] = "law"
        page["entity"] = "citizensinfo"
        page["entity_type"] = "article"
        yield page


@dlt.source(name="citizensinformation")
def citizensinformation_source(max_pages: int = 400):
    """DLT source for the Citizens Information Board (CIB).

    Returns 1 resource:

    - `articles` — CIB rights/entitlements/appeals articles
    """

    @dlt.resource(
        name="articles",
        write_disposition="merge",
        primary_key=["url"],
    )
    def articles():
        yield from _crawl_citizensinfo_articles(max_pages=max_pages)

    return articles
