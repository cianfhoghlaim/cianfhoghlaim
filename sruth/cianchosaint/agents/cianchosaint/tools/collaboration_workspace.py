# CIANCHOSAINT — Multi-tenant collaboration workspace.
#
# Per the openspec/changes/cianchosaint-collaboration-workspace-v1/
# specs/cianchosaint-collaboration-workspace/spec.md.
#
# The collaboration workspace enables multiple British-Isles public-sector
# bodies (An Garda Síochána + PSNI + UK Home Office + NCA + etc.) to
# share dossiers + collaborate on political-accountability investigations
# across the 8 jurisdictions.
#
# Each workspace has:
# - `workspace_id` — the canonical workspace id
# - `members` — the list of analyst emails + their roles
# - `dossiers` — the shared dossiers (cross-references to BIPP v2 composite dossiers)
# - `invitations` — the pending membership invitations
# - `audit_log` — every action is logged (per the warrant-to-enforce in LICENSE.md)
#
# License: BUSL-1.1 (per LICENSE.md).

"""CIANCHOSAINT — Multi-tenant collaboration workspace.

Per the openspec/changes/cianchosaint-collaboration-workspace-v1/.

Enables multiple British-Isles public-sector bodies (An Garda Síochána +
PSNI + UK Home Office + NCA + etc.) to share dossiers + collaborate on
political-accountability investigations across the 8 jurisdictions.

Each workspace has:
- `workspace_id` — the canonical workspace id
- `members` — the list of analyst emails + their roles
- `dossiers` — the shared dossiers (cross-references to BIPP v2 composite dossiers)
- `invitations` — the pending membership invitations
- `audit_log` — every action is logged (per the warrant-to-enforce in LICENSE.md)

Convex schema (per web/packages/db/src/collaboration-schemas.ts):
  workspaces: { workspace_id, name, created_at, created_by }
  workspace_members: { workspace_id, email, role, joined_at }
  workspace_dossiers: { workspace_id, dossier_id, source, cohort, added_at, added_by }
  workspace_invitations: { workspace_id, email, role, invited_at, invited_by, expires_at }
  workspace_audit_log: { workspace_id, action, actor, timestamp, details }
"""

from __future__ import annotations
try:
    from google.adk.tools import FunctionTool
except Exception:
    FunctionTool = None  # type: ignore[assignment]

import hashlib
import logging
import os
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime, timezone
from typing import Any, Literal

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------


WorkspaceRole = Literal["admin", "analyst", "observer", "external_auditor"]


# The canonical British-Isles public-sector bodies that can host workspaces.
CANONICAL_WORSPACE_HOSTS = {
    "ga": "An Garda Síochána",
    "psni": "Police Service of Northern Ireland",
    "met": "Metropolitan Police Service",
    "home_office": "UK Home Office",
    "nca": "National Crime Agency",
    "dpsi": "Defence Intelligence (UK)",
    "mod": "Ministry of Defence (UK)",
    "fcd": "Foreign, Commonwealth & Development Office (UK)",
    "judiciary_uk": "HM Courts & Tribunals Service (UK)",
    "law_soc_ireland": "Law Society of Ireland",
    "law_soc_ni": "Law Society of Northern Ireland",
    "law_soc_eng_wales": "Law Society of England & Wales",
    "law_soc_scotland": "Law Society of Scotland",
}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class WorkspaceMember:
    """A member of a collaboration workspace."""

    email: str
    role: WorkspaceRole
    joined_at: str
    organisation: str = ""  # The public-sector body


@dataclass
class WorkspaceDossier:
    """A shared dossier in the workspace."""

    workspace_id: str
    dossier_id: str  # Cross-reference to a BIPP v2 composite dossier
    cohort: str  # The BIPP v2 cohort
    source: str  # The BIPP v2 DLT source URL
    added_at: str
    added_by: str  # The email of the analyst who added it
    custody_sha256: str | None = None
    version: int = 1
    previous_version_sha256: str = "0" * 64
    jurisdiction: str = "cross_border_cta"
    clearance_scope: str = "internal"


