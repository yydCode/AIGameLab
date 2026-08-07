"""Versioned, crash-safe save slots for the local single-player runtime."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Iterable


SAVE_VERSION = 1
MANUAL_SLOTS = {"slot_1", "slot_2", "slot_3"}
AUTOSAVE_SLOT = "autosave"
DATABASE_NAMES = (
    "conversation_memory.db",
    "game_progress.db",
    "token_usage.db",
    "runtime_settings.db",
    "npc_actions.db",
    "world_events.db",
)


class SaveSlotService:
    """Snapshot all local game stores without serializing runtime objects."""

    def __init__(self, data_dir: str | Path, autosave_interval_seconds: float = 30.0):
        self.data_dir = Path(data_dir)
        self.root = self.data_dir / "save_slots"
        self.root.mkdir(parents=True, exist_ok=True)
        self.autosave_interval_seconds = max(1.0, autosave_interval_seconds)
        self._last_autosave = 0.0
        self._lock = threading.RLock()

    def list_slots(self) -> list[Dict]:
        return [
            self._read_metadata(slot)
            for slot in ("slot_1", "slot_2", "slot_3", AUTOSAVE_SLOT)
            if self._slot_path(slot).is_dir()
        ]

    def save(self, slot: str, label: str = "") -> Dict:
        self._validate_slot(slot)
        with self._lock:
            stage_path = Path(tempfile.mkdtemp(prefix=f".{slot}-", dir=self.root))
            try:
                files = self._snapshot_databases(stage_path)
                metadata = {
                    "save_version": SAVE_VERSION,
                    "slot": slot,
                    "label": label.strip()[:80],
                    "created_at": datetime.now(timezone.utc).isoformat(
                        timespec="seconds"
                    ),
                    "files": files,
                }
                self._write_json_atomic(stage_path / "manifest.json", metadata)
                self._replace_slot(slot, stage_path)
                return metadata
            except Exception:
                shutil.rmtree(stage_path, ignore_errors=True)
                raise

    def autosave_if_due(self) -> Dict | None:
        now = time.monotonic()
        if now - self._last_autosave < self.autosave_interval_seconds:
            return None
        result = self.save(AUTOSAVE_SLOT, "自动存档")
        self._last_autosave = now
        return result

    def load(self, slot: str) -> Dict:
        self._validate_slot(slot)
        with self._lock:
            slot_path = self._slot_path(slot)
            metadata = self._read_metadata(slot)
            if int(metadata.get("save_version", 0)) != SAVE_VERSION:
                raise ValueError("该存档版本暂不支持加载")
            self._verify_snapshot(slot_path, metadata.get("files", []))
            restore_path = Path(
                tempfile.mkdtemp(prefix=f".restore-{slot}-", dir=self.data_dir)
            )
            backups: list[tuple[Path, Path]] = []
            try:
                for item in metadata["files"]:
                    name = item["name"]
                    staged = restore_path / name
                    shutil.copy2(slot_path / name, staged)
                for item in metadata["files"]:
                    name = item["name"]
                    destination = self.data_dir / name
                    staged = restore_path / name
                    backup = destination.with_suffix(destination.suffix + ".bak")
                    if destination.exists():
                        shutil.copy2(destination, backup)
                        backups.append((destination, backup))
                        destination.unlink()
                    os.replace(staged, destination)
                    for sidecar in (
                        destination.with_name(destination.name + "-wal"),
                        destination.with_name(destination.name + "-shm"),
                    ):
                        sidecar.unlink(missing_ok=True)
            except Exception:
                for destination, backup in backups:
                    if backup.exists():
                        shutil.copy2(backup, destination)
                raise
            finally:
                shutil.rmtree(restore_path, ignore_errors=True)
            return metadata

    def _snapshot_databases(self, destination: Path) -> list[Dict]:
        files: list[Dict] = []
        for name in DATABASE_NAMES:
            source = self.data_dir / name
            if not source.is_file():
                continue
            target = destination / name
            self._backup_database(source, target)
            files.append({"name": name, "sha256": self._checksum(target)})
        if not files:
            raise RuntimeError("没有可保存的游戏数据库")
        return files

    @staticmethod
    def _backup_database(source: Path, destination: Path) -> None:
        source_connection = sqlite3.connect(source)
        target_connection = sqlite3.connect(destination)
        try:
            source_connection.backup(target_connection)
        finally:
            target_connection.close()
            source_connection.close()

    def _replace_slot(self, slot: str, stage_path: Path) -> None:
        target = self._slot_path(slot)
        previous = self.root / f".{slot}.previous"
        if previous.exists():
            shutil.rmtree(previous, ignore_errors=True)
        if target.exists():
            os.replace(target, previous)
        try:
            # Windows can reject a directory rename even when the target does
            # not exist. The completed staging directory and previous slot keep
            # this copy-and-swap path recoverable on every supported platform.
            shutil.copytree(stage_path, target)
        except Exception:
            shutil.rmtree(target, ignore_errors=True)
            if previous.exists() and not target.exists():
                os.replace(previous, target)
            raise
        finally:
            shutil.rmtree(stage_path, ignore_errors=True)
        shutil.rmtree(previous, ignore_errors=True)

    def _read_metadata(self, slot: str) -> Dict:
        manifest = self._slot_path(slot) / "manifest.json"
        if not manifest.is_file():
            raise ValueError("存档槽为空或损坏")
        try:
            return json.loads(manifest.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError("存档元数据无法读取") from exc

    def _verify_snapshot(self, slot_path: Path, files: Iterable[Dict]) -> None:
        for item in files:
            name = item.get("name", "")
            source = slot_path / name
            if name not in DATABASE_NAMES or not source.is_file():
                raise ValueError("存档内容不完整")
            if item.get("sha256") != self._checksum(source):
                raise ValueError("存档校验失败")

    def _slot_path(self, slot: str) -> Path:
        return self.root / slot

    @staticmethod
    def _checksum(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(64 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    @staticmethod
    def _write_json_atomic(path: Path, value: Dict) -> None:
        temporary = path.with_suffix(".tmp")
        temporary.write_text(
            json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        os.replace(temporary, path)

    @staticmethod
    def _validate_slot(slot: str) -> None:
        if slot not in {*MANUAL_SLOTS, AUTOSAVE_SLOT}:
            raise ValueError("无效存档槽")
