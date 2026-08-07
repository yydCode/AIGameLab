"""Compatibility facade for the NPC application services.

Routes and existing Godot code continue to call ``NPCAgentManager`` while new
features are implemented behind focused services instead of a god object.
"""

from __future__ import annotations

from pathlib import Path
import threading
from typing import Dict, List, Optional

from autonomy_service import AutonomyService
from conversation_memory import ConversationMemoryStore
from dialogue_service import DialogueService, NPCDialogueAgent
from game_progress import GameProgressStore
from llm_gateway import LLMGateway, ModelConfigurationRequired
from npc_actions import NPCActionStore
from npc_profiles import NPC_PROFILES
from prompt_assembler import build_character_prompt
from relationship_manager import RelationshipManager
from runtime_settings import RuntimeSettingsStore
from simulation_engine import WorldSimulation
from save_slot_service import SaveSlotService
from token_usage import TokenUsageStore
from world_command_service import WorldCommandService
from config import settings


NPC_ROLES = NPC_PROFILES
DATA_DIR = Path(__file__).with_name("memory_data")
SCENARIO_PATH = Path(__file__).with_name("scenarios") / "startup_team_v1.json"


class NPCAgentManager:
    """Compose application services and preserve the existing game API."""

    def __init__(self) -> None:
        self._state_lock = threading.RLock()
        self.llm = LLMGateway(
            model_id=settings.LLM_MODEL_ID,
            base_url=settings.LLM_BASE_URL,
            api_key=settings.LLM_API_KEY,
            temperature=0.6,
            timeout_seconds=20.0,
        )
        self.agents = self._create_agents()
        self.conversation_memory = ConversationMemoryStore(
            DATA_DIR / "conversation_memory.db", recent_turn_limit=6
        )
        self.game_progress = GameProgressStore(DATA_DIR / "game_progress.db")
        self.token_usage = TokenUsageStore(DATA_DIR / "token_usage.db")
        self.runtime_settings = RuntimeSettingsStore(
            DATA_DIR / "runtime_settings.db"
        )
        self.npc_actions = NPCActionStore(DATA_DIR / "npc_actions.db")
        self.world_simulation = WorldSimulation(
            SCENARIO_PATH, DATA_DIR / "world_events.db"
        )
        self.relationship_manager = RelationshipManager(
            self.game_progress, npc_names=NPC_ROLES.keys()
        )
        self.dialogue_service = DialogueService(
            llm=self.llm,
            agents=self.agents,
            conversation_memory=self.conversation_memory,
            game_progress=self.game_progress,
            relationship_manager=self.relationship_manager,
            runtime_settings=self.runtime_settings,
            token_usage=self.token_usage,
            npc_actions=self.npc_actions,
            world_simulation=self.world_simulation,
        )
        self.autonomy_service = AutonomyService(
            agents=self.agents,
            dialogue_service=self.dialogue_service,
            npc_actions=self.npc_actions,
            world_simulation=self.world_simulation,
        )
        self.world_commands = WorldCommandService(
            dialogue_service=self.dialogue_service,
            npc_actions=self.npc_actions,
            world_simulation=self.world_simulation,
        )
        self.save_slots = SaveSlotService(DATA_DIR)

    @staticmethod
    def _create_agents() -> Dict[str, NPCDialogueAgent]:
        return {
            name: NPCDialogueAgent(
                name=name,
                system_prompt=build_character_prompt(name, profile),
            )
            for name, profile in NPC_ROLES.items()
        }

    def chat(self, npc_name: str, message: str, player_id: str = "player") -> str:
        return "".join(self.stream_chat(npc_name, message, player_id))

    def stream_chat(
        self, npc_name: str, message: str, player_id: str = "player"
    ):
        with self._state_lock:
            yield from self.dialogue_service.stream_chat(npc_name, message, player_id)
            self.save_slots.autosave_if_due()

    def require_model(self, player_id: str = "player") -> None:
        self.dialogue_service.require_model(player_id)

    def is_model_configured(self, player_id: str = "player") -> bool:
        return self.dialogue_service.is_model_configured(player_id)

    def get_runtime_settings(self, player_id: str = "player") -> Dict:
        runtime = self.runtime_settings.get(player_id)
        runtime["model_id"] = runtime["model_id"] or self.llm.model
        runtime["base_url"] = runtime["base_url"] or settings.LLM_BASE_URL
        runtime["has_api_key"] = runtime["has_api_key"] or bool(settings.LLM_API_KEY)
        runtime["configured"] = self.is_model_configured(player_id)
        return runtime

    def update_runtime_settings(self, player_id: str, changes: Dict) -> Dict:
        self.runtime_settings.update(player_id, changes)
        return self.get_runtime_settings(player_id)

    def get_token_usage(self, player_id: str = "player") -> Dict:
        return self.token_usage.get_summary(player_id)

    def record_gameplay_interaction(
        self, npc_name: str, message: str, player_id: str = "player"
    ) -> Dict:
        return self.game_progress.record_chat(player_id, npc_name, message)

    def get_game_state(self, player_id: str = "player") -> Dict:
        return self.game_progress.get_state(player_id)

    def get_world_state(self, player_id: str = "player") -> Dict:
        return self.world_simulation.get_state(player_id)

    def get_world_events(self, player_id: str = "player", limit: int = 50) -> List[Dict]:
        return self.world_simulation.get_events(player_id, limit)

    def advance_world_day(self, player_id: str = "player") -> Dict:
        with self._state_lock:
            state = self.world_commands.advance_day(player_id)
            self.save_slots.autosave_if_due()
            return state

    def advance_world_time(self, player_id: str = "player") -> Dict:
        with self._state_lock:
            state = self.world_commands.advance_time(player_id)
            self.save_slots.autosave_if_due()
            return state

    def resolve_world_risk(self, player_id: str, risk_id: str, action_id: str) -> Dict:
        with self._state_lock:
            state = self.world_commands.resolve_risk(player_id, risk_id, action_id)
            self.save_slots.autosave_if_due()
            return state

    def resolve_world_period_action(self, player_id: str, action_id: str) -> Dict:
        with self._state_lock:
            state = self.world_commands.resolve_period_action(player_id, action_id)
            self.save_slots.autosave_if_due()
            return state

    def resolve_world_goal_opportunity(
        self, player_id: str, opportunity_id: str, choice_id: str
    ) -> Dict:
        with self._state_lock:
            state = self.world_commands.resolve_goal_opportunity(
                player_id, opportunity_id, choice_id
            )
            self.save_slots.autosave_if_due()
            return state

    def resolve_world_opportunity(
        self, player_id: str, opportunity_id: str, choice_id: str
    ) -> Dict:
        with self._state_lock:
            state = self.world_commands.resolve_world_opportunity(
                player_id, opportunity_id, choice_id
            )
            self.save_slots.autosave_if_due()
            return state

    def renegotiate_world_commitment(
        self, player_id: str, commitment_id: str, change_id: str
    ) -> Dict:
        with self._state_lock:
            state = self.world_commands.renegotiate_commitment(player_id, commitment_id, change_id)
            self.save_slots.autosave_if_due()
            return state

    def run_autonomous_day(self, player_id: str, day: int) -> None:
        with self._state_lock:
            self.autonomy_service.run_day(player_id, day)
            self.save_slots.autosave_if_due()

    def create_dialogue_action(
        self, npc_name: str, message: str, player_id: str = "player"
    ) -> Dict | None:
        with self._state_lock:
            action = self.world_commands.create_meeting_from_dialogue(
                npc_name, message, player_id
            )
            if action:
                self.save_slots.autosave_if_due()
            return action

    def get_active_actions(self, player_id: str = "player") -> List[Dict]:
        return self.npc_actions.get_active(player_id)

    def complete_action(self, action_id: int, player_id: str = "player") -> Dict | None:
        with self._state_lock:
            action = self.world_commands.complete_meeting(action_id, player_id)
            if action:
                self.save_slots.autosave_if_due()
            return action

    def generate_action_collaboration(
        self, action_id: int, player_id: str = "player"
    ) -> Dict:
        with self._state_lock:
            result = self.dialogue_service.generate_collaboration(action_id, player_id)
            self.save_slots.autosave_if_due()
            return result

    def list_save_slots(self) -> list[Dict]:
        return self.save_slots.list_slots()

    def save_game(self, slot: str, label: str = "") -> Dict:
        with self._state_lock:
            return self.save_slots.save(slot, label)

    def load_game(self, slot: str) -> Dict:
        with self._state_lock:
            return self.save_slots.load(slot)

    def get_npc_info(self, npc_name: str) -> Dict[str, str]:
        profile = NPC_ROLES.get(npc_name)
        if profile is None:
            return {}
        return {
            "name": npc_name,
            "title": profile["title"],
            "location": profile["location"],
            "activity": profile["activity"],
            "available": True,
        }

    def get_all_npcs(self) -> list[Dict[str, str]]:
        return [self.get_npc_info(name) for name in NPC_ROLES]

    def get_npc_memories(
        self, npc_name: str, player_id: str = "player", limit: int = 10
    ) -> List[Dict]:
        if npc_name not in self.agents:
            return []
        return self.conversation_memory.list_memories(npc_name, player_id, limit)

    def clear_npc_memory(
        self,
        npc_name: str,
        player_id: str = "player",
        memory_type: Optional[str] = None,
    ) -> None:
        if npc_name not in self.agents:
            return
        self.conversation_memory.clear(npc_name, player_id, memory_type)

    def get_npc_affinity(self, npc_name: str, player_id: str = "player") -> Dict:
        affinity = self.relationship_manager.get_affinity(npc_name, player_id)
        return {
            "affinity": affinity,
            "level": self.relationship_manager.get_affinity_level(affinity),
            "modifier": self.relationship_manager.get_affinity_modifier(affinity),
        }

    def get_all_affinities(self, player_id: str = "player") -> Dict[str, Dict]:
        return self.relationship_manager.get_all_affinities(player_id)

    def set_npc_affinity(
        self, npc_name: str, affinity: float, player_id: str = "player"
    ) -> None:
        self.relationship_manager.set_affinity(npc_name, affinity, player_id)


_npc_manager: NPCAgentManager | None = None


def get_npc_manager() -> NPCAgentManager:
    global _npc_manager
    if _npc_manager is None:
        _npc_manager = NPCAgentManager()
    return _npc_manager
