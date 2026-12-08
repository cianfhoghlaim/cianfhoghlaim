"""SpacetimeDB HTTP/WS client adapter for `tuatha_player_progress` & `game_state`.

Provides a clean async client targeting the active `tuath-game` SpacetimeDB
module (`SPACETIMEDB_HTTP_URL` / `SPACETIMEDB_WS_URL` / `SPACETIMEDB_DB_NAME`)
with an automatic in-memory dev fallback whenever SpacetimeDB is not reachable
in the local development environment.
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
    """HTTP/WS adapter for Tuatha `game_state` & `player_progress` with dev fallback."""

    config: SpacetimeDBConfig = field(default_factory=SpacetimeDBConfig.from_env)
    _memory_players: dict[str, dict[str, Any]] = field(default_factory=dict)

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

    async def get_player_progress(self, player_id: str) -> dict[str, Any]:
        """Fetch player progress from SpacetimeDB SQL endpoint or in-memory store."""
        sql_path = f"/v1/database/{self.config.database}/sql"
        remote = self._post_json(
            sql_path,
            {"query": f"SELECT * FROM player_progress WHERE player_id = '{player_id}'"},
        )
        if isinstance(remote, list) and remote:
            rows = remote[0].get("rows", []) if isinstance(remote[0], dict) else []
            if rows:
                return {"player_id": player_id, "backend": "spacetimedb", "row": rows[0]}

        if player_id not in self._memory_players:
            self._memory_players[player_id] = {
                "player_id": player_id,
                "display_name": f"Laoch {player_id[:8]}",
                "level": 1,
                "xp": 0,
                "current_zone": "tutorial_zone",
                "languages": {"ga": {"level": "beginner", "vocabulary_count": 0}},
                "active_quests": ["tutorial_greetings"],
                "completed_quests": [],
                "achievements": [],
                "updated_at": datetime.now(UTC).isoformat(),
                "backend": "in_memory_fallback",
            }
        return dict(self._memory_players[player_id])

    async def call_reducer(self, reducer_name: str, args: dict[str, Any]) -> dict[str, Any]:
        """Invoke a SpacetimeDB reducer (e.g. `award_xp`, `complete_quest`) with local fallback."""
        reducer_path = f"/v1/database/{self.config.database}/call/{reducer_name}"
        remote = self._post_json(reducer_path, args)
        if remote is not None:
            return {"ok": True, "backend": "spacetimedb", "reducer": reducer_name, "result": remote}

        player_id = str(args.get("player_id", "unknown"))
        state = await self.get_player_progress(player_id)
        if reducer_name == "award_xp":
            xp = int(args.get("amount", 0))
            state["xp"] = int(state.get("xp", 0)) + xp
            state["level"] = (state["xp"] // 1000) + 1
        elif reducer_name == "update_zone" and "zone" in args:
            state["current_zone"] = str(args["zone"])
        state["updated_at"] = datetime.now(UTC).isoformat()
        state["backend"] = "in_memory_fallback"
        self._memory_players[player_id] = state
        return {"ok": True, "backend": "in_memory_fallback", "reducer": reducer_name, "state": state}


_DEFAULT_CLIENT: SpacetimeDBClient | None = None


def get_spacetimedb_client() -> SpacetimeDBClient:
    """Return the process-wide SpacetimeDB client singleton."""
    global _DEFAULT_CLIENT
    if _DEFAULT_CLIENT is None:
        _DEFAULT_CLIENT = SpacetimeDBClient()
    return _DEFAULT_CLIENT


__all__ = [
    "SpacetimeDBConfig",
    "SpacetimeDBClient",
    "get_spacetimedb_client",
]
