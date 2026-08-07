"""Application commands that may change authoritative game state."""

from __future__ import annotations

from typing import Any, Dict

from dialogue_service import DialogueService


class WorldCommandService:
    """Validate player intent before applying deterministic world transitions."""

    def __init__(
        self,
        *,
        dialogue_service: DialogueService,
        npc_actions: Any,
        world_simulation: Any,
    ) -> None:
        self.dialogue_service = dialogue_service
        self.npc_actions = npc_actions
        self.world_simulation = world_simulation

    def advance_time(self, player_id: str) -> Dict:
        self.dialogue_service.require_model(player_id)
        return self.world_simulation.advance_time(player_id)

    def advance_day(self, player_id: str) -> Dict:
        self.dialogue_service.require_model(player_id)
        return self.world_simulation.advance_day(player_id)

    def create_meeting_from_dialogue(
        self, npc_name: str, player_message: str, player_id: str
    ) -> Dict | None:
        target = self.npc_actions.target_from_message(npc_name, player_message)
        if not target:
            return None
        action = self.npc_actions.create_go_to_npc(player_id, npc_name, target)
        self.world_simulation.record_npc_action_started(
            player_id, action["id"], npc_name, target
        )
        return action

    def complete_meeting(self, action_id: int, player_id: str) -> Dict | None:
        before = self.npc_actions.get(action_id, player_id)
        action = self.npc_actions.complete(action_id, player_id)
        if before and before["status"] == "active" and action:
            self.world_simulation.record_npc_meeting_completed(
                player_id, action_id, action["npc_name"], action["target_npc"]
            )
        return action
