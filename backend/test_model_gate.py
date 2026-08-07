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
        return {"day": 2}

    def advance_world_time(self, *_args) -> dict:
        self.mutated = True
        return {"day": 1}

    def generate_action_collaboration(self, *_args) -> dict:
        self.mutated = True
        return {}

    def is_model_configured(self, _player_id: str) -> bool:
        return False

    def get_world_state(self, _player_id: str) -> dict:
        return {"day": 1}

    def run_autonomous_day(self, *_args) -> None:
        self.mutated = True

    def resolve_world_risk(self, _player_id: str, risk_id: str, action_id: str) -> dict:
        self.mutated = True
        return {"risk_id": risk_id, "action_id": action_id}

    def resolve_world_period_action(self, _player_id: str, action_id: str) -> dict:
        self.mutated = True
        return {"action_id": action_id}

    def renegotiate_world_commitment(
        self, _player_id: str, commitment_id: str, change_id: str
    ) -> dict:
        self.mutated = True
        return {"commitment_id": commitment_id, "change_id": change_id}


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


def test_time_advance_remains_available_without_a_configured_model(monkeypatch):
    manager = UnconfiguredManager()
    monkeypatch.setattr(api, "get_managers", lambda: (manager, None))

    assert asyncio.run(api.advance_world_day({"player_id": "player"}, BackgroundTasks())) == {"day": 2}
    assert asyncio.run(api.advance_world_time({"player_id": "player"}, BackgroundTasks())) == {"day": 1}
    assert manager.mutated is True


def test_rule_risk_resolution_remains_available_without_a_configured_model(monkeypatch):
    manager = UnconfiguredManager()
    monkeypatch.setattr(api, "get_managers", lambda: (manager, None))

    result = asyncio.run(api.resolve_world_risk(
        "risk-1", {"player_id": "player", "action_id": "handle"}
    ))

    assert result == {"risk_id": "risk-1", "action_id": "handle"}
    assert manager.mutated is True


def test_period_actions_remain_available_without_a_configured_model(monkeypatch):
    manager = UnconfiguredManager()
    monkeypatch.setattr(api, "get_managers", lambda: (manager, None))

    result = asyncio.run(api.resolve_world_period_action(
        "period-1-morning-set_priorities", {"player_id": "player"}
    ))

    assert result == {"action_id": "period-1-morning-set_priorities"}
    assert manager.mutated is True


def test_commitment_renegotiation_remains_available_without_a_configured_model(monkeypatch):
    manager = UnconfiguredManager()
    monkeypatch.setattr(api, "get_managers", lambda: (manager, None))

    result = asyncio.run(api.renegotiate_world_commitment(
        "commitment-1", {"player_id": "player", "change_id": "delay_one_day"}
    ))

    assert result == {"commitment_id": "commitment-1", "change_id": "delay_one_day"}
    assert manager.mutated is True


def test_npc_collaboration_requires_a_configured_model(monkeypatch):
    manager = UnconfiguredManager()
    monkeypatch.setattr(api, "get_managers", lambda: (manager, None))

    assert_model_precondition(api.collaborate_action(7, "player"), manager)