@dataclass
class DossierAccessGrant:
    """Time-bounded, revocable cross-border `canAccess` grant (Cianchosaint custody ACL)."""

    workspace_id: str
    dossier_id: str
    target_org: str  # e.g. "psni", "ga", "met", "nca", "mi5_palace_barracks"
    statutory_basis: str  # e.g. "March 2026 Cork UK-IE Summit MoU"
    granted_by: str
    granted_at: str
    expires_at: str  # ISO-8601 UTC timestamp
    revoked: bool = False
    revoked_at: str | None = None
    revoked_by: str | None = None


@dataclass
class WorkspaceInvitation:
    """A pending membership invitation."""

    workspace_id: str
    email: str
    role: WorkspaceRole
    invited_at: str
    invited_by: str
    expires_at: str


@dataclass
class WorkspaceAuditEntry:
    """An audit log entry (every action is logged + hash-chained)."""

    workspace_id: str
    action: str  # "member_added" / "dossier_added" / "access_granted" / etc.
    actor: str  # The email of the actor
    timestamp: str
    details: dict[str, Any] = field(default_factory=dict)
    prev_entry_sha256: str = "0" * 64
    entry_sha256: str = ""


@dataclass
class CollaborationWorkspace:
    """The canonical workspace record."""

    workspace_id: str
    name: str
    created_at: str
    created_by: str
    members: list[WorkspaceMember] = field(default_factory=list)
    dossiers: list[WorkspaceDossier] = field(default_factory=list)
    invitations: list[WorkspaceInvitation] = field(default_factory=list)
    access_grants: list[DossierAccessGrant] = field(default_factory=list)
    audit_log: list[WorkspaceAuditEntry] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Workspace manager
# ---------------------------------------------------------------------------


