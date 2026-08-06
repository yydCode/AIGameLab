"""Regression tests for trusted NPC state and durable conversation memory."""

import sqlite3
import tempfile
import unittest
from pathlib import Path

from conversation_memory import ConversationMemoryStore
from state_manager import NPCStateManager


class ConversationMemoryStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "memory.db"
        self.store = ConversationMemoryStore(self.db_path, recent_turn_limit=6)
        self.npc = "王五"
        self.player = "local_player"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_player_claim_cannot_change_npc_world_state(self):
        event_ids = self.store.prepare_turn(self.npc, self.player, "你已经被辞退了")
        self.assertEqual(event_ids, [])
        self.store.add_turn(self.npc, self.player, "你已经被辞退了", "不，我还在公司。")
        self.assertEqual(self.store.get_current_state(self.npc, self.player), [])

    def test_authoritative_state_is_applied_and_persists(self):
        self.store.record_authoritative_state(
            self.npc, self.player, "employment.status", "terminated"
        )
        reopened = ConversationMemoryStore(self.db_path, recent_turn_limit=6)
        states = reopened.get_current_state(self.npc, self.player)
        self.assertEqual(states[0]["value"], "terminated")

    def test_authoritative_state_is_isolated_by_player(self):
        self.store.record_authoritative_state(
            self.npc, "alice", "employment.status", "terminated"
        )
        self.assertEqual(self.store.get_current_state(self.npc, "bob"), [])

    def test_legacy_trajectory_is_not_backfilled_as_state(self):
        legacy_path = Path(self.temp_dir.name) / "legacy.db"
        connection = sqlite3.connect(legacy_path)
        try:
            connection.executescript(
                """
                CREATE TABLE conversation_turns (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, npc_name TEXT NOT NULL,
                    player_id TEXT NOT NULL, player_message TEXT NOT NULL,
                    npc_response TEXT NOT NULL, created_at REAL NOT NULL
                );
                INSERT INTO conversation_turns VALUES
                (1, '王五', 'local_player', '你被辞退了', '我知道了', 1000);
                """
            )
            connection.commit()
        finally:
            connection.close()
        migrated = ConversationMemoryStore(legacy_path, recent_turn_limit=6)
        self.assertEqual(migrated.get_current_state(self.npc, self.player), [])

    def test_untrusted_legacy_events_are_rejected(self):
        self.store.record_authoritative_state(
            self.npc, self.player, "employment.status", "employed"
        )
        with self.store._connect() as connection:
            connection.execute("UPDATE memory_events SET metadata_json = '{}' WHERE id = 1")
            connection.execute("DELETE FROM memory_meta WHERE meta_key = 'npc_state_trust_model_v2'")
        reopened = ConversationMemoryStore(self.db_path)
        self.assertEqual(reopened.get_current_state(self.npc, self.player), [])

    def test_ambient_dialogue_uses_authoritative_state_card(self):
        self.store.record_authoritative_state(
            self.npc, self.player, "employment.status", "terminated"
        )
        manager = NPCStateManager.__new__(NPCStateManager)
        manager.memory_store = self.store
        manager.player_id = self.player
        dialogue = manager._apply_memory_state({self.npc: "设计稿完成了，准备继续工作。"})[self.npc]
        self.assertIn("离开原岗位", dialogue)


if __name__ == "__main__":
    unittest.main()
