"""
Shared helpers split from ireland/examinations.py

Phase 3D of openspec change.
"""

import contextlib
import logging
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

logger = logging.getLogger(__name__)

ALL_JC_SUBJECTS = [
    "mathematics", "english", "gaeilge", "science", "geography", "history",
    "french", "german", "spanish", "business-studies", "home-economics",
    "music", "graphics", "wood-technology", "visual-art", "classics",
    "religious-education",
]

ALL_LCA_SUBJECTS = [
    "english-and-communications",
    "mathematical-applications",
    "information-technology",
]

ALL_LC_SUBJECTS = [
    "mathematics", "english", "gaeilge", "biology", "chemistry", "physics",
    "geography", "history", "french", "german", "spanish", "accounting",
    "business", "economics", "art", "music", "home-economics", "computer-science",
    "agricultural-science", "applied-mathematics", "classical-studies",
    "construction-studies", "design-and-communication-graphics", "engineering",
    "italian", "japanese", "latin", "physical-education", "physics-and-chemistry",
    "politics-and-society", "religious-education", "technology",
]

def _crawl_examinations(
    content_type: str | None = None,
    max_pages: int = 100,
) -> Iterator[dict[str, Any]]:
    """Crawl examinations.ie reading from local bridged manifest with Firecrawl fallback."""
    from pathlib import Path
    manifest_path = Path("stedding/ingest_queue/unified_manifest.parquet")
    local_count = 0

    if manifest_path.exists():
        try:
            import pyarrow.parquet as pq
            table = pq.read_table(manifest_path)
            for row in table.to_pylist():
                if row.get("authority") == "examinations.ie":
                    if content_type and content_type != "exam_materials" and content_type not in row.get("relative_path", ""):
                        continue
                    local_count += 1
                    yield {
                        "url": f"file://{row['file_path']}",
                        "title": row.get("file_name"),
                        "description": f"{row.get('subject')} {row.get('level')} {row.get('document_type')}",
                        "file_path": row.get("file_path"),
                        "sha256": row.get("sha256"),
                        "subject": row.get("subject"),
                        "level": row.get("level"),
                        "document_type": row.get("document_type"),
                        "status": "local_corpus_hit",
                        "source": "examinations_manifest",
                        "crawled_at": datetime.now(UTC).isoformat(),
                    }
                    if local_count >= max_pages:
                        return
        except Exception:
            pass

    if local_count > 0:
        return

    from dlt_sources.common.firecrawl_source import crawl_website

    # Build include paths based on content type
    include_paths = []
    content_type_paths = {
        "examiner_reports": ["/archive/examiners_reports/"],
        "exam_materials": ["/exammaterialarchive/"],
        "statistics": ["/statistics/"],
        "circulars": ["/schools/circulars/"],
    }

    if content_type and content_type in content_type_paths:
        include_paths = content_type_paths[content_type]
    else:
        for paths in content_type_paths.values():
            include_paths.extend(paths)

    for page in crawl_website(
        base_url="https://www.examinations.ie",
        include_paths=include_paths,
        max_pages=max_pages,
        max_depth=3,
        formats=["markdown", "links"],
    ):
        status = page.get("status", "unknown")
        if status != "success":
            if "error" in page:
                logger.error("examinations_crawl_failed", error=page["error"])
            yield {
                "url": page.get("url", "https://www.examinations.ie"),
                "source": "examinations",
                "crawled_at": page.get("crawled_at", datetime.now(UTC).isoformat()),
                "status": status,
                **({"error": page["error"]} if "error" in page else {}),
            }
            continue
        yield {
            "url": page.get("url"),
            "title": page.get("title"),
            "description": page.get("description"),
            "markdown": page.get("markdown"),
            "links": page.get("links", []),
            "content_type": content_type,
            "source": "examinations",
            "crawled_at": page.get("crawled_at", datetime.now(UTC).isoformat()),
            "status": "success",
        }

