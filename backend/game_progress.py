"""Persistent, deterministic gameplay state for the AI Town runtime."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable


NPC_NAMES = ("张三", "李四", "王五")

QUESTS = (
    {
        "id": "meet_the_team",
        "title": "认识团队",
        "description": "和小镇里的三位同事分别聊一聊。",
        "objectives": (
            ("meet_zhang", "和张三交谈"),
            ("meet_li", "和李四交谈"),
            ("meet_wang", "和王五交谈"),
        ),
    },
    {
        "id": "ship_the_prototype",
        "title": "制作产品原型",
        "description": "把需求转成一份能落地的原型方案。",
        "objectives": (
            ("brief", "和李四确认需求或方案"),
            ("engineering", "找张三讨论技术实现"),
            ("design", "找王五评审界面设计"),
        ),
    },
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class GameProgressStore:
    """SQLite-backed quest, relationship, and interaction state.

    The store deliberately keeps progression rule based. Chat generation can stay
    streaming and a slow or failed model response can never lose player progress.
    """

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS player_quest_state (
                    player_id TEXT NOT NULL,
                    quest_id TEXT NOT NULL,
                    state TEXT NOT NULL,
                    objective_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (player_id, quest_id)
                );
                CREATE TABLE IF NOT EXISTS relationship_affinity (
                    player_id TEXT NOT NULL,
                    npc_name TEXT NOT NULL,
                    affinity REAL NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (player_id, npc_name)
                );
                CREATE TABLE IF NOT EXISTS game_interactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    player_id TEXT NOT NULL,
                    npc_name TEXT NOT NULL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                """
            )

    def _ensure_player(self, player_id: str) -> None:
        now = _now()
        with self._connect() as connection:
            for index, quest in enumerate(QUESTS):
                objectives = {key: False for key, _ in quest["objectives"]}
                connection.execute(
                    """
                    INSERT OR IGNORE INTO player_quest_state
                    (player_id, quest_id, state, objective_json, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        player_id,
                        quest["id"],
                        "active" if index == 0 else "locked",
                        json.dumps(objectives, ensure_ascii=False),
                        now,
                    ),
                )
            for npc_name in NPC_NAMES:
                connection.execute(
                    """
                    INSERT OR IGNORE INTO relationship_affinity
                    (player_id, npc_name, affinity, updated_at)
                    VALUES (?, ?, 50.0, ?)
                    """,
                    (player_id, npc_name, now),
                )

    def get_affinity(self, npc_name: str, player_id: str) -> float:
        self._ensure_player(player_id)
        with self._connect() as connection:
            row = connection.execute(
                "SELECT affinity FROM relationship_affinity WHERE player_id = ? AND npc_name = ?",
                (player_id, npc_name),
            ).fetchone()
        return float(row["affinity"]) if row else 50.0

    def set_affinity(self, npc_name: str, affinity: float, player_id: str) -> None:
        self._ensure_player(player_id)
        with self._connect() as connection:
            connection.execute(
                """
                UPDATE relationship_affinity
                SET affinity = ?, updated_at = ?
                WHERE player_id = ? AND npc_name = ?
                """,
                (max(0.0, min(100.0, affinity)), _now(), player_id, npc_name),
            )

    def record_chat(self, player_id: str, npc_name: str, message: str) -> Dict:
        """Record an interaction and advance any matching deterministic objectives."""
        self._ensure_player(player_id)
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO game_interactions (player_id, npc_name, message, created_at)
                   VALUES (?, ?, ?, ?)""",
                (player_id, npc_name, message, _now()),
            )
            rows = connection.execute(
                "SELECT quest_id, state, objective_json FROM player_quest_state WHERE player_id = ?",
                (player_id,),
            ).fetchall()
            quest_rows = {row["quest_id"]: row for row in rows}
            changed = []

            welcome = quest_rows["meet_the_team"]
            welcome_objectives = json.loads(welcome["objective_json"])
            key_by_npc = {"张三": "meet_zhang", "李四": "meet_li", "王五": "meet_wang"}
            objective_key = key_by_npc.get(npc_name)
            if welcome["state"] == "active" and objective_key and not welcome_objectives[objective_key]:
                welcome_objectives[objective_key] = True
                changed.append("认识团队：" + npc_name)
            welcome_complete = all(welcome_objectives.values())
            self._save_quest(connection, player_id, "meet_the_team", "completed" if welcome_complete else "active", welcome_objectives)

            prototype = quest_rows["ship_the_prototype"]
            prototype_objectives = json.loads(prototype["objective_json"])
            prototype_state = prototype["state"]
            if welcome_complete and prototype_state == "locked":
                prototype_state = "active"
                changed.append("新任务：制作产品原型")
            if prototype_state == "active":
                normalized = message.lower()
                brief_words = ("需求", "方案", "原型", "项目", "功能", "规划")
                if npc_name == "李四" and any(word in normalized for word in brief_words):
                    if not prototype_objectives["brief"]:
                        prototype_objectives["brief"] = True
                        changed.append("需求已确认")
                elif prototype_objectives["brief"] and npc_name == "张三":
                    if not prototype_objectives["engineering"]:
                        prototype_objectives["engineering"] = True
                        changed.append("技术方案已讨论")
                elif prototype_objectives["brief"] and npc_name == "王五":
                    if not prototype_objectives["design"]:
                        prototype_objectives["design"] = True
                        changed.append("界面方案已评审")
            prototype_complete = all(prototype_objectives.values())
            if prototype_complete and prototype_state != "completed":
                changed.append("任务完成：制作产品原型")
            self._save_quest(
                connection,
                player_id,
                "ship_the_prototype",
                "completed" if prototype_complete else prototype_state,
                prototype_objectives,
            )

        state = self.get_state(player_id)
        state["changes"] = changed
        return state

    def _save_quest(
        self, connection: sqlite3.Connection, player_id: str, quest_id: str, state: str, objectives: Dict[str, bool]
    ) -> None:
        connection.execute(
            """UPDATE player_quest_state SET state = ?, objective_json = ?, updated_at = ?
               WHERE player_id = ? AND quest_id = ?""",
            (state, json.dumps(objectives, ensure_ascii=False), _now(), player_id, quest_id),
        )

    def get_state(self, player_id: str) -> Dict:
        self._ensure_player(player_id)
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT quest_id, state, objective_json FROM player_quest_state WHERE player_id = ?",
                (player_id,),
            ).fetchall()
            affinity_rows = connection.execute(
                "SELECT npc_name, affinity FROM relationship_affinity WHERE player_id = ?",
                (player_id,),
            ).fetchall()
        row_by_id = {row["quest_id"]: row for row in rows}
        quests = []
        for definition in QUESTS:
            row = row_by_id[definition["id"]]
            progress = json.loads(row["objective_json"])
            quests.append(
                {
                    "id": definition["id"],
                    "title": definition["title"],
                    "description": definition["description"],
                    "state": row["state"],
                    "objectives": [
                        {"id": key, "text": text, "completed": bool(progress.get(key))}
                        for key, text in definition["objectives"]
                    ],
                }
            )
        relationships = {
            row["npc_name"]: {"affinity": round(float(row["affinity"]), 1), "level": self.affinity_level(float(row["affinity"]))}
            for row in affinity_rows
        }
        return {"player_id": player_id, "quests": quests, "relationships": relationships, "changes": []}

    @staticmethod
    def affinity_level(affinity: float) -> str:
        if affinity >= 80:
            return "挚友"
        if affinity >= 60:
            return "亲密"
        if affinity >= 40:
            return "友好"
        if affinity >= 20:
            return "熟悉"
        return "陌生"
