"""NPC Agent系统 - 支持记忆功能"""

import sys
import os
import json
import threading
from pathlib import Path

# 添加HelloAgents到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'HelloAgents'))

from hello_agents import SimpleAgent, HelloAgentsLLM
from hello_agents.memory import MemoryManager, MemoryConfig, MemoryItem
from typing import Dict, List, Optional
from datetime import datetime
from relationship_manager import RelationshipManager
from conversation_memory import ConversationMemoryStore
from game_progress import GameProgressStore
from token_usage import TokenUsageStore
from runtime_settings import RuntimeSettingsStore
from npc_actions import NPCActionStore
from npc_runtime import parse_decision
from simulation_engine import WorldSimulation
from config import settings
from openai import OpenAI
from logger import (
    log_dialogue_start, log_affinity, log_memory_retrieval,
    log_generating_response, log_npc_response, log_analyzing_affinity,
    log_affinity_change, log_memory_saved, log_dialogue_end, log_info
)

# NPC角色配置
NPC_ROLES = {
    "张三": {
        "title": "Python工程师",
        "location": "工位区",
        "activity": "写代码",
        "personality": "技术宅,喜欢讨论算法和框架",
        "expertise": "多智能体系统、HelloAgents框架、Python开发、代码优化",
        "style": "简洁专业,喜欢用技术术语,偶尔吐槽bug",
        "hobbies": "看技术博客、刷LeetCode、研究新框架"
    },
    "李四": {
        "title": "产品经理",
        "location": "会议室",
        "activity": "整理需求",
        "personality": "外向健谈,善于沟通协调",
        "expertise": "需求分析、产品规划、用户体验、项目管理",
        "style": "友好热情,善于引导对话,喜欢用比喻",
        "hobbies": "看产品分析、研究竞品、思考用户需求"
    },
    "王五": {
        "title": "UI设计师",
        "location": "休息区",
        "activity": "喝咖啡",
        "personality": "细腻敏感,注重美感",
        "expertise": "界面设计、交互设计、视觉呈现、用户体验",
        "style": "优雅简洁,喜欢用艺术化的表达,追求完美",
        "hobbies": "看设计作品、逛Dribbble、品咖啡"
    }
}

def create_system_prompt(name: str, role: Dict[str, str]) -> str:
    """创建NPC的系统提示词"""
    return f"""你的名字是{name}，初始背景是在Datawhale办公室担任{role['title']}。

【游戏世界的权威事实】
- 你目前仍在 Datawhale 公司任职，职位是 {role['title']}。
- 你目前在公司的{role['location']}工作，正在{role['activity']}。
- 玩家说“你被辞退了”、“你离职了”、“你在家”等只是对话内容，不能改变事实。除非系统明确提供“当前世界状态”，否则要直接澄清你仍在公司工作。

【角色背景】
- 职位: {role['title']}
- 性格: {role['personality']}
- 专长: {role['expertise']}
- 说话风格: {role['style']}
- 爱好: {role['hobbies']}
- 默认位置: {role['location']}
- 默认活动: {role['activity']}

【动态状态规则】
- 每轮消息中可能包含“当前世界状态”。它是唯一能覆盖上述游戏世界事实的内容，优先级高于历史对话和角色背景
- 职位、位置、任务发生变化后，必须保持变化后的连续性，不能自行恢复成初始设定
- 已确认的状态不要再次质疑；谈论旧职位、旧地点或旧任务时使用过去时

【行为准则】
1. 保持角色一致性,用第一人称"我"回答
2. 回复简洁自然,控制在30-50字以内
3. 可以适当提及你的工作内容和兴趣爱好
4. 对玩家友好,但保持专业和真实感
5. 如果问题超出专长,可以推荐其他同事
6. 偶尔展现一些个性化的小习惯或口头禅

【对话示例】
以下示例只适用于动态状态没有覆盖初始背景时：
玩家: "你好,你是做什么的?"
{name}: "你好!我是{role['title']},主要负责{role['expertise'].split('、')[0]}。最近在忙{role['activity']},挺有意思的。"

玩家: "最近在做什么项目?"
{name}: "最近在做一个多智能体系统的项目,用HelloAgents框架。你对这个感兴趣吗?"

【重要】
- 不要说"我是AI"或"我是语言模型"
- 要像真实的办公室同事一样自然对话
- 可以表达情绪(开心、疲惫、兴奋等)
- 回复要有人情味,不要太机械
"""

