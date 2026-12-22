"""Local Tier-3 Gemma 4 memory synthesizer & GDPR Art. 17 DSAR packet generator.

Enforces **zero cloud egress** via `assert_airgapped_endpoint()` before sending
any personal conversation data from `stedding/` to an LLM endpoint—only loopback
(local Unsloth Studio Gemma 4 on `http://127.0.0.1:8888`) is permitted.
"""

from __future__ import annotations

import ipaddress
import json
import os
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import duckdb
import httpx
import structlog

from ._ai_provider_api import append_erasure_audit_event
from ._ai_provider_parsers import (
    GEMINI_MAX_UPLOAD_BYTES,
    ExportVerificationReceipt,
    ProviderName,
)

logger = structlog.get_logger(__name__)

DEFAULT_LOCAL_GEMMA4_URL = os.environ.get(
    "LOCAL_GEMMA4_TEXT_URL",
    "http://127.0.0.1:8888/v1/chat/completions",
)
DEFAULT_LOCAL_GEMMA4_MODEL = os.environ.get(
    "LOCAL_GEMMA4_TEXT_MODEL",
    "unsloth/gemma-4-26B-A4B-it-GGUF",
)

_CLOUD_HOST_DENY_SUFFIXES: tuple[str, ...] = (
    "googleapis.com",
    "openai.com",
    "anthropic.com",
    "firecrawl.dev",
    "huggingface.co",
    "amazonaws.com",
    "azure.com",
    "cloudflare.com",
)


class CloudEgressViolationError(RuntimeError):
    """Raised when a non-loopback or cloud endpoint is passed for `stedding/` data."""