def _get_exam_materials_browser(
    subjects: list[str],
    years: list[int],
    level: str,
    language: str,
    material_types: list[str] | None = None,
) -> Iterator[dict[str, Any]]:
    """
    Get exam materials using browser automation with session reuse.

    Uses scrape_materials_batch which initializes Stagehand once for all
    subjects instead of re-initializing per subject (~30s savings each).

    When USE_LOCAL_SCRAPES=true, skips browser automation entirely
    and yields a stub record indicating the skip.
    """
    # USE_LOCAL_SCRAPES: skip browser automation for testing/offline mode
    if os.environ.get("USE_LOCAL_SCRAPES", "").lower() == "true":
        logger.info("Skipping browser automation (USE_LOCAL_SCRAPES=true)")
        for subject in subjects:
            yield {
                "subject": subject,
                "year": 0,
                "level": level,
                "material_type": "skipped",
                "pdf_url": "",
                "status": "skipped_local_mode",
                "scraped_at": datetime.now(UTC).isoformat(),
            }
        return

    # Strategy: Try Playwright-native first (zero LLM cost, deterministic).
    # Fall back to Stagehand (LLM-driven) if Playwright fails.
    try:
        from sruth_browser.tools.examinations_scraper import (
            scrape_materials_playwright_sync,
        )
    except ImportError:
        scrape_materials_playwright_sync = None

    try:
        from sruth_browser.tools.examinations_scraper import (
            scrape_materials_batch_sync,
        )
    except ImportError:
        scrape_materials_batch_sync = None

    # Try Playwright-native first
    if scrape_materials_playwright_sync is not None:
        try:
            logger.info("Attempting Playwright-native scrape (zero LLM cost)")
            materials = scrape_materials_playwright_sync(
                subjects=subjects,
                years=years,
                level=level,
                language=language,
                material_types=material_types,
            )
            real_materials = [m for m in materials if m.pdf_url and m.content_hash != "error"]
            if real_materials:
                logger.info(f"Playwright-native succeeded: {len(real_materials)} materials")
                for material in materials:
                    record = material.to_dict()
                    if record.get("content_hash") == "error":
                        record["status"] = "error"
                        record["error"] = record.get("title", "unknown error")
                    else:
                        record["status"] = "success"
                    record["scraper"] = "playwright"
                    yield record
                return
            else:
                logger.warning("Playwright-native returned 0 real materials, falling back to Stagehand")
        except Exception as e:
            logger.warning(f"Playwright-native failed: {e}, falling back to Stagehand")

    # Fall back to Stagehand (LLM-driven)
    if scrape_materials_batch_sync is not None:
        try:
            logger.info("Attempting Stagehand LLM scrape")
            materials = scrape_materials_batch_sync(
                subjects=subjects,
                years=years,
                level=level,
                language=language,
                material_types=material_types,
            )

            for material in materials:
                record = material.to_dict()
                if record.get("material_type") == "paper" and record.get("content_hash") == "error":
                    record["status"] = "error"
                    record["error"] = record.get("title", "unknown error")
                else:
                    record["status"] = "success"
                record["scraper"] = "stagehand"
                yield record
            return

        except Exception as e:
            logger.error(f"batch_browser_scrape_failed: {e}")

    # No scraper available
    logger.error("No browser scraper available")
    for subject in subjects:
        yield {
            "subject": subject,
            "year": 0,
            "level": level,
            "material_type": "error",
            "pdf_url": "",
            "status": "no_scraper_available",
            "scraped_at": datetime.now(UTC).isoformat(),
        }

def _map_examiner_reports(max_urls: int = 500) -> Iterator[dict[str, Any]]:
    """Map examiner report PDF URLs from examinations.ie via OssBrowserRouter."""
    from dlt_sources.common.firecrawl_source import map_urls

    try:
        for url in map_urls(
            "https://www.examinations.ie",
            search="examiners_reports",
            max_urls=max_urls,
        ):
            if not url or ".pdf" not in url.lower():
                continue

            # Extract subject and year from URL if possible
            subject = None
            year = None

            # URLs like: /archive/examiners_reports/cer_2023/LC_English.pdf
            parts = url.split("/")
            for part in parts:
                if part.startswith("cer_"):
                    with contextlib.suppress(ValueError):
                        year = int(part.replace("cer_", ""))
                if ".pdf" in part:
                    subject = part.replace(".pdf", "").replace("_", " ")

            yield {
                "url": url,
                "content_type": "examiner_report_pdf",
                "subject": subject,
                "year": year,
                "source": "examinations",
                "discovered_at": datetime.now(UTC).isoformat(),
            }
    except (RuntimeError, ConnectionError, TimeoutError, ValueError) as e:
        logger.warning("examiner_reports_map_failed", error=str(e))

def junior_cycle_exams_source(
    subjects: list[str] | None = None,
    years: list[int] | None = None,
    language: str = "en",
    material_types: list[str] | None = None,
):
    """DLT source for Junior Cycle exam materials."""
    from .sec_examinations_browser import sec_examinations_browser_source
    return sec_examinations_browser_source(
        subjects=subjects,
        years=years,
        level="junior_cycle",
        language=language,
        material_types=material_types,
    )

def leaving_certificate_source(
    subjects: list[str] | None = None,
    years: list[int] | None = None,
    language: str = "en",
    material_types: list[str] | None = None,
):
    """DLT source for Leaving Certificate exam materials."""
    from .sec_examinations_browser import sec_examinations_browser_source
    return sec_examinations_browser_source(
        subjects=subjects,
        years=years,
        level="leaving_certificate",
        language=language,
        material_types=material_types,
    )

def mathematics_exams_source(
    years: list[int] | None = None,
    level: str = "leaving_certificate",
    language: str = "en",
    material_types: list[str] | None = None,
):
    """DLT source for Mathematics exam materials only."""
    from .sec_examinations_browser import sec_examinations_browser_source
    return sec_examinations_browser_source(
        subjects=["mathematics"],
        years=years,
        level=level,
        language=language,
        material_types=material_types,
    )

def science_subjects_exams_source(
    years: list[int] | None = None,
    language: str = "en",
    material_types: list[str] | None = None,
):
    """DLT source for all science subjects (Biology, Chemistry, Physics)."""
    from .sec_examinations_browser import sec_examinations_browser_source
    return sec_examinations_browser_source(
        subjects=["biology", "chemistry", "physics", "agricultural-science"],
        years=years,
        level="leaving_certificate",
        language=language,
        material_types=material_types,
    )
