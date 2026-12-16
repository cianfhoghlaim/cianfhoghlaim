"""Unit tests for Google Drive -> stedding/deep_research -> CocoIndex 1.4 & ADK sync."""
from __future__ import annotations

import json
from pathlib import Path

from agents.adk.workflows.deep_research_workflow import (
    AdkWorkflowDescriptor,
    get_a2a_agent_card,
    tool_sync_gdrive_deep_research,
)
from cocoindex_flows.corpus.deep_research_flow import (
    _read_research_file_with_meta,
    _strip_yaml_frontmatter,
)
from dlt_sources.raw_files.gemini_deep_research import (
    _is_excluded_research_path,
    _parse_markdown_frontmatter,
)
from scripts.deep_research.gdrive_sync import (
    GDriveDocRecord,
    MANIFEST_FILENAME,
    collapse_duplicate_docs,
    discover_local_gdoc_stubs,
    format_markdown_with_frontmatter,
    is_likely_deep_research_markdown,
    load_manifest,
    normalize_doc_title,
    parse_frontmatter,
    sync_gdrive_deep_research,
)


class _FakeExporter:
    name = "fake-drive"

    def __init__(self, docs: list[GDriveDocRecord], bodies: dict[str, bytes]) -> None:
        self._docs = docs
        self._bodies = bodies
        self.export_calls: list[tuple[str, str]] = []

    def list_folder_docs(
        self,
        *,
        folder_name: str,
        folder_id: str | None = None,
        scan_root: bool = False,
    ) -> list[GDriveDocRecord]:
        return list(self._docs)

    def export_doc(self, doc_id: str, *, export_format: str = "md") -> bytes:
        self.export_calls.append((doc_id, export_format))
        return self._bodies[doc_id]


def test_normalize_and_collapse_duplicates() -> None:
    assert normalize_doc_title("CIANCHOSAINT Road Safety (2).gdoc") == "CIANCHOSAINT Road Safety"
    records = [
        GDriveDocRecord(
            doc_id="id_old",
            title="CIANCHOSAINT Road Safety (1)",
            modified_time="2026-11-19T20:07:00+00:00",
            web_view_link="https://docs.google.com/document/d/id_old/edit",
        ),
        GDriveDocRecord(
            doc_id="id_newest",
            title="CIANCHOSAINT Road Safety",
            modified_time="2026-11-19T20:23:00+00:00",
            web_view_link="https://docs.google.com/document/d/id_newest/edit",
        ),
        GDriveDocRecord(
            doc_id="id_mid",
            title="CIANCHOSAINT Road Safety (2)",
            modified_time="2026-11-19T20:16:00+00:00",
            web_view_link="https://docs.google.com/document/d/id_mid/edit",
        ),
    ]
    collapsed = collapse_duplicate_docs(records)
    assert len(collapsed) == 1
    assert collapsed[0].doc_id == "id_newest"
    assert set(collapsed[0].superseded_ids) == {"id_old", "id_mid"}


def test_discover_local_gdoc_stubs(tmp_path: Path) -> None:
    my_drive = tmp_path / "My Drive"
    dedicated = my_drive / "Gemini Deep Research"
    dedicated.mkdir(parents=True)

    (dedicated / "CocoIndex Architecture.gdoc").write_text(
        json.dumps({"doc_id": "doc_folder_1", "email": "test@example.com"}),
        encoding="utf-8",
    )
    (my_drive / "Root Research Report.gdoc").write_text(
        json.dumps({"doc_id": "doc_root_1", "email": "test@example.com"}),
        encoding="utf-8",
    )

    folder_only = discover_local_gdoc_stubs(my_drive, scan_root=False)
    assert [r.doc_id for r in folder_only] == ["doc_folder_1"]

    with_root = discover_local_gdoc_stubs(my_drive, scan_root=True)
    assert {r.doc_id for r in with_root} == {"doc_folder_1", "doc_root_1"}


