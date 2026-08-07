import asyncio

import pytest
from fastapi import BackgroundTasks, HTTPException

import main as api
from llm_gateway import ModelConfigurationRequired
from models import ChatRequest


class UnconfiguredManager:
    def __init__(self) -> None:
        self.mutated = False

    def get_npc_info(self, _npc_name: str) -> dict:
        return {"title": "AI工程师"}

    def require_model(self, _player_id: str) -> None:
        raise ModelConfigurationRequired("请先配置模型")

    def chat(self, *_args) -> str:
        self.mutated = True
        return "unreachable"

    def advance_world_day(self, *_args) -> dict:
        self.mutated = True
        return {}

    def advance_world_time(self, *_args) -> dict:
        self.mutated = True
        return {}

    def generate_action_collaboration(self, *_args) -> dict:
        self.mutated = True
        return {}


def assert_model_precondition(coroutine, manager: UnconfiguredManager) -> None:
    with pytest.raises(HTTPException) as raised:
        asyncio.run(coroutine)
    assert raised.value.status_code == 428
    assert manager.mutated is False


def test_chat_endpoints_require_a_configured_model(monkeypatch):
    manager = UnconfiguredManager()
    monkeypatch.setattr(api, "get_managers", lambda: (manager, None))
    request = ChatRequest(npc_name="张三", message="检查今天的任务")

    assert_model_precondition(api.chat_with_npc(request), manager)
    assert_model_precondition(api.stream_chat_with_npc(request), manager)


def test_time_advance_requires_a_configured_model(monkeypatch):
    manager = UnconfiguredManager()
    monkeypatch.setattr(api, "get_managers", lambda: (manager, None))

    assert_model_precondition(
        api.advance_world_day({"player_id": "player"}, BackgroundTasks()),
        manager,
    )
    assert_model_precondition(
        api.advance_world_time({"player_id": "player"}, BackgroundTasks()),
        manager,
    )


def test_npc_collaboration_requires_a_configured_model(monkeypatch):
    manager = UnconfiguredManager()
    monkeypatch.setattr(api, "get_managers", lambda: (manager, None))

    assert_model_precondition(api.collaborate_action(7, "player"), manager)
