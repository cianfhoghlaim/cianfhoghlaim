"""Unit tests for Ireland statutory & operational law DLT sources."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

CIANDLITHE_ROOT = Path(__file__).resolve().parents[2]
if str(CIANDLITHE_ROOT.parent.parent) not in sys.path:
    sys.path.insert(0, str(CIANDLITHE_ROOT.parent.parent))

from sruth.ciandlithe.dlt_sources.law.ireland import sources as ie_sources  # noqa: E402


def test_package_json_has_no_ghost_workspaces() -> None:
    pkg = json.loads((CIANDLITHE_ROOT / "package.json").read_text(encoding="utf-8"))
    assert "workspaces" not in pkg


def test_ireland_law_factory_registers_all_eight_sources() -> None:
    expected = {
        "irish_statute_book",
        "courts_ie",
        "workplace_relations",
        "injuries_ie",
        "citizensinformation",
        "doj",
        "lawreform",
        "gov_ie_law",
    }
    assert set(ie_sources.IRELAND_LAW_SOURCE_FACTORIES.keys()) == expected
    for name, spec in ie_sources.IRELAND_LAW_SOURCE_FACTORIES.items():
        assert spec.osint_ceiling_enforced is True, f"{name} must enforce OSINT ceiling"
        assert spec.analyst_review_required is True, f"{name} must require analyst review"
        assert spec.law_category in {"statutory", "operational"}


def test_composite_sources_expose_expected_resources() -> None:
    stat_src = ie_sources.ireland_statutory_law_source()
    op_src = ie_sources.ireland_operational_law_source()
    all_src = ie_sources.ireland_all_law_source()

    assert set(stat_src.resources.keys()) == {
        "irish_statute_book_acts",
        "doj_pages",
        "lawreform_pages",
    }
    assert set(op_src.resources.keys()) == {
        "courts_ie_forms",
        "courts_ie_judgements",
        "courts_ie_fees",
        "courts_ie_rules",
        "workplace_relations_pages",
        "workplace_relations_decisions",
        "injuries_ie_pages",
        "injuries_ie_forms",
        "citizensinformation_articles",
        "gov_ie_law_pages",
    }
    assert len(all_src.resources) == 13


def test_osint_ceiling_cannot_be_disabled() -> None:
    for fn in (
        ie_sources.irish_statute_book_law_source,
        ie_sources.courts_ie_law_source,
        ie_sources.workplace_relations_law_source,
        ie_sources.injuries_ie_law_source,
        ie_sources.citizensinformation_law_source,
        ie_sources.doj_law_source,
        ie_sources.lawreform_law_source,
        ie_sources.gov_ie_law_source,
        ie_sources.ireland_statutory_law_source,
        ie_sources.ireland_operational_law_source,
        ie_sources.ireland_all_law_source,
    ):
        with pytest.raises(ValueError, match="osint_ceiling_enforced"):
            fn(osint_ceiling_enforced=False)


def test_delegated_resources_yield_osint_enforced_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sruth.ciandlithe.dlt_sources.ciandlithe.ireland.law import (
        citizensinformation,
        courts_ie,
        doj,
        gov_ie_law,
        injuries_ie,
        irish_statute_book,
        lawreform,
        workplace_relations,
    )

    def _fake_crawl_statutes(start_year: int, end_year: int, max_pages: int):
        yield {"act_id": f"{start_year}/1", "year": start_year, "url": "https://www.irishstatutebook.ie/eli/2024/act/1/enacted/en/xml"}

    def _fake_crawl_source(source_name: str = "", base_url: str = "", **kwargs: Any):
        yield {"url": base_url, "title": source_name, "status": "success"}

    monkeypatch.setattr(irish_statute_book, "_crawl_statutes", _fake_crawl_statutes)
    for mod in (
        courts_ie,
        workplace_relations,
        injuries_ie,
        citizensinformation,
        doj,
        lawreform,
        gov_ie_law,
    ):
        monkeypatch.setattr(mod, "_crawl_source", _fake_crawl_source)

    rows = list(ie_sources.ireland_all_law_source(start_year=2024, end_year=2024, max_pages=1))
    # 13 resources across 8 sources (doj & lawreform each crawl 3 URLs = 17 total rows)
    assert len(rows) == 17
    for row in rows:
        assert row["osint_ceiling_enforced"] is True
        assert row["analyst_review_required"] is True
        assert row["jurisdiction"] == "ireland"
        assert row["source_family"] in ie_sources.IRELAND_LAW_SOURCE_FACTORIES
        assert row["law_category"] in {"statutory", "operational"}

    courts_rows = list(ie_sources.courts_ie_law_source(max_pages=2))
    assert len(courts_rows) == 4
    assert all(r["osint_ceiling_enforced"] is True for r in courts_rows)
