# CIANCHOSAINT — Sovereign Datasite Policy (`syft.pub.yaml` + `.syftignore` rewrite).
#
# Provides declarative per-agency path/file-type ACLs and non-overridable local
# ignore rules preventing private vaults (`stedding/**`), GGUF weights, keys, or
# raw restricted tables from ever syncing off-node.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""Declarative Datasite ACL policies and non-overridable ignore rules."""

from __future__ import annotations

import fnmatch
import posixpath
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

AccessAction = Literal["read", "write", "rpc"]

MAX_ENVELOPE_BYTES: int = 262_144  # 256 KiB default ceiling per RPC/sync envelope
DEFAULT_ALLOWED_EXTENSIONS: frozenset[str] = frozenset({".cbor", ".json"})

# Non-overridable local exclusion rules (`.syftignore` analogue).
# These paths MUST NEVER leave the host node or enter a sync bundle.
NON_OVERRIDABLE_IGNORE_PATTERNS: tuple[str, ...] = (
    "stedding/**",
    "*/stedding/**",
    "leabharlann/**",
    "*/leabharlann/**",
    "*.gguf",
    "*.pem",
    "*.key",
    "*.p12",
    "*.env",
    ".env.*",
    "*restricted_raw*",
    "*private_vault*",
    "*chosaint_vault*",
    "*dlithe_vault*",
    "*identity/*",
)


class DatasitePolicyError(PermissionError):
    """Raised when a Datasite ACL rule, extension check, size limit, or ignore rule fails."""


def normalize_virtual_path(path: str) -> str:
    """Normalize a Datasite virtual path and reject traversal attempts (`..`)."""
    raw = str(path or "").strip().replace("\\", "/")
    if not raw:
        raise DatasitePolicyError("Datasite path must not be empty")
    if "\x00" in raw:
        raise DatasitePolicyError("Datasite path contains null byte")
    # Check raw segments before normpath to reject traversal deterministically.
    segments = [seg for seg in raw.split("/") if seg and seg != "."]
    if any(seg == ".." for seg in segments):
        raise DatasitePolicyError(f"Path traversal forbidden in Datasite path: {path!r}")
    normalized = "/" + posixpath.normpath("/".join(segments)).lstrip("/")
    if normalized == "/.":
        return "/"
    return normalized


class DatasiteIgnoreFilter:
    """Local exclusion filter (`.syftignore` analogue) with non-overridable vault guards."""

    def __init__(self, extra_patterns: Iterable[str] = ()) -> None:
        self._patterns: tuple[str, ...] = tuple(
            dict.fromkeys((*NON_OVERRIDABLE_IGNORE_PATTERNS, *(p.strip() for p in extra_patterns if p.strip())))
        )

    @property
    def patterns(self) -> tuple[str, ...]:
        return self._patterns

    def is_ignored(self, path: str) -> bool:
        """Return True iff `path` matches any non-overridable or custom ignore pattern."""
        raw = str(path or "").strip().replace("\\", "/").lstrip("/")
        if not raw:
            return True
        norm = normalize_virtual_path(raw).lstrip("/")
        lower_candidates = (raw.lower(), norm.lower(), posixpath.basename(norm).lower())
        for pattern in self._patterns:
            pat = pattern.lower().lstrip("/")
            if any(fnmatch.fnmatch(cand, pat) for cand in lower_candidates):
                return True
            if pat.endswith("/**"):
                prefix = pat[:-3].rstrip("/")
                if norm.lower() == prefix or norm.lower().startswith(prefix + "/"):
                    return True
        return False

    def assert_publishable(self, path: str) -> str:
        """Validate `path` is safe to publish/sync; raise `DatasitePolicyError` if ignored."""
        normalized = normalize_virtual_path(path)
        if self.is_ignored(path) or self.is_ignored(normalized):
            raise DatasitePolicyError(
                f"Path {path!r} is hard-blocked by DatasiteIgnoreFilter (non-overridable local boundary)."
            )
        return normalized


@dataclass(frozen=True)
class DatasiteACLRule:
    """Single declarative permission entry (`syft.pub.yaml` rule equivalent)."""

    peer_org: str  # "*" for public read paths, or canonical agency org (e.g. "psni", "ga")
    actions: frozenset[AccessAction]
    path_prefixes: tuple[str, ...]
    allowed_extensions: frozenset[str] = DEFAULT_ALLOWED_EXTENSIONS
    max_bytes: int = MAX_ENVELOPE_BYTES

    def matches(
        self,
        *,
        peer_org: str,
        action: AccessAction,
        path: str,
        payload_bytes: int = 0,
    ) -> bool:
        clean_peer = peer_org.strip().lower()
        if self.peer_org not in ("*", clean_peer):
            return False
        if action not in self.actions:
            return False
        norm_path = normalize_virtual_path(path)
        path_ok = False
        for prefix in self.path_prefixes:
            norm_prefix = normalize_virtual_path(prefix)
            if norm_prefix == "/" or norm_path == norm_prefix or norm_path.startswith(norm_prefix.rstrip("/") + "/"):
                path_ok = True
                break
        if not path_ok:
            return False
        ext = posixpath.splitext(norm_path)[1].lower()
        if ext and self.allowed_extensions and ext not in self.allowed_extensions:
            return False
        if payload_bytes > self.max_bytes:
            return False
        return True


