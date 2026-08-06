"""Deterministic NPC actions triggered by player dialogue."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List


NPC_NAMES = ("张三", "李四", "王五")


class NPCActionStore:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS npc_actions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_id TEXT NOT NULL,
                    npc_name TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    target_npc TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    completed_at TEXT,
                    collaboration_json TEXT,
                    collaboration_started_at TEXT
                )
                """
            )
            columns = {
                row["name"]
                for row in connection.execute("PRAGMA table_info(npc_actions)")
            }
            if "collaboration_json" not in columns:
                connection.execute("ALTER TABLE npc_actions ADD COLUMN collaboration_json TEXT")
            if "collaboration_started_at" not in columns:
                connection.execute(
                    "ALTER TABLE npc_actions ADD COLUMN collaboration_started_at TEXT"
                )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def create_go_to_npc(self, player_id: str, npc_name: str, target_npc: str) -> Dict:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as connection:
            connection.execute(
                """UPDATE npc_actions SET status = 'cancelled', completed_at = ?
                   WHERE player_id = ? AND npc_name = ? AND status = 'active'""",
                (now, player_id, npc_name),
            )
            cursor = connection.execute(
                """INSERT INTO npc_actions
                   (player_id, npc_name, action_type, target_npc, status, created_at)
                   VALUES (?, ?, 'go_to_npc', ?, 'active', ?)""",
                (player_id, npc_name, target_npc, now),
            )
            action_id = int(cursor.lastrowid)
        return self.get(action_id, player_id)

    def get(self, action_id: int, player_id: str) -> Dict | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM npc_actions WHERE id = ? AND player_id = ?",
                (action_id, player_id),
            ).fetchone()
        return dict(row) if row else None

    def get_active(self, player_id: str) -> List[Dict]:
        with self._connect() as connection:
            rows = connection.execute(
                """SELECT * FROM npc_actions WHERE player_id = ? AND status = 'active'
                   ORDER BY id""",
                (player_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def complete(self, action_id: int, player_id: str) -> Dict | None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as connection:
            connection.execute(
                """UPDATE npc_actions SET status = 'completed', completed_at = ?
                   WHERE id = ? AND player_id = ? AND status = 'active'""",
                (now, action_id, player_id),
            )
        return self.get(action_id, player_id)

    def get_collaboration(self, action_id: int, player_id: str) -> List[Dict] | None:
        action = self.get(action_id, player_id)
        if not action or not action.get("collaboration_json"):
            return None
        try:
            dialogue = json.loads(action["collaboration_json"])
        except json.JSONDecodeError:
            return None
        return dialogue if isinstance(dialogue, list) else None

    def save_collaboration(
        self, action_id: int, player_id: str, dialogue: List[Dict]
    ) -> Dict | None:
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._connect() as connection:
            connection.execute(
                """UPDATE npc_actions
                   SET collaboration_json = ?, collaboration_started_at = ?
                   WHERE id = ? AND player_id = ? AND status = 'active'""",
                (json.dumps(dialogue, ensure_ascii=False), now, action_id, player_id),
            )
        return self.get(action_id, player_id)

    @staticmethod
    def target_from_message(npc_name: str, message: str) -> str | None:
        text = message.replace(" ", "")
        for target in NPC_NAMES:
            if target == npc_name:
                continue
            if re.search(rf"(?:去|找|前往|过去).{{0,3}}{re.escape(target)}", text):
                return target
        return None
