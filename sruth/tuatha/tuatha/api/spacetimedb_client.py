"""SpacetimeDB HTTP/WS client adapter matching `tuath-game/src/lib.rs` 1-to-1.

Synchronizes with the authoritative `tuath-game` SpacetimeDB module tables:
- `player_progress` (`id`, `player_identity`, `jurisdiction`, `subject`, `lo_code`,
  `mastery_bp`, `vernacular_completed`, `provenance_sha256`, `updated_at`)
- `anam_companion_state` (`player_identity`, `anam_spirit_balance`, `companion_level`,
  `formation`, `color_hex`, `native_vernacular_streak`)
- `player_runtime_state` (`player_identity`, `xp`, `level`, `current_zone`, `updated_at`)

And reducers:
- `award_anam_spirit(base_amount, jurisdiction, language_used, provenance_sha256)`
- `record_chamber_mastery(jurisdiction, subject, lo_code, mastery_bp, language_used, provenance_sha256)`
- `award_xp(amount)`
- `update_zone(zone)`

Provides an automatic in-memory offline fallback ledger whenever SpacetimeDB is
not running locally, enforcing the exact same Evidence Ladder G7 provenance
check and 1.5x Native Celtic Vernacular Multiplier.
"""
from __future__ import annotations

import json
import logging
import os
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

logger = logging.getLogger(__name__)

NATIVE_CELTIC_VERNACULARS: frozenset[str] = frozenset(
    {"ga", "gd", "cy", "gv", "kw", "br", "sco", "nrf"}
)

ANAM_FORMATIONS: tuple[str, ...] = (
    "AmbientCloak",
    "ScoutWisp",
    "ProtectiveBarrier",
    "KineticSwarm",
    "OghamGlyphProjection",
)


def is_native_celtic_vernacular(language_used: str) -> bool:
    """Return True when `language_used` is one of the 8 native Celtic / insular vernaculars."""
    normalized = (language_used or "").strip().lower()
    base = normalized.replace("_", "-").split("-", 1)[0]
    return base in NATIVE_CELTIC_VERNACULARS


def validate_provenance_sha256(provenance_sha256: str) -> str:
    """Enforce Evidence Ladder Gate G7: `provenance_sha256` must not be empty."""
    cleaned = (provenance_sha256 or "").strip()
    if not cleaned:
        raise ValueError(
            "Evidence Ladder G7 violation: provenance_sha256 must not be empty"
        )
    return cleaned


def compute_anam_spirit_award(base_amount: int, language_used: str) -> tuple[int, bool]:
    """Apply the 1.5x Native Celtic Vernacular Multiplier matching `tuath-game`."""
    if base_amount < 0:
        raise ValueError("base_amount must be non-negative")
    if is_native_celtic_vernacular(language_used):
        return (base_amount * 3) // 2, True
    return base_amount, False


def resolve_companion_tier(
    anam_spirit_balance: int,
    native_vernacular_streak: int,
) -> tuple[int, str, str]:
    """Resolve `(companion_level, formation, color_hex)` 1-to-1 with `tuath-game`."""
    if anam_spirit_balance >= 1200 or native_vernacular_streak >= 5:
        return 5, "OghamGlyphProjection", "#F59E0B"
    if anam_spirit_balance >= 700 or native_vernacular_streak >= 4:
        return 4, "KineticSwarm", "#FBBF24"
    if anam_spirit_balance >= 350 or native_vernacular_streak >= 3:
        return 3, "ProtectiveBarrier", "#34D399"
    if anam_spirit_balance >= 150 or native_vernacular_streak >= 2:
        return 2, "ScoutWisp", "#38BDF8"
    return 1, "AmbientCloak", "#2DD4BF"


