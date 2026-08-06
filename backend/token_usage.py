"""Persistent accounting for token usage returned by the model provider."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Dict


class TokenUsageStore:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS token_usage_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_id TEXT NOT NULL,
                    model TEXT NOT NULL,
                    usage_day TEXT NOT NULL,
                    input_cache_hit INTEGER NOT NULL,
                    input_cache_miss INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def record(self, player_id: str, model: str, usage: Dict[str, int]) -> None:
        values = {
            "input_cache_hit": max(0, int(usage.get("input_cache_hit", 0))),
            "input_cache_miss": max(0, int(usage.get("input_cache_miss", 0))),
            "output_tokens": max(0, int(usage.get("output_tokens", 0))),
        }
        if not any(values.values()):
            return
        now = datetime.now(timezone.utc)
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO token_usage_events
                (player_id, model, usage_day, input_cache_hit, input_cache_miss,
                 output_tokens, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    player_id,
                    model,
                    now.date().isoformat(),
                    values["input_cache_hit"],
                    values["input_cache_miss"],
                    values["output_tokens"],
                    now.isoformat(timespec="seconds"),
                ),
            )

    def get_summary(self, player_id: str) -> Dict[str, Any]:
        today = date.today().isoformat()
        with self._connect() as connection:
            daily = self._sum(connection, player_id, "AND usage_day = ?", (today,))
            total = self._sum(connection, player_id, "", ())
        return {"date": today, "today": daily, "total": total}

    @staticmethod
    def _sum(
        connection: sqlite3.Connection, player_id: str, extra_sql: str, parameters: tuple
    ) -> Dict[str, int]:
        row = connection.execute(
            f"""
            SELECT COALESCE(SUM(input_cache_hit), 0) AS input_cache_hit,
                   COALESCE(SUM(input_cache_miss), 0) AS input_cache_miss,
                   COALESCE(SUM(output_tokens), 0) AS output_tokens
            FROM token_usage_events WHERE player_id = ? {extra_sql}
            """,
            (player_id, *parameters),
        ).fetchone()
        result = dict(row)
        result["total_tokens"] = sum(result.values())
        return result
