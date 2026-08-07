"""Application service for one bounded NPC decision per completed game day."""

from __future__ import annotations

import threading
from typing import Any, Mapping

from dialogue_service import DialogueService, NPCDialogueAgent
from logger import log_info
from npc_runtime import parse_decision
from prompt_assembler import build_autonomy_input


class AutonomyService:
    """Turn a validated model proposal into a deterministic world event."""

    def __init__(
        self,
        *,
        agents: Mapping[str, NPCDialogueAgent],
        dialogue_service: DialogueService,
        npc_actions: Any,
        world_simulation: Any,
    ) -> None:
        self.agents = agents
        self.dialogue_service = dialogue_service
        self.npc_actions = npc_actions
        self.world_simulation = world_simulation
        self._lock = threading.Lock()
        self._inflight_days: set[tuple[str, int]] = set()

    def run_day(self, player_id: str, day: int) -> None:
        key = (player_id, int(day))
        with self._lock:
            if key in self._inflight_days or self._already_decided(player_id, day):
                return
            self._inflight_days.add(key)
        try:
            npc_name = self.world_simulation.select_npc_for_autonomy(player_id, day)
            if npc_name not in self.agents:
                raise RuntimeError(f"缺少角色配置: {npc_name}")
            state = self.world_simulation.get_state(player_id)
            prompt = build_autonomy_input(
                world_context=self.world_simulation.build_agent_context(
                    player_id, npc_name
                ),
                day=day,
                state=state,
            )
            candidate = parse_decision(
                self.dialogue_service.generate_text(npc_name, prompt, player_id, 160)
            )
            if not candidate:
                log_info(f"第{day}天 {npc_name} 自主决策输出无效，已忽略")
                return
            decision_event = self.world_simulation.apply_autonomous_decision(
                player_id, npc_name, candidate, day
            )
            if not decision_event:
                log_info(f"第{day}天 {npc_name} 自主决策不满足世界规则，已忽略")
                return
            world_proposal = candidate.get("world_proposal")
            if isinstance(world_proposal, dict) and hasattr(self.world_simulation, "submit_world_proposal"):
                opportunity_event = self.world_simulation.submit_world_proposal(
                    player_id, npc_name, world_proposal, decision_event["id"]
                )
                if not opportunity_event:
                    log_info(f"第{day}天 {npc_name} 的世界事件候选未通过规则校验")
            payload = decision_event["payload"]
            if payload["chosen_action"] == "request_meeting":
                action = self.npc_actions.create_go_to_npc(
                    player_id, npc_name, payload["target"]
                )
                self.world_simulation.record_npc_action_started(
                    player_id,
                    action["id"],
                    npc_name,
                    payload["target"],
                    cause_event_id=decision_event["id"],
                )
        except Exception as exc:
            log_info(f"第{day}天 NPC自主决策失败，不影响世界推进: {exc}")
        finally:
            with self._lock:
                self._inflight_days.discard(key)

    def _already_decided(self, player_id: str, day: int) -> bool:
        return any(
            event["event_type"] == "npc_autonomous_decision"
            and int(event["tick"]) == int(day)
            for event in self.world_simulation.get_events(player_id, 200)
        )
