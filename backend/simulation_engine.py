"""Event-driven startup simulation and delayed consequence scheduler."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Dict, List

from event_store import EventStore
from game_time import (
    TIME_SLOT_DETAILS,
    TIME_STORY_HINTS,
    next_time_slot,
    normalize_time_slot,
)
from intent_interpreter import (
    POLICY_TEMPLATES,
    interpret_policy_dialogue,
    interpret_strategy_dialogue,
    interpret_task_commitment,
)
from npc_runtime import validate_decision
from scenario_loader import (
    build_npc_states,
    build_relationships,
    initial_world_state,
    load_scenario,
)
from world_state import apply_event, public_world_state


class WorldSimulation:
    def __init__(self, scenario_path: str | Path, db_path: str | Path):
        self.scenario = load_scenario(scenario_path)
        self.events = EventStore(db_path)

    def _ensure(self, player_id: str) -> Dict:
        state = self.events.ensure_world(
            player_id,
            self.scenario["scenario_id"],
            initial_world_state(self.scenario, player_id),
        )
        changed = False
        scenario_company_name = self.scenario["company"]["name"]
        if state["company"].get("name") != scenario_company_name:
            state["company"]["name"] = scenario_company_name
            changed = True
        for key, default in (("retention", 48),):
            if key not in state["company"]:
                state["company"][key] = default
                changed = True
        for key, default in (
            ("time_slot", "morning"),
            ("policies", []),
            ("pending_policies", []),
            ("latest_autonomous_decision", None),
            ("npc_states", build_npc_states(self.scenario)),
            ("relationships", build_relationships(self.scenario)),
        ):
            if key not in state:
                state[key] = default
                changed = True
        for npc_name, profile in self.scenario["npcs"].items():
            stored_profile = state["npcs"].setdefault(npc_name, {})
            for key, value in profile.items():
                if key not in stored_profile:
                    stored_profile[key] = value
                    changed = True
        if changed:
            self.events.save_state(player_id, state)
        return state

    def get_state(self, player_id: str) -> Dict:
        state = self._ensure(player_id)
        return public_world_state(state, len(self.events.list_events(player_id, 200)))

    def get_events(self, player_id: str, limit: int = 50) -> List[Dict]:
        self._ensure(player_id)
        return self.events.list_events(player_id, limit)

    def build_agent_context(self, player_id: str, npc_name: str) -> str:
        state = self._ensure(player_id)
        company = state["company"]
        npc = state["npc_states"][npc_name]
        time_slot = normalize_time_slot(state.get("time_slot"))
        time_details = TIME_SLOT_DETAILS[time_slot]
        runway = round(max(0.0, float(company["cash"])) / max(1.0, float(company["monthly_burn"])), 1)
        lines = [
            "【当前创业世界状态（权威事实）】",
            f"- 第 {state['day']} 天，{time_details['label']} {time_details['hour']:02d}:00，公司状态：{company['status']}",
            f"- 时段语境：{TIME_STORY_HINTS[time_slot]}",
            f"- 现金：{int(company['cash'])} 元，预计可维持 {runway} 个月",
            f"- 产品：{company['product_stage']}，项目进度 {int(company['project_progress'])}%",
            f"- 用户：{company['users']}，收入：{int(company['revenue'])} 元",
            f"- 方向置信度：{int(company['direction_confidence'])}，技术债：{int(company['technical_debt'])}，团队士气：{int(company['team_morale'])}",
            "【你的个人状态（只有你知道）】",
            f"- 职责：{npc['role']}；公开目标：{npc['public_goal']}",
            f"- 精力 {int(npc['energy'])}/100，压力 {int(npc['stress'])}/100，负荷 {int(npc['workload'])}/100，情绪：{npc['mood']}",
            f"- 价值观：{'、'.join(npc['values']) or '完成团队职责'}",
            f"- 底线：{npc['bottom_line']}",
        ]
        active_goals = [goal for goal in npc["goals"] if goal.get("status") == "active"]
        if active_goals:
            lines.append("【你的目标】")
            for goal in sorted(active_goals, key=lambda item: item["priority"], reverse=True):
                lines.append(
                    f"- {goal['id']}：{goal['description']}（优先级{goal['priority']}，进展{goal.get('progress', 0)}）"
                )
        if state.get("active_strategy"):
            lines.append(f"- 当前产品策略：{state['active_strategy']}")
        owned_tasks = [
            task for task in state["tasks"]
            if task["status"] == "active" and task["owner"] == npc_name
        ]
        for task in owned_tasks:
            lines.append(f"- 你的任务：{task['title']}，预计第 {task['due_day']} 天完成")
        active_commitments = [
            item for item in npc["commitments"]
            if item.get("status") in {"active", "overdue"}
        ]
        for commitment in active_commitments:
            lines.append(
                f"- 你的承诺：{commitment['title']}，状态 {commitment['status']}，截止第 {commitment.get('due_day', '?')} 天"
            )
        if state["policies"]:
            names = "、".join(policy["name"] for policy in state["policies"])
            lines.append(f"- 当前有效团队制度：{names}")
        for other_name in state["npc_states"]:
            if other_name == npc_name:
                continue
            relation = state["relationships"].get(
                "|".join(sorted((npc_name, other_name))), {}
            )
            lines.append(
                f"- 你与{other_name}：信任{int(relation.get('trust', 50))}，尊重{int(relation.get('respect', 50))}，冲突{int(relation.get('conflict', 0))}"
            )
        if npc["beliefs"]:
            lines.append("【你的判断】")
            for belief in npc["beliefs"][-5:]:
                lines.append(
                    f"- {belief['statement']}（置信度 {float(belief.get('confidence', 0.5)):.0%}）"
                )
        visible_events = npc["observations"][-5:]
        if visible_events:
            lines.append("【你知道的近期事件】")
            for observation in visible_events:
                lines.append(f"- 第{observation['day']}天：{observation['summary']}")
        lines.append("不能读取其他人的私有状态、目标、信念或未对你可见的事件；不能凭空改变数值或宣称任务已经完成。")
        return "\n".join(lines)

    def record_dialogue(
        self, player_id: str, npc_name: str, player_message: str, npc_response: str
    ) -> Dict:
        dialogue = self._commit(
            player_id, "dialogue_completed", npc_name, ["player"],
            {
                "player_message": player_message,
                "npc_response": npc_response,
                "summary": f"玩家与{npc_name}完成了一次交流",
            },
        )
        strategy = interpret_strategy_dialogue(npc_name, player_message, npc_response)
        if strategy:
            self._record_strategy(player_id, npc_name, strategy, dialogue["id"])

        policy = interpret_policy_dialogue(npc_name, player_message, npc_response)
        if policy:
            self._record_policy_proposal(player_id, policy, dialogue["id"])

        commitment = interpret_task_commitment(npc_name, player_message, npc_response)
        if commitment and not strategy:
            self._record_commitment(player_id, commitment, dialogue["id"])
        return self.get_state(player_id)

    def _record_strategy(
        self, player_id: str, npc_name: str, interpretation: Dict, cause_event_id: int
    ) -> None:
        proposal = self._commit(
            player_id, "proposal_created", "player", [npc_name],
            {
                "strategy": interpretation["strategy"],
                "summary": "玩家提出先做用户调研" if interpretation["strategy"] == "research_first" else "玩家提出快速上线产品",
            },
            causes=[cause_event_id],
        )
        if not interpretation["accepted"]:
            self._commit(
                player_id, "proposal_rejected", npc_name, ["player"],
                {"strategy": interpretation["strategy"], "summary": f"{npc_name}拒绝了这项产品策略"},
                causes=[proposal["id"]],
            )
            return

        decision = self._commit(
            player_id, "strategy_decided", npc_name, ["团队"],
            {
                "strategy": interpretation["strategy"],
                "summary": "团队决定先验证用户需求" if interpretation["strategy"] == "research_first" else "团队决定优先快速上线",
            },
            causes=[proposal["id"]],
        )
        if interpretation["strategy"] == "research_first":
            self._create_task(
                player_id, "user-research", "完成用户调研", "王五", 2,
                {"direction_confidence": 20, "project_progress": 8, "cash": -6000, "team_morale": 1},
                decision["id"],
            )
        else:
            self._create_task(
                player_id, "fast-prototype", "完成快速原型", "张三", 2,
                {
                    "project_progress": 38,
                    "technical_debt": 12,
                    "direction_confidence": -6,
                    "product_stage": "prototype",
                    "users": 80,
                    "revenue": 1200,
                    "reputation": 2,
                    "retention": -6,
                },
                decision["id"],
            )

    def _record_commitment(
        self, player_id: str, commitment: Dict, cause_event_id: int
    ) -> None:
        owner = commitment["owner"]
        if not commitment["accepted"]:
            self._commit(
                player_id, "commitment_rejected", owner, ["player"],
                {"summary": f"{owner}没有接受玩家安排的工作"}, causes=[cause_event_id],
            )
            return
        commitment_id = f"commitment-{cause_event_id}-{owner}"
        event = self._commit(
            player_id, "commitment_made", owner, ["player", "团队"],
            {
                "summary": f"{owner}承诺{commitment['title']}",
                "title": commitment["title"],
                "commitment": {
                    "id": commitment_id, "title": commitment["title"], "status": "active",
                },
            },
            causes=[cause_event_id],
        )
        self._create_task(
            player_id, commitment["kind"], commitment["title"], owner,
            commitment["duration_days"], commitment["effects"], event["id"],
            commitment_id=commitment_id,
        )

    def _record_policy_proposal(
        self, player_id: str, interpretation: Dict, cause_event_id: int
    ) -> Dict | None:
        policy = dict(interpretation["policy"])
        sponsor = interpretation["sponsor"]
        if not interpretation["accepted"]:
            return self._commit(
                player_id, "policy_proposal_rejected", sponsor, ["player"],
                {"policy_id": policy["id"], "summary": f"{sponsor}没有同意发起“{policy['name']}”制度讨论"},
                causes=[cause_event_id],
            )
        state = self._ensure(player_id)
        if any(item["id"] == policy["id"] for item in [*state["policies"], *state["pending_policies"]]):
            return None
        policy.update({"status": "pending", "sponsor": sponsor, "proposed_day": state["day"]})
        proposal = self._commit(
            player_id, "policy_proposed", sponsor, ["团队"],
            {"policy": policy, "summary": f"{sponsor}发起“{policy['name']}”制度投票"},
            causes=[cause_event_id],
        )
        votes = self._policy_votes(policy["id"], sponsor, state)
        yes_count = sum(1 for vote in votes if vote["support"])
        adopted = yes_count >= 2
        self.events.schedule(
            player_id, int(state["day"]) + 1, "policy_vote_resolved", "团队", ["团队"],
            {
                "policy": policy,
                "votes": votes,
                "adopted": adopted,
                "summary": f"“{policy['name']}”获得 {yes_count}/3 票，" + ("正式生效" if adopted else "未获通过"),
            },
            proposal["id"],
        )
        return proposal

    @staticmethod
    def _policy_votes(policy_id: str, sponsor: str, state: Dict) -> List[Dict]:
        preferences = {
            "quality_gate": {"张三", "李四"},
            "user_validation": {"李四", "王五"},
            "sustainable_pace": {"张三", "王五"},
            "daily_sync": {"李四", "王五"},
        }
        supporters = preferences.get(policy_id, set()) | {sponsor}
        return [
            {
                "voter": npc_name,
                "support": npc_name in supporters,
                "reason": "符合我的职责与当前团队目标" if npc_name in supporters else "担心增加当前执行成本",
            }
            for npc_name in state["npcs"]
        ]

    def record_npc_action_started(
        self, player_id: str, action_id: int, npc_name: str, target_npc: str,
        cause_event_id: int | None = None,
    ) -> Dict:
        return self._commit(
            player_id, "npc_action_started", npc_name, [target_npc],
            {"action_id": action_id, "summary": f"{npc_name}动身去找{target_npc}"},
            causes=[cause_event_id] if cause_event_id else [],
            idempotency_key=f"npc-action-start:{action_id}",
        )

    def record_npc_meeting_completed(
        self, player_id: str, action_id: int, npc_name: str, target_npc: str
    ) -> Dict:
        starts = [
            event for event in self.events.list_events(player_id, 200)
            if event["event_type"] == "npc_action_started"
            and int(event["payload"].get("action_id", -1)) == action_id
        ]
        return self._commit(
            player_id, "npc_meeting_completed", npc_name, [target_npc],
            {"action_id": action_id, "summary": f"{npc_name}与{target_npc}完成协作，项目推进"},
            causes=[starts[0]["id"]] if starts else [],
            idempotency_key=f"npc-action-complete:{action_id}",
        )

    def advance_day(self, player_id: str) -> Dict:
        state = self._ensure(player_id)
        if state["company"]["status"] == "failed":
            return self.get_state(player_id)
        next_day = int(state["day"]) + 1
        day_event = self._commit(
            player_id, "day_advanced", "system", ["公司"],
            {
                "day": next_day,
                "time_slot": "morning",
                "summary": f"晨光照进办公室，进入创业第 {next_day} 天",
            },
            tick_override=next_day,
        )
        self._apply_daily_policy_effects(player_id, next_day)
        for effect in self.events.due_effects(player_id, next_day):
            event = self._commit(
                player_id, effect["event_type"], effect["actor"], effect["targets"],
                effect["payload"], causes=[effect["cause_event_id"]],
                idempotency_key=f"scheduled-effect:{effect['id']}",
            )
            self.events.mark_effect_executed(effect["id"], event["id"])
            if effect["event_type"] == "task_completed":
                self._after_task_completed(player_id, event)
        self._derive_company_status(player_id, day_event["id"])
        return self.get_state(player_id)

    def advance_time(self, player_id: str) -> Dict:
        state = self._ensure(player_id)
        if state["company"]["status"] == "failed":
            return self.get_state(player_id)
        next_slot, crosses_day = next_time_slot(state.get("time_slot"))
        if crosses_day:
            return self.advance_day(player_id)
        details = TIME_SLOT_DETAILS[next_slot]
        summaries = {
            "afternoon": "午后的键盘声和会议提醒填满了办公室",
            "evening": "窗外暗了下来，办公室的灯陆续亮起",
            "night": "夜已经很深，仍亮着的屏幕显得格外醒目",
        }
        self._commit(
            player_id,
            "time_advanced",
            "system",
            ["公司", "团队"],
            {
                "time_slot": next_slot,
                "hour": details["hour"],
                "summary": summaries[next_slot],
            },
        )
        return self.get_state(player_id)

    def apply_autonomous_decision(
        self, player_id: str, npc_name: str, candidate: Dict, day: int
    ) -> Dict | None:
        state = self._ensure(player_id)
        decision = validate_decision(candidate, npc_name, state)
        if not decision or int(state["day"]) < int(day):
            return None
        day_causes = [
            event["id"] for event in self.events.list_events(player_id, 100)
            if event["event_type"] == "day_advanced"
            and int(event["payload"].get("day", event["tick"])) == int(day)
        ]
        event = self._commit(
            player_id, "npc_autonomous_decision", npc_name,
            [decision["target"]] if decision.get("target") else ["团队"],
            {**decision, "summary": self._decision_summary(npc_name, decision)},
            causes=day_causes[:1],
            idempotency_key=f"npc-autonomous:{npc_name}:{day}",
        )
        action = decision["chosen_action"]
        if action == "work_on_task":
            npc = state["npc_states"][npc_name]
            productivity = 1 if npc["energy"] < 35 or npc["stress"] > 65 else 2
            self._commit(
                player_id, "npc_focused_work", npc_name, ["公司"],
                {
                    "effects": {"project_progress": productivity},
                    "energy_cost": 8,
                    "stress_cost": 4,
                    "summary": f"{npc_name}围绕“{decision['thought_summary']}”主动推进了当前任务",
                },
                causes=[event["id"]], idempotency_key=f"npc-work:{npc_name}:{day}",
            )
        elif action == "rest":
            self._commit(
                player_id, "npc_recovered", npc_name, [npc_name],
                {"effects": {"team_morale": 1}, "summary": f"{npc_name}主动调整节奏，团队压力有所缓解"},
                causes=[event["id"]], idempotency_key=f"npc-rest:{npc_name}:{day}",
            )
        elif action == "raise_concern":
            concern = decision["arguments"]["concern"]
            self._commit(
                player_id, "npc_concern_raised", npc_name, ["团队"],
                {"concern": concern, "summary": f"{npc_name}向团队提醒：{concern}"},
                causes=[event["id"]], idempotency_key=f"npc-concern:{npc_name}:{day}",
            )
        elif action == "propose_policy":
            policy_id = decision["arguments"]["policy_id"]
            self._record_policy_proposal(
                player_id,
                {"policy": dict(POLICY_TEMPLATES[policy_id]), "sponsor": npc_name, "accepted": True},
                event["id"],
            )
        return event

    def select_npc_for_autonomy(self, player_id: str, day: int) -> str:
        state = self._ensure(player_id)
        scores = {}
        for npc_name, npc in state["npc_states"].items():
            active_tasks = sum(
                task["owner"] == npc_name and task["status"] == "active"
                for task in state["tasks"]
            )
            days_waiting = max(0, int(day) - int(npc.get("last_decision_day", 0)))
            scores[npc_name] = (
                npc["stress"] * 0.4
                + npc["workload"] * 0.35
                + (100 - npc["energy"]) * 0.15
                + active_tasks * 24
                + min(5, days_waiting) * 7
                - (80 if days_waiting == 0 else 0)
            )
        return max(state["npc_states"], key=lambda name: (scores[name], -list(state["npc_states"]).index(name)))

    def rule_based_decision(self, player_id: str, npc_name: str) -> Dict:
        state = self._ensure(player_id)
        npc = state["npc_states"][npc_name]
        goal = max(
            (item for item in npc["goals"] if item["status"] == "active"),
            key=lambda item: item["priority"],
        )
        if npc["energy"] < 38 or npc["stress"] > 68:
            return {
                "thought_summary": "当前状态继续硬撑会降低后续判断质量",
                "chosen_action": "rest", "target": None, "arguments": {},
                "expected_outcome": "恢复精力并降低压力", "goal_id": goal["id"],
            }
        if any(
            task["owner"] == npc_name and task["status"] == "active"
            for task in state["tasks"]
        ):
            return {
                "thought_summary": "已经接受的任务需要按时兑现",
                "chosen_action": "work_on_task", "target": None, "arguments": {},
                "expected_outcome": "推进承诺中的工作", "goal_id": goal["id"],
            }
        preferred_policy = {
            "张三": "quality_gate", "李四": "user_validation", "王五": "sustainable_pace",
        }.get(npc_name, "daily_sync")
        if not any(
            item["id"] == preferred_policy
            for item in [*state["policies"], *state["pending_policies"]]
        ):
            return {
                "thought_summary": "团队需要一条与我的职责目标一致的工作规则",
                "chosen_action": "propose_policy", "target": None,
                "arguments": {"policy_id": preferred_policy},
                "expected_outcome": "降低重复出现的协作风险", "goal_id": goal["id"],
            }
        target = min(
            (name for name in state["npc_states"] if name != npc_name),
            key=lambda name: state["relationships"]["|".join(sorted((npc_name, name)))]["trust"],
        )
        return {
            "thought_summary": "主动同步能减少角色之间的信息偏差",
            "chosen_action": "request_meeting", "target": target,
            "arguments": {"topic": goal["description"]},
            "expected_outcome": "改善协作并校准下一步", "goal_id": goal["id"],
        }

    def _apply_daily_policy_effects(self, player_id: str, day: int) -> None:
        state = self._ensure(player_id)
        for policy in list(state["policies"]):
            self._commit(
                player_id, "policy_effect_applied", "system", ["团队"],
                {
                    "policy_id": policy["id"],
                    "effects": policy.get("effects", {}),
                    "summary": f"团队执行“{policy['name']}”，公司状态受到持续影响",
                },
                causes=[int(policy["source_event_id"])],
                idempotency_key=f"policy-effect:{policy['id']}:{day}",
            )

    @staticmethod
    def _decision_summary(npc_name: str, decision: Dict) -> str:
        action_text = {
            "work_on_task": "主动推进手头任务",
            "request_meeting": f"主动去找{decision.get('target')}协作",
            "propose_policy": "主动发起团队制度讨论",
            "rest": "决定调整工作节奏",
            "raise_concern": "向团队提出了风险提醒",
        }
        return f"{npc_name}{action_text[decision['chosen_action']]}"

    def _create_task(
        self,
        player_id: str,
        task_kind: str,
        title: str,
        owner: str,
        duration_days: int,
        effects: Dict,
        cause_event_id: int,
        commitment_id: str | None = None,
    ) -> Dict:
        state = self._ensure(player_id)
        task_id = f"{task_kind}-{cause_event_id}"
        due_day = int(state["day"]) + duration_days
        task = {
            "id": task_id, "kind": task_kind, "title": title,
            "owner": owner, "status": "active", "created_day": state["day"],
            "due_day": due_day,
        }
        if commitment_id:
            task["commitment_id"] = commitment_id
        created = self._commit(
            player_id, "task_created", owner, ["公司"],
            {"task": task, "summary": f"{owner}开始{title}"},
            causes=[cause_event_id],
        )
        self.events.schedule(
            player_id, due_day, "task_completed", owner, ["公司"],
            {"task_id": task_id, "task_kind": task_kind, "effects": effects, "summary": f"{owner}完成了{title}"},
            created["id"],
        )
        return created

    def _after_task_completed(self, player_id: str, event: Dict) -> None:
        task_kind = event["payload"].get("task_kind")
        if task_kind == "user-research":
            state = self._ensure(player_id)
            self._create_task(
                player_id, "validated-prototype", "制作已验证方向的原型", "张三", 3,
                {"project_progress": 35, "technical_debt": 4, "product_stage": "prototype", "cash": -9000},
                event["id"],
            )
            self._schedule_strategy_reaction(
                player_id, int(state["day"]) + 1, "李四", "research_first",
                "李四把访谈纪要摊满白板：三个听起来很酷的需求，原来没人真想用。",
                {"stress": -4, "workload": 2}, {"trust": 3, "respect": 2}, event["id"],
            )
        elif task_kind in {"fast-prototype", "validated-prototype"}:
            state = self._ensure(player_id)
            confidence = int(state["company"]["direction_confidence"])
            roll = self._stable_roll(player_id, event["id"])
            positive = roll < confidence
            strategy = "fast_launch" if task_kind == "fast-prototype" else "research_first"
            if strategy == "fast_launch":
                effects = (
                    {"users": 130, "revenue": 4000, "reputation": 5, "team_morale": 2, "retention": -3}
                    if positive else
                    {"users": 20, "revenue": 500, "reputation": -4, "team_morale": -6, "technical_debt": 4, "retention": -9}
                )
                summary = (
                    "首批用户蜂拥而入，数据很好看；但他们停留得比预想短。"
                    if positive else "首批用户没有留下来，团队发现赶出来的流程并不可靠。"
                )
            else:
                effects = (
                    {"users": 90, "revenue": 2800, "reputation": 6, "team_morale": 3, "retention": 17}
                    if positive else
                    {"users": 28, "revenue": 1000, "reputation": 1, "team_morale": -1, "retention": 9}
                )
                summary = (
                    "产品增长不算爆炸，但访谈中验证的核心流程让用户愿意留下。"
                    if positive else "首批反馈并不热烈，但调研结论避免了大规模返工，用户留存仍在改善。"
                )
            self.events.schedule(
                player_id, int(state["day"]) + 2, "customer_feedback_received", "市场", ["团队"],
                {
                    "strategy": strategy,
                    "outcome": "positive" if positive else "negative",
                    "effects": effects,
                    "summary": summary,
                },
                event["id"],
            )
            if task_kind == "fast-prototype":
                self.events.schedule(
                    player_id, int(state["day"]) + 4, "launch_support_cost", "客服工单", ["团队"],
                    {
                        "strategy": strategy,
                        "effects": {"cash": -5000, "technical_debt": 8, "team_morale": -5, "retention": -10, "users": -18},
                        "summary": "快速上线积累的故障和咨询集中出现，团队拿出预算和晚间时间救火。",
                    },
                    event["id"],
                )
                self._schedule_strategy_reaction(
                    player_id, int(state["day"]) + 1, "张三", strategy,
                    "张三盯着临时补丁沉默了几秒：它能跑，但接下来每加一个功能都会更贵。",
                    {"stress": 6, "workload": 3}, {"trust": -2, "conflict": 3}, event["id"],
                )
            else:
                self._schedule_strategy_reaction(
                    player_id, int(state["day"]) + 1, "王五", strategy,
                    "王五把访谈里的卡点贴到原型边上：这次终于不是为了好看而做界面。",
                    {"stress": -2, "workload": 1}, {"trust": 2, "respect": 2}, event["id"],
                )

    def _schedule_strategy_reaction(
        self,
        player_id: str,
        due_day: int,
        npc_name: str,
        strategy: str,
        summary: str,
        npc_effects: Dict,
        relationship_effects: Dict,
        cause_event_id: int,
    ) -> None:
        self.events.schedule(
            player_id, due_day, "npc_strategy_reaction", npc_name, ["player", "团队"],
            {
                "strategy": strategy,
                "npc_effects": npc_effects,
                "relationship_effects": relationship_effects,
                "summary": summary,
            },
            cause_event_id,
        )

    def _derive_company_status(self, player_id: str, cause_event_id: int) -> None:
        state = self._ensure(player_id)
        company = state["company"]
        if company["status"] == "operating" and float(company["cash"]) <= 0:
            self._commit(
                player_id, "company_failed", "system", ["团队"],
                {"summary": "公司现金耗尽，创业项目宣告失败"}, causes=[cause_event_id],
            )
        elif company["status"] == "operating" and (
            int(company["users"]) >= 1000 or float(company["revenue"]) >= 50000
        ):
            self._commit(
                player_id, "company_grew", "system", ["团队"],
                {"summary": "公司进入增长阶段"}, causes=[cause_event_id],
            )

    def _commit(
        self,
        player_id: str,
        event_type: str,
        actor: str,
        targets: List[str],
        payload: Dict,
        causes: List[int] | None = None,
        idempotency_key: str | None = None,
        tick_override: int | None = None,
    ) -> Dict:
        state = self._ensure(player_id)
        event_payload = dict(payload)
        event_payload.setdefault("time_slot", normalize_time_slot(state.get("time_slot")))
        event = self.events.append(
            player_id, int(tick_override if tick_override is not None else state["day"]),
            event_type, actor, targets, event_payload,
            causes=causes or [], visibility=["player", actor, *targets],
            idempotency_key=idempotency_key,
        )
        if int(event["id"]) > int(state["version"]):
            state = apply_event(state, event)
            self.events.save_state(player_id, state)
        return event

    @staticmethod
    def _stable_roll(player_id: str, event_id: int) -> int:
        digest = hashlib.sha256(f"{player_id}:{event_id}".encode("utf-8")).digest()
        return int.from_bytes(digest[:2], "big") % 100
