"""tuatha.badges.identity — Context-scoped HMAC-SHA256 pseudonymous student commitments.

Upgrades Havona's `SHA256(hardcoded_seed:member_id)` pattern to fail-closed
`HMAC-SHA256(infisical_secret, domain_sep || context_id || student_id)` so
on-chain commitments cannot be correlated across schools or apps (per ERC-4361
§Security Considerations "Identifier Reuse" and GDPR under-18 safeguarding).
"""
from __future__ import annotations

import hashlib
import hmac
import os

_DOMAIN_SEPARATOR: bytes = b"tuatha-student-commitment-v1\x00"


class IdentityConfigError(RuntimeError):
    """Raised when `TUATHA_STUDENT_HMAC_KEY` is missing outside explicit dev/test mode."""


def derive_student_commitment(
    student_id: str,
    *,
    context_id: str,
    secret_key: bytes | None = None,
    allow_dev_fallback: bool = False,
) -> str:
    """Return a non-reversible, context-scoped 64-char lowercase hex commitment."""
    if not student_id.strip():
        raise ValueError("student_id must not be empty")
    if not context_id.strip():
        raise ValueError("context_id must not be empty")

    key = secret_key
    if key is None:
        env_key = os.environ.get("TUATHA_STUDENT_HMAC_KEY", "").strip()
        if env_key:
            key = env_key.encode("utf-8")
        elif allow_dev_fallback:
            key = b"tuatha-dev-only-non-production-hmac-key"
        else:
            raise IdentityConfigError(
                "Missing TUATHA_STUDENT_HMAC_KEY (Infisical-managed secret required; "
                "hardcoded production seed fallbacks are forbidden)."
            )

    message = (
        _DOMAIN_SEPARATOR
        + context_id.strip().encode("utf-8")
        + b"\x00"
        + student_id.strip().encode("utf-8")
    )
    return hmac.new(key, message, hashlib.sha256).hexdigest()


__all__ = ["IdentityConfigError", "derive_student_commitment"]
