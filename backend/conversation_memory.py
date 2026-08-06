"""Persistent, retrieval-friendly conversation memory for game NPCs."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Dict, Iterable, Iterator, List, Set


SHORT_ACKNOWLEDGEMENTS = {
    "好",
    "好的",
    "行",
    "可以",
    "嗯",
    "哦",
    "对",
    "是的",
    "知道了",
    "明白了",
    "继续",
}

AFFIRMATIONS = {"是", "是的", "对", "对的", "没错", "嗯", "确定", "真的"}
NEGATIONS = {"不", "不是", "没有", "没", "不对", "不是的", "没有这回事"}

STATE_LABELS = {
    "employment.status": "任职状态",
    "location.current": "当前位置",
    "task.current": "当前任务",
}

STATE_VALUE_LABELS = {
    ("employment.status", "terminated"): "已被辞退（当前不再任职）",
    ("employment.status", "resigned"): "已主动离职（当前不再任职）",
    ("employment.status", "employed"): "在职",
}


class ConversationMemoryStore:
    """Store trajectories, durable facts, events, and current NPC state."""

    def __init__(self, db_path: Path, recent_turn_limit: int = 3):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.recent_turn_limit = recent_turn_limit
        self._write_lock = threading.Lock()
        self._initialize()
        self._backfill_state_events()
        self._invalidate_untrusted_legacy_state()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.db_path, timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                PRAGMA journal_mode=WAL;
                CREATE TABLE IF NOT EXISTS conversation_turns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    npc_name TEXT NOT NULL,
                    player_id TEXT NOT NULL,
                    player_message TEXT NOT NULL,
                    npc_response TEXT NOT NULL,
                    created_at REAL NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_turns_owner
                ON conversation_turns(npc_name, player_id, id DESC);

                CREATE TABLE IF NOT EXISTS player_facts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    npc_name TEXT NOT NULL,
                    player_id TEXT NOT NULL,
                    fact_key TEXT NOT NULL,
                    fact_value TEXT NOT NULL,
                    source_message TEXT NOT NULL,
                    updated_at REAL NOT NULL,
                    UNIQUE(npc_name, player_id, fact_key)
                );
                CREATE INDEX IF NOT EXISTS idx_facts_owner
                ON player_facts(npc_name, player_id, updated_at DESC);

                CREATE TABLE IF NOT EXISTS memory_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    npc_name TEXT NOT NULL,
                    player_id TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    state_key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    display_value TEXT NOT NULL,
                    status TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    importance REAL NOT NULL,
                    source_message TEXT NOT NULL,
                    source_turn_id INTEGER,
                    occurred_at REAL NOT NULL,
                    supersedes_event_id INTEGER,
                    metadata_json TEXT NOT NULL DEFAULT '{}'
                );
                CREATE INDEX IF NOT EXISTS idx_events_owner
                ON memory_events(npc_name, player_id, occurred_at DESC);
                CREATE INDEX IF NOT EXISTS idx_events_state
                ON memory_events(npc_name, player_id, state_key, occurred_at DESC);
                CREATE UNIQUE INDEX IF NOT EXISTS idx_events_source
                ON memory_events(npc_name, player_id, source_turn_id, state_key, event_type)
                WHERE source_turn_id IS NOT NULL;

                CREATE TABLE IF NOT EXISTS npc_state (
                    npc_name TEXT NOT NULL,
                    player_id TEXT NOT NULL,
                    state_key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    display_value TEXT NOT NULL,
                    source_event_id INTEGER NOT NULL,
                    version INTEGER NOT NULL,
                    updated_at REAL NOT NULL,
                    PRIMARY KEY (npc_name, player_id, state_key)
                );

                CREATE TABLE IF NOT EXISTS memory_meta (
                    meta_key TEXT PRIMARY KEY,
                    meta_value TEXT NOT NULL
                );
                """
            )

    def prepare_turn(self, npc_name: str, player_id: str, message: str) -> List[int]:
        """Reserve player turns for dialogue and player facts only.

        A player can claim that an NPC was fired, moved, or resigned, but that is
        not an authoritative game event. World state must come from game rules or
        a server-side narrative event, never from an unverified chat message.
        """
        return []

    def add_turn(
        self,
        npc_name: str,
        player_id: str,
        player_message: str,
        npc_response: str,
        prepared_event_ids: Iterable[int] = (),
    ) -> int:
        now = time.time()
        facts = self._extract_facts(player_message)
        with self._write_lock, self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO conversation_turns
                    (npc_name, player_id, player_message, npc_response, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (npc_name, player_id, player_message, npc_response, now),
            )
            turn_id = int(cursor.lastrowid)
            event_ids = list(prepared_event_ids)
            if event_ids:
                placeholders = ",".join("?" for _ in event_ids)
                connection.execute(
                    f"""
                    UPDATE memory_events SET source_turn_id = ?
                    WHERE id IN ({placeholders}) AND source_turn_id IS NULL
                    """,
                    (turn_id, *event_ids),
                )
            for fact in facts:
                if fact["key"].startswith(("like:", "dislike:")):
                    opposite_prefix = (
                        "dislike:" if fact["key"].startswith("like:") else "like:"
                    )
                    connection.execute(
                        """
                        DELETE FROM player_facts
                        WHERE npc_name = ? AND player_id = ?
                          AND fact_key LIKE ? AND fact_value = ?
                        """,
                        (npc_name, player_id, f"{opposite_prefix}%", fact["value"]),
                    )
                connection.execute(
                    """
                    INSERT INTO player_facts
                        (npc_name, player_id, fact_key, fact_value, source_message, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    ON CONFLICT(npc_name, player_id, fact_key) DO UPDATE SET
                        fact_value = excluded.fact_value,
                        source_message = excluded.source_message,
                        updated_at = excluded.updated_at
                    """,
                    (
                        npc_name,
                        player_id,
                        fact["key"],
                        fact["value"],
                        player_message,
                        now,
                    ),
                )
            return turn_id

    def record_authoritative_state(
        self,
        npc_name: str,
        player_id: str,
        state_key: str,
        value: str,
        display_value: str | None = None,
        event_type: str = "game_state_update",
    ) -> int:
        """Apply a state transition emitted by the game, not by player dialogue."""
        candidate = {
            "event_type": event_type,
            "state_key": state_key,
            "value": value,
            "display_value": display_value or STATE_VALUE_LABELS.get((state_key, value), value),
            "importance": 1.0,
        }
        with self._write_lock, self._connect() as connection:
            return self._apply_confirmed_state(
                connection,
                npc_name,
                player_id,
                candidate,
                source_message="游戏系统事件",
                source_turn_id=None,
                occurred_at=time.time(),
                metadata={"source": "game"},
            )

    def get_current_state(self, npc_name: str, player_id: str) -> List[Dict]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT state_key, value, display_value, source_event_id,
                       version, updated_at
                FROM npc_state
                WHERE npc_name = ? AND player_id = ?
                ORDER BY state_key
                """,
                (npc_name, player_id),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_events(
        self,
        npc_name: str,
        player_id: str,
        limit: int = 20,
        status: str | None = "confirmed",
    ) -> List[Dict]:
        status_clause = "AND status = ?" if status else ""
        parameters: tuple = (
            (npc_name, player_id, status, limit)
            if status
            else (npc_name, player_id, limit)
        )
        with self._connect() as connection:
            rows = connection.execute(
                f"""
                SELECT id, event_type, state_key, value, display_value, status,
                       operation, importance, source_message, source_turn_id,
                       occurred_at, supersedes_event_id, metadata_json
                FROM memory_events
                WHERE npc_name = ? AND player_id = ? {status_clause}
                ORDER BY occurred_at DESC, id DESC
                LIMIT ?
                """,
                parameters,
            ).fetchall()
        events = []
        for row in rows:
            event = dict(row)
            event["metadata"] = json.loads(event.pop("metadata_json") or "{}")
            events.append(event)
        return events

    def get_relevant_events(
        self,
        npc_name: str,
        player_id: str,
        query: str,
        limit: int = 3,
    ) -> List[Dict]:
        normalized_query = self._normalize(query)
        if not normalized_query or normalized_query in SHORT_ACKNOWLEDGEMENTS:
            return []

        events = self.get_events(npc_name, player_id, limit=100)
        query_grams = self._character_ngrams(normalized_query)
        state_scope = self._query_state_scope(normalized_query)
        now = time.time()
        scored = []
        for event in events:
            candidate = self._normalize(
                f"{event['source_message']} {event['display_value']} {event['state_key']}"
            )
            candidate_grams = self._character_ngrams(candidate)
            overlap = len(query_grams & candidate_grams)
            scoped = event["state_key"] in state_scope
            if overlap == 0 and not scoped:
                continue
            coverage = overlap / len(query_grams) if query_grams else 0.0
            if not scoped and coverage < 0.18:
                continue
            age_days = max(0.0, (now - event["occurred_at"]) / 86400)
            recency = 1.0 / (1.0 + age_days / 30.0)
            score = coverage * 0.55 + event["importance"] * 0.3 + recency * 0.15
            if scoped:
                score += 0.4
            scored.append((score, event))

        scored.sort(key=lambda item: (item[0], item[1]["id"]), reverse=True)
        return [event for _, event in scored[:limit]]

    def _backfill_state_events(self) -> None:
        """Mark legacy trajectories as migrated without treating chat as world truth."""
        marker = "npc_state_backfill_v2"
        with self._write_lock, self._connect() as connection:
            completed = connection.execute(
                "SELECT meta_value FROM memory_meta WHERE meta_key = ?", (marker,)
            ).fetchone()
            if completed:
                return

            connection.execute(
                "INSERT INTO memory_meta(meta_key, meta_value) VALUES (?, ?)",
                (marker, str(time.time())),
            )

    def _invalidate_untrusted_legacy_state(self) -> None:
        """Remove state cards made by the pre-v2 player-message parser.

        Trajectories remain intact for audit/history, but their claims can no
        longer override the actual game world.
        """
        marker = "npc_state_trust_model_v2"
        with self._write_lock, self._connect() as connection:
            if connection.execute(
                "SELECT 1 FROM memory_meta WHERE meta_key = ?", (marker,)
            ).fetchone():
                return
            rows = connection.execute(
                "SELECT id, metadata_json FROM memory_events"
            ).fetchall()
            untrusted_ids = []
            for row in rows:
                metadata = json.loads(row["metadata_json"] or "{}")
                if metadata.get("source") != "game":
                    untrusted_ids.append(int(row["id"]))
            if untrusted_ids:
                placeholders = ",".join("?" for _ in untrusted_ids)
                connection.execute(
                    f"DELETE FROM npc_state WHERE source_event_id IN ({placeholders})",
                    untrusted_ids,
                )
                connection.execute(
                    f"""
                    UPDATE memory_events
                    SET status = 'rejected', operation = 'NOOP',
                        metadata_json = '{{"migration":"untrusted_player_claim"}}'
                    WHERE id IN ({placeholders})
                    """,
                    untrusted_ids,
                )
            connection.execute(
                "INSERT INTO memory_meta(meta_key, meta_value) VALUES (?, ?)",
                (marker, str(time.time())),
            )

    def _process_state_input(
        self,
        connection: sqlite3.Connection,
        npc_name: str,
        player_id: str,
        message: str,
        source_turn_id: int | None,
        occurred_at: float,
    ) -> List[int]:
        normalized = self._normalize(message)
        if normalized in AFFIRMATIONS or normalized in NEGATIONS:
            resolved = self._resolve_pending_event(
                connection,
                npc_name,
                player_id,
                confirmed=normalized in AFFIRMATIONS,
                confirmation_message=message,
                source_turn_id=source_turn_id,
                occurred_at=occurred_at,
            )
            return [resolved] if resolved else []

        candidate = self._extract_state_candidate(npc_name, message)
        if not candidate:
            return []
        event_id = self._record_state_event(
            connection,
            npc_name,
            player_id,
            candidate,
            message,
            source_turn_id,
            occurred_at,
        )
        return [event_id] if event_id else []

    def _record_state_event(
        self,
        connection: sqlite3.Connection,
        npc_name: str,
        player_id: str,
        candidate: Dict,
        source_message: str,
        source_turn_id: int | None,
        occurred_at: float,
    ) -> int | None:
        if source_turn_id is not None:
            existing = connection.execute(
                """
                SELECT id FROM memory_events
                WHERE npc_name = ? AND player_id = ? AND source_turn_id = ?
                  AND state_key = ? AND event_type = ?
                """,
                (
                    npc_name,
                    player_id,
                    source_turn_id,
                    candidate["state_key"],
                    candidate["event_type"],
                ),
            ).fetchone()
            if existing:
                return int(existing["id"])

        if candidate.get("pending"):
            cursor = connection.execute(
                """
                INSERT INTO memory_events
                    (npc_name, player_id, event_type, state_key, value,
                     display_value, status, operation, importance,
                     source_message, source_turn_id, occurred_at, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, 'pending', 'PENDING', ?, ?, ?, ?, '{}')
                """,
                (
                    npc_name,
                    player_id,
                    candidate["event_type"],
                    candidate["state_key"],
                    candidate["value"],
                    candidate["display_value"],
                    candidate["importance"],
                    source_message,
                    source_turn_id,
                    occurred_at,
                ),
            )
            return int(cursor.lastrowid)

        return self._apply_confirmed_state(
            connection,
            npc_name,
            player_id,
            candidate,
            source_message,
            source_turn_id,
            occurred_at,
        )

    def _apply_confirmed_state(
        self,
        connection: sqlite3.Connection,
        npc_name: str,
        player_id: str,
        candidate: Dict,
        source_message: str,
        source_turn_id: int | None,
        occurred_at: float,
        metadata: Dict | None = None,
    ) -> int:
        current = connection.execute(
            """
            SELECT value, source_event_id, version FROM npc_state
            WHERE npc_name = ? AND player_id = ? AND state_key = ?
            """,
            (npc_name, player_id, candidate["state_key"]),
        ).fetchone()
        if current is None:
            operation = "ADD"
            supersedes_event_id = None
            version = 1
        elif current["value"] == candidate["value"]:
            operation = "NOOP"
            supersedes_event_id = current["source_event_id"]
            version = current["version"]
        else:
            operation = "UPDATE"
            supersedes_event_id = current["source_event_id"]
            version = current["version"] + 1

        cursor = connection.execute(
            """
            INSERT INTO memory_events
                (npc_name, player_id, event_type, state_key, value,
                 display_value, status, operation, importance,
                 source_message, source_turn_id, occurred_at,
                 supersedes_event_id, metadata_json)
            VALUES (?, ?, ?, ?, ?, ?, 'confirmed', ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                npc_name,
                player_id,
                candidate["event_type"],
                candidate["state_key"],
                candidate["value"],
                candidate["display_value"],
                operation,
                candidate["importance"],
                source_message,
                source_turn_id,
                occurred_at,
                supersedes_event_id,
                json.dumps(metadata or {}, ensure_ascii=False),
            ),
        )
        event_id = int(cursor.lastrowid)
        if operation != "NOOP":
            connection.execute(
                """
                INSERT INTO npc_state
                    (npc_name, player_id, state_key, value, display_value,
                     source_event_id, version, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(npc_name, player_id, state_key) DO UPDATE SET
                    value = excluded.value,
                    display_value = excluded.display_value,
                    source_event_id = excluded.source_event_id,
                    version = excluded.version,
                    updated_at = excluded.updated_at
                """,
                (
                    npc_name,
                    player_id,
                    candidate["state_key"],
                    candidate["value"],
                    candidate["display_value"],
                    event_id,
                    version,
                    occurred_at,
                ),
            )
        return event_id

    def _resolve_pending_event(
        self,
        connection: sqlite3.Connection,
        npc_name: str,
        player_id: str,
        confirmed: bool,
        confirmation_message: str,
        source_turn_id: int | None,
        occurred_at: float,
    ) -> int | None:
        pending = connection.execute(
            """
            SELECT * FROM memory_events
            WHERE npc_name = ? AND player_id = ? AND status = 'pending'
              AND occurred_at >= ?
            ORDER BY occurred_at DESC, id DESC
            LIMIT 1
            """,
            (npc_name, player_id, occurred_at - 900),
        ).fetchone()
        if not pending:
            return None

        metadata = json.loads(pending["metadata_json"] or "{}")
        metadata["confirmation_message"] = confirmation_message
        metadata["confirmation_turn_id"] = source_turn_id
        if not confirmed:
            connection.execute(
                """
                UPDATE memory_events
                SET status = 'rejected', operation = 'NOOP', metadata_json = ?
                WHERE id = ?
                """,
                (json.dumps(metadata, ensure_ascii=False), pending["id"]),
            )
            return int(pending["id"])

        connection.execute(
            "UPDATE memory_events SET status = 'resolved' WHERE id = ?",
            (pending["id"],),
        )
        candidate = {
            "event_type": pending["event_type"],
            "state_key": pending["state_key"],
            "value": pending["value"],
            "display_value": pending["display_value"],
            "importance": pending["importance"],
        }
        return self._apply_confirmed_state(
            connection,
            npc_name,
            player_id,
            candidate,
            confirmation_message,
            source_turn_id,
            occurred_at,
            metadata={"confirmed_event_id": pending["id"]},
        )

    @classmethod
    def _extract_state_candidate(cls, npc_name: str, message: str) -> Dict | None:
        text = message.strip()
        target = rf"(?:你|{re.escape(npc_name)})"
        employment_terms = r"(?:辞退|开除|解雇|炒鱿鱼)"
        refers_to_npc = re.search(
            rf"(?:{target}.{{0,8}}{employment_terms}|{employment_terms}.{{0,4}}{target})",
            text,
        )

        if re.search(rf"{target}.{{0,6}}(?:重新录用|重新入职|复职|返聘)", text):
            return cls._state_candidate(
                "employment_rehired", "employment.status", "employed", 0.98
            )
        if re.search(rf"{target}.{{0,6}}(?:主动)?(?:辞职|离职)(?:了|啦)?", text):
            return cls._state_candidate(
                "employment_resigned", "employment.status", "resigned", 0.96
            )
        if refers_to_npc:
            rhetorical_assertion = "忘了" in text or bool(
                re.search(rf"不是.{{0,8}}{employment_terms}.{{0,3}}[吗么]", text)
            )
            is_question = not rhetorical_assertion and bool(
                re.search(r"(?:是不是|是否|有没有)", text)
                or re.search(r"(?:吗|么|\?|？)\s*$", text)
            )
            negated = re.search(
                rf"(?:{target}.{{0,5}}(?:没|没有|并未|不是).{{0,3}}{employment_terms}|"
                rf"(?:没|没有|并未).{{0,4}}{employment_terms}.{{0,3}}{target})",
                text,
            )
            if negated and "是不是" not in text and not rhetorical_assertion:
                candidate = cls._state_candidate(
                    "employment_not_terminated", "employment.status", "employed", 0.96
                )
                candidate["pending"] = is_question
                return candidate
            candidate = cls._state_candidate(
                "employment_terminated", "employment.status", "terminated", 0.99
            )
            candidate["pending"] = is_question
            return candidate

        task_match = re.search(
            rf"{target}(?:现在)?(?:去|要去|需要去|应该去)([^，。！？,.!?]{{1,30}})",
            text,
        )
        if task_match:
            task = task_match.group(1).strip()
            return {
                "event_type": "task_assigned",
                "state_key": "task.current",
                "value": task,
                "display_value": task,
                "importance": 0.85,
                "pending": False,
            }
        return None

    @staticmethod
    def _state_candidate(
        event_type: str, state_key: str, value: str, importance: float
    ) -> Dict:
        return {
            "event_type": event_type,
            "state_key": state_key,
            "value": value,
            "display_value": STATE_VALUE_LABELS.get((state_key, value), value),
            "importance": importance,
            "pending": False,
        }

    @staticmethod
    def _query_state_scope(normalized_query: str) -> Set[str]:
        scope: Set[str] = set()
        if any(
            word in normalized_query
            for word in (
                "辞退", "开除", "解雇", "离职", "辞职", "复职", "录用",
                "工作", "上班", "在职", "职位", "职业", "设计师", "工程师", "产品经理",
            )
        ):
            scope.add("employment.status")
        if any(word in normalized_query for word in ("任务", "去找", "要做", "安排")):
            scope.add("task.current")
        if any(word in normalized_query for word in ("在哪", "位置", "去了哪里")):
            scope.add("location.current")
        return scope

    def get_recent_turns(
        self, npc_name: str, player_id: str, limit: int | None = None
    ) -> List[Dict]:
        turn_limit = limit or self.recent_turn_limit
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, player_message, npc_response, created_at
                FROM conversation_turns
                WHERE npc_name = ? AND player_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (npc_name, player_id, turn_limit),
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def get_facts(
        self, npc_name: str, player_id: str, limit: int = 12
    ) -> List[Dict]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, fact_key, fact_value, source_message, updated_at
                FROM player_facts
                WHERE npc_name = ? AND player_id = ?
                ORDER BY updated_at DESC
                LIMIT ?
                """,
                (npc_name, player_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_relevant_turns(
        self,
        npc_name: str,
        player_id: str,
        query: str,
        exclude_ids: Iterable[int] = (),
        limit: int = 2,
    ) -> List[Dict]:
        normalized_query = self._normalize(query)
        if len(normalized_query) <= 1 or normalized_query in SHORT_ACKNOWLEDGEMENTS:
            return []

        excluded = set(exclude_ids)
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, player_message, npc_response, created_at
                FROM conversation_turns
                WHERE npc_name = ? AND player_id = ?
                ORDER BY id DESC
                LIMIT 100
                """,
                (npc_name, player_id),
            ).fetchall()

        scored = []
        query_grams = self._character_ngrams(normalized_query)
        for row in rows:
            if row["id"] in excluded:
                continue
            candidate = self._normalize(
                f"{row['player_message']} {row['npc_response']}"
            )
            candidate_grams = self._character_ngrams(candidate)
            if not candidate_grams:
                continue
            overlap = len(query_grams & candidate_grams)
            union = len(query_grams | candidate_grams)
            query_coverage = overlap / len(query_grams) if query_grams else 0.0
            jaccard = overlap / union if union else 0.0
            score = query_coverage * 0.7 + jaccard * 0.3
            if normalized_query in candidate:
                score += 0.35
            if overlap > 0 and score >= 0.10:
                scored.append((score, dict(row)))

        scored.sort(key=lambda item: (item[0], item[1]["id"]), reverse=True)
        return [row for _, row in scored[:limit]]

    def build_context(self, npc_name: str, player_id: str, query: str) -> str:
        current_state = self.get_current_state(npc_name, player_id)
        recent = self.get_recent_turns(npc_name, player_id)
        relevant_events = self.get_relevant_events(npc_name, player_id, query)
        relevant = self.get_relevant_turns(
            npc_name,
            player_id,
            query,
            exclude_ids=(turn["id"] for turn in recent),
        )
        facts = self.get_facts(npc_name, player_id)
        sections: List[str] = []

        if current_state:
            lines = ["【当前世界状态（最高优先级，覆盖初始角色背景和旧对话）】"]
            state_keys = set()
            for state in current_state:
                state_keys.add(state["state_key"])
                label = STATE_LABELS.get(state["state_key"], state["state_key"])
                lines.append(
                    f"- {npc_name}{label}: {state['display_value']} "
                    f"(状态版本 v{state['version']})"
                )
            if any(
                state["state_key"] == "employment.status"
                and state["value"] in {"terminated", "resigned"}
                for state in current_state
            ):
                lines.append(
                    f"- 连续性约束: {npc_name}当前已不在原岗位。不能声称仍在职、"
                    "正在推进公司新项目或继续接受公司工作；过去经历只能用过去时表达。"
                )
            if "task.current" in state_keys:
                lines.append("- 当前任务必须持续承接，除非玩家明确取消或更新任务。")
            sections.append("\n".join(lines))

        if recent:
            lines = ["【最近对话（按时间顺序，必须直接承接）】"]
            for turn in recent:
                lines.append(f"玩家: {turn['player_message']}")
                lines.append(f"{npc_name}: {turn['npc_response']}")
            sections.append("\n".join(lines))

        if relevant_events:
            lines = ["【与当前问题相关的历史事件（按重要性与相关性召回）】"]
            for event in relevant_events:
                time_text = time.strftime(
                    "%Y-%m-%d %H:%M", time.localtime(event["occurred_at"])
                )
                lines.append(
                    f"- [{time_text}] {event['display_value']}；"
                    f"来源: 玩家说“{event['source_message']}”"
                )
            sections.append("\n".join(lines))

        if facts:
            labels = {
                "identity:name": "玩家名字",
                "identity:job": "玩家职业",
                "identity:location": "玩家住址",
            }
            lines = ["【你记得的玩家信息】"]
            for fact in reversed(facts):
                fact_key = fact["fact_key"]
                if fact_key.startswith("like:"):
                    label = "玩家喜欢"
                elif fact_key.startswith("dislike:"):
                    label = "玩家不喜欢"
                elif fact_key.startswith("remember:"):
                    label = "玩家要求记住"
                else:
                    label = labels.get(fact_key, "玩家信息")
                lines.append(f"- {label}: {fact['fact_value']}")
            sections.append("\n".join(lines))

        if relevant:
            lines = ["【相关的较早对话】"]
            for turn in relevant:
                lines.append(f"玩家: {turn['player_message']}")
                lines.append(f"{npc_name}: {turn['npc_response']}")
            sections.append("\n".join(lines))

        if sections:
            sections.append(
                "【记忆使用规则】当前世界状态 > 当前消息 > 最近对话 > 历史事件。"
                "状态已经确认时必须自然承认并保持连续，不要再次质疑、遗忘或恢复成初始设定；"
                "只使用以上真实记忆，不要编造未出现过的经历或玩家信息。"
            )
        return "\n\n".join(sections)

    def list_memories(
        self, npc_name: str, player_id: str, limit: int = 10
    ) -> List[Dict]:
        turns = self.get_recent_turns(npc_name, player_id, limit)
        facts = self.get_facts(npc_name, player_id, limit)
        events = self.get_events(npc_name, player_id, limit)
        states = self.get_current_state(npc_name, player_id)
        memories = []
        for turn in reversed(turns):
            memories.append(
                {
                    "id": str(turn["id"]),
                    "content": (
                        f"玩家说: {turn['player_message']}\n"
                        f"{npc_name}说: {turn['npc_response']}"
                    ),
                    "type": "conversation",
                    "importance": 0.7,
                    "timestamp": turn["created_at"],
                    "metadata": {"player_id": player_id, "npc_name": npc_name},
                }
            )
        for fact in facts:
            memories.append(
                {
                    "id": f"fact-{fact['id']}",
                    "content": fact["fact_value"],
                    "type": "fact",
                    "importance": 0.9,
                    "timestamp": fact["updated_at"],
                    "metadata": {
                        "player_id": player_id,
                        "npc_name": npc_name,
                        "fact_key": fact["fact_key"],
                        "source_message": fact["source_message"],
                    },
                }
            )
        for event in events:
            memories.append(
                {
                    "id": f"event-{event['id']}",
                    "content": event["display_value"],
                    "type": "event",
                    "importance": event["importance"],
                    "timestamp": event["occurred_at"],
                    "metadata": {
                        "player_id": player_id,
                        "npc_name": npc_name,
                        "event_type": event["event_type"],
                        "state_key": event["state_key"],
                        "operation": event["operation"],
                        "source_message": event["source_message"],
                    },
                }
            )
        for state in states:
            memories.append(
                {
                    "id": f"state-{state['state_key']}",
                    "content": state["display_value"],
                    "type": "state",
                    "importance": 1.0,
                    "timestamp": state["updated_at"],
                    "metadata": {
                        "player_id": player_id,
                        "npc_name": npc_name,
                        "state_key": state["state_key"],
                        "version": state["version"],
                    },
                }
            )
        memories.sort(key=lambda item: item["timestamp"], reverse=True)
        return memories[:limit]

    def clear(
        self, npc_name: str, player_id: str, memory_type: str | None = None
    ) -> None:
        normalized_type = (memory_type or "all").lower()
        if normalized_type not in {
            "all",
            "working",
            "episodic",
            "conversation",
            "semantic",
            "fact",
            "facts",
            "event",
            "events",
            "state",
        }:
            raise ValueError(f"不支持的记忆类型: {memory_type}")

        with self._write_lock, self._connect() as connection:
            if normalized_type in {
                "all",
                "working",
                "conversation",
            }:
                connection.execute(
                    "DELETE FROM conversation_turns WHERE npc_name = ? AND player_id = ?",
                    (npc_name, player_id),
                )
            if normalized_type in {"all", "semantic", "fact", "facts"}:
                connection.execute(
                    "DELETE FROM player_facts WHERE npc_name = ? AND player_id = ?",
                    (npc_name, player_id),
                )
            if normalized_type in {"all", "episodic", "event", "events", "state"}:
                connection.execute(
                    "DELETE FROM memory_events WHERE npc_name = ? AND player_id = ?",
                    (npc_name, player_id),
                )
                connection.execute(
                    "DELETE FROM npc_state WHERE npc_name = ? AND player_id = ?",
                    (npc_name, player_id),
                )

    @classmethod
    def _extract_facts(cls, message: str) -> List[Dict[str, str]]:
        patterns = [
            ("identity:name", r"(?:我叫|我的名字是)\s*([\u4e00-\u9fffA-Za-z0-9_-]{1,16})"),
            ("identity:job", r"我是(?:一名|一个)?\s*([^，。！？,.!?]{2,24}(?:师|员|学生|老板))"),
            ("identity:location", r"我住在\s*([^，。！？,.!?]{2,30})"),
        ]
        facts: List[Dict[str, str]] = []
        for key, pattern in patterns:
            match = re.search(pattern, message)
            if match:
                facts.append({"key": key, "value": match.group(1).strip()})

        preferences = [
            ("like", r"我(?:很|最)?喜欢\s*([^，。！？,.!?]{1,30})"),
            ("dislike", r"我(?:很|最)?不喜欢\s*([^，。！？,.!?]{1,30})"),
            ("remember", r"(?:请)?记住[：:，,\s]*([^。！？.!?]{1,60})"),
        ]
        for prefix, pattern in preferences:
            for match in re.finditer(pattern, message):
                value = match.group(1).strip()
                digest = hashlib.sha1(value.encode("utf-8")).hexdigest()[:12]
                facts.append({"key": f"{prefix}:{digest}", "value": value})
        return facts

    @staticmethod
    def _normalize(text: str) -> str:
        return re.sub(r"[^\u4e00-\u9fffA-Za-z0-9]", "", text).lower()

    @staticmethod
    def _character_ngrams(text: str) -> Set[str]:
        if not text:
            return set()
        if len(text) == 1:
            return {text}
        return {text[index : index + 2] for index in range(len(text) - 1)}