@dataclass(frozen=True)
class SpacetimeDBConfig:
    """Connection configuration for the Tuatha SpacetimeDB module."""

    http_url: str = "http://127.0.0.1:3000"
    ws_url: str = "ws://127.0.0.1:3000"
    database: str = "tuath-game"
    auth_token: str | None = None
    timeout_s: float = 3.0
    force_in_memory: bool = False

    @classmethod
    def from_env(cls) -> SpacetimeDBConfig:
        return cls(
            http_url=os.environ.get("SPACETIMEDB_HTTP_URL", "http://127.0.0.1:3000").rstrip("/"),
            ws_url=os.environ.get("SPACETIMEDB_WS_URL", "ws://127.0.0.1:3000").rstrip("/"),
            database=os.environ.get("SPACETIMEDB_DB_NAME", "tuath-game"),
            auth_token=os.environ.get("SPACETIMEDB_AUTH_TOKEN"),
            timeout_s=float(os.environ.get("SPACETIMEDB_TIMEOUT_S", "3.0")),
            force_in_memory=os.environ.get("SPACETIMEDB_IN_MEMORY", "").lower() in {"1", "true", "yes"},
        )


@dataclass
class SpacetimeDBClient:
    """HTTP/WS adapter for Tuatha `player_progress`, `anam_companion_state`, and reducers."""

    config: SpacetimeDBConfig = field(default_factory=SpacetimeDBConfig.from_env)
    _memory_players: dict[str, dict[str, Any]] = field(default_factory=dict)
    _memory_progress_rows: list[dict[str, Any]] = field(default_factory=list)
    _memory_companion: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def ws_subscribe_url(self) -> str:
        """WebSocket subscription URL for live Babylon.js / PixiJS clients."""
        return f"{self.config.ws_url}/v1/database/{self.config.database}/subscribe"

    def _headers(self) -> dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.config.auth_token:
            headers["Authorization"] = f"Bearer {self.config.auth_token}"
        return headers

    def _post_json(self, path: str, payload: Any) -> Any | None:
        if self.config.force_in_memory:
            return None
        url = f"{self.config.http_url}{path}"
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers=self._headers(), method="POST")
        try:
            with urllib.request.urlopen(req, timeout=self.config.timeout_s) as resp:  # noqa: S310
                body = resp.read().decode("utf-8")
                return json.loads(body) if body else {}
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
            logger.debug("SpacetimeDB HTTP call %s unavailable (%s); using in-memory fallback", url, exc)
            return None

    def _ensure_memory_player(self, player_id: str) -> dict[str, Any]:
        if player_id not in self._memory_players:
            self._memory_players[player_id] = {
                "player_id": player_id,
                "player_identity": player_id,
                "display_name": f"Laoch {player_id[:8]}",
                "level": 1,
                "xp": 0,
                "current_zone": "tutorial_zone",
                "anam_spirit_balance": 0,
                "celtic_bonus_applied": False,
                "companion_level": 1,
                "companion_formation": "AmbientCloak",
                "companion_color_hex": "#2DD4BF",
                "native_vernacular_streak": 0,
                "provenance_sha256": None,
                "languages": {"ga": {"level": "beginner", "vocabulary_count": 0}},
                "active_quests": ["tutorial_greetings"],
                "completed_quests": [],
                "achievements": [],
                "mastery_records": [],
                "updated_at": datetime.now(UTC).isoformat(),
                "backend": "in_memory_fallback",
            }
        if player_id not in self._memory_companion:
            self._memory_companion[player_id] = {
                "player_identity": player_id,
                "anam_spirit_balance": 0,
                "companion_level": 1,
                "formation": "AmbientCloak",
                "color_hex": "#2DD4BF",
                "native_vernacular_streak": 0,
            }
        return self._memory_players[player_id]

    async def get_player_progress(self, player_id: str) -> dict[str, Any]:
        """Fetch player progress from SpacetimeDB `player_progress` SQL endpoint or fallback store."""
        safe_id = player_id.replace("'", "''")
        sql_path = f"/v1/database/{self.config.database}/sql"
        remote = self._post_json(
            sql_path,
            {"query": f"SELECT * FROM player_progress WHERE player_identity = '{safe_id}'"},
        )
        if isinstance(remote, list) and remote:
            rows = remote[0].get("rows", []) if isinstance(remote[0], dict) else []
            if rows:
                return {"player_id": player_id, "backend": "spacetimedb", "rows": rows, "row": rows[0]}

        return dict(self._ensure_memory_player(player_id))

    async def get_anam_companion_state(self, player_id: str) -> dict[str, Any]:
        """Fetch `anam_companion_state` from SpacetimeDB or the local fallback ledger."""
        safe_id = player_id.replace("'", "''")
        sql_path = f"/v1/database/{self.config.database}/sql"
        remote = self._post_json(
            sql_path,
            {"query": f"SELECT * FROM anam_companion_state WHERE player_identity = '{safe_id}'"},
        )
        if isinstance(remote, list) and remote:
            rows = remote[0].get("rows", []) if isinstance(remote[0], dict) else []
            if rows:
                return {"player_identity": player_id, "backend": "spacetimedb", "row": rows[0]}

        self._ensure_memory_player(player_id)
        return dict(self._memory_companion[player_id])

    async def award_anam_spirit(
        self,
        *,
        player_id: str,
        base_amount: int,
        jurisdiction: str,
        language_used: str,
        provenance_sha256: str,
    ) -> dict[str, Any]:
        """Invoke `award_anam_spirit` reducer with G7 check and 1.5x Celtic vernacular bonus."""
        checked_sha = validate_provenance_sha256(provenance_sha256)
        if not (jurisdiction or "").strip():
            raise ValueError("jurisdiction must not be empty")
        return await self.call_reducer(
            "award_anam_spirit",
            {
                "player_id": player_id,
                "base_amount": int(base_amount),
                "jurisdiction": jurisdiction.strip(),
                "language_used": language_used.strip(),
                "provenance_sha256": checked_sha,
            },
        )

    async def record_chamber_mastery(
        self,
        *,
        player_id: str,
        jurisdiction: str,
        subject: str,
        lo_code: str,
        mastery_bp: int,
        language_used: str,
        provenance_sha256: str,
    ) -> dict[str, Any]:
        """Invoke `record_chamber_mastery` reducer with G7 check."""
        checked_sha = validate_provenance_sha256(provenance_sha256)
        if not jurisdiction.strip() or not subject.strip() or not lo_code.strip():
            raise ValueError("jurisdiction, subject, and lo_code must all be non-empty")
        return await self.call_reducer(
            "record_chamber_mastery",
            {
                "player_id": player_id,
                "jurisdiction": jurisdiction.strip(),
                "subject": subject.strip(),
                "lo_code": lo_code.strip(),
                "mastery_bp": max(0, min(10_000, int(mastery_bp))),
                "language_used": language_used.strip(),
                "provenance_sha256": checked_sha,
            },
        )

    async def award_xp(self, *, player_id: str, amount: int) -> dict[str, Any]:
        """Invoke `award_xp` reducer."""
        return await self.call_reducer("award_xp", {"player_id": player_id, "amount": int(amount)})

    async def update_zone(self, *, player_id: str, zone: str) -> dict[str, Any]:
        """Invoke `update_zone` reducer."""
        if not (zone or "").strip():
            raise ValueError("zone must not be empty")
        return await self.call_reducer("update_zone", {"player_id": player_id, "zone": zone.strip()})

    async def call_reducer(self, reducer_name: str, args: dict[str, Any]) -> dict[str, Any]:
        """Invoke a `tuath-game` reducer with 1-to-1 local fallback ledger enforcement."""
        if reducer_name in {"award_anam_spirit", "record_chamber_mastery"}:
            validate_provenance_sha256(str(args.get("provenance_sha256", "")))

        reducer_path = f"/v1/database/{self.config.database}/call/{reducer_name}"
        remote_payload = {k: v for k, v in args.items() if k != "player_id"} if reducer_name in {
            "award_anam_spirit",
            "record_chamber_mastery",
            "award_xp",
            "update_zone",
        } else args
        remote = self._post_json(reducer_path, remote_payload)
        if remote is not None:
            return {"ok": True, "backend": "spacetimedb", "reducer": reducer_name, "result": remote}

        player_id = str(args.get("player_id") or args.get("player_identity") or "unknown")
        state = self._ensure_memory_player(player_id)
        now_iso = datetime.now(UTC).isoformat()

        if reducer_name == "award_xp":
            xp = int(args.get("amount", 0))
            state["xp"] = int(state.get("xp", 0)) + xp
            state["level"] = (state["xp"] // 1000) + 1

        elif reducer_name == "update_zone" and "zone" in args:
            state["current_zone"] = str(args["zone"])

        elif reducer_name == "award_anam_spirit":
            checked_sha = validate_provenance_sha256(str(args.get("provenance_sha256", "")))
            base_amount = int(args.get("base_amount", 0))
            lang = str(args.get("language_used", "en"))
            awarded, celtic_bonus = compute_anam_spirit_award(base_amount, lang)

            comp = self._memory_companion[player_id]
            new_balance = int(comp["anam_spirit_balance"]) + awarded
            new_streak = (int(comp["native_vernacular_streak"]) + 1) if celtic_bonus else 0
            lvl, formation, color_hex = resolve_companion_tier(new_balance, new_streak)

            comp.update(
                {
                    "anam_spirit_balance": new_balance,
                    "companion_level": lvl,
                    "formation": formation,
                    "color_hex": color_hex,
                    "native_vernacular_streak": new_streak,
                }
            )
            state.update(
                {
                    "anam_spirit_balance": new_balance,
                    "celtic_bonus_applied": celtic_bonus,
                    "last_anam_awarded": awarded,
                    "companion_level": lvl,
                    "companion_formation": formation,
                    "companion_color_hex": color_hex,
                    "native_vernacular_streak": new_streak,
                    "provenance_sha256": checked_sha,
                }
            )

        elif reducer_name == "record_chamber_mastery":
            checked_sha = validate_provenance_sha256(str(args.get("provenance_sha256", "")))
            jurisdiction = str(args.get("jurisdiction", "IE"))
            subject = str(args.get("subject", "mathematics"))
            lo_code = str(args.get("lo_code", ""))
            mastery_bp = max(0, min(10_000, int(args.get("mastery_bp", 0))))
            lang = str(args.get("language_used", "en"))
            vernacular = is_native_celtic_vernacular(lang)

            existing = next(
                (
                    r
                    for r in self._memory_progress_rows
                    if r["player_identity"] == player_id
                    and r["jurisdiction"] == jurisdiction
                    and r["subject"] == subject
                    and r["lo_code"] == lo_code
                ),
                None,
            )
            if existing is not None:
                existing["mastery_bp"] = max(int(existing["mastery_bp"]), mastery_bp)
                existing["vernacular_completed"] = bool(existing["vernacular_completed"]) or vernacular
                existing["provenance_sha256"] = checked_sha
                existing["updated_at"] = now_iso
                row = existing
            else:
                row = {
                    "id": len(self._memory_progress_rows) + 1,
                    "player_identity": player_id,
                    "jurisdiction": jurisdiction,
                    "subject": subject,
                    "lo_code": lo_code,
                    "mastery_bp": mastery_bp,
                    "vernacular_completed": vernacular,
                    "provenance_sha256": checked_sha,
                    "updated_at": now_iso,
                }
                self._memory_progress_rows.append(row)

            state["provenance_sha256"] = checked_sha
            state["celtic_bonus_applied"] = vernacular
            state["mastery_records"] = [
                dict(r) for r in self._memory_progress_rows if r["player_identity"] == player_id
            ]

        state["updated_at"] = now_iso
        state["backend"] = "in_memory_fallback"
        self._memory_players[player_id] = state
        return {"ok": True, "backend": "in_memory_fallback", "reducer": reducer_name, "state": dict(state)}


_DEFAULT_CLIENT: SpacetimeDBClient | None = None


def get_spacetimedb_client() -> SpacetimeDBClient:
    """Return the process-wide SpacetimeDB client singleton."""
    global _DEFAULT_CLIENT
    if _DEFAULT_CLIENT is None:
        _DEFAULT_CLIENT = SpacetimeDBClient()
    return _DEFAULT_CLIENT


__all__ = [
    "ANAM_FORMATIONS",
    "NATIVE_CELTIC_VERNACULARS",
    "SpacetimeDBClient",
    "SpacetimeDBConfig",
    "compute_anam_spirit_award",
    "get_spacetimedb_client",
    "is_native_celtic_vernacular",
    "resolve_companion_tier",
    "validate_provenance_sha256",
]