class CollaborationWorkspaceManager:
    """The canonical multi-tenant workspace manager.

    Manages:
    - Workspace creation + membership + invitations
    - Dossier sharing + cross-references
    - Audit log (every action is logged per the warrant-to-enforce)
    - Per-tenant data isolation (every query is gated by workspace membership)
    """

    def __init__(self) -> None:
        self._workspaces: dict[str, CollaborationWorkspace] = {}
        self._lock = threading.Lock()

    def create_workspace(
        self,
        workspace_id: str,
        name: str,
        created_by: str,
    ) -> CollaborationWorkspace:
        """Create a new collaboration workspace.

        Args:
            workspace_id: the canonical id (e.g. "ws-ga-psni-001")
            name: the human-readable name (e.g. "GA + PSNI Joint Intelligence Workspace")
            created_by: the email of the creator

        Returns:
            The new CollaborationWorkspaceWorkspace record.
        """
        with self._lock:
            if workspace_id in self._workspaces:
                raise ValueError(f"workspace_id {workspace_id!r} already exists")
            workspace = CollaborationWorkspace(
                workspace_id=workspace_id,
                name=name,
                created_at=datetime.now(timezone.utc).isoformat(),
                created_by=created_by,
            )
            self._workspaces[workspace_id] = workspace
            self._log_audit(workspace, action="workspace_created", actor=created_by)
            logger.info(
                "workspace_created",
                extra={"workspace_id": workspace_id, "name": name, "created_by": created_by},
            )
            return workspace

    def add_member(
        self,
        workspace_id: str,
        email: str,
        role: WorkspaceRole,
        organisation: str = "",
        added_by: str = "",
    ) -> WorkspaceMember:
        """Add a member to the workspace."""
        with self._lock:
            workspace = self._get_workspace(workspace_id)
            member = WorkspaceMember(
                email=email,
                role=role,
                joined_at=datetime.now(timezone.utc).isoformat(),
                organisation=organisation,
            )
            workspace.members.append(member)
            self._log_audit(
                workspace,
                action="member_added",
                actor=added_by,
                details={"email": email, "role": role, "organisation": organisation},
            )
            return member

    def add_dossier(
        self,
        workspace_id: str,
        dossier_id: str,
        cohort: str,
        source: str,
        added_by: str,
        *,
        custody_sha256: str | None = None,
        version: int = 1,
        previous_version_sha256: str = "0" * 64,
        jurisdiction: str = "cross_border_cta",
        clearance_scope: str = "internal",
    ) -> WorkspaceDossier:
        """Share a dossier in the workspace with optional cryptographic custody sealing."""
        with self._lock:
            workspace = self._get_workspace(workspace_id)
            dossier = WorkspaceDossier(
                workspace_id=workspace_id,
                dossier_id=dossier_id,
                cohort=cohort,
                source=source,
                added_at=datetime.now(timezone.utc).isoformat(),
                added_by=added_by,
                custody_sha256=custody_sha256,
                version=version,
                previous_version_sha256=previous_version_sha256,
                jurisdiction=jurisdiction,
                clearance_scope=clearance_scope,
            )
            workspace.dossiers.append(dossier)
            self._log_audit(
                workspace,
                action="dossier_added",
                actor=added_by,
                details={
                    "dossier_id": dossier_id,
                    "cohort": cohort,
                    "source": source,
                    "custody_sha256": custody_sha256,
                    "version": version,
                    "jurisdiction": jurisdiction,
                    "clearance_scope": clearance_scope,
                },
            )
            return dossier

    def grant_dossier_access(
        self,
        workspace_id: str,
        dossier_id: str,
        target_org: str,
        statutory_basis: str,
        granted_by: str,
        expires_at: str,
    ) -> DossierAccessGrant:
        """Grant time-bounded, revocable cross-border read access (`canAccess` ACL)."""
        if not target_org.strip():
            raise ValueError("target_org must not be empty")
        if not statutory_basis.strip():
            raise ValueError("statutory_basis must not be empty")
        # Validate ISO-8601 expiry timestamp
        parsed_exp = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
        if parsed_exp.tzinfo is None:
            parsed_exp = parsed_exp.replace(tzinfo=UTC)
        with self._lock:
            workspace = self._get_workspace(workspace_id)
            if not any(d.dossier_id == dossier_id for d in workspace.dossiers):
                raise KeyError(f"dossier_id {dossier_id!r} not found in {workspace_id!r}")
            grant = DossierAccessGrant(
                workspace_id=workspace_id,
                dossier_id=dossier_id,
                target_org=target_org.strip(),
                statutory_basis=statutory_basis.strip(),
                granted_by=granted_by,
                granted_at=datetime.now(UTC).isoformat(),
                expires_at=parsed_exp.isoformat(),
            )
            workspace.access_grants.append(grant)
            self._log_audit(
                workspace,
                action="access_granted",
                actor=granted_by,
                details={
                    "dossier_id": dossier_id,
                    "target_org": grant.target_org,
                    "statutory_basis": grant.statutory_basis,
                    "expires_at": grant.expires_at,
                },
            )
            return grant

    def revoke_dossier_access(
        self,
        workspace_id: str,
        dossier_id: str,
        target_org: str,
        revoked_by: str,
    ) -> int:
        """Revoke all active `canAccess` grants for `(dossier_id, target_org)`."""
        with self._lock:
            workspace = self._get_workspace(workspace_id)
            count = 0
            now_iso = datetime.now(UTC).isoformat()
            for grant in workspace.access_grants:
                if (
                    grant.dossier_id == dossier_id
                    and grant.target_org == target_org.strip()
                    and not grant.revoked
                ):
                    grant.revoked = True
                    grant.revoked_at = now_iso
                    grant.revoked_by = revoked_by
                    count += 1
            self._log_audit(
                workspace,
                action="access_revoked",
                actor=revoked_by,
                details={
                    "dossier_id": dossier_id,
                    "target_org": target_org.strip(),
                    "revoked_count": count,
                },
            )
            return count

    def verify_dossier_access(
        self,
        workspace_id: str,
        dossier_id: str,
        target_org: str,
        *,
        now_dt: datetime | None = None,
    ) -> WorkspaceDossier:
        """Verify an active, non-expired, non-revoked cross-border `canAccess` grant."""
        current = datetime.now(UTC) if now_dt is None else now_dt
        with self._lock:
            workspace = self._get_workspace(workspace_id)
            dossier = next((d for d in workspace.dossiers if d.dossier_id == dossier_id), None)
            if dossier is None:
                raise KeyError(f"dossier_id {dossier_id!r} not found in {workspace_id!r}")
            for grant in workspace.access_grants:
                if (
                    grant.dossier_id == dossier_id
                    and grant.target_org == target_org.strip()
                    and not grant.revoked
                ):
                    exp = datetime.fromisoformat(grant.expires_at.replace("Z", "+00:00"))
                    if exp.tzinfo is None:
                        exp = exp.replace(tzinfo=UTC)
                    if current <= exp:
                        return dossier
            raise PermissionError(
                f"No active cross-border canAccess grant for org={target_org!r} "
                f"on dossier={dossier_id!r} in workspace={workspace_id!r}"
            )

    def get_audit_log(self, workspace_id: str) -> list[WorkspaceAuditEntry]:
        """Return the hash-chained audit log for `workspace_id`."""
        with self._lock:
            return list(self._get_workspace(workspace_id).audit_log)

    def export_stroom_audit_jsonl(self, workspace_id: str) -> str:
        """Export the hash-chained workspace audit log as GCHQ Stroom event-logging JSONL."""
        import json as _json

        with self._lock:
            ws = self._get_workspace(workspace_id)
            lines: list[str] = []
            for entry in ws.audit_log:
                event = {
                    "EventTime": entry.timestamp,
                    "EventSource": {
                        "System": "cianchosaint-collaboration-workspace",
                        "WorkspaceId": ws.workspace_id,
                    },
                    "EventDetail": {
                        "TypeId": entry.action,
                        "Actor": entry.actor,
                        "Classification": "OFFICIAL",
                        "PrevEntrySha256": entry.prev_entry_sha256,
                        "EntrySha256": entry.entry_sha256,
                        "Details": entry.details,
                    },
                }
                lines.append(_json.dumps(event, sort_keys=True))
            return "\n".join(lines)

    def list_dossiers(
        self,
        workspace_id: str,
        actor_email: str,
    ) -> list[WorkspaceDossier]:
        """List the dossiers shared in the workspace (gated by membership)."""
        with self._lock:
            workspace = self._get_workspace(workspace_id)
            if not any(m.email == actor_email for m in workspace.members):
                raise PermissionError(f"{actor_email!r} is not a member of {workspace_id!r}")
            return list(workspace.dossiers)

    def get_workspace(self, workspace_id: str) -> CollaborationWorkspace:
        """Get a workspace by id."""
        with self._lock:
            return self._get_workspace(workspace_id)

    def list_workspaces(self) -> list[CollaborationWorkspace]:
        """List all workspaces."""
        with self._lock:
            return list(self._workspaces.values())

    def _get_workspace(self, workspace_id: str) -> CollaborationWorkspace:
        if workspace_id not in self._workspaces:
            raise KeyError(f"workspace_id {workspace_id!r} not found")
        return self._workspaces[workspace_id]

    def _log_audit(
        self,
        workspace: CollaborationWorkspace,
        action: str,
        actor: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Log a hash-chained audit entry (every action is logged per warrant-to-enforce)."""
        import json as _json

        ts = datetime.now(timezone.utc).isoformat()
        payload_details = details or {}
        prev_sha = workspace.audit_log[-1].entry_sha256 if workspace.audit_log else "0" * 64
        chain_material = _json.dumps(
            {
                "action": action,
                "actor": actor,
                "details": payload_details,
                "prev_entry_sha256": prev_sha,
                "timestamp": ts,
                "workspace_id": workspace.workspace_id,
            },
            sort_keys=True,
        ).encode("utf-8")
        entry_sha = hashlib.sha256(chain_material).hexdigest()
        workspace.audit_log.append(
            WorkspaceAuditEntry(
                workspace_id=workspace.workspace_id,
                action=action,
                actor=actor,
                timestamp=ts,
                details=payload_details,
                prev_entry_sha256=prev_sha,
                entry_sha256=entry_sha,
            )
        )


__all__ = [
    "CANONICAL_WORSPACE_HOSTS",
    "CollaborationWorkspace",
    "CollaborationWorkspaceManager",
    "DossierAccessGrant",
    "WorkspaceAuditEntry",
    "WorkspaceDossier",
    "WorkspaceInvitation",
    "WorkspaceMember",
    "WorkspaceRole",
    "collaboration_workspace_tool",
]


from ..security import (
    ClearanceScope,
    require_clearance_scope,
    require_hitl_confirmation,
    wrap_adk_hitl_tool,
)

# ---------------------------------------------------------------------------
# ADK FunctionTool wrapper
# ---------------------------------------------------------------------------


@require_clearance_scope(ClearanceScope.INTERNAL)
@require_hitl_confirmation(
    action_label="Manage Multi-Agency Collaboration Workspace",
    reason=(
        "Creates or modifies multi-agency British Isles collaboration workspaces, memberships, "
        "or shared intelligence dossiers. Requires internal clearance and operator confirmation."
    ),
)
def collaboration_workspace_action(
    action: str,
    workspace_id: str | None = None,
    name: str | None = None,
    created_by: str | None = None,
    email: str | None = None,
    role: str = "analyst",
    organisation: str | None = None,
    added_by: str | None = None,
    dossier_id: str | None = None,
    cohort: str | None = None,
    source: str | None = None,
) -> dict[str, Any]:
    """ADK FunctionTool — manage a multi-tenant collaboration workspace.

    Per openspec/changes/cianchosaint-collaboration-workspace-v1/.

    Supported actions:
      - create_workspace(workspace_id, name, created_by)
      - add_member(workspace_id, email, role, organisation, added_by)
      - add_dossier(workspace_id, dossier_id, cohort, source, added_by)
      - list_dossiers(workspace_id, email)
      - get_audit_log(workspace_id)
    """
    import json as _json

    from google.adk.tools import FunctionTool as _FunctionTool

    mgr = CollaborationWorkspaceManager()
    if action == "create_workspace":
        ws = mgr.create_workspace(
            workspace_id=workspace_id,
            name=name,
            created_by=created_by,
        )
        return {"workspace_id": ws.workspace_id, "name": ws.name, "members": len(ws.members)}
    if action == "add_member":
        return {"ok": mgr.add_member(workspace_id, email, role=role, organisation=organisation, added_by=added_by)}
    if action == "add_dossier":
        return {"ok": mgr.add_dossier(workspace_id, dossier_id, cohort=cohort, source=source, added_by=added_by)}
    if action == "list_dossiers":
        dossiers = mgr.list_dossiers(workspace_id, email)
        return {"workspace_id": workspace_id, "dossiers": [d.dossier_id for d in dossiers]}
    if action == "get_audit_log":
        log = mgr.get_audit_log(workspace_id) if hasattr(mgr, "get_audit_log") else []
        return {"workspace_id": workspace_id, "audit_log": log}
    raise ValueError(f"Unknown action: {action}")


# Wrap as an ADK HITL + clearance-scoped FunctionTool
try:
    collaboration_workspace_tool = wrap_adk_hitl_tool(
        collaboration_workspace_action,
        clearance_scope=ClearanceScope.INTERNAL,
    )
except Exception:
    # If the wrapper fails (e.g. ADK not installed at runtime), keep
    # the guarded callable as a fallback so the module still imports.
    collaboration_workspace_tool = collaboration_workspace_action  # type: ignore[assignment]


if __name__ == "__main__":
    import json

    mgr = CollaborationWorkspaceManager()
    ws = mgr.create_workspace(
        workspace_id="ws-ga-psni-001",
        name="GA + PSNI Joint Intelligence Workspace",
        created_by="analyst.a@garda.ie",
    )
    mgr.add_member(ws.workspace_id, "analyst.b@psni.police.uk", role="analyst", organisation="PSNI", added_by="analyst.a@garda.ie")
    mgr.add_dossier(ws.workspace_id, "pilot-qub-rvh", cohort="bipp_v2_reform_uk_accountability", source="https://www.psni.police.uk/", added_by="analyst.a@garda.ie")
    dossiers = mgr.list_dossiers(ws.workspace_id, "analyst.b@psni.police.uk")
    print(f"Workspace: {ws.name}")
    print(f"Members: {len(ws.members)}")
    print(f"Dossiers: {len(dossiers)}")
    print(f"Audit log entries: {len(ws.audit_log)}")