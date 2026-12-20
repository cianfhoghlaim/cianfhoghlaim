"""Unit tests for Plan 01 Sprint 2 (.docx manifest backfill + fail-closed promote.py)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from dlt_sources.raw_files.gemini_deep_research import (
    _load_gdrive_manifest_index,
    _lookup_manifest_entry,
)
from scripts.deep_research.promote import (
    audit_public_promotion_safety,
    promote_deep_research_doc,
)


def test_docx_manifest_backfill_by_path_sha_and_name(tmp_path: Path) -> None:
    exports = tmp_path / "gdrive_exports"
    exports.mkdir(parents=True)
    docx_file = exports / "geospatial_road_risk__1YoeYFEStF.docx"
    payload = b"PK\x03\x04fake-docx-bytes"
    docx_file.write_bytes(payload)
    digest = hashlib.sha256(payload).hexdigest()

    manifest = {
        "version": 1,
        "docs": {
            "1Yoe_YFEStF7Xqe0VJ7znNBMw96S8N-gydId3ialIeVw": {
                "doc_id": "1Yoe_YFEStF7Xqe0VJ7znNBMw96S8N-gydId3ialIeVw",
                "title": "CIANFHOGHLAIM Geospatial Road Risk Architecture",
                "modified_time": "2026-12-20T18:00:00Z",
                "web_view_link": "https://docs.google.com/document/d/1Yoe_YFEStF7Xqe0VJ7znNBMw96S8N-gydId3ialIeVw/edit",
                "local_path": str(docx_file),
                "sha256": digest,
            }
        },
    }
    (exports / ".gdrive_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    index = _load_gdrive_manifest_index(tmp_path)
    hit = _lookup_manifest_entry(docx_file, digest, index)
    assert hit["gdrive_doc_id"] == "1Yoe_YFEStF7Xqe0VJ7znNBMw96S8N-gydId3ialIeVw"
    assert hit["gdrive_title"] == "CIANFHOGHLAIM Geospatial Road Risk Architecture"
    assert hit["gdrive_modified_time"] == "2026-12-20T18:00:00Z"
    assert "1Yoe_YFEStF7Xqe0VJ7znNBMw96S8N-gydId3ialIeVw" in hit["gdrive_url"]


def test_promote_fail_closed_blocks_secrets_pii_and_private_vaults(tmp_path: Path) -> None:
    leaky = tmp_path / "leaky.md"
    leaky.write_text(
        "# Report\n"
        "Contact: alice@example.com\n"
        "Key: AIzaSyDummyTestKeyValue123456789012345\n"
        "Path: /Users/cianmacandeisigh/dev/cianfhoghlaim\n"
        "Vault: dlithe_vault\n"
        "PPSN: 1234567AB\n",
        encoding="utf-8",
    )
    findings = audit_public_promotion_safety(leaky.read_text(encoding="utf-8"), source_path=leaky)
    rules = {f.rule for f in findings}
    assert {
        "email_address",
        "google_api_key",
        "hardcoded_user_home_path",
        "private_vault_reference",
        "irish_ppsn",
    }.issubset(rules)

    out_docs = tmp_path / "public_docs"
    res = promote_deep_research_doc(
        leaky,
        zone="public",
        target_kind="docs",
        dry_run=False,
        public_docs_dir=out_docs,
    )
    assert res.ok is False
    assert not out_docs.exists()

    # Private vault path blocked even on clean content
    vault_file = tmp_path / "stedding" / "dlithe_vault" / "clean.md"
    vault_file.parent.mkdir(parents=True)
    vault_file.write_text("# Clean text\n", encoding="utf-8")
    res_vault = promote_deep_research_doc(
        vault_file,
        zone="public",
        dry_run=False,
        public_docs_dir=out_docs,
    )
    assert res_vault.ok is False
    assert any(f.rule.startswith("blocked_vault_path:") for f in res_vault.findings)


def test_promote_clean_public_dry_run_and_apply_and_private_mode(tmp_path: Path) -> None:
    clean = tmp_path / "stedding" / "deep_research" / "gdrive_exports" / "road_risk_summary.md"
    clean.parent.mkdir(parents=True)
    clean.write_text(
        '---\ngdrive_doc_id: "1Yoe_YFEStF7Xqe0VJ7znNBMw96S8N-gydId3ialIeVw"\n'
        'local_stub_path: "should_be_stripped"\n---\n\n'
        "# Public Geospatial Architecture Summary\n\nPure H3 physics overview.\n",
        encoding="utf-8",
    )
    out_docs = tmp_path / "docs_out"

    # Private mode never writes to tracked destination
    res_priv = promote_deep_research_doc(clean, zone="private", dry_run=False, public_docs_dir=out_docs)
    assert res_priv.ok is True
    assert not out_docs.exists()

    # Public dry-run audits without writing
    res_dry = promote_deep_research_doc(clean, zone="public", dry_run=True, public_docs_dir=out_docs)
    assert res_dry.ok is True
    assert res_dry.findings == []
    assert not out_docs.exists()

    # Public apply writes sanitized Markdown
    res_apply = promote_deep_research_doc(clean, zone="public", dry_run=False, public_docs_dir=out_docs)
    assert res_apply.ok is True
    dest = Path(res_apply.destination_path)
    assert dest.is_file()
    written = dest.read_text(encoding="utf-8")
    assert 'privacy_tier: "public_tracked"' in written
    assert "local_stub_path" not in written


def test_promote_openspec_draft_targets_openspec_changes_dir(tmp_path: Path) -> None:
    draft_dir = tmp_path / "geospatial_road_risk" / "openspec_draft"
    draft_dir.mkdir(parents=True)
    (draft_dir / "proposal.md").write_text("# Proposal\n\nClean change proposal.\n", encoding="utf-8")
    (draft_dir / "tasks.md").write_text("# Tasks\n\n- [ ] 1.1 Verify\n", encoding="utf-8")
    (draft_dir / "spec_delta.md").write_text("## ADDED Requirements\n", encoding="utf-8")

    changes_dir = tmp_path / "openspec" / "changes"
    docs_dir = tmp_path / "docs_out"

    res_dry = promote_deep_research_doc(
        draft_dir,
        zone="public",
        target_kind="openspec_draft",
        dry_run=True,
        public_docs_dir=docs_dir,
        openspec_changes_dir=changes_dir,
    )
    assert res_dry.ok is True
    assert str(changes_dir) in res_dry.destination_path
    assert "geospatial-road-risk" in res_dry.destination_path
    assert not res_dry.destination_path.endswith(".md")
    assert not changes_dir.exists()

    res_apply = promote_deep_research_doc(
        draft_dir,
        zone="public",
        target_kind="openspec_draft",
        dry_run=False,
        public_docs_dir=docs_dir,
        openspec_changes_dir=changes_dir,
    )
    assert res_apply.ok is True
    dest = Path(res_apply.destination_path)
    assert dest.is_dir()
    assert sorted(p.name for p in dest.iterdir()) == ["proposal.md", "spec_delta.md", "tasks.md"]
    assert not docs_dir.exists()
