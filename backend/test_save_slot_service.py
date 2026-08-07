import sqlite3

import pytest

import agents
from save_slot_service import SaveSlotService


def write_value(database_path, value: str) -> None:
    connection = sqlite3.connect(database_path)
    try:
        connection.execute("CREATE TABLE IF NOT EXISTS sample (value TEXT NOT NULL)")
        connection.execute("DELETE FROM sample")
        connection.execute("INSERT INTO sample (value) VALUES (?)", (value,))
        connection.commit()
    finally:
        connection.close()


def read_value(database_path) -> str:
    connection = sqlite3.connect(database_path)
    try:
        return connection.execute("SELECT value FROM sample").fetchone()[0]
    finally:
        connection.close()


def test_save_slot_restores_a_consistent_database_snapshot(tmp_path):
    data_dir = tmp_path / "memory_data"
    data_dir.mkdir()
    database = data_dir / "world_events.db"
    write_value(database, "before-save")
    saves = SaveSlotService(data_dir)

    metadata = saves.save("slot_1", "测试存档")
    write_value(database, "after-save")
    restored = saves.load("slot_1")

    assert metadata["slot"] == "slot_1"
    assert restored["label"] == "测试存档"
    assert read_value(database) == "before-save"
    assert database.with_suffix(".db.bak").is_file()


def test_save_slot_rejects_tampered_snapshot(tmp_path):
    data_dir = tmp_path / "memory_data"
    data_dir.mkdir()
    database = data_dir / "world_events.db"
    write_value(database, "safe")
    saves = SaveSlotService(data_dir)
    saves.save("slot_1")

    snapshot = data_dir / "save_slots" / "slot_1" / "world_events.db"
    snapshot.write_bytes(snapshot.read_bytes() + b"tampered")

    with pytest.raises(ValueError, match="校验失败"):
        saves.load("slot_1")


def test_manager_creates_a_full_save_snapshot_in_an_isolated_data_directory(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(agents, "DATA_DIR", tmp_path / "memory_data")
    manager = agents.NPCAgentManager()
    manager.get_world_state("test-player")

    metadata = manager.save_game("slot_1", "管理器集成测试")

    assert metadata["slot"] == "slot_1"
    assert {item["name"] for item in metadata["files"]} == {
        "conversation_memory.db",
        "game_progress.db",
        "token_usage.db",
        "runtime_settings.db",
        "npc_actions.db",
        "world_events.db",
    }