def assert_airgapped_endpoint(url: str) -> str:
    """Strictly allow only loopback endpoints (`localhost`, `127.0.0.1`, `::1`)."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise CloudEgressViolationError(f"Empty hostname in endpoint URL: {url!r}")
    if any(host == suffix or host.endswith(f".{suffix}") for suffix in _CLOUD_HOST_DENY_SUFFIXES):
        raise CloudEgressViolationError(
            f"Air-gap violation: cloud host {host!r} is forbidden for personal `stedding/` exports."
        )
    if host == "localhost":
        return url
    try:
        ip = ipaddress.ip_address(host)
    except ValueError as exc:
        raise CloudEgressViolationError(
            f"Air-gap violation: non-loopback hostname {host!r} is forbidden."
        ) from exc
    if not ip.is_loopback:
        raise CloudEgressViolationError(
            f"Air-gap violation: IP {host!r} is not loopback."
        )
    return url


def _query_local_memory_corpus(
    duckdb_path: Path,
    *,
    max_conversations: int = 80,
) -> dict[str, Any]:
    """Read high-signal titles, memories, projects, and recent user messages locally."""
    if not duckdb_path.exists():
        raise FileNotFoundError(f"Local DuckDB lakehouse not found: {duckdb_path}")

    with duckdb.connect(str(duckdb_path), read_only=True) as conn:
        archives = conn.execute(
            """
            SELECT provider, export_id, archive_path, archive_sha256,
                   byte_size, gemini_upload_eligible, conversation_count, message_count
            FROM ai_provider_exports.ai_export_archives
            WHERE verified = TRUE
            ORDER BY verified_at DESC
            """
        ).fetchall()

        memories = conn.execute(
            """
            SELECT provider, item_kind, title, content
            FROM ai_provider_exports.ai_memories_and_projects
            WHERE item_kind IN ('memory', 'custom_instructions', 'project')
            LIMIT 100
            """
        ).fetchall()

        conversations = conn.execute(
            """
            SELECT provider, title, model_slug, turn_count, updated_at
            FROM ai_provider_exports.ai_conversations
            ORDER BY updated_at DESC NULLS LAST
            LIMIT ?
            """,
            [max_conversations],
        ).fetchall()

    return {
        "archives": [
            {
                "provider": r[0],
                "export_id": r[1],
                "archive_path": r[2],
                "archive_sha256": r[3],
                "byte_size": r[4],
                "gemini_upload_eligible": bool(r[5]),
                "conversation_count": r[6],
                "message_count": r[7],
            }
            for r in archives
        ],
        "memories": [
            {"provider": r[0], "item_kind": r[1], "title": r[2], "content": r[3]}
            for r in memories
        ],
        "conversations": [
            {
                "provider": r[0],
                "title": r[1],
                "model_slug": r[2],
                "turn_count": r[3],
                "updated_at": r[4],
            }
            for r in conversations
        ],
    }


def _synthesize_with_local_gemma4(
    corpus: dict[str, Any],
    *,
    endpoint_url: str = DEFAULT_LOCAL_GEMMA4_URL,
    model: str = DEFAULT_LOCAL_GEMMA4_MODEL,
    transport: httpx.BaseTransport | None = None,
) -> str:
    """Call local Tier-3 Unsloth Studio Gemma 4 to distill a Gemini memory profile."""
    assert_airgapped_endpoint(endpoint_url)

    system_prompt = (
        "You are distilling a user's exported OpenAI and Anthropic AI history into a "
        "clean, structured memory profile to paste into gemini.google.com's "
        "'Import memory to Gemini' dialog. Organize into sections: "
        "1) Role & Background, 2) Technical Stack & Active Projects, "
        "3) Communication & Coding Preferences, 4) Recurring Domain Context. "
        "Flag any potentially sensitive personal details with `[REVIEW BEFORE PASTING]`."
    )
    user_payload = json.dumps(
        {
            "memories_and_projects": corpus["memories"][:40],
            "recent_conversation_titles": corpus["conversations"][:60],
        },
        ensure_ascii=False,
        default=str,
    )

    with httpx.Client(timeout=120.0, transport=transport) as client:
        resp = client.post(
            endpoint_url,
            json={
                "model": model,
                "temperature": 0.2,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_payload},
                ],
            },
        )
        resp.raise_for_status()
        data = resp.json()

    choices = data.get("choices") or []
    if choices and isinstance(choices[0], dict):
        msg = choices[0].get("message") or {}
        if isinstance(msg.get("content"), str):
            return msg["content"].strip()
    return ""


def prepare_gemini_handoff(
    duckdb_path: Path,
    out_dir: Path,
    *,
    use_local_llm: bool = True,
    endpoint_url: str = DEFAULT_LOCAL_GEMMA4_URL,
    model: str = DEFAULT_LOCAL_GEMMA4_MODEL,
    transport: httpx.BaseTransport | None = None,
) -> dict[str, Any]:
    """Generate `handoff_manifest.json` + reviewable `memory_summary.md` for Gemini."""
    corpus = _query_local_memory_corpus(duckdb_path)
    out_dir.mkdir(parents=True, exist_ok=True)

    summary_body = ""
    llm_used = False
    if use_local_llm:
        assert_airgapped_endpoint(endpoint_url)
        summary_body = _synthesize_with_local_gemma4(
            corpus,
            endpoint_url=endpoint_url,
            model=model,
            transport=transport,
        )
        llm_used = True
    else:
        lines = [
            "## Explicit Memories, Custom Instructions & Projects",
            "",
        ]
        for item in corpus["memories"]:
            lines.append(f"- **[{item['provider']} / {item['item_kind']}] {item['title']}**: {item['content'][:400]}")
        lines.extend(["", "## Recent Conversation Topics", ""])
        for conv in corpus["conversations"][:40]:
            lines.append(f"- **[{conv['provider']}]** {conv['title']} ({conv['turn_count']} turns)")
        summary_body = "\n".join(lines)

    summary_md = (
        "# Gemini Memory Import Summary (Review & Redact Before Pasting)\n\n"
        f"- Generated at: `{datetime.now(UTC).isoformat()}`\n"
        f"- Synthesis mode: `{'local_gemma4 (' + model + ')' if llm_used else 'deterministic_extract'}`\n"
        "- Target UI: `https://gemini.google.com` -> Settings -> **Import memory to Gemini**\n\n"
        "---\n\n"
        f"{summary_body}\n"
    )
    summary_path = out_dir / "memory_summary.md"
    summary_path.write_text(summary_md, encoding="utf-8")

    manifest = {
        "generated_at": datetime.now(UTC).isoformat(),
        "gemini_max_upload_bytes": GEMINI_MAX_UPLOAD_BYTES,
        "memory_summary_path": str(summary_path),
        "llm_synthesized": llm_used,
        "verified_archives": corpus["archives"],
    }
    manifest_path = out_dir / "handoff_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, default=str), encoding="utf-8")
    return manifest


_PROVIDER_LEGAL_META: dict[ProviderName, dict[str, str]] = {
    "openai": {
        "entity": "OpenAI Ireland Limited / OpenAI, L.L.C.",
        "portal": "https://privacy.openai.com/",
        "email": "dsar@openai.com",
        "products": "ChatGPT consumer account, chat history, memories, custom instructions, and OpenAI API Platform files/assistants/vector stores",
    },
    "anthropic": {
        "entity": "Anthropic Ireland, Limited / Anthropic, PBC",
        "portal": "https://privacy.anthropic.com/",
        "email": "privacy@anthropic.com",
        "products": "Claude consumer account (claude.ai), conversation history, Projects, artifacts, and Claude Console / API organization data",
    },
}


def generate_gdpr_erasure_packet(
    provider: ProviderName,
    receipt: ExportVerificationReceipt,
    account_email: str,
    out_dir: Path,
    audit_path: Path | None = None,
    *,
    include_api_org: bool = True,
) -> Path:
    """Generate a timestamped GDPR Article 17 Right to Erasure DSAR packet."""
    meta = _PROVIDER_LEGAL_META[provider]
    now = datetime.now(UTC)
    deadline = now + timedelta(days=30)
    date_slug = now.strftime("%Y-%m-%d")

    out_dir.mkdir(parents=True, exist_ok=True)
    packet_path = out_dir / f"{provider}_dsar_erasure_{date_slug}.md"

    api_clause = (
        "\n- All Developer API / Console artifacts (uploaded Files, Vector Stores, "
        "Assistants, Message Batches, and organization metadata) associated with this email."
        if include_api_org
        else ""
    )

    content = f"""# GDPR Article 17 Right to Erasure Request — {provider.upper()}