def test_frontmatter_roundtrip_and_cocoindex_stripping(tmp_path: Path) -> None:
    rec = GDriveDocRecord(
        doc_id="abc1234567",
        title="Agentic Coding Subscriptions",
        modified_time="2026-12-15T09:00:00+00:00",
        web_view_link="https://docs.google.com/document/d/abc1234567/edit",
        superseded_ids=("old_1",),
    )
    rendered = format_markdown_with_frontmatter("# Heading\n\nBody text.", rec)
    meta, body = parse_frontmatter(rendered)
    assert meta["gdrive_doc_id"] == "abc1234567"
    assert meta["gdrive_title"] == "Agentic Coding Subscriptions"
    assert body.startswith("# Heading")

    # Verify DLT & CocoIndex parsers agree
    dlt_meta, dlt_body = _parse_markdown_frontmatter(rendered)
    assert dlt_meta["gdrive_doc_id"] == "abc1234567"
    assert dlt_body == body

    md_file = tmp_path / "sample.md"
    md_file.write_text(rendered, encoding="utf-8")
    coco_body, coco_meta = _read_research_file_with_meta(md_file)
    assert coco_meta["gdrive_doc_id"] == "abc1234567"
    assert coco_body == body
    assert _strip_yaml_frontmatter("# Plain MD")[0] == {}


def test_incremental_sync_and_filter(tmp_path: Path) -> None:
    long_report = (
        "# Deep Research Report\n\n"
        + ("Detailed analysis of CocoIndex 1.4 and Google ADK workflows. " * 35)
        + "\n\n## Works cited\n1. https://ai.google.dev/gemini-api/docs/deep-research\n"
    ).encode("utf-8")
    short_note = b"# Grocery list\n- milk\n- bread\n"

    assert is_likely_deep_research_markdown(long_report.decode("utf-8")) is True
    assert is_likely_deep_research_markdown(short_note.decode("utf-8")) is False

    docs = [
        GDriveDocRecord(
            doc_id="doc_long",
            title="CocoIndex Deep Research",
            modified_time="2026-12-15T10:00:00+00:00",
            web_view_link="https://docs.google.com/document/d/doc_long/edit",
        ),
        GDriveDocRecord(
            doc_id="doc_short",
            title="Quick Scratchpad",
            modified_time="2026-12-15T10:05:00+00:00",
            web_view_link="https://docs.google.com/document/d/doc_short/edit",
        ),
    ]
    exporter = _FakeExporter(docs, {"doc_long": long_report, "doc_short": short_note})
    out_dir = tmp_path / "gdrive_exports"

    # First run: exports long report, skips short scratchpad
    res1 = sync_gdrive_deep_research(
        output_dir=out_dir,
        only_deep_research=True,
        exporter=exporter,
    )
    assert res1.exported_count == 1
    assert res1.skipped_non_research == 1
    assert res1.failed_count == 0
    assert len(res1.changed_paths) == 1
    assert Path(res1.changed_paths[0]).is_file()

    manifest = load_manifest(out_dir / MANIFEST_FILENAME)
    assert "doc_long" in manifest["docs"]
    assert "doc_short" not in manifest["docs"]

    # Second run with identical modified_time: skips unchanged
    res2 = sync_gdrive_deep_research(
        output_dir=out_dir,
        only_deep_research=True,
        exporter=exporter,
    )
    assert res2.exported_count == 0
    assert res2.skipped_unchanged == 1
    assert res2.changed_paths == []


def test_excluded_paths_and_adk_registration() -> None:
    assert _is_excluded_research_path(Path("stedding/deep_research/compiled_plans/foo/plan.md"))
    assert _is_excluded_research_path(Path("stedding/deep_research/gdrive_exports/.gdrive_manifest.json"))
    assert not _is_excluded_research_path(Path("stedding/deep_research/gdrive_exports/report.md"))

    desc = AdkWorkflowDescriptor(
        name="deep_research_to_lakehouse_workflow",
        model="gemini-4-neon",
        adk_runtime_available=False,
    )
    assert "sync_gdrive_deep_research" in desc.a2a_skills
    card = get_a2a_agent_card()
    assert any(s["id"] == "sync_gdrive_deep_research" for s in card["skills"])
    assert callable(tool_sync_gdrive_deep_research)