@dataclass
class DatasitePolicy:
    """Declarative governance policy for one sovereign agency Datasite node."""

    owner_org: str
    jurisdiction: str  # "ie" | "ni" | "en" | "cross_border_cta"
    clearance_scope: str = "internal"
    rules: list[DatasiteACLRule] = field(default_factory=list)
    ignore_filter: DatasiteIgnoreFilter = field(default_factory=DatasiteIgnoreFilter)
    allowed_http_hosts: frozenset[str] = field(default_factory=frozenset)

    def check_access(
        self,
        *,
        peer_org: str,
        action: AccessAction,
        path: str,
        payload_bytes: int = 0,
    ) -> str:
        """Validate ignore rules, ACL permissions, file extension, and byte ceiling.

        Returns the normalized virtual path if permitted; raises `DatasitePolicyError` otherwise.
        """
        norm_path = self.ignore_filter.assert_publishable(path)
        if peer_org.strip().lower() == self.owner_org.strip().lower():
            if payload_bytes > MAX_ENVELOPE_BYTES:
                raise DatasitePolicyError(
                    f"Payload {payload_bytes} bytes exceeds MAX_ENVELOPE_BYTES={MAX_ENVELOPE_BYTES}"
                )
            return norm_path
        for rule in self.rules:
            if rule.matches(
                peer_org=peer_org,
                action=action,
                path=norm_path,
                payload_bytes=payload_bytes,
            ):
                return norm_path
        raise DatasitePolicyError(
            f"Access denied on datasite={self.owner_org!r}: peer={peer_org!r}, "
            f"action={action!r}, path={norm_path!r}, bytes={payload_bytes}"
        )

    def check_egress_host(self, host: str) -> bool:
        """Verify an optional bridge host is explicitly allowlisted (`syft-http-bridge` pattern)."""
        clean = host.strip().lower()
        if not clean:
            return False
        if clean not in self.allowed_http_hosts:
            raise DatasitePolicyError(
                f"Egress host {clean!r} is not on datasite={self.owner_org!r} allowlist."
            )
        return True

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> DatasitePolicy:
        """Build a `DatasitePolicy` from a parsed `datasite_policy.yaml` dict."""
        owner = str(data.get("owner_org", "")).strip().lower()
        if not owner:
            raise DatasitePolicyError("datasite_policy requires non-empty owner_org")
        jurisdiction = str(data.get("jurisdiction", "cross_border_cta")).strip().lower()
        clearance_scope = str(data.get("clearance_scope", "internal")).strip().lower()
        rules: list[DatasiteACLRule] = []
        raw_rules = data.get("permissions", [])
        if not isinstance(raw_rules, Sequence):
            raise DatasitePolicyError("permissions must be a list of rule dicts")
        for entry in raw_rules:
            if not isinstance(entry, Mapping):
                raise DatasitePolicyError("each permission entry must be a mapping")
            peer = str(entry.get("user") or entry.get("peer_org") or "").strip().lower()
            actions = frozenset(str(a).strip().lower() for a in entry.get("access", ()))
            paths = tuple(normalize_virtual_path(str(p)) for p in entry.get("paths", entry.get("path", ())))
            exts = frozenset(
                str(e).strip().lower() for e in entry.get("file_types", DEFAULT_ALLOWED_EXTENSIONS)
            )
            max_b = int(entry.get("max_bytes", MAX_ENVELOPE_BYTES))
            rules.append(
                DatasiteACLRule(
                    peer_org=peer,
                    actions=actions,  # type: ignore[arg-type]
                    path_prefixes=paths,
                    allowed_extensions=exts,
                    max_bytes=max_b,
                )
            )
        extra_ignores = [str(p) for p in data.get("ignore_patterns", ())]
        allowed_hosts = frozenset(str(h).strip().lower() for h in data.get("allowed_http_hosts", ()))
        return cls(
            owner_org=owner,
            jurisdiction=jurisdiction,
            clearance_scope=clearance_scope,
            rules=rules,
            ignore_filter=DatasiteIgnoreFilter(extra_ignores),
            allowed_http_hosts=allowed_hosts,
        )


def build_default_agency_policy(
    owner_org: str,
    *,
    jurisdiction: str,
    trusted_peers: Iterable[str],
    clearance_scope: str = "internal",
) -> DatasitePolicy:
    """Create a least-privilege British-Isles inter-agency Datasite policy."""
    owner_clean = owner_org.strip().lower()
    peers = [p.strip().lower() for p in trusted_peers if p.strip().lower() != owner_clean]
    rules: list[DatasiteACLRule] = [
        DatasiteACLRule(
            peer_org="*",
            actions=frozenset({"read"}),
            path_prefixes=("/public/mock_twins",),
            allowed_extensions=frozenset({".json", ".cbor"}),
        )
    ]
    for peer in peers:
        rules.extend(
            [
                DatasiteACLRule(
                    peer_org=peer,
                    actions=frozenset({"write", "rpc"}),
                    path_prefixes=("/inbox/requests", "/fl/rounds"),
                    allowed_extensions=frozenset({".cbor", ".json"}),
                ),
                DatasiteACLRule(
                    peer_org=peer,
                    actions=frozenset({"read"}),
                    path_prefixes=("/outbox/responses", "/fl/rounds"),
                    allowed_extensions=frozenset({".cbor", ".json"}),
                ),
            ]
        )
    return DatasitePolicy(
        owner_org=owner_clean,
        jurisdiction=jurisdiction,
        clearance_scope=clearance_scope,
        rules=rules,
    )