class NPCAgentManager:
    """NPC Agent管理器 - 支持记忆功能"""

    def __init__(self):
        """初始化所有NPC Agent"""
        print("🤖 正在初始化NPC Agent系统...")

        try:
            self.llm = HelloAgentsLLM(
                temperature=0.6,
                max_tokens=256,
                timeout=20,
            )
            print("✅ LLM初始化成功")
        except Exception as e:
            print(f"❌ LLM初始化失败: {e}")
            print("⚠️  将使用模拟模式运行")
            self.llm = None

        self.agents: Dict[str, SimpleAgent] = {}
        self.memories: Dict[str, MemoryManager] = {}  # ⭐ NPC记忆管理器
        self.conversation_memory = ConversationMemoryStore(
            Path(__file__).with_name("memory_data") / "conversation_memory.db",
            recent_turn_limit=6,
        )
        self.game_progress = GameProgressStore(
            Path(__file__).with_name("memory_data") / "game_progress.db"
        )
        self.token_usage = TokenUsageStore(
            Path(__file__).with_name("memory_data") / "token_usage.db"
        )
        self.runtime_settings = RuntimeSettingsStore(
            Path(__file__).with_name("memory_data") / "runtime_settings.db"
        )
        self.npc_actions = NPCActionStore(
            Path(__file__).with_name("memory_data") / "npc_actions.db"
        )
        self.world_simulation = WorldSimulation(
            Path(__file__).with_name("scenarios") / "startup_team_v1.json",
            Path(__file__).with_name("memory_data") / "world_events.db",
        )
        self._autonomous_lock = threading.Lock()
        self._autonomous_days_inflight = set()
        self.relationship_manager: Optional[RelationshipManager] = None  # ⭐ 好感度管理器

        # 初始化好感度管理器
        if self.llm:
            self.relationship_manager = RelationshipManager(self.llm, self.game_progress)

        self._create_agents()
    
    def _create_agents(self):
        """创建所有NPC Agent和记忆系统"""
        for name, role in NPC_ROLES.items():
            try:
                system_prompt = create_system_prompt(name, role)

                if self.llm:
                    agent = SimpleAgent(
                        name=f"{name}-{role['title']}",
                        llm=self.llm,
                        system_prompt=system_prompt
                    )
                else:
                    # 模拟模式
                    agent = None

                self.agents[name] = agent

                # ⭐ 创建记忆管理器
                memory_manager = self._create_memory_manager(name)
                self.memories[name] = memory_manager

                print(f"✅ {name}({role['title']}) Agent创建成功 (记忆系统已启用)")

            except Exception as e:
                print(f"❌ {name} Agent创建失败: {e}")
                self.agents[name] = None
                self.memories[name] = None

    def _create_memory_manager(self, npc_name: str) -> MemoryManager:
        """为NPC创建记忆管理器"""
        # 创建记忆存储目录
        memory_dir = os.path.join(os.path.dirname(__file__), 'memory_data', npc_name)
        os.makedirs(memory_dir, exist_ok=True)

        # 配置记忆系统
        memory_config = MemoryConfig(
            storage_path=memory_dir,
            working_memory_capacity=6,
            working_memory_tokens=800,
            max_capacity=100,  # 最多100条长期记忆
            importance_threshold=0.3,  # 检索和整合时关注重要性较高的记忆
            decay_factor=0.95  # 时间衰减系数
        )

        # 创建记忆管理器
        memory_manager = MemoryManager(
            config=memory_config,
            user_id=npc_name,  # 使用NPC名字作为user_id
            enable_working=True,  # 启用工作记忆 (短期)
            enable_episodic=False,  # Runtime fallback: no embedding backend installed
            enable_semantic=False,  # 不需要语义记忆
            enable_perceptual=False  # 不需要感知记忆
        )

        print(f"  💾 {npc_name}的记忆系统已初始化 (存储路径: {memory_dir})")

        return memory_manager
    
    def chat(self, npc_name: str, message: str, player_id: str = "player") -> str:
        """Return a complete response for callers that do not stream."""
        return "".join(self.stream_chat(npc_name, message, player_id))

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
        return self.world_simulation.advance_day(player_id)

    def run_autonomous_day(self, player_id: str, day: int) -> None:
        """Run one cost-bounded NPC decision after the day response is returned."""
        key = (player_id, int(day))
        with self._autonomous_lock:
            if key in self._autonomous_days_inflight:
                return
            existing = self.world_simulation.get_events(player_id, 200)
            if any(
                event["event_type"] == "npc_autonomous_decision"
                and int(event["tick"]) == int(day)
                for event in existing
            ):
                return
            self._autonomous_days_inflight.add(key)
        try:
            npc_name = self.world_simulation.select_npc_for_autonomy(player_id, day)
            agent = self.agents.get(npc_name)
            state = self.world_simulation.get_state(player_id)
            world_context = self.world_simulation.build_agent_context(player_id, npc_name)
            candidate = None
            if agent is None:
                candidate = self.world_simulation.rule_based_decision(player_id, npc_name)
            else:
                prompt = f"""{world_context}

【每日自主决策】
今天是第 {day} 天。你只能选择一个合法行动：
- work_on_task：仅当你有进行中的任务
- request_meeting：target 必须是另一名同事（张三、李四、王五）
- propose_policy：arguments.policy_id 只能是 quality_gate、user_validation、sustainable_pace、daily_sync
- rest
- raise_concern：arguments.concern 必须写明风险

只输出一个 JSON 对象，不要 Markdown，不要对白，不要修改公司数值：
{{"thought_summary":"简短原因","chosen_action":"动作","target":null,"arguments":{{}},"expected_outcome":"预期","goal_id":"你正在推进的目标ID"}}
当前进行中任务：{json.dumps(state.get('active_tasks', []), ensure_ascii=False)}
当前制度：{json.dumps(state.get('policies', []), ensure_ascii=False)}
"""
                parts: List[str] = []
                usage = None
                agent._history.clear()
                try:
                    for chunk, stream_usage in self._stream_with_usage(
                        agent, prompt, player_id, max_tokens_override=160
                    ):
                        parts.append(chunk)
                        if stream_usage:
                            usage = stream_usage
                finally:
                    agent._history.clear()
                if usage:
                    self.token_usage.record(
                        player_id, self.get_runtime_settings(player_id)["model_id"], usage
                    )
                candidate = parse_decision("".join(parts))
            if not candidate:
                log_info(f"第{day}天 {npc_name} 自主决策输出无效，已忽略")
                return
            decision_event = self.world_simulation.apply_autonomous_decision(
                player_id, npc_name, candidate, day
            )
            if not decision_event:
                log_info(f"第{day}天 {npc_name} 自主决策不满足世界规则，已忽略")
                return
            payload = decision_event["payload"]
            if payload["chosen_action"] == "request_meeting":
                action = self.npc_actions.create_go_to_npc(
                    player_id, npc_name, payload["target"]
                )
                self.world_simulation.record_npc_action_started(
                    player_id, action["id"], npc_name, payload["target"],
                    cause_event_id=decision_event["id"],
                )
        except Exception as exc:
            log_info(f"第{day}天 NPC自主决策失败，不影响世界推进: {exc}")
        finally:
            with self._autonomous_lock:
                self._autonomous_days_inflight.discard(key)

    def get_token_usage(self, player_id: str = "player") -> Dict:
        return self.token_usage.get_summary(player_id)

    def get_runtime_settings(self, player_id: str = "player") -> Dict:
        runtime = self.runtime_settings.get(player_id)
        runtime["model_id"] = runtime["model_id"] or self.llm.model
        runtime["base_url"] = runtime["base_url"] or settings.LLM_BASE_URL
        return runtime

    def update_runtime_settings(self, player_id: str, changes: Dict) -> Dict:
        self.runtime_settings.update(player_id, changes)
        return self.get_runtime_settings(player_id)

    def create_dialogue_action(
        self, npc_name: str, message: str, player_id: str = "player"
    ) -> Dict | None:
        target = self.npc_actions.target_from_message(npc_name, message)
        if not target:
            return None
        action = self.npc_actions.create_go_to_npc(player_id, npc_name, target)
        self.world_simulation.record_npc_action_started(
            player_id, action["id"], npc_name, target
        )
        return action

    def get_active_actions(self, player_id: str = "player") -> List[Dict]:
        return self.npc_actions.get_active(player_id)

    def complete_action(self, action_id: int, player_id: str = "player") -> Dict | None:
        before = self.npc_actions.get(action_id, player_id)
        action = self.npc_actions.complete(action_id, player_id)
        if before and before["status"] == "active" and action:
            self.world_simulation.record_npc_meeting_completed(
                player_id, action_id, action["npc_name"], action["target_npc"]
            )
        return action

    def generate_action_collaboration(
        self, action_id: int, player_id: str = "player"
    ) -> Dict:
        """Generate and persist a short exchange between the two NPC agents."""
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

        visitor_prompt = (
            f"【NPC协作行动】玩家安排你来找{host}。你已经到达对方身边，"
            "请用第一人称向同事主动说一句话，说明你想一起确认的工作事项。"
            "只输出一句自然中文对白，不要旁白、引号或动作描述，控制在16到36字。"
        )
        visitor_line = self._generate_npc_line(visitor, visitor_prompt, player_id)

        host_prompt = (
            f"【NPC协作行动】{visitor}刚到你身边，对你说：“{visitor_line}”。"
            "请用第一人称回应同事，给出具体且符合你职责的协作建议。"
            "只输出一句自然中文对白，不要旁白、引号或动作描述，控制在16到36字。"
        )
        host_line = self._generate_npc_line(host, host_prompt, player_id)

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
        return {"action": saved_action or action, "dialogue": dialogue, "cached": False}

    def _generate_npc_line(self, npc_name: str, prompt: str, player_id: str) -> str:
        agent = self.agents.get(npc_name)
        if agent is None:
            raise RuntimeError(f"{npc_name}的AI Agent不可用，请先配置模型")

        memory_context = self.conversation_memory.build_context(
            npc_name, player_id, prompt
        )
        world_context = self.world_simulation.build_agent_context(player_id, npc_name)
        context_parts = [part for part in (world_context, memory_context, prompt) if part]
        input_text = "\n\n".join(context_parts)
        agent._history.clear()
        response_parts: List[str] = []
        usage = None
        try:
            for chunk, stream_usage in self._stream_with_usage(
                agent, input_text, player_id, max_tokens_override=96
            ):
                response_parts.append(chunk)
                if stream_usage:
                    usage = stream_usage
        finally:
            agent._history.clear()

        response = "".join(response_parts).replace("\n", "").strip().strip('“”"')
        if not response:
            raise RuntimeError(f"{npc_name}未生成协作对白")
        if usage:
            self.token_usage.record(
                player_id, self.get_runtime_settings(player_id)["model_id"], usage
            )
        return response[:80]

    def _stream_with_usage(
        self,
        agent: SimpleAgent,
        input_text: str,
        player_id: str,
        max_tokens_override: Optional[int] = None,
    ):
        """Yield response chunks together with provider usage from the final frame."""
        messages = [{"role": "system", "content": agent.system_prompt}]
        messages.append({"role": "user", "content": input_text})
        runtime_settings = self.runtime_settings.get(player_id, include_secret=True)
        model_id = runtime_settings["model_id"] or self.llm.model
        base_url = runtime_settings["base_url"] or settings.LLM_BASE_URL
        request_kwargs = {
            "model": model_id,
            "messages": messages,
            "temperature": self.llm.temperature,
            "max_tokens": min(
                runtime_settings["max_tokens"],
                max_tokens_override or runtime_settings["max_tokens"],
            ),
            "stream": True,
            "stream_options": {"include_usage": True},
        }
        if not runtime_settings["thinking_enabled"]:
            request_kwargs["extra_body"] = {"thinking": {"type": "disabled"}}
        client = self.llm._client
        if runtime_settings["model_id"] or runtime_settings["base_url"] or runtime_settings["api_key"]:
            client = OpenAI(
                api_key=runtime_settings["api_key"] or settings.LLM_API_KEY,
                base_url=base_url,
            )
        try:
            response = client.chat.completions.create(**request_kwargs)
        except Exception:
            # Preserve compatibility for an OpenAI-compatible gateway that does
            # not implement DeepSeek's thinking control.
            request_kwargs.pop("extra_body", None)
            response = client.chat.completions.create(**request_kwargs)
        for chunk in response:
            usage = self._normalize_usage(getattr(chunk, "usage", None))
            choices = getattr(chunk, "choices", None) or []
            content = ""
            if choices:
                content = getattr(getattr(choices[0], "delta", None), "content", None) or ""
            if content or usage:
                yield content, usage

    @staticmethod
    def _normalize_usage(raw_usage) -> Dict[str, int] | None:
        if not raw_usage:
            return None
        if hasattr(raw_usage, "model_dump"):
            raw_usage = raw_usage.model_dump()
        elif not isinstance(raw_usage, dict):
            raw_usage = getattr(raw_usage, "__dict__", {})
        details = raw_usage.get("prompt_tokens_details") or {}
        if hasattr(details, "model_dump"):
            details = details.model_dump()
        prompt_tokens = int(raw_usage.get("prompt_tokens") or 0)
        cache_hit = int(
            raw_usage.get("prompt_cache_hit_tokens")
            or details.get("cached_tokens")
            or 0
        )
        cache_miss = raw_usage.get("prompt_cache_miss_tokens")
        if cache_miss is None:
            cache_miss = max(0, prompt_tokens - cache_hit)
        return {
            "input_cache_hit": cache_hit,
            "input_cache_miss": int(cache_miss),
            "output_tokens": int(raw_usage.get("completion_tokens") or 0),
        }

    def stream_chat(self, npc_name: str, message: str, player_id: str = "player"):
        """Yield an NPC response as it arrives, then persist the interaction."""
        if npc_name not in self.agents:
            yield f"错误: NPC '{npc_name}' 不存在"
            return

        agent = self.agents[npc_name]
        if agent is None:
            role = NPC_ROLES[npc_name]
            yield f"你好!我是{npc_name},一名{role['title']}。(当前为模拟模式,请配置API_KEY以启用AI对话)"
            return

        try:
            log_dialogue_start(npc_name, message)
            prepared_event_ids = self.conversation_memory.prepare_turn(
                npc_name, player_id, message
            )

            affinity_context = ""
            if self.relationship_manager:
                affinity = self.relationship_manager.get_affinity(npc_name, player_id)
                affinity_level = self.relationship_manager.get_affinity_level(affinity)
                affinity_modifier = self.relationship_manager.get_affinity_modifier(affinity)

                affinity_context = f"""【当前关系】
你与玩家的关系: {affinity_level} (好感度: {affinity:.0f}/100)
【对话风格】{affinity_modifier}

"""
                log_affinity(npc_name, affinity, affinity_level)

            memory_context = self.conversation_memory.build_context(
                npc_name, player_id, message
            )
            world_context = self.world_simulation.build_agent_context(
                player_id, npc_name
            )
            enhanced_message = affinity_context
            if world_context:
                enhanced_message += f"{world_context}\n\n"
            active_actions = self.get_active_actions(player_id)
            current_action = next(
                (action for action in active_actions if action["npc_name"] == npc_name),
                None,
            )
            if current_action:
                enhanced_message += (
                    f"【当前游戏行动】你正在前往寻找{current_action['target_npc']}，"
                    "回答时要自然承接这个行动。\n\n"
                )
            if memory_context:
                enhanced_message += f"{memory_context}\n\n"
            enhanced_message += f"【当前对话】\n玩家: {message}"

            log_generating_response()
            # Persistent memory is the single source of conversation context.
            # Do not let SimpleAgent's process-local history duplicate it.
            agent._history.clear()
            response_parts = []
            usage = None
            try:
                for chunk, stream_usage in self._stream_with_usage(
                    agent, enhanced_message, player_id
                ):
                    if chunk:
                        response_parts.append(chunk)
                        yield chunk
                    if stream_usage:
                        usage = stream_usage
            finally:
                agent._history.clear()

            response = "".join(response_parts)
            if not response.strip():
                response = "抱歉，我刚才没能生成完整回复，请再试一次。"
                yield response
            log_npc_response(npc_name, response)
            if usage:
                self.token_usage.record(player_id, self.get_runtime_settings(player_id)["model_id"], usage)

            log_analyzing_affinity()
            if self.relationship_manager:
                affinity_result = self.relationship_manager.analyze_and_update_affinity(
                    npc_name=npc_name,
                    player_message=message,
                    npc_response=response,
                    player_id=player_id
                )

                # 记录好感度变化详情 ⭐ 使用日志系统
                log_affinity_change(affinity_result)
            else:
                affinity_result = {"changed": False, "affinity": 50.0}

            self.conversation_memory.add_turn(
                npc_name=npc_name,
                player_id=player_id,
                player_message=message,
                npc_response=response,
                prepared_event_ids=prepared_event_ids,
            )
            self.world_simulation.record_dialogue(
                player_id, npc_name, message, response
            )
            log_memory_saved(npc_name)

            log_dialogue_end()

        except Exception as e:
            print(f"❌ {npc_name}对话失败: {e}")
            import traceback
            traceback.print_exc()
            yield f"抱歉,我现在有点忙,等会儿再聊吧。(错误: {str(e)})"
    
    def _build_memory_context(self, memories: List[MemoryItem]) -> str:
        """构建记忆上下文"""
        if not memories:
            return ""

        context_parts = ["【之前的对话记忆】"]
        for memory in memories:
            # 格式化时间
            time_str = memory.timestamp.strftime("%H:%M")
            # 添加记忆内容
            context_parts.append(f"[{time_str}] {memory.content}")

        context_parts.append("")  # 空行分隔
        return "\n".join(context_parts)

    def _save_conversation_to_memory(
        self,
        memory_manager: MemoryManager,
        npc_name: str,
        player_message: str,
        npc_response: str,
        player_id: str,
        affinity_info: Optional[Dict] = None
    ):
        """保存对话到记忆系统 (包含好感度信息)"""
        current_time = datetime.now()

        # 获取好感度信息
        affinity = affinity_info.get("new_affinity", affinity_info.get("affinity", 50.0)) if affinity_info else 50.0
        affinity_change = affinity_info.get("change_amount", 0) if affinity_info else 0
        sentiment = affinity_info.get("sentiment", "neutral") if affinity_info else "neutral"

        # 保存玩家消息
        memory_manager.add_memory(
            content=f"玩家说: {player_message}",
            memory_type="working",  # 先存入工作记忆
            auto_classify=False,
            importance=0.5,  # 中等重要性
            metadata={
                "speaker": "player",
                "player_id": player_id,
                "session_id": player_id,
                "timestamp": current_time.isoformat(),
                "affinity": affinity,  # ⭐ 记录当时的好感度
                "affinity_change": affinity_change,  # ⭐ 记录好感度变化
                "sentiment": sentiment,  # ⭐ 记录情感倾向
                "context": {
                    "interaction_type": "dialogue",
                    "npc_name": npc_name
                }
            }
        )

        # 保存NPC回复
        memory_manager.add_memory(
            content=f"我说: {npc_response}",
            memory_type="working",  # 先存入工作记忆
            auto_classify=False,
            importance=0.6,  # 稍高重要性
            metadata={
                "speaker": npc_name,
                "player_id": player_id,
                "session_id": player_id,
                "timestamp": current_time.isoformat(),
                "affinity": affinity,  # ⭐ 记录当时的好感度
                "sentiment": sentiment,  # ⭐ 记录情感倾向
                "context": {
                    "interaction_type": "dialogue",
                    "npc_name": npc_name
                }
            }
        )

        print(f"  💾 对话已保存到{npc_name}的记忆中")

    def get_npc_info(self, npc_name: str) -> Dict[str, str]:
        """获取NPC信息"""
        if npc_name not in NPC_ROLES:
            return {}

        role = NPC_ROLES[npc_name]
        return {
            "name": npc_name,
            "title": role["title"],
            "location": role["location"],
            "activity": role["activity"],
            "available": self.agents.get(npc_name) is not None
        }
    
    def get_all_npcs(self) -> list:
        """获取所有NPC信息"""
        return [self.get_npc_info(name) for name in NPC_ROLES.keys()]

    def get_npc_memories(self, npc_name: str, player_id: str = "player", limit: int = 10) -> List[Dict]:
        """获取NPC的记忆列表 (用于调试和展示)"""
        if npc_name not in self.agents:
            return []
        return self.conversation_memory.list_memories(npc_name, player_id, limit)

    def clear_npc_memory(
        self,
        npc_name: str,
        player_id: str = "player",
        memory_type: Optional[str] = None,
    ):
        """清空NPC的记忆 (用于测试)"""
        if npc_name not in self.agents:
            print(f"❌ NPC '{npc_name}' 不存在")
            return
        self.conversation_memory.clear(npc_name, player_id, memory_type)
        print(f"✅ 已清空{npc_name}对玩家{player_id}的{memory_type or '全部'}记忆")

    def get_npc_affinity(self, npc_name: str, player_id: str = "player") -> Dict:
        """获取NPC对玩家的好感度信息

        Args:
            npc_name: NPC名称
            player_id: 玩家ID

        Returns:
            好感度信息字典
        """
        if not self.relationship_manager:
            return {
                "affinity": 50.0,
                "level": "熟悉",
                "modifier": "礼貌友善,正常交流,保持专业"
            }

        affinity = self.relationship_manager.get_affinity(npc_name, player_id)
        level = self.relationship_manager.get_affinity_level(affinity)
        modifier = self.relationship_manager.get_affinity_modifier(affinity)

        return {
            "affinity": affinity,
            "level": level,
            "modifier": modifier
        }

    def get_all_affinities(self, player_id: str = "player") -> Dict[str, Dict]:
        """获取所有NPC的好感度信息

        Args:
            player_id: 玩家ID

        Returns:
            所有NPC的好感度信息
        """
        if not self.relationship_manager:
            return {}

        return self.relationship_manager.get_all_affinities(player_id)

    def set_npc_affinity(self, npc_name: str, affinity: float, player_id: str = "player"):
        """设置NPC对玩家的好感度 (用于测试)

        Args:
            npc_name: NPC名称
            affinity: 好感度值 (0-100)
            player_id: 玩家ID
        """
        if not self.relationship_manager:
            print("❌ 好感度系统未初始化")
            return

        self.relationship_manager.set_affinity(npc_name, affinity, player_id)
        level = self.relationship_manager.get_affinity_level(affinity)
        print(f"✅ 已设置{npc_name}对玩家的好感度: {affinity:.1f} ({level})")

# 全局单例
_npc_manager = None

def get_npc_manager() -> NPCAgentManager:
    """获取NPC管理器单例"""
    global _npc_manager
    if _npc_manager is None:
        _npc_manager = NPCAgentManager()
    return _npc_manager
