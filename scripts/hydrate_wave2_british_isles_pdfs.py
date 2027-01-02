"""Wave 2 Polite Multi-Subnation English-Medium PDF Hydrator.

Hydrates official English-medium syllabus specifications, past papers, and government
circulars into `../stedding/downloads/british_isles/<subnation>/<qualification>/<subject>/`
for:
  - Tier 1 Gaps: England (AQA GCSE/A-Level + DfE National Curriculum) & NI (CCEA/DENI Circulars + missing subjects)
  - Tier 2 Transfer: Scotland (SQA N5/Higher), Wales (WJEC GCSE/A-Level), Isle of Man (DESC gov.im)

Safety invariants:
  - Strictly validates `%PDF-` magic bytes before writing any file.
  - Polite rate-limiting (0.4s delay), 20s timeout, never bypasses CAPTCHAs or anti-bot gates.
  - Idempotent: skips files already downloaded on disk.
  - Records every run into `stedding/lakehouse/observability_lineage.duckdb`.

Usage:
    uv run python scripts/hydrate_wave2_british_isles_pdfs.py --subnation all --dry-run
    uv run python scripts/hydrate_wave2_british_isles_pdfs.py --subnation all --limit-per-subnation 4
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import contextlib  # noqa: E402

from observability.run_lineage import RunLineageRecorder  # noqa: E402
from observability.storage_inventory_service import downloads_root  # noqa: E402

USER_AGENT = "CianfhoghlaimEducationResearchBot/1.0 (+https://cianfhoghlaim.ie; educational syllabus indexing)"


@dataclass(frozen=True)
class SeedTarget:
    subnation: str
    subnation_dir: str
    qualification: str
    subject: str
    url: str
    kind: str  # "direct_pdf" | "discover_pdfs"
    allowed_domains: tuple[str, ...]


WAVE2_SEEDS: tuple[SeedTarget, ...] = (
    # --- England (Tier 1: DfE National Curriculum + Ofqual + AQA/OCR/Edexcel Core Subjects) ---
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gov_policies",
        subject="dfe_national_curriculum",
        url="https://www.gov.uk/government/publications/national-curriculum-in-england-secondary-curriculum",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gov_policies",
        subject="dfe_primary_curriculum",
        url="https://www.gov.uk/government/publications/national-curriculum-in-england-primary-curriculum",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="ks3",
        subject="computing",
        url="https://www.gov.uk/government/publications/national-curriculum-in-england-computing-programmes-of-study",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="ks3",
        subject="history",
        url="https://www.gov.uk/government/publications/national-curriculum-in-england-history-programmes-of-study",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="ks3",
        subject="geography",
        url="https://www.gov.uk/government/publications/national-curriculum-in-england-geography-programmes-of-study",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="mathematics",
        url="https://www.ocr.org.uk/qualifications/gcse/mathematics-j560-from-2015/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="chemistry",
        url="https://www.ocr.org.uk/qualifications/gcse/gateway-science-suite-chemistry-a-j248-from-2016/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="biology",
        url="https://www.ocr.org.uk/qualifications/gcse/gateway-science-suite-biology-a-j247-from-2016/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="physics",
        url="https://www.ocr.org.uk/qualifications/gcse/gateway-science-suite-physics-a-j249-from-2016/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="english_language",
        url="https://www.ocr.org.uk/qualifications/gcse/english-language-j351-from-2015/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="english_literature",
        url="https://www.ocr.org.uk/qualifications/gcse/english-literature-j352-from-2015/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="history",
        url="https://www.ocr.org.uk/qualifications/gcse/history-a-explaining-the-modern-world-j410-from-2016/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="geography",
        url="https://www.ocr.org.uk/qualifications/gcse/geography-a-geographical-themes-j383-from-2016/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="economics",
        url="https://www.ocr.org.uk/qualifications/gcse/economics-j205-from-2017/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="business",
        url="https://www.ocr.org.uk/qualifications/gcse/business-j204-from-2017/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="mathematics",
        url="https://www.ocr.org.uk/qualifications/as-and-a-level/mathematics-a-h230-h240-from-2017/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="chemistry",
        url="https://www.ocr.org.uk/qualifications/as-and-a-level/chemistry-a-h032-h432-from-2015/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="biology",
        url="https://www.ocr.org.uk/qualifications/as-and-a-level/biology-a-h020-h420-from-2015/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="physics",
        url="https://www.ocr.org.uk/qualifications/as-and-a-level/physics-a-h156-h556-from-2015/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="english_literature",
        url="https://www.ocr.org.uk/qualifications/as-and-a-level/english-literature-h072-h472-from-2015/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="history",
        url="https://www.ocr.org.uk/qualifications/as-and-a-level/history-a-h105-h505-from-2015/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="geography",
        url="https://www.ocr.org.uk/qualifications/as-and-a-level/geography-h081-h481-from-2016/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="economics",
        url="https://www.ocr.org.uk/qualifications/as-and-a-level/economics-h060-h460-from-2019/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="ks3",
        subject="mathematics",
        url="https://assets.publishing.service.gov.uk/media/5a7c1408e5274a1f5cc75a68/SECONDARY_national_curriculum_-_Mathematics.pdf",
        kind="direct_pdf",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="ks3",
        subject="english_language",
        url="https://assets.publishing.service.gov.uk/media/5a7b8761ed915d4147620f6b/SECONDARY_national_curriculum_-_English2.pdf",
        kind="direct_pdf",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="ks3",
        subject="computer_science",
        url="https://assets.publishing.service.gov.uk/media/5a7c576be5274a1b00423213/SECONDARY_national_curriculum_-_Computing.pdf",
        kind="direct_pdf",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="ks3",
        subject="science",
        url="https://assets.publishing.service.gov.uk/media/5a7d563de5274a2af0ae2ffa/SECONDARY_national_curriculum_-_Science_220714.pdf",
        kind="direct_pdf",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="ks3",
        subject="history",
        url="https://assets.publishing.service.gov.uk/media/5a7c2917e5274a1f5cc762cf/SECONDARY_national_curriculum_-_History.pdf",
        kind="direct_pdf",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="ks3",
        subject="geography",
        url="https://assets.publishing.service.gov.uk/media/5a7c1ecae5274a1f5cc75e97/SECONDARY_national_curriculum_-_Geography.pdf",
        kind="direct_pdf",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="mathematics",
        url="https://www.gov.uk/government/publications/gcse-mathematics",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="english_language",
        url="https://www.gov.uk/government/publications/gcse-english-language-and-gcse-english-literature-new-content",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="computer_science",
        url="https://www.gov.uk/government/publications/gcse-computer-science",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="biology",
        url="https://www.gov.uk/government/publications/gcse-single-science",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="history",
        url="https://www.gov.uk/government/publications/gcse-history",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="geography",
        url="https://www.gov.uk/government/publications/gcse-geography",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="mathematics",
        url="https://www.gov.uk/government/publications/gce-as-and-a-level-mathematics",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="computer_science",
        url="https://www.gov.uk/government/publications/gce-as-and-a-level-computer-science",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="english_literature",
        url="https://www.gov.uk/government/publications/gce-as-and-a-level-for-english",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="physics",
        url="https://www.gov.uk/government/publications/gce-as-and-a-level-single-science",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="history",
        url="https://www.gov.uk/government/publications/gce-as-and-a-level-for-history",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="geography",
        url="https://www.gov.uk/government/publications/gce-as-and-a-level-for-geography",
        kind="discover_pdfs",
        allowed_domains=("publishing.service.gov.uk", "gov.uk"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="chemistry",
        url="https://www.aqa.org.uk/subjects/science/gcse/chemistry-8462/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="chemistry",
        url="https://www.aqa.org.uk/subjects/science/as-and-a-level/chemistry-7405/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="mathematics",
        url="https://www.aqa.org.uk/subjects/mathematics/gcse/mathematics-8300/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="computer_science",
        url="https://www.aqa.org.uk/subjects/computer-science/gcse/computer-science-8525/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="biology",
        url="https://www.aqa.org.uk/subjects/science/gcse/biology-8461/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="physics",
        url="https://www.aqa.org.uk/subjects/science/gcse/physics-8463/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="english_language",
        url="https://www.aqa.org.uk/subjects/english/gcse/english-language-8700/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="history",
        url="https://www.aqa.org.uk/subjects/history/gcse/history-8145/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="geography",
        url="https://www.aqa.org.uk/subjects/geography/gcse/geography-8035/specification-at-a-glance",
        kind="discover_pdfs",
        allowed_domains=("aqa.org.uk", "cdn.sanity.io"),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="gcse",
        subject="computer_science",
        url="https://www.ocr.org.uk/qualifications/gcse/computer-science-j277-from-2020/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    SeedTarget(
        subnation="en",
        subnation_dir="england",
        qualification="a_level",
        subject="computer_science",
        url="https://www.ocr.org.uk/qualifications/as-and-a-level/computer-science-h046-h446-from-2015/",
        kind="discover_pdfs",
        allowed_domains=("ocr.org.uk",),
    ),
    # --- Northern Ireland (Tier 1: CCEA KS3, GCSE, GCE A-Level, Gaeilge & DENI Circulars) ---
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="deni_circulars",
        subject="ccea_circulars",
        url="https://ccea.org.uk/downloads/docs/Circulars/S/2026/March/S-IF-17-26-March.pdf",
        kind="direct_pdf",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="deni_circulars",
        subject="ccea_circulars",
        url="https://ccea.org.uk/downloads/docs/Circulars/S/2026/January/S-IF-1-26-January_0.pdf",
        kind="direct_pdf",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="art_and_design",
        url="https://ccea.org.uk/downloads/docs/Specifications/GCSE/GCSE%20Art%20and%20Design%20%282017%29/GCSE%20Art%20and%20Design%20%282017%29-specification-Standard_1.pdf",
        kind="direct_pdf",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="irish",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-irish-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="gaeilge",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-gaeilge-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="a_level",
        subject="irish",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-irish-2016",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="mathematics",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-mathematics-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="chemistry",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-chemistry-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="digital_technology",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-digital-technology-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="history",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-history-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="geography",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-geography-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="a_level",
        subject="software_systems_development",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-software-systems-development-2016",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="a_level",
        subject="chemistry",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-chemistry-2016",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="a_level",
        subject="mathematics",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-mathematics-2018",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="biology",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-biology-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="physics",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-physics-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="english_language",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-english-language-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="english_literature",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-english-literature-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="economics",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-economics-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="business_studies",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-business-studies-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="french",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-french-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="spanish",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-spanish-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="music",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-music-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="gcse",
        subject="religious_studies",
        url="https://ccea.org.uk/key-stage-4/gcse/subjects/gcse-religious-studies-2017",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="a_level",
        subject="biology",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-biology-2016",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="a_level",
        subject="physics",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-physics-2016",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="a_level",
        subject="history",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-history-2016",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="a_level",
        subject="geography",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-geography-2016",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="a_level",
        subject="english_literature",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-english-literature-2016",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="a_level",
        subject="economics",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-economics-2016",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="a_level",
        subject="government_and_politics",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-government-and-politics-2016",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    SeedTarget(
        subnation="ni",
        subnation_dir="northern_ireland",
        qualification="a_level",
        subject="digital_technology",
        url="https://ccea.org.uk/post-16/gce/subjects/gce-digital-technology-2016",
        kind="discover_pdfs",
        allowed_domains=("ccea.org.uk",),
    ),
    # --- Scotland (Tier 2 Transfer: SQA N5 & Higher) ---
    SeedTarget(
        subnation="sc",
        subnation_dir="scotland",
        qualification="higher",
        subject="chemistry",
        url="https://www.sqa.org.uk/sqa/47913.html",
        kind="discover_pdfs",
        allowed_domains=("sqa.org.uk",),
    ),
    SeedTarget(
        subnation="sc",
        subnation_dir="scotland",
        qualification="national_5",
        subject="mathematics",
        url="https://www.sqa.org.uk/sqa/47419.html",
        kind="discover_pdfs",
        allowed_domains=("sqa.org.uk",),
    ),
    SeedTarget(
        subnation="sc",
        subnation_dir="scotland",
        qualification="higher",
        subject="computing_science",
        url="https://www.sqa.org.uk/sqa/47927.html",
        kind="discover_pdfs",
        allowed_domains=("sqa.org.uk",),
    ),
    # --- Wales (Tier 2 Transfer: Curriculum for Wales GOV.WALES + WJEC GCSE & A-Level) ---
    SeedTarget(
        subnation="wl",
        subnation_dir="wales",
        qualification="gov_policies",
        subject="curriculum_for_wales",
        url="https://www.gov.wales/statements-what-matters-code",
        kind="discover_pdfs",
        allowed_domains=("gov.wales",),
    ),
    SeedTarget(
        subnation="wl",
        subnation_dir="wales",
        qualification="gov_policies",
        subject="curriculum_for_wales",
        url="https://www.gov.wales/progression-code",
        kind="discover_pdfs",
        allowed_domains=("gov.wales",),
    ),
    SeedTarget(
        subnation="wl",
        subnation_dir="wales",
        qualification="gcse",
        subject="chemistry",
        url="https://www.wjec.co.uk/qualifications/chemistry-gcse/",
        kind="discover_pdfs",
        allowed_domains=("wjec.co.uk",),
    ),
    SeedTarget(
        subnation="wl",
        subnation_dir="wales",
        qualification="a_level",
        subject="chemistry",
        url="https://www.wjec.co.uk/qualifications/chemistry-as-a-level/",
        kind="discover_pdfs",
        allowed_domains=("wjec.co.uk",),
    ),
    SeedTarget(
        subnation="wl",
        subnation_dir="wales",
        qualification="gcse",
        subject="mathematics",
        url="https://www.wjec.co.uk/qualifications/mathematics-gcse/",
        kind="discover_pdfs",
        allowed_domains=("wjec.co.uk",),
    ),
    # --- Isle of Man (Tier 2 Transfer: DESC gov.im) ---
    SeedTarget(
        subnation="im",
        subnation_dir="isle_of_man",
        qualification="gov_policies",
        subject="desc_curriculum_essentials",
        url="https://www.gov.im/categories/education-training-and-careers/schools-and-colleges/curriculum-and-assessment/",
        kind="discover_pdfs",
        allowed_domains=("gov.im",),
    ),
)


def _safe_filename(url: str, fallback: str) -> str:
    parsed = urlparse(url)
    name = Path(parsed.path).name or fallback
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name).strip("_")
    if not name.lower().endswith(".pdf"):
        name = f"{name}.pdf"
    return name[:120]


def _extract_pdf_links(html: str, base_url: str, allowed_domains: tuple[str, ...]) -> list[str]:
    links: list[str] = []
    seen: set[str] = set()
    for href in re.findall(r'href=["\']([^"\']+\.pdf(?:\?[^"\']*)?)["\']', html, flags=re.I):
        full = urljoin(base_url, href)
        host = (urlparse(full).hostname or "").lower()
        if allowed_domains and not any(host.endswith(d) for d in allowed_domains):
            continue
        if full not in seen:
            seen.add(full)
            links.append(full)
    return links


def hydrate_wave2(
    *,
    subnation: str = "all",
    limit_per_subnation: int = 4,
    dry_run: bool = False,
    root: Path | None = None,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    base = root or downloads_root()
    targets = [t for t in WAVE2_SEEDS if subnation == "all" or t.subnation == subnation]
    results: list[dict[str, Any]] = []
    counts_by_sub: dict[str, int] = {}

    if dry_run:
        return {
            "dry_run": True,
            "subnation": subnation,
            "planned_targets": [
                {
                    "subnation": t.subnation,
                    "qualification": t.qualification,
                    "subject": t.subject,
                    "kind": t.kind,
                    "url": t.url,
                }
                for t in targets
            ],
            "count": len(targets),
        }

    own_client = client is None
    http = client or httpx.Client(
        follow_redirects=True,
        timeout=20.0,
        headers={"User-Agent": USER_AGENT},
    )

    try:
        for t in targets:
            if counts_by_sub.get(t.subnation, 0) >= limit_per_subnation:
                continue
            dest_dir = base / t.subnation_dir / t.qualification / t.subject
            dest_dir.mkdir(parents=True, exist_ok=True)

            pdf_urls: list[str] = []
            if t.kind == "direct_pdf":
                pdf_urls = [t.url]
            else:
                try:
                    resp = http.get(t.url)
                    if resp.status_code == 200:
                        pdf_urls = _extract_pdf_links(resp.text, str(resp.url), t.allowed_domains)[:4]
                    else:
                        results.append({"subnation": t.subnation, "url": t.url, "status": f"http_{resp.status_code}"})
                except Exception as exc:
                    results.append({"subnation": t.subnation, "url": t.url, "status": f"error:{type(exc).__name__}"})

            for purl in pdf_urls:
                if counts_by_sub.get(t.subnation, 0) >= limit_per_subnation:
                    break
                fname = _safe_filename(purl, f"{t.subject}_spec.pdf")
                out_path = dest_dir / fname
                if out_path.exists() and out_path.stat().st_size > 1000:
                    counts_by_sub[t.subnation] = counts_by_sub.get(t.subnation, 0) + 1
                    results.append({"subnation": t.subnation, "path": str(out_path), "status": "already_exists"})
                    continue
                try:
                    r = http.get(purl)
                    if r.status_code == 200 and r.content[:5] == b"%PDF-":
                        out_path.write_bytes(r.content)
                        counts_by_sub[t.subnation] = counts_by_sub.get(t.subnation, 0) + 1
                        results.append(
                            {
                                "subnation": t.subnation,
                                "subject": t.subject,
                                "path": str(out_path),
                                "bytes": len(r.content),
                                "status": "downloaded",
                            }
                        )
                    else:
                        results.append({"subnation": t.subnation, "url": purl, "status": f"non_pdf_or_{r.status_code}"})
                except Exception as exc:
                    results.append({"subnation": t.subnation, "url": purl, "status": f"error:{type(exc).__name__}"})
                time.sleep(0.35)
    finally:
        if own_client:
            http.close()

    downloaded = [r for r in results if r.get("status") in ("downloaded", "already_exists")]
    with contextlib.suppress(Exception):
        RunLineageRecorder().record_file_processing_run(
            pipeline_stage="wave2_british_isles_pdf_hydration",
            source_path=str(base),
            output_path=str(base),
            row_count=len(downloaded),
            status="completed",
            metadata={"subnation": subnation, "counts_by_subnation": counts_by_sub},
        )

    return {
        "dry_run": False,
        "subnation": subnation,
        "counts_by_subnation": counts_by_sub,
        "downloaded_or_present": len(downloaded),
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Wave 2 British Isles English-medium PDF hydrator")
    parser.add_argument("--subnation", default="all", help="all | en | ni | sc | wl | im")
    parser.add_argument("--limit-per-subnation", type=int, default=4)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    out = hydrate_wave2(
        subnation=args.subnation,
        limit_per_subnation=args.limit_per_subnation,
        dry_run=args.dry_run,
    )
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
