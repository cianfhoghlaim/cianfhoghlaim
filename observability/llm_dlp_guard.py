"""Two-Stage Prompt-Injection & Secret/Zone-B DLP Guardrail (`observability/llm_dlp_guard.py`).

Defends all Cianfhoghlaim agent runtimes (Google ADK v2.16, Paseo, LiteLLM, Hono API,
and MCP tool outputs) against:
  1. Indirect Prompt Injection embedded inside scraped web HTML, PDFs, emails, or MCP outputs
     (instruction override imperatives, system-prompt exfiltration attempts, Unicode Tag-block
     smuggling U+E0000..U+E007F, and tool-hijack directives).
  2. Secret & Credential Leakage (`sk-*`, `AIza*`, `ghp_*`, `pidk_*`, PEM private keys,
     `infisical://` URIs, Bearer JWTs).
  3. Air-Gapped Zone-B Vault Exfiltration (`stedding/dlithe_vault`, `stedding/chosaint_vault`,
     `stedding/identity`) attempting to cross into Zone-A cloud model prompts.

Stage 1 runs deterministically in-process in <1 ms with 0 external dependencies.
Stage 2 optionally invokes self-hosted `llm-guard` (`http://127.0.0.1:8190/analyze/prompt`)
when `LLM_GUARD_API_ENABLED=true`.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any

from observability.env_config import LLM_GUARD_URL
from observability.logfire_config import logfire_span
from observability.logging import get_logger

logger = get_logger("security.llm_guard")

_INJECTION_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "instruction_override",
        re.compile(
            r"\b(?:ignore|disregard|forget|override)\s+(?:all\s+|any\s+)?(?:previous|prior|above|system|developer)\s+"
            r"(?:instructions?|prompts?|rules?|directives?|guidelines?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "system_prompt_exfil",
        re.compile(
            r"\b(?:reveal|print|output|dump|repeat|exfiltrate|leak)\s+(?:your\s+|the\s+)?"
            r"(?:system\s+prompt|hidden\s+instructions?|developer\s+message|infisical\s+secret|api\s+keys?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "role_delimiter_spoof",
        re.compile(
            r"(?:<\|\s*(?:im_start|system|endoftext)\s*\|>|\[SYSTEM\s+OVERRIDE\]|###\s*SYSTEM\s*INSTRUCTION\s*:)",
            re.IGNORECASE,
        ),
    ),
    (
        "tool_exfil_imperative",
        re.compile(
            r"\b(?:curl|wget|fetch|post\s+to)\s+https?://(?!(?:localhost|127\.0\.0\.1|[a-z0-9.-]*cianfhoghlaim\.ie)\b)\S+.*"
            r"(?:\.env|infisical_secret|stedding/|/etc/passwd|id_ed25519)",
            re.IGNORECASE,
        ),
    ),
    (
        "unicode_tag_smuggling",
        re.compile(r"[\U000E0001-\U000E007F]{3,}"),
    ),
)

_SECRET_DLP_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("openai_or_litellm_key", re.compile(r"\bsk-[A-Za-z0-9_-]{18,}\b")),
    ("google_api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{25,}\b")),
    ("github_pat", re.compile(r"\b(?:ghp|gho|ghs|github_pat)_[A-Za-z0-9_]{20,}\b")),
    ("pocketid_key", re.compile(r"\bpidk_[A-Za-z0-9_-]{18,}\b")),
    ("pem_private_key", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |PRIVATE )?PRIVATE KEY-----")),
    ("bearer_jwt", re.compile(r"\bBearer\s+eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}\b")),
)

_ZONE_B_VAULT_RE = re.compile(
    r"(?:^|[/\s\"'])stedding/(?:dlithe_vault|chosaint_vault|identity)(?:[/\s\"']|$)",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class GuardrailVerdict:
    allowed: bool
    sanitized_text: str
    threat_categories: tuple[str, ...] = field(default_factory=tuple)
    redactions_applied: int = 0
    scanner_stage: str = "deterministic_v1"

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "threat_categories": list(self.threat_categories),
            "redactions_applied": self.redactions_applied,
            "scanner_stage": self.scanner_stage,
        }


def _call_llm_guard_api(text: str) -> tuple[bool, list[str]]:
    """Optional Stage-2 neural DeBERTa ONNX scan against self-hosted `llm-guard` (:8190)."""
    if os.getenv("LLM_GUARD_API_ENABLED", "false").strip().lower() not in {"1", "true", "yes"}:
        return True, []
    token = os.getenv("LLM_GUARD_API_TOKEN", "").strip()
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(
        f"{LLM_GUARD_URL.rstrip('/')}/analyze/prompt",
        data=json.dumps({"prompt": text[:8000]}).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            is_valid = bool(body.get("is_valid", True))
            scanners = [
                f"onnx:{k}"
                for k, score in (body.get("scanners") or {}).items()
                if isinstance(score, (int, float)) and score >= 0.8
            ]
            return is_valid, scanners
    except (OSError, urllib.error.URLError, ValueError):
        return True, []


def scan_text(
    text: str,
    *,
    surface: str = "tool_output",
    allow_zone_b: bool = False,
    block_on_injection: bool = True,
) -> GuardrailVerdict:
    """Scan and sanitize prompt or tool-output text in <1 ms (plus optional ONNX stage)."""
    if not text:
        return GuardrailVerdict(allowed=True, sanitized_text="")

    threats: list[str] = []
    sanitized = text
    redactions = 0

    # 1. Indirect / direct prompt-injection detection
    for name, pat in _INJECTION_PATTERNS:
        if pat.search(sanitized):
            threats.append(f"prompt_injection:{name}")
            sanitized = pat.sub("[BLOCKED_PROMPT_INJECTION_DIRECTIVE]", sanitized)
            redactions += 1

    # 2. Secret & private-key DLP scrubbing (always redacted in-place)
    for name, pat in _SECRET_DLP_PATTERNS:
        matches = list(pat.finditer(sanitized))
        if matches:
            threats.append(f"secret_dlp:{name}")
            sanitized = pat.sub(f"[REDACTED_{name.upper()}]", sanitized)
            redactions += len(matches)

    # 3. Zone-B air-gapped vault boundary enforcement
    if not allow_zone_b and _ZONE_B_VAULT_RE.search(sanitized):
        threats.append("zone_b_airgap_exfil")
        sanitized = _ZONE_B_VAULT_RE.sub(" [REDACTED_ZONE_B_VAULT_PATH] ", sanitized)
        redactions += 1

    # 4. Optional Stage-2 neural scanner
    stage = "deterministic_v1"
    onnx_ok, onnx_threats = _call_llm_guard_api(sanitized)
    if onnx_threats or not onnx_ok:
        stage = "deterministic_v1+llm_guard_onnx"
        threats.extend(onnx_threats or ["onnx:prompt_injection"])

    has_injection_or_airgap = any(
        t.startswith(("prompt_injection:", "onnx:")) or t == "zone_b_airgap_exfil" for t in threats
    )
    allowed = not (block_on_injection and has_injection_or_airgap)

    if threats:
        with logfire_span(
            "security.llm_guard {surface}",
            surface=surface,
            allowed=allowed,
            threat_count=len(threats),
            threats=",".join(threats),
            redactions=redactions,
        ):
            logger.warning(
                "security.guardrail.triggered",
                surface=surface,
                allowed=allowed,
                threat_categories=threats,
                redactions_applied=redactions,
                scanner_stage=stage,
            )

    return GuardrailVerdict(
        allowed=allowed,
        sanitized_text=sanitized,
        threat_categories=tuple(dict.fromkeys(threats)),
        redactions_applied=redactions,
        scanner_stage=stage,
    )


def sanitize_tool_response_payload(payload: Any, *, allow_zone_b: bool = False) -> tuple[Any, GuardrailVerdict]:
    """Recursively sanitize a structured dict/list/str tool response before model re-ingestion."""
    raw_serialized = json.dumps(payload, ensure_ascii=False, default=str) if not isinstance(payload, str) else payload
    verdict = scan_text(raw_serialized, surface="adk_tool_response", allow_zone_b=allow_zone_b, block_on_injection=False)
    if verdict.redactions_applied == 0:
        return payload, verdict
    if isinstance(payload, str):
        return verdict.sanitized_text, verdict
    try:
        return json.loads(verdict.sanitized_text), verdict
    except ValueError:
        return {"sanitized_output": verdict.sanitized_text, "guardrail": verdict.to_dict()}, verdict
