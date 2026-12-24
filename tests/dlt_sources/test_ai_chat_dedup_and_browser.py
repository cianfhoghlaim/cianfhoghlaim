"""Unit tests for `_ai_chat_dedup.py` and manifest helpers in `_ai_provider_browser.py`.

Uses synthetic fixtures under `tmp_path` only (no real vault data, no network calls).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from dlt_sources.local._ai_chat_dedup import (
    DEFAULT_PRIVACY_TIER,
    assign_privacy_tier,
    compute_conversation_fingerprint,
    match_drive_doc_to_takeout,
)
from dlt_sources.local._ai_provider_browser import (
    DisallowedDomainError,
    ExportManifestEntry,
    read_export_manifest,
    validate_export_manifest_entry,
    write_export_manifest,
)


# ---------------------------------------------------------------------------
# Export manifest helpers (_ai_provider_browser.py)
# ---------------------------------------------------------------------------


def test_export_manifest_roundtrip(tmp_path: Path) -> None:
    manifest_path = tmp_path / "manifests" / "gemini_export_manifest.json"
    entries = [
        ExportManifestEntry(
            source_provider="gemini",
            source_surface="drive_doc",
            source_account_id="acct_personal_1",
            exported_at="2026-12-24T08:00:00Z",
            conversation_url="https://gemini.google.com/app/abc123",
            doc_id="1AbCdEfGhIj",
            doc_created_time="2026-12-20T14:30:00Z",
            sha256="a" * 64,
        ),
        {
            "source_provider": "openai",
            "source_surface": "web_export",
            "source_account_id": "acct_personal_2",
            "exported_at": "2026-12-24T08:05:00Z",
            "conversation_url": "https://chatgpt.com/c/xyz789",
            "sha256": "b" * 64,
            "privacy_tier": "",  # empty -> fail-closed default
        },
    ]

    out = write_export_manifest(manifest_path, entries)
    assert out == manifest_path
    loaded = read_export_manifest(manifest_path)
    assert len(loaded) == 2
    assert loaded[0].source_provider == "gemini"
    assert loaded[0].privacy_tier == DEFAULT_PRIVACY_TIER
    assert loaded[1].source_provider == "openai"
    assert loaded[1].privacy_tier == DEFAULT_PRIVACY_TIER


def test_validate_export_manifest_rejects_bad_provider_surface_or_url() -> None:
    with pytest.raises(ValueError, match="source_provider"):
        validate_export_manifest_entry(
            {
                "source_provider": "unknown_vendor",
                "source_surface": "web_export",
                "source_account_id": "acct_1",
                "exported_at": "2026-12-24T08:00:00Z",
            }
        )

    with pytest.raises(ValueError, match="source_surface"):
        validate_export_manifest_entry(
            {
                "source_provider": "gemini",
                "source_surface": "random_scrape",
                "source_account_id": "acct_1",
                "exported_at": "2026-12-24T08:00:00Z",
            }
        )

    with pytest.raises(DisallowedDomainError):
        validate_export_manifest_entry(
            {
                "source_provider": "gemini",
                "source_surface": "drive_doc",
                "source_account_id": "acct_1",
                "exported_at": "2026-12-24T08:00:00Z",
                "conversation_url": "https://evil.example.com/app/123",
            }
        )


# ---------------------------------------------------------------------------
# Conversation fingerprinting (_ai_chat_dedup.py)
# ---------------------------------------------------------------------------


def test_compute_conversation_fingerprint_is_deterministic_across_accounts() -> None:
    conv_a = [
        {"role": "user", "text": "Explain   Leaving Cert Calculus basics!"},
        {"role": "assistant", "text": "Here is version A of the answer."},
        {"role": "user", "text": "Give me two practice questions."},
    ]
    conv_b = [
        {"sender": "human", "content": "explain leaving cert calculus basics"},
        {"sender": "assistant", "content": "Completely different assistant wording."},
        {"sender": "human", "content": "Give me two practice questions!"},
    ]
    conv_c = [
        {"role": "user", "text": "Explain Leaving Cert Organic Chemistry instead."},
    ]

    fp_a = compute_conversation_fingerprint(conv_a)
    fp_b = compute_conversation_fingerprint(conv_b)
    fp_c = compute_conversation_fingerprint(conv_c)

    assert len(fp_a) == 64
    assert fp_a == fp_b
    assert fp_a != fp_c


# ---------------------------------------------------------------------------
# Drive Docs <-> Takeout matching (_ai_chat_dedup.py)
# ---------------------------------------------------------------------------


def test_match_drive_doc_to_takeout_accepts_later_export_even_months_later() -> None:
    shared_text = (
        "The Irish Leaving Certificate higher level mathematics syllabus covers "
        "probability statistics geometry trigonometry and calculus foundations"
    )
    takeout_msgs = [
        {
            "conversation_id": "conv_lc_001",
            "message_id": "msg_1",
            "valid_at": "2025-03-10T10:00:00Z",
            "text": shared_text,
        }
    ]
    # Exported ~9 months later (must NOT be restricted to +-5 min window)
    docs = [
        {
            "doc_id": "doc_001",
            "createdTime": "2025-12-15T09:30:00Z",
            "text": shared_text + " exported notes summary",
        }
    ]

    matches = match_drive_doc_to_takeout(docs, takeout_msgs, min_jaccard=0.35)
    assert len(matches) == 1
    assert matches[0]["doc_id"] == "doc_001"
    assert matches[0]["conversation_id"] == "conv_lc_001"
    assert matches[0]["jaccard"] >= 0.35


def test_match_drive_doc_to_takeout_rejects_doc_older_than_chat_turn() -> None:
    identical_text = (
        "Detailed curriculum comparison between Leaving Certificate Chemistry "
        "and A Level Chemistry practical laboratory assessment requirements"
    )
    takeout_msgs = [
        {
            "conversation_id": "conv_chem_01",
            "message_id": "msg_99",
            "valid_at": "2026-06-01T12:00:00Z",
            "text": identical_text,
        }
    ]
    # Created 1 minute BEFORE the message -> MUST be rejected
    older_doc = [
        {
            "doc_id": "doc_older",
            "created_time": "2026-06-01T11:59:00Z",
            "text": identical_text,
        }
    ]

    assert match_drive_doc_to_takeout(older_doc, takeout_msgs, min_jaccard=0.1) == []


def test_match_drive_doc_to_takeout_rejects_low_overlap_and_missing_timestamps() -> None:
    takeout_msgs = [
        {
            "conversation_id": "conv_1",
            "message_id": "msg_1",
            "valid_at": "2026-01-01T00:00:00Z",
            "text": "alpha beta gamma delta epsilon zeta eta theta",
        },
        {
            "conversation_id": "conv_2",
            "message_id": "msg_2",
            "text": "completely matching text without any timestamp at all",
        },
    ]
    docs = [
        {
            "doc_id": "doc_diff",
            "created_time": "2026-02-01T00:00:00Z",
            "text": "one two three four five six seven eight",
        },
        {
            "doc_id": "doc_no_ts",
            "text": "alpha beta gamma delta epsilon zeta eta theta",
        },
        {
            "doc_id": "doc_matches_tsless_msg",
            "created_time": "2026-02-01T00:00:00Z",
            "text": "completely matching text without any timestamp at all",
        },
    ]

    assert match_drive_doc_to_takeout(docs, takeout_msgs, min_jaccard=0.35) == []


# ---------------------------------------------------------------------------
# Fail-closed privacy classification (_ai_chat_dedup.py)
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "path_hint", "explicit_tier", "expected"),
    [
        # Ambiguous / missing defaults fail-closed
        ("hello world", "", None, "zero_egress_stedding"),
        ("", "", None, "zero_egress_stedding"),
        ("general study notes", "", "unknown_tier", "zero_egress_stedding"),
        # Sensitive markers ALWAYS override even explicit public_edu
        ("Summary of Garda complaint timeline", "", "public_edu", "zero_egress_stedding"),
        ("Ordinary notes", "stedding/dlithe_vault/case.md", "public_edu", "zero_egress_stedding"),
        ("Ordinary notes", "stedding/chosaint_vault/log.md", "cleared_planning", "zero_egress_stedding"),
        ("My PPSN and passport renewal", "", "public_edu", "zero_egress_stedding"),
        ("ciandlithe legal strategy memo", "", "public_edu", "zero_egress_stedding"),
        ("cianchosaint OSINT report", "", "cleared_planning", "zero_egress_stedding"),
        ("identity/keys backup", "", "public_edu", "zero_egress_stedding"),
        # Clean explicit tiers are honored
        ("Leaving Cert Maths HL syllabus overview", "curriculum/maths.md", "public_edu", "public_edu"),
        ("Roadmap for Tuatha realm UI", "docs/roadmap.md", "cleared_planning", "cleared_planning"),
    ],
)
def test_assign_privacy_tier(
    text: str,
    path_hint: str,
    explicit_tier: str | None,
    expected: str,
) -> None:
    assert assign_privacy_tier(text, path_hint=path_hint, explicit_tier=explicit_tier) == expected
