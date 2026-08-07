"""Application service for model-backed NPC dialogue.

The service owns prompt assembly and the persistence that happens only after a
model response is complete. Rules and world state remain in their dedicated
stores.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterator, Mapping

from llm_gateway import LLMGateway, ModelConfigurationRequired
from logger import (
    log_affinity,
    log_affinity_change,
    log_analyzing_affinity,
    log_dialogue_end,
    log_dialogue_start,
    log_generating_response,
    log_memory_saved,
    log_npc_response,
)
from prompt_assembler import build_collaboration_input, build_dialogue_input


@dataclass(frozen=True)
class NPCDialogueAgent:
    name: str
    system_prompt: str


class DialogueService:
    """Generate NPC language while preserving deterministic game authority."""

    def __init__(
        self,
        *,
        llm: LLMGateway,
        agents: Mapping[str, NPCDialogueAgent],
        conversation_memory: Any,
        game_progress: Any,
        relationship_manager: Any,
        runtime_settings: Any,
        token_usage: Any,
        npc_actions: Any,
        world_simulation: Any,
    ) -> None:
        self.llm = llm
        self.agents = agents
        self.conversation_memory = conversation_memory
        self.game_progress = game_progress
        self.relationship_manager = relationship_manager
        self.runtime_settings = runtime_settings
        self.token_usage = token_usage
        self.npc_actions = npc_actions
        self.world_simulation = world_simulation

    def is_model_configured(self, player_id: str) -> bool:
        runtime = self.runtime_settings.get(player_id, include_secret=True)
        return self.llm.is_configured(runtime)

    def require_model(self, player_id: str) -> None:
        if not self.is_model_configured(player_id):
            raise ModelConfigurationRequired(
                "请先在游戏设置中配置模型名称、接口地址和访问密钥"
            )

    def stream_chat(
        self, npc_name: str, message: str, player_id: str = "player"
    ) -> Iterator[str]:
        agent = self.agents.get(npc_name)
        if agent is None:
            raise ValueError(f"NPC '{npc_name}' 不存在")
        self.require_model(player_id)

        log_dialogue_start(npc_name, message)
        prepared_event_ids = self.conversation_memory.prepare_turn(
            npc_name, player_id, message
        )
        affinity = self.relationship_manager.get_affinity(npc_name, player_id)
        affinity_level = self.relationship_manager.get_affinity_level(affinity)
        affinity_modifier = self.relationship_manager.get_affinity_modifier(affinity)
        affinity_context = (
            f"关系阶段：{affinity_level}；好感度：{affinity:.0f}/100；"
            f"表达边界：{affinity_modifier}"
        )
        log_affinity(npc_name, affinity, affinity_level)

        memory_context = self.conversation_memory.build_context(
            npc_name, player_id, message
        )
        world_context = self.world_simulation.build_agent_context(player_id, npc_name)
        current_action = next(
            (
                action
                for action in self.npc_actions.get_active(player_id)
                if action["npc_name"] == npc_name
            ),
            None,
        )
        current_action_context = ""
        if current_action:
            current_action_context = (
                f"正在前往寻找{current_action['target_npc']}，对白需要自然承接该行动。"
            )
        input_text = build_dialogue_input(
            world_context=world_context,
            memory_context=memory_context,
            relationship_context=affinity_context,
            current_action_context=current_action_context,
            player_message=message,
        )

        log_generating_response()
        response_parts: list[str] = []
        usage: Dict[str, int] | None = None
        for chunk, stream_usage in self._stream_with_usage(agent, input_text, player_id):
            if chunk:
                response_parts.append(chunk)
                yield chunk
            if stream_usage:
                usage = stream_usage

        response = "".join(response_parts)
        if not response.strip():
            response = "抱歉，我刚才没能生成完整回复，请再试一次。"
            yield response
        self._record_usage(player_id, usage)
        log_npc_response(npc_name, response)
        self._persist_completed_dialogue(
            npc_name=npc_name,
            player_id=player_id,
            player_message=message,
            npc_response=response,
            prepared_event_ids=prepared_event_ids,
        )
        log_dialogue_end()

    def generate_collaboration(
        self, action_id: int, player_id: str = "player"
    ) -> Dict:
        action = self.npc_actions.get(action_id, player_id)
        if not action or action["status"] != "active":
            raise ValueError("Action not found or no longer active")
        cached = self.npc_actions.get_collaboration(action_id, player_id)
        if cached:
            return {"action": action, "dialogue": cached, "cached": True}

        visitor = action["npc_name"]
        host = action["target_npc"]
        if visitor not in self.agents or host not in self.agents:
            raise ValueError("Unknown NPC in action")

        visitor_line = self._generate_short_line(
            visitor, build_collaboration_input(visitor=visitor, host=host), player_id
        )
        host_line = self._generate_short_line(
            host,
            build_collaboration_input(
                visitor=visitor, host=host, visitor_line=visitor_line
            ),
            player_id,
        )
        dialogue = [
            {"speaker": visitor, "text": visitor_line},
            {"speaker": host, "text": host_line},
        ]
        self.conversation_memory.add_turn(
            visitor, player_id, f"与{host}会面协作。", visitor_line
        )
        self.conversation_memory.add_turn(
            host, player_id, f"{visitor}在协作会面中说：{visitor_line}", host_line
        )
        saved_action = self.npc_actions.save_collaboration(
            action_id, player_id, dialogue
        )
        return {
            "action": saved_action or action,
            "dialogue": dialogue,
            "cached": False,
        }

    def generate_text(
        self,
        npc_name: str,
        input_text: str,
        player_id: str,
        max_tokens: int,
    ) -> str:
        agent = self.agents.get(npc_name)
        if agent is None:
            raise ValueError(f"NPC '{npc_name}' 不存在")
        self.require_model(player_id)
        parts: list[str] = []
        usage: Dict[str, int] | None = None
        for chunk, stream_usage in self._stream_with_usage(
            agent, input_text, player_id, max_tokens_override=max_tokens
        ):
            parts.append(chunk)
            if stream_usage:
                usage = stream_usage
        self._record_usage(player_id, usage)
        return "".join(parts)

    def _generate_short_line(
        self, npc_name: str, prompt: str, player_id: str
    ) -> str:
        memory_context = self.conversation_memory.build_context(
            npc_name, player_id, prompt
        )
        world_context = self.world_simulation.build_agent_context(player_id, npc_name)
        input_text = "\n\n".join(
            part for part in (world_context, memory_context, prompt) if part
        )
        response = self.generate_text(npc_name, input_text, player_id, 96)
        response = response.replace("\n", "").strip().strip('“”"')
        if not response:
            raise RuntimeError(f"{npc_name}未生成协作对白")
        return response[:80]

    def _stream_with_usage(
        self,
        agent: NPCDialogueAgent,
        input_text: str,
        player_id: str,
        max_tokens_override: int | None = None,
    ) -> Iterator[tuple[str, Dict[str, int] | None]]:
        runtime = self.runtime_settings.get(player_id, include_secret=True)
        yield from self.llm.stream_text(
            system_prompt=agent.system_prompt,
            user_prompt=input_text,
            runtime=runtime,
            max_tokens_override=max_tokens_override,
        )

    def _record_usage(
        self, player_id: str, usage: Dict[str, int] | None
    ) -> None:
        if not usage:
            return
        runtime = self.runtime_settings.get(player_id, include_secret=True)
        model_id = self.llm.effective_config(runtime).model_id
        self.token_usage.record(player_id, model_id, usage)

    def _persist_completed_dialogue(
        self,
        *,
        npc_name: str,
        player_id: str,
        player_message: str,
        npc_response: str,
        prepared_event_ids: list[int],
    ) -> None:
        self.game_progress.record_chat(player_id, npc_name, player_message)
        log_analyzing_affinity()
        affinity_result = self.relationship_manager.analyze_and_update_affinity(
            npc_name=npc_name,
            player_message=player_message,
            npc_response=npc_response,
            player_id=player_id,
        )
        log_affinity_change(affinity_result)
        self.conversation_memory.add_turn(
            npc_name=npc_name,
            player_id=player_id,
            player_message=player_message,
            npc_response=npc_response,
            prepared_event_ids=prepared_event_ids,
        )
        self.world_simulation.record_dialogue(
            player_id, npc_name, player_message, npc_response
        )
        log_memory_saved(npc_name)
