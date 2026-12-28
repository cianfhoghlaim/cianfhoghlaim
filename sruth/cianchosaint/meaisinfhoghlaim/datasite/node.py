# CIANCHOSAINT — Sovereign Agency Datasite Node (`SyftBox` 3-way hash sync rewrite).
#
# Implements store-and-forward content-hash synchronization tolerating air-gapped
# Cross-Domain Solutions (CDS) and intermittent border links without opening inbound
# firewall ports or silently overwriting conflicting forensic artefacts.
#
# Licence: BUSL-1.1 (CIANCHOSAINT edition, per LICENSE.md)

"""SovereignDatasiteNode with deterministic 3-way SHA-256 sync state machine."""

from __future__ import annotations

import hashlib
import threading
from dataclasses import dataclass, field
from typing import Any, Literal

from .crypto_channel import DatasiteKeyPair, DatasitePublicKeyBundle, ReplayGuard
from .policy import DatasitePolicy, build_default_agency_policy
from .rds_governance import RDSApprovalQueue
from .twin import TwinAsset

SyncDecision = Literal["NO_OP", "FAST_FORWARD_PULL", "PUSH_LOCAL", "CONFLICT_QUARANTINED"]


@dataclass(frozen=True)
class SyncStateRecord:
    """3-way content-hash record mirroring `SyftBox` sync semantics."""

    path: str
    last_synced_sha256: str | None
    local_sha256: str | None
    remote_sha256: str | None
    decision: SyncDecision


def compute_3way_sync_decision(
    *,
    path: str,
    last_synced_sha256: str | None,
    local_sha256: str | None,
    remote_sha256: str | None,
) -> SyncStateRecord:
    """Resolve sync action without ever silently clobbering divergent forensic copies."""
    if local_sha256 == remote_sha256:
        return SyncStateRecord(path, last_synced_sha256, local_sha256, remote_sha256, "NO_OP")
    if local_sha256 == last_synced_sha256 and remote_sha256 is not None:
        return SyncStateRecord(
            path, last_synced_sha256, local_sha256, remote_sha256, "FAST_FORWARD_PULL"
        )
    if remote_sha256 == last_synced_sha256 and local_sha256 is not None:
        return SyncStateRecord(path, last_synced_sha256, local_sha256, remote_sha256, "PUSH_LOCAL")
    return SyncStateRecord(
        path, last_synced_sha256, local_sha256, remote_sha256, "CONFLICT_QUARANTINED"
    )


@dataclass
class SovereignDatasiteNode:
    """One sovereign public-sector agency node (`ga`, `psni`, `met`, `mi5_palace_barracks`, `mod`, `idf`)."""

    org_id: str
    jurisdiction: str  # "ie" | "ni" | "en" | "cross_border_cta"
    clearance_scope: str = "internal"
    policy: DatasitePolicy = field(init=False)
    keypair: DatasiteKeyPair = field(init=False)
    replay_guard: ReplayGuard = field(default_factory=ReplayGuard)
    rds_queue: RDSApprovalQueue = field(default_factory=RDSApprovalQueue)
    _local_store: dict[str, bytes] = field(default_factory=dict, repr=False)
    _last_synced_hashes: dict[str, str] = field(default_factory=dict, repr=False)
    _quarantine: dict[str, tuple[bytes, bytes]] = field(default_factory=dict, repr=False)
    _twins: dict[str, TwinAsset] = field(default_factory=dict, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def __post_init__(self) -> None:
        self.org_id = self.org_id.strip().lower()
        self.jurisdiction = self.jurisdiction.strip().lower()
        self.clearance_scope = self.clearance_scope.strip().lower()
        self.keypair = DatasiteKeyPair(self.org_id)
        self.policy = build_default_agency_policy(
            self.org_id,
            jurisdiction=self.jurisdiction,
            trusted_peers=(),
            clearance_scope=self.clearance_scope,
        )

    def set_policy(self, policy: DatasitePolicy) -> None:
        self.policy = policy

    def public_bundle(self) -> DatasitePublicKeyBundle:
        return self.keypair.public_bundle()

    def write_bytes(self, *, actor_org: str, path: str, content: bytes) -> str:
        """Write bytes into the node virtual store after ignore & ACL checks."""
        norm_path = self.policy.check_access(
            peer_org=actor_org,
            action="write",
            path=path,
            payload_bytes=len(content),
        )
        digest = hashlib.sha256(content).hexdigest()
        with self._lock:
            self._local_store[norm_path] = bytes(content)
        return digest

    def read_bytes(self, *, actor_org: str, path: str) -> bytes:
        norm_path = self.policy.check_access(peer_org=actor_org, action="read", path=path)
        with self._lock:
            if norm_path not in self._local_store:
                raise FileNotFoundError(f"Path {norm_path!r} not found on datasite {self.org_id!r}")
            return self._local_store[norm_path]

    def sync_with_remote(
        self,
        *,
        path: str,
        remote_content: bytes | None,
        peer_org: str,
    ) -> SyncStateRecord:
        """Run deterministic 3-way hash sync for `path` against a remote snapshot."""
        norm_path = self.policy.ignore_filter.assert_publishable(path)
        with self._lock:
            local_bytes = self._local_store.get(norm_path)
            local_hash = hashlib.sha256(local_bytes).hexdigest() if local_bytes is not None else None
            remote_hash = (
                hashlib.sha256(remote_content).hexdigest() if remote_content is not None else None
            )
            last_hash = self._last_synced_hashes.get(norm_path)
            rec = compute_3way_sync_decision(
                path=norm_path,
                last_synced_sha256=last_hash,
                local_sha256=local_hash,
                remote_sha256=remote_hash,
            )
            if rec.decision == "FAST_FORWARD_PULL" and remote_content is not None:
                self.policy.check_access(
                    peer_org=peer_org,
                    action="write",
                    path=norm_path,
                    payload_bytes=len(remote_content),
                )
                self._local_store[norm_path] = bytes(remote_content)
                self._last_synced_hashes[norm_path] = remote_hash  # type: ignore[assignment]
            elif rec.decision == "PUSH_LOCAL" and local_hash is not None:
                self._last_synced_hashes[norm_path] = local_hash
            elif rec.decision == "NO_OP" and local_hash is not None:
                self._last_synced_hashes[norm_path] = local_hash
            elif rec.decision == "CONFLICT_QUARANTINED":
                self._quarantine[norm_path] = (
                    bytes(local_bytes or b""),
                    bytes(remote_content or b""),
                )
            return rec

    def register_twin(self, twin: TwinAsset) -> None:
        if twin.owner_org != self.org_id:
            raise ValueError(
                f"Twin owner_org={twin.owner_org!r} != datasite org_id={self.org_id!r}"
            )
        with self._lock:
            self._twins[twin.asset_id] = twin

    def get_twin(self, asset_id: str) -> TwinAsset:
        with self._lock:
            if asset_id not in self._twins:
                raise KeyError(f"Twin {asset_id!r} not registered on {self.org_id!r}")
            return self._twins[asset_id]

    def list_twin_metadata(self) -> list[dict[str, Any]]:
        with self._lock:
            return [t.metadata() for t in self._twins.values()]

    def list_quarantined_paths(self) -> list[str]:
        with self._lock:
            return sorted(self._quarantine.keys())