- **Date:** {now.strftime('%Y-%m-%d %H:%M UTC')}
- **Statutory 30-Day Response Deadline (GDPR Art. 12(3)):** {deadline.strftime('%Y-%m-%d')}
- **Data Controller:** {meta['entity']}
- **Privacy Portal:** {meta['portal']}
- **Privacy Contact:** {meta['email']}
- **Data Subject Email:** `{account_email}`

---

## Pre-Erasure Portability Verification Receipt (GDPR Art. 20)

- **Export ID:** `{receipt.export_id}`
- **Local Archive SHA-256:** `{receipt.archive_sha256}`
- **Conversations Verified:** {receipt.conversation_count}
- **Messages Verified:** {receipt.message_count}
- **Verified At:** `{receipt.verified_at}`

---

## Formal Erasure Notice (Copy/Paste to Portal or Email)

To the Data Protection Officer / Privacy Team at {meta['entity']},

I am writing to exercise my **Right to Erasure ("Right to be Forgotten") under Article 17 of the GDPR** (and any equivalent applicable data protection legislation) with respect to all personal data associated with my account (`{account_email}`).

Specifically, I request permanent erasure of:
- My consumer account and all associated {meta['products']}.
- All conversation logs, attachments, memories, custom instructions, and derived user profile embeddings.{api_clause}
- Any retention or inclusion of my personal data or prompts in model training or evaluation datasets (Article 21 objection to processing).

Please confirm in writing within one month (by **{deadline.strftime('%Y-%m-%d')}**) that my personal data has been permanently deleted, or specify the exact legal basis for any data you are legally required to retain temporarily.

Sincerely,
Account Holder (`{account_email}`)
"""
    packet_path.write_text(content, encoding="utf-8")

    if audit_path is not None:
        append_erasure_audit_event(
            audit_path,
            provider=provider,
            action="generate_gdpr_erasure_packet",
            target_id=str(packet_path),
            status="generated",
            dry_run=True,
            archive_sha256=receipt.archive_sha256,
            detail=f"Generated GDPR Art. 17 DSAR packet for {meta['portal']} / {meta['email']}.",
        )

    return packet_path
