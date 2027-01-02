"""DLT sources for England A-Level curricula (per the 2026-08-10-england-biep-pipeline-v1 change).

3 boards x 49 A-Level subjects = 147 CocoIndex Apps + 3 DLT sources.
"""
from __future__ import annotations

import contextlib
import hashlib
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import dlt

from dlt_sources.british_isles._cross.jurisdiction_pipeline_base import DOWNLOADS_BI_ROOT

# The 3 England A-Level boards
ENGLAND_A_LEVEL_BOARDS: tuple[str, ...] = ("aqa", "ocr", "edexcel")

# The 49 A-Level subjects per board
ENGLAND_A_LEVEL_SUBJECTS: tuple[str, ...] = (
    "mathematics",
    "further_mathematics",
    "english_language",
    "english_literature",
    "biology",
    "chemistry",
    "physics",
    "geography",
    "history",
    "french",
    "german",
    "spanish",
    "italian",
    "russian",
    "chinese",
    "japanese",
    "latin",
    "greek",
    "classical_civilisation",
    "ancient_history",
    "religious_studies",
    "religious_philosophy",
    "theology",
    "philosophy",
    "psychology",
    "sociology",
    "politics",
    "government_and_politics",
    "economics",
    "business",
    "accounting",
    "law",
    "computer_science",
    "design_technology",
    "food_technology",
    "art_and_design",
    "fine_art",
    "graphic_design",
    "photography",
    "textile_design",
    "3d_design",
    "music",
    "music_technology",
    "drama",
    "theatre_studies",
    "media_studies",
    "film_studies",
    "physical_education",
    "dance",
    "statistics",
)


def _infer_board_from_pdf(pdf: Path) -> str:
    low = f"{pdf.parent.name}_{pdf.name}".lower()
    if "ocr" in low:
        return "ocr"
    if "edexcel" in low or "pearson" in low or "9ma0" in low or "9ch0" in low:
        return "edexcel"
    return "aqa"


def _scan_a_level_board(board: str, root: Path) -> Iterator[dict[str, Any]]:
    seen: set[Path] = set()
    board_dir = root / board
    if board_dir.exists():
        for pdf in sorted(board_dir.glob("**/*.pdf")):
            resolved = pdf.resolve()
            if resolved in seen:
                continue
            seen.add(resolved)
            parts = pdf.relative_to(board_dir).parts
            subject = parts[0] if len(parts) > 1 else pdf.stem.split("_")[0]
            yield {
                "file_path": pdf,
                "subject": subject,
                "board": board,
                "qualification": "a_level",
                "level": "a_level",
                "language": "en",
            }
    if root.exists():
        for child in sorted(root.iterdir()):
            if not child.is_dir() or child.name in ENGLAND_A_LEVEL_BOARDS:
                continue
            for pdf in sorted(child.glob("**/*.pdf")):
                resolved = pdf.resolve()
                if resolved in seen or _infer_board_from_pdf(pdf) != board:
                    continue
                seen.add(resolved)
                yield {
                    "file_path": pdf,
                    "subject": child.name,
                    "board": board,
                    "qualification": "a_level",
                    "level": "a_level",
                    "language": "en",
                }


def _row(record: dict[str, Any]) -> dict[str, Any]:
    file_path = record["file_path"]
    file_hash = ""
    with contextlib.suppress(OSError):
        file_hash = hashlib.sha256(file_path.read_bytes()).hexdigest()
    return {
        "id": hashlib.sha256(
            f"{file_hash}:{file_path.name}:{record['subject']}".encode()
        ).hexdigest()[:16],
        "file_hash": file_hash,
        "file_name": file_path.name,
        "file_path": str(file_path),
        "pdf_path": str(file_path),
        "file_size_bytes": file_path.stat().st_size if file_path.exists() else 0,
        "subject": record["subject"],
        "board": record["board"],
        "qualification": record["qualification"],
        "level": record["level"],
        "language": record["language"],
    }


def make_a_level_resource(board: str):
    """Factory for one A-Level board's DLT resource."""

    @dlt.resource(
        name=f"a_level_{board}_subjects",
        write_disposition="merge",
        primary_key="id",
        columns={
            "id": {"data_type": "text"},
            "file_hash": {"data_type": "text"},
            "file_name": {"data_type": "text"},
            "file_path": {"data_type": "text"},
            "pdf_path": {"data_type": "text"},
            "file_size_bytes": {"data_type": "bigint"},
            "subject": {"data_type": "text"},
            "board": {"data_type": "text"},
            "qualification": {"data_type": "text"},
            "level": {"data_type": "text"},
            "language": {"data_type": "text"},
        },
    )
    def _a_level_board_subjects(
        root_path: str = str(DOWNLOADS_BI_ROOT / "england" / "a_level"),
    ) -> Iterator[dict[str, Any]]:
        candidate_roots = [Path(root_path)]
        legacy = Path(os.environ.get("STEDDING_INGEST_QUEUE", "")) / "england" / "a_level"
        if os.environ.get("STEDDING_INGEST_QUEUE") and legacy not in candidate_roots:
            candidate_roots.append(legacy)
        for root in candidate_roots:
            for record in _scan_a_level_board(board, root):
                yield _row(record)

    # See the identical note in england_gcse_sources.py's make_gcse_resource.
    _a_level_board_subjects.__name__ = f"a_level_{board}_subjects"
    return _a_level_board_subjects


# Pre-built resources for the 3 boards
a_level_aqa_subjects = make_a_level_resource("aqa")
a_level_ocr_subjects = make_a_level_resource("ocr")
a_level_edexcel_subjects = make_a_level_resource("edexcel")


__all__ = [
    "ENGLAND_A_LEVEL_BOARDS",
    "ENGLAND_A_LEVEL_SUBJECTS",
    "a_level_aqa_subjects",
    "a_level_edexcel_subjects",
    "a_level_ocr_subjects",
]
