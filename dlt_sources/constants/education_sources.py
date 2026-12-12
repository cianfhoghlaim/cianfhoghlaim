"""`dlt_sources.constants.education_sources` — Irish education seed site configs."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from dlt_sources.common.paths import get_repo_root

_SEED_ROOT: Path = get_repo_root() / "stedding" / "site_scrape_samples"

EDUCATION_SITES: dict[str, dict[str, Any]] = {
    "ncca": {
        "name": "NCCA",
        "base_url": "https://ncca.ie",
        "seed_file": _SEED_ROOT / "ncca.json",
    },
    "curriculumonline": {
        "name": "Curriculum Online",
        "base_url": "https://www.curriculumonline.ie",
        "seed_file": _SEED_ROOT / "curriculum_oide.json",
    },
    "examinations": {
        "name": "State Examinations Commission",
        "base_url": "https://www.examinations.ie",
        "seed_file": _SEED_ROOT / "examinations.ie.json",
    },
}

__all__ = ["EDUCATION_SITES"]
