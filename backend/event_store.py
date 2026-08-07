"""Append-only world event log with causal links and delayed effects."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable, List


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class EventStore:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(
                """
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS worlds (
                    player_id TEXT PRIMARY KEY,
                    scenario_id TEXT NOT NULL,
                    state_json TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS world_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_id TEXT NOT NULL,
                    tick INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    targets_json TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    visibility_json TEXT NOT NULL,
                    idempotency_key TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE(player_id, idempotency_key)
                );
                CREATE INDEX IF NOT EXISTS idx_world_events_player
                ON world_events(player_id, id DESC);
                CREATE TABLE IF NOT EXISTS event_causes (
                    player_id TEXT NOT NULL,
                    event_id INTEGER NOT NULL,
                    cause_event_id INTEGER NOT NULL,
                    PRIMARY KEY (player_id, event_id, cause_event_id)
                );
                CREATE TABLE IF NOT EXISTS scheduled_effects (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_id TEXT NOT NULL,
                    due_tick INTEGER NOT NULL,
                    event_type TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    targets_json TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    cause_event_id INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    executed_event_id INTEGER
                );
                CREATE INDEX IF NOT EXISTS idx_scheduled_due
                ON scheduled_effects(player_id, status, due_tick);
                """
            )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def ensure_world(self, player_id: str, scenario_id: str, initial_state: Dict) -> Dict:
        with self._connect() as connection:
            connection.execute(
                """INSERT OR IGNORE INTO worlds
                   (player_id, scenario_id, state_json, version, updated_at)
                   VALUES (?, ?, ?, 0, ?)""",
                (player_id, scenario_id, json.dumps(initial_state, ensure_ascii=False), _now()),
            )
        return self.get_state(player_id)

    def get_state(self, player_id: str) -> Dict | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT state_json FROM worlds WHERE player_id = ?", (player_id,)
            ).fetchone()
        return json.loads(row["state_json"]) if row else None

    def save_state(self, player_id: str, state: Dict) -> None:
        with self._connect() as connection:
            connection.execute(
                """UPDATE worlds SET state_json = ?, version = ?, updated_at = ?
                   WHERE player_id = ?""",
                (json.dumps(state, ensure_ascii=False), int(state["version"]), _now(), player_id),
            )

    def append(
        self,
        player_id: str,
        tick: int,
        event_type: str,
        actor: str,
        targets: Iterable[str],
        payload: Dict,
        causes: Iterable[int] = (),
        visibility: Iterable[str] = ("player",),
        idempotency_key: str | None = None,
    ) -> Dict:
        with self._connect() as connection:
            if idempotency_key:
                existing = connection.execute(
                    "SELECT * FROM world_events WHERE player_id = ? AND idempotency_key = ?",
                    (player_id, idempotency_key),
                ).fetchone()
                if existing:
                    return self._decode_event(existing, connection)
            cursor = connection.execute(
                """INSERT INTO world_events
                   (player_id, tick, event_type, actor, targets_json, payload_json,
                    visibility_json, idempotency_key, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    player_id, tick, event_type, actor,
                    json.dumps(list(targets), ensure_ascii=False),
                    json.dumps(payload, ensure_ascii=False),
                    json.dumps(list(visibility), ensure_ascii=False),
                    idempotency_key, _now(),
                ),
            )
            event_id = int(cursor.lastrowid)
            for cause_id in dict.fromkeys(int(value) for value in causes if int(value) > 0):
                connection.execute(
                    "INSERT OR IGNORE INTO event_causes (player_id, event_id, cause_event_id) VALUES (?, ?, ?)",
                    (player_id, event_id, cause_id),
                )
            row = connection.execute(
                "SELECT * FROM world_events WHERE id = ?", (event_id,)
            ).fetchone()
            return self._decode_event(row, connection)

    def list_events(self, player_id: str, limit: int = 50) -> List[Dict]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM world_events WHERE player_id = ? ORDER BY id DESC LIMIT ?",
                (player_id, max(1, min(200, int(limit)))),
            ).fetchall()
            return [self._decode_event(row, connection) for row in rows]

    def schedule(
        self,
        player_id: str,
        due_tick: int,
        event_type: str,
        actor: str,
        targets: Iterable[str],
        payload: Dict,
        cause_event_id: int,
    ) -> int:
        with self._connect() as connection:
            cursor = connection.execute(
                """INSERT INTO scheduled_effects
                   (player_id, due_tick, event_type, actor, targets_json,
                    payload_json, cause_event_id, status, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
                (
                    player_id, due_tick, event_type, actor,
                    json.dumps(list(targets), ensure_ascii=False),
                    json.dumps(payload, ensure_ascii=False), cause_event_id, _now(),
                ),
            )
            return int(cursor.lastrowid)

    def due_effects(self, player_id: str, tick: int) -> List[Dict]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT * FROM scheduled_effects
                   WHERE player_id = ? AND status = 'pending' AND due_tick <= ?
                   ORDER BY due_tick, id""",
                (player_id, tick),
            ).fetchall()
        effects = []
        for row in rows:
            value = dict(row)
            value["targets"] = json.loads(value.pop("targets_json"))
            value["payload"] = json.loads(value.pop("payload_json"))
            effects.append(value)
        return effects

    def mark_effect_executed(self, effect_id: int, event_id: int) -> None:
        with self._connect() as connection:
            connection.execute(
                """UPDATE scheduled_effects SET status = 'executed', executed_event_id = ?
                   WHERE id = ? AND status = 'pending'""",
                (event_id, effect_id),
            )

    def update_pending_task_completion(
        self,
        player_id: str,
        task_id: str,
        *,
        due_tick: int | None = None,
        effects: Dict | None = None,
        actor: str | None = None,
    ) -> bool:
        """Revise one pending task settlement without creating a duplicate effect."""
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT id, payload_json FROM scheduled_effects
                   WHERE player_id = ? AND status = 'pending' AND event_type = 'task_completed'
                   ORDER BY id""",
                (player_id,),
            ).fetchall()
            for row in rows:
                payload = json.loads(row["payload_json"])
                if payload.get("task_id") != task_id:
                    continue
                if effects is not None:
                    payload["effects"] = effects
                assignments = ["payload_json = ?"]
                values: list[object] = [json.dumps(payload, ensure_ascii=False)]
                if due_tick is not None:
                    assignments.append("due_tick = ?")
                    values.append(int(due_tick))
                if actor is not None:
                    assignments.append("actor = ?")
                    values.append(actor)
                values.append(int(row["id"]))
                connection.execute(
                    "UPDATE scheduled_effects SET " + ", ".join(assignments) + " WHERE id = ?",
                    values,
                )
                return True
        return False

    def cancel_pending_task_completion(self, player_id: str, task_id: str) -> bool:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT id, payload_json FROM scheduled_effects
                   WHERE player_id = ? AND status = 'pending' AND event_type = 'task_completed'""",
                (player_id,),
            ).fetchall()
            for row in rows:
                if json.loads(row["payload_json"]).get("task_id") != task_id:
                    continue
                connection.execute(
                    "UPDATE scheduled_effects SET status = 'cancelled' WHERE id = ? AND status = 'pending'",
                    (int(row["id"]),),
                )
                return True
        return False

    @staticmethod
    def _decode_event(row: sqlite3.Row, connection: sqlite3.Connection) -> Dict:
        value = dict(row)
        value["targets"] = json.loads(value.pop("targets_json"))
        value["payload"] = json.loads(value.pop("payload_json"))
        value["visibility"] = json.loads(value.pop("visibility_json"))
        causes = connection.execute(
            "SELECT cause_event_id FROM event_causes WHERE player_id = ? AND event_id = ? ORDER BY cause_event_id",
            (value["player_id"], value["id"]),
        ).fetchall()
        value["cause_event_ids"] = [int(cause["cause_event_id"]) for cause in causes]
        return value
