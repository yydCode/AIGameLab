"""Player-controlled runtime settings that affect NPC generation."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Dict


DEFAULTS = {
    "thinking_enabled": False,
    "max_tokens": 256,
    "token_hud_visible": True,
}
ALLOWED_MAX_TOKENS = {128, 256, 512}


class RuntimeSettingsStore:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS player_runtime_settings (
                    player_id TEXT PRIMARY KEY,
                    thinking_enabled INTEGER NOT NULL,
                    max_tokens INTEGER NOT NULL,
                    token_hud_visible INTEGER NOT NULL,
                    model_id TEXT NOT NULL DEFAULT '',
                    base_url TEXT NOT NULL DEFAULT '',
                    api_key TEXT NOT NULL DEFAULT ''
                )
                """
            )
            existing_columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(player_runtime_settings)")
            }
            for column, definition in (
                ("model_id", "TEXT NOT NULL DEFAULT ''"),
                ("base_url", "TEXT NOT NULL DEFAULT ''"),
                ("api_key", "TEXT NOT NULL DEFAULT ''"),
            ):
                if column not in existing_columns:
                    connection.execute(
                        f"ALTER TABLE player_runtime_settings ADD COLUMN {column} {definition}"
                    )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def get(self, player_id: str, include_secret: bool = False) -> Dict[str, Any]:
        with self._connect() as connection:
            connection.execute(
                """INSERT OR IGNORE INTO player_runtime_settings
                   (player_id, thinking_enabled, max_tokens, token_hud_visible)
                   VALUES (?, ?, ?, ?)""",
                (player_id, 0, DEFAULTS["max_tokens"], 1),
            )
            row = connection.execute(
                """SELECT thinking_enabled, max_tokens, token_hud_visible,
                          model_id, base_url, api_key
                   FROM player_runtime_settings WHERE player_id = ?""",
                (player_id,),
            ).fetchone()
        result = {
            "thinking_enabled": bool(row["thinking_enabled"]),
            "max_tokens": int(row["max_tokens"]),
            "token_hud_visible": bool(row["token_hud_visible"]),
            "model_id": row["model_id"],
            "base_url": row["base_url"],
            "has_api_key": bool(row["api_key"]),
        }
        if include_secret:
            result["api_key"] = row["api_key"]
        return result

    def update(self, player_id: str, changes: Dict[str, Any]) -> Dict[str, Any]:
        current = self.get(player_id, include_secret=True)
        if "thinking_enabled" in changes:
            current["thinking_enabled"] = bool(changes["thinking_enabled"])
        if "token_hud_visible" in changes:
            current["token_hud_visible"] = bool(changes["token_hud_visible"])
        if "max_tokens" in changes:
            max_tokens = int(changes["max_tokens"])
            if max_tokens not in ALLOWED_MAX_TOKENS:
                raise ValueError("max_tokens must be one of 128, 256, 512")
            current["max_tokens"] = max_tokens
        for key in ("model_id", "base_url"):
            if key in changes:
                value = str(changes[key]).strip()
                if len(value) > 300:
                    raise ValueError(f"{key} is too long")
                current[key] = value
        if "api_key" in changes and str(changes["api_key"]).strip():
            current["api_key"] = str(changes["api_key"]).strip()
            current["has_api_key"] = True
        with self._connect() as connection:
            connection.execute(
                """UPDATE player_runtime_settings
                   SET thinking_enabled = ?, max_tokens = ?, token_hud_visible = ?,
                       model_id = ?, base_url = ?, api_key = ?
                   WHERE player_id = ?""",
                (
                    int(current["thinking_enabled"]),
                    current["max_tokens"],
                    int(current["token_hud_visible"]),
                    current["model_id"],
                    current["base_url"],
                    current["api_key"],
                    player_id,
                ),
            )
        return self.get(player_id)
