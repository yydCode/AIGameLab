"""Event-driven startup simulation and delayed consequence scheduler."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Dict, List

from event_store import EventStore
from commitment_rules import available_reassignment_owners
from game_time import (
    TIME_SLOT_DETAILS,
    TIME_STORY_HINTS,
    next_time_slot,
    normalize_time_slot,
)
from goal_opportunities import build_goal_opportunity, public_goal_opportunities
from world_opportunities import build_world_opportunity, public_world_opportunities
from intent_interpreter import (
    POLICY_TEMPLATES,
    interpret_policy_dialogue,
    interpret_strategy_dialogue,
    interpret_task_commitment,
)
from npc_runtime import validate_decision
from period_actions import build_period_actions
from risk_board import build_risk_board
from team_climate import action_climate_effects, derive_team_climate, unattended_risk_effects
from scenario_loader import (
    build_npc_states,
    build_relationships,
    initial_world_state,
    load_scenario,
)
from world_state import apply_event, public_world_state


PERIOD_ACTION_GOAL_PROGRESS = {
    "set_priorities": [("李四", "align_team", 5, "把优先级说清楚")],
    "pair_on_blocker": [
        ("张三", "stable_product", 5, "结对拆解工程阻塞"),
        ("王五", "design_consistency", 3, "在协作中校准体验细节"),
    ],
    "short_retro": [("李四", "align_team", 5, "复盘并校准团队协作")],
    "leave_on_time": [("王五", "design_consistency", 3, "为可持续的设计节奏留出余地")],
    "close_for_rest": [("王五", "design_consistency", 3, "让体验工作保持可持续节奏")],
}

TASK_GOAL_PROGRESS = {
    "engineering-commitment": [("张三", "stable_product", 20, "完成工程交付")],
    "design-commitment": [
        ("王五", "usable_experience", 20, "完成产品设计交付"),
        ("王五", "design_consistency", 8, "把设计交付纳入统一体验"),
    ],
    "product-commitment": [
        ("李四", "validate_need", 20, "完成需求验证工作"),
        ("李四", "align_team", 8, "用产品结论对齐下一步"),
    ],
    "user-research": [
        ("李四", "validate_need", 20, "完成用户调研"),
        ("李四", "align_team", 8, "把调研结论带回团队"),
    ],
    "validated-prototype": [
        ("张三", "stable_product", 20, "完成经过验证的原型"),
        ("王五", "usable_experience", 12, "让验证结果落到核心流程"),
    ],
    "fast-prototype": [("张三", "stable_product", 15, "完成快速原型")],
}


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
            ("attention_points", 0),
            ("current_risks", []),
            ("current_period_actions", []),
            ("open_goal_opportunities", []),
            ("open_world_opportunities", []),
            ("weekly_reviews", []),
            ("latest_weekly_review", None),
            ("ending", None),
            ("team_climate", "forming"),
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
        if not state.get("current_risks"):
            self._publish_risk_board(player_id, state)
            state = self._ensure(player_id)
        if not state.get("current_period_actions"):
            self._publish_period_actions(player_id, state)
            state = self._ensure(player_id)
        return public_world_state(state, len(self.events.list_events(player_id, 200)))

    def get_events(self, player_id: str, limit: int = 50) -> List[Dict]:
        self.get_state(player_id)
        events = self.events.list_events(player_id, limit)
        for event in events:
            opportunity = event["payload"].get("opportunity")
            if not isinstance(opportunity, dict):
                continue
            if event["event_type"] == "goal_opportunity_opened":
                event["payload"]["opportunity"] = public_goal_opportunities([opportunity])[0]
            elif event["event_type"] == "world_opportunity_opened":
                event["payload"]["opportunity"] = public_world_opportunities([opportunity])[0]
        return events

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
                    "id": commitment_id,
                    "title": commitment["title"],
                    "scope": commitment["title"],
                    "status": "active",
                    "created_day": int(self._ensure(player_id)["day"]),
                    "source_summary": f"玩家与{owner}达成安排",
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
        # This command is retained as an administrative/test day skip. The playable path
        # advances through periods and settles its open risks before crossing midnight.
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
        if next_day % 7 == 0:
            self._record_weekly_review(player_id, next_day, day_event["id"])
        if next_day >= 14 and not self._ensure(player_id).get("ending"):
            self._conclude_campaign(player_id, day_event["id"])
        self._publish_risk_board(player_id, self._ensure(player_id))
        self._publish_period_actions(player_id, self._ensure(player_id))
        return self.get_state(player_id)

    def advance_time(self, player_id: str) -> Dict:
        state = self._ensure(player_id)
        if state["company"]["status"] == "failed" or state.get("ending"):
            return self.get_state(player_id)
        self._ensure_risk_board(player_id, state)
        self._resolve_unattended_risks(player_id, self._ensure(player_id))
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
        self._publish_risk_board(player_id, self._ensure(player_id))
        self._publish_period_actions(player_id, self._ensure(player_id))
        return self.get_state(player_id)

    def resolve_risk(self, player_id: str, risk_id: str, action_id: str) -> Dict:
        """Spend attention on one visible risk without allowing arbitrary state edits."""
        state = self._ensure(player_id)
        self._ensure_risk_board(player_id, state)
        state = self._ensure(player_id)
        risk = next((item for item in state["current_risks"] if item["id"] == risk_id), None)
        if not risk:
            raise ValueError("该风险已经结束或不存在")
        if risk.get("status") != "open":
            raise ValueError("该风险已经处理过")
        action = next((item for item in risk.get("actions", []) if item["id"] == action_id), None)
        if not action:
            raise ValueError("这个处理动作不可用")
        cost = int(action.get("cost", 1))
        if int(state.get("attention_points", 0)) < cost:
            raise ValueError("本时段的关注点不足")
        source_event_id = int(risk.get("source_event_id") or 0)
        event = self._commit(
            player_id, "risk_resolved", risk["npc_name"], ["player", "团队"],
            {
                "risk_id": risk_id,
                "action_id": action_id,
                "action_label": action["label"],
                "cost": cost,
                "effects": action.get("effects", {}),
                "npc_effects": action.get("npc_effects", {}),
                "relationship_effects": action.get("relationship_effects", {}),
                "time_slot": state["time_slot"],
                "summary": action["summary"],
            },
            causes=[source_event_id] if source_event_id else [],
            idempotency_key=f"risk-resolved:{risk_id}",
        )
        self._progress_primary_goal(
            player_id, risk["npc_name"], 4, "亲自处理了一个工作风险", event["id"]
        )
        return self.get_state(player_id)

    def resolve_period_action(self, player_id: str, action_id: str) -> Dict:
        """Take one authored action for the current period without exposing arbitrary edits."""
        state = self._ensure(player_id)
        self._ensure_period_actions(player_id, state)
        state = self._ensure(player_id)
        action = next(
            (item for item in state["current_period_actions"] if item["id"] == action_id), None
        )
        if not action:
            raise ValueError("这个时段行动已经结束或不存在")
        if action.get("status") != "open":
            raise ValueError("这个时段行动已经执行过")
        if any(item.get("status") == "resolved" for item in state["current_period_actions"]):
            raise ValueError("每个时段只能执行一项行动")
        climate_id = derive_team_climate(state)
        action_key = action["id"].rsplit("-", 1)[-1]
        climate_adjustment = action_climate_effects(action_key, climate_id)
        action_effects = dict(action.get("effects", {}))
        for key, value in climate_adjustment["effects"].items():
            action_effects[key] = action_effects.get(key, 0) + value
        npc_effects = {
            npc_name: dict(changes)
            for npc_name, changes in action.get("npc_effects", {}).items()
        }
        for npc_name in npc_effects:
            for key, value in climate_adjustment["npc_effects"].items():
                npc_effects[npc_name][key] = npc_effects[npc_name].get(key, 0) + value
        source_event_id = int(action.get("source_event_id") or 0)
        event = self._commit(
            player_id,
            "period_action_resolved",
            "player",
            ["player", "团队"],
            {
                "action_id": action_id,
                "action_label": action["label"],
                "time_slot": state["time_slot"],
                "effects": action_effects,
                "npc_effects": npc_effects,
                "team_climate": climate_id,
                "summary": action["summary"],
            },
            causes=[source_event_id] if source_event_id else [],
            idempotency_key=f"period-action:{action_id}",
        )
        for npc_name, goal_id, amount, reason in PERIOD_ACTION_GOAL_PROGRESS.get(action_key, []):
            self._progress_goal(player_id, npc_name, goal_id, amount, reason, event["id"])
        return self.get_state(player_id)

    def resolve_goal_opportunity(
        self, player_id: str, opportunity_id: str, choice_id: str
    ) -> Dict:
        """Resolve one milestone story choice through the authoritative reducer."""
        state = self._ensure(player_id)
        opportunity = next(
            (item for item in state["open_goal_opportunities"] if item["id"] == opportunity_id),
            None,
        )
        if not opportunity or opportunity.get("status") != "open":
            raise ValueError("这个个人故事机会已经结束或不存在")
        choice = next(
            (item for item in opportunity.get("choices", []) if item["id"] == choice_id),
            None,
        )
        if not choice:
            raise ValueError("这个回应方式不可用")
        event = self._commit(
            player_id,
            "goal_opportunity_resolved",
            "player",
            [opportunity["npc_name"], "团队"],
            {
                "opportunity_id": opportunity_id,
                "npc_name": opportunity["npc_name"],
                "goal_id": opportunity["goal_id"],
                "action_id": choice_id,
                "action_label": choice["label"],
                "effects": choice.get("effects", {}),
                "npc_effects": choice.get("npc_effects", {}),
                "relationship_effects": choice.get("relationship_effects", {}),
                "summary": choice["summary"],
            },
            causes=[int(opportunity["milestone_event_id"])],
            idempotency_key=f"goal-opportunity-resolved:{opportunity_id}",
        )
        self._progress_goal(
            player_id,
            opportunity["npc_name"],
            opportunity["goal_id"],
            int(choice.get("goal_progress", 0)),
            "玩家选择了支持方式：" + choice["label"],
            event["id"],
        )
        return self.get_state(player_id)

    def submit_world_proposal(
        self, player_id: str, npc_name: str, candidate: Dict, source_event_id: int
    ) -> Dict | None:
        """Turn one model-proposed situation into a locally-authored opportunity."""
        state = self._ensure(player_id)
        if state.get("ending") or any(
            item.get("status") == "open" for item in state["open_world_opportunities"]
        ):
            return None
        opportunity = build_world_opportunity(candidate, npc_name, state, source_event_id)
        if not opportunity:
            return None
        return self._commit(
            player_id,
            "world_opportunity_opened",
            npc_name,
            ["player", "团队"],
            {
                "opportunity": opportunity,
                "summary": f"{npc_name}注意到一件需要团队决定的事：{opportunity['title']}",
            },
            causes=[int(source_event_id)],
            idempotency_key=f"world-opportunity:{int(source_event_id)}",
        )

    def resolve_world_opportunity(
        self, player_id: str, opportunity_id: str, choice_id: str
    ) -> Dict:
        state = self._ensure(player_id)
        opportunity = next(
            (item for item in state["open_world_opportunities"] if item["id"] == opportunity_id),
            None,
        )
        if not opportunity or opportunity.get("status") != "open":
            raise ValueError("这个世界机会已经结束或不存在")
        choice = next(
            (item for item in opportunity.get("choices", []) if item["id"] == choice_id),
            None,
        )
        if not choice:
            raise ValueError("这个回应方式不可用")
        self._commit(
            player_id,
            "world_opportunity_resolved",
            "player",
            [opportunity["source_npc"], "团队"],
            {
                "opportunity_id": opportunity_id,
                "source_npc": opportunity["source_npc"],
                "action_id": choice_id,
                "action_label": choice["label"],
                "effects": choice["effects"],
                "npc_effects": choice["npc_effects"],
                "relationship_effects": choice["relationship_effects"],
                "summary": choice["summary"],
            },
            causes=[int(opportunity["source_event_id"])],
            idempotency_key=f"world-opportunity-resolved:{opportunity_id}",
        )
        return self.get_state(player_id)

    def renegotiate_commitment(
        self, player_id: str, commitment_id: str, change_id: str
    ) -> Dict:
        """Apply a bounded revision to a public commitment and its pending task effect."""
        if change_id not in {"delay_one_day", "reduce_scope", "cancel"} and not change_id.startswith("reassign:"):
            raise ValueError("这个协商方式暂不可用")
        state = self._ensure(player_id)
        owner = ""
        commitment: Dict | None = None
        for npc_name, npc_state in state["npc_states"].items():
            candidate = next(
                (item for item in npc_state["commitments"] if item.get("id") == commitment_id),
                None,
            )
            if candidate:
                owner = npc_name
                commitment = candidate
                break
        if not commitment:
            raise ValueError("该承诺不存在")
        if commitment.get("status") not in {"active", "overdue"}:
            raise ValueError("已完成的承诺不能再协商")
        if change_id != "cancel" and int(commitment.get("renegotiation_count", 0)) >= 2:
            raise ValueError("这项承诺已经协商过两次，请先完成现有安排")
        task_id = str(commitment.get("task_id", ""))
        task = next((item for item in state["tasks"] if item.get("id") == task_id), None)
        if not task or task.get("status") != "active":
            raise ValueError("这项承诺没有可调整的进行中任务")
        if change_id == "cancel":
            event = self._commit(
                player_id,
                "commitment_cancelled",
                owner,
                ["player", "团队"],
                {
                    "commitment_id": commitment_id,
                    "task_id": task_id,
                    "effects": {"reputation": -3, "team_morale": -2},
                    "summary": f"撤回了{owner}负责的“{task['title']}”。任务被取消，团队和外部都会记住这次变更。",
                },
                causes=[int(commitment.get("source_event_id") or 0)],
            )
            if not self.events.cancel_pending_task_completion(player_id, task_id):
                raise RuntimeError("未找到待取消的承诺任务")
            return self.get_state(player_id)
        if change_id.startswith("reassign:"):
            new_owner = change_id.removeprefix("reassign:")
            if new_owner not in available_reassignment_owners(task, state["npc_states"]):
                raise ValueError("当前没有满足职责和负荷条件的接手者")
            self._commit(
                player_id,
                "commitment_reassigned",
                owner,
                ["player", "团队"],
                {
                    "commitment_id": commitment_id,
                    "task_id": task_id,
                    "new_owner": new_owner,
                    "effects": {"team_morale": -1},
                    "summary": f"{owner}与{new_owner}核对职责和当前负荷后，完成了“{task['title']}”的交接。",
                },
                causes=[int(commitment.get("source_event_id") or 0)],
            )
            if not self.events.update_pending_task_completion(player_id, task_id, actor=new_owner):
                raise RuntimeError("未找到待交接的承诺任务")
            return self.get_state(player_id)
        previous_due_day = int(task["due_day"])
        previous_scope = str(commitment.get("scope") or task.get("scope") or task["title"])
        new_due_day = previous_due_day
        new_scope = previous_scope
        scheduled_effects: Dict | None = None
        effects: Dict = {}
        summary = ""
        if change_id == "delay_one_day":
            new_due_day += 1
            effects = {"reputation": -1, "team_morale": 1}
            summary = f"与{owner}协商后，“{task['title']}”延后一天交付；团队获得喘息，外部信誉略受影响。"
        else:
            new_scope = previous_scope if "仅核心部分" in previous_scope else f"{previous_scope}（仅核心部分）"
            scheduled_effects = self._reduced_task_effects(player_id, task_id)
            effects = {"team_morale": 1}
            summary = f"与{owner}确认只交付“{task['title']}”的核心部分；范围缩小，后续收益也会相应减少。"
        event = self._commit(
            player_id,
            "commitment_renegotiated",
            owner,
            ["player", "团队"],
            {
                "commitment_id": commitment_id,
                "task_id": task_id,
                "change_id": change_id,
                "previous_due_day": previous_due_day,
                "new_due_day": new_due_day,
                "previous_scope": previous_scope,
                "new_scope": new_scope,
                "effects": effects,
                "summary": summary,
            },
            causes=[int(commitment.get("source_event_id") or 0)],
        )
        if not self.events.update_pending_task_completion(
            player_id, task_id, due_tick=new_due_day, effects=scheduled_effects
        ):
            raise RuntimeError("未找到待结算的承诺任务")
        return self.get_state(player_id)

    def _reduced_task_effects(self, player_id: str, task_id: str) -> Dict:
        for effect in self.events.due_effects(player_id, 10**9):
            if effect["event_type"] != "task_completed" or effect["payload"].get("task_id") != task_id:
                continue
            original: Dict = effect["payload"].get("effects", {})
            return {
                key: int(value * 0.6) if isinstance(value, (int, float)) else value
                for key, value in original.items()
            }
        raise ValueError("这项任务已经进入结算，无法再缩小范围")

    def _ensure_risk_board(self, player_id: str, state: Dict) -> None:
        if not state.get("current_risks"):
            self._publish_risk_board(player_id, state)

    def _ensure_period_actions(self, player_id: str, state: Dict) -> None:
        if not state.get("current_period_actions"):
            self._publish_period_actions(player_id, state)

    def _publish_risk_board(self, player_id: str, state: Dict) -> None:
        time_slot = normalize_time_slot(state.get("time_slot"))
        board_key = f"risk-board:{state['day']}:{time_slot}"
        self._commit(
            player_id, "risk_board_updated", "system", ["player", "团队"],
            {
                "time_slot": time_slot,
                "attention_points": 2,
                "risks": build_risk_board(int(state["day"]), time_slot),
                "summary": f"{TIME_SLOT_DETAILS[time_slot]['label']}的办公室出现了三件需要真正关注的事。",
            },
            idempotency_key=board_key,
        )

    def _publish_period_actions(self, player_id: str, state: Dict) -> None:
        time_slot = normalize_time_slot(state.get("time_slot"))
        board_key = f"period-actions:{state['day']}:{time_slot}"
        labels = {
            "morning": "上午适合对齐方向，把有限的注意力留给真正重要的事。",
            "afternoon": "下午适合执行或拆阻塞，进度与质量必须二选一地倾斜。",
            "evening": "傍晚是修复协作与恢复精力的窗口，错过后只剩更高成本。",
            "night": "深夜可以冲刺，也可以关灯；两种选择都会留下明天的痕迹。",
        }
        self._commit(
            player_id,
            "period_actions_updated",
            "system",
            ["player", "团队"],
            {
                "time_slot": time_slot,
                "actions": build_period_actions(int(state["day"]), time_slot),
                "summary": labels[time_slot],
            },
            idempotency_key=board_key,
        )

    def _resolve_unattended_risks(self, player_id: str, state: Dict) -> None:
        climate_id = derive_team_climate(state)
        climate_adjustment = unattended_risk_effects(climate_id)
        for risk in list(state.get("current_risks", [])):
            if risk.get("status") != "open":
                continue
            unattended = risk.get("unattended", {})
            source_event_id = int(risk.get("source_event_id") or 0)
            self._commit(
                player_id, "risk_unattended", risk["npc_name"], ["player", "团队"],
                {
                    "risk_id": risk["id"],
                    "title": risk["title"],
                    "effects": {**unattended.get("effects", {}), **climate_adjustment["effects"]},
                    "npc_effects": {**unattended.get("npc_effects", {}), **climate_adjustment["npc_effects"]},
                    "team_climate": climate_id,
                    "relationship_effects": unattended.get("relationship_effects", {}),
                    "time_slot": state["time_slot"],
                    "summary": unattended["summary"],
                },
                causes=[source_event_id] if source_event_id else [],
                idempotency_key=f"risk-unattended:{risk['id']}",
            )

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
        self._progress_goal(
            player_id, npc_name, decision["goal_id"], 2, "主动推进了自己的工作", event["id"]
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
        for npc_name, goal_id, amount, reason in TASK_GOAL_PROGRESS.get(task_kind, []):
            self._progress_goal(player_id, npc_name, goal_id, amount, reason, event["id"])
        if task_kind == "engineering-commitment" and int(event["payload"].get("effects", {}).get("technical_debt", 0)) <= 0:
            self._progress_goal(player_id, "张三", "control_debt", 10, "工程交付没有继续累积技术债", event["id"])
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

    def _progress_primary_goal(
        self, player_id: str, npc_name: str, amount: int, reason: str, cause_event_id: int
    ) -> None:
        state = self._ensure(player_id)
        npc = state["npc_states"].get(npc_name)
        if not npc:
            return
        active_goals = [goal for goal in npc.get("goals", []) if goal.get("status") == "active"]
        if not active_goals:
            return
        goal = max(active_goals, key=lambda item: int(item.get("priority", 0)))
        self._progress_goal(player_id, npc_name, goal["id"], amount, reason, cause_event_id)

    def _progress_goal(
        self,
        player_id: str,
        npc_name: str,
        goal_id: str,
        amount: int,
        reason: str,
        cause_event_id: int,
    ) -> None:
        """Record one public, causal goal update and its crossed milestones."""
        state = self._ensure(player_id)
        npc = state["npc_states"].get(npc_name)
        if not npc or amount <= 0:
            return
        goal = next((item for item in npc.get("goals", []) if item.get("id") == goal_id), None)
        if not goal or goal.get("status") != "active":
            return
        before = int(goal.get("progress", 0))
        event = self._commit(
            player_id,
            "npc_goal_progressed",
            npc_name,
            ["player", "团队"],
            {
                "goal_id": goal_id,
                "amount": int(amount),
                "reason": reason,
                "summary": f"{npc_name}的目标“{goal['description']}”推进了：{reason}",
            },
            causes=[cause_event_id],
            idempotency_key=f"goal-progress:{cause_event_id}:{npc_name}:{goal_id}",
        )
        after_state = self._ensure(player_id)
        after_npc = after_state["npc_states"].get(npc_name, {})
        after_goal = next((item for item in after_npc.get("goals", []) if item.get("id") == goal_id), goal)
        after = int(after_goal.get("progress", before))
        for threshold in (25, 50, 75, 100):
            if before < threshold <= after:
                summary = (
                    f"{npc_name}完成了个人目标“{after_goal['description']}”"
                    if threshold == 100 else
                    f"{npc_name}的目标“{after_goal['description']}”达到 {threshold}% 里程碑"
                )
                self._commit(
                    player_id,
                    "npc_goal_milestone_reached",
                    npc_name,
                    ["player", "团队"],
                    {"goal_id": goal_id, "threshold": threshold, "summary": summary},
                    causes=[event["id"]],
                    idempotency_key=f"goal-milestone:{event['id']}:{threshold}",
                )
                if threshold == 25:
                    opportunity = build_goal_opportunity(npc_name, after_goal, event["id"])
                    if opportunity:
                        self._commit(
                            player_id,
                            "goal_opportunity_opened",
                            npc_name,
                            ["player", "团队"],
                            {
                                "opportunity": opportunity,
                                "summary": f"{npc_name}的目标出现了一个需要你决定的下一步",
                            },
                            causes=[event["id"]],
                            idempotency_key=f"goal-opportunity:{event['id']}",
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

    def _record_weekly_review(self, player_id: str, day: int, cause_event_id: int) -> Dict:
        state = self._ensure(player_id)
        week = max(1, int(day) // 7)
        recent_events = [
            event for event in self.events.list_events(player_id, 200)
            if int(day) - 6 <= int(event["tick"]) <= int(day)
            and event["event_type"] not in {"weekly_review_recorded", "day_advanced"}
        ]
        highlights = []
        for event in recent_events:
            summary = event.get("payload", {}).get("summary")
            if summary and summary not in highlights:
                highlights.append(summary)
            if len(highlights) >= 4:
                break
        company = state["company"]
        review = {
            "id": f"week-{week}",
            "week": week,
            "day": int(day),
            "headline": "这一周没有白过，但白板上的字确实变多了",
            "highlights": highlights or ["团队完成了一周的基础运转"],
            "metrics": {
                "cash": int(company["cash"]),
                "project_progress": int(company["project_progress"]),
                "direction_confidence": int(company["direction_confidence"]),
                "team_morale": int(company["team_morale"]),
                "technical_debt": int(company["technical_debt"]),
            },
        }
        return self._commit(
            player_id,
            "weekly_review_recorded",
            "system",
            ["player", "鍥㈤槦"],
            {"review": review, "summary": f"第 {week} 周复盘：{review['headline']}"},
            causes=[cause_event_id],
            idempotency_key=f"weekly-review:{week}",
        )

    def _conclude_campaign(self, player_id: str, cause_event_id: int) -> Dict | None:
        state = self._ensure(player_id)
        if state.get("ending"):
            return None
        company = state["company"]
        climate = derive_team_climate(state)
        if float(company["cash"]) <= 0 or company["status"] == "failed":
            ending_id, title, summary = "runway_collapsed", "现金先走了，团队还没来得及散会", "项目没有撑过现金流，但团队留下了关于取舍和边界的真实记录。"
        elif int(company["users"]) >= 1000 or float(company["revenue"]) >= 50000:
            ending_id, title, summary = "breakout_growth", "产品突然有了自己的惯性", "增长来得很快，接下来最难的问题不再是能不能做，而是能不能继续做对。"
        elif int(company["project_progress"]) >= 75 and int(company["direction_confidence"]) >= 65 and int(company["retention"]) >= 60:
            ending_id, title, summary = "sustainable_product", "慢一点，但真的做成了", "团队没有把每一次加班都当成胜利，产品和协作一起过了第一道验证。"
        elif climate == "tense" or int(company["team_morale"]) < 35:
            ending_id, title, summary = "growth_at_cost", "数字很好看，办公室安静得不太自然", "项目还在增长，但团队关系和身体状态已经把代价写在了明面上。"
        elif int(company["project_progress"]) >= 45:
            ending_id, title, summary = "promising_survival", "还没赢，但已经值得继续", "产品有了方向，团队也没有被过程完全磨平；下一轮会更难，也更有希望。"
        else:
            ending_id, title, summary = "unfinished_alive", "项目暂时没有答案，但还活着", "这轮没有找到漂亮结论，不过留下的证据足够支撑下一次更聪明的尝试。"
        key_event_ids = [int(cause_event_id)]
        review = state.get("latest_weekly_review")
        if review:
            key_event_ids.extend(
                int(event["id"]) for event in self.events.list_events(player_id, 200)
                if event["event_type"] == "weekly_review_recorded"
                and event["payload"].get("review", {}).get("id") == review.get("id")
            )
        return self._commit(
            player_id,
            "campaign_ended",
            "system",
            ["player", "鍥㈤槦"],
            {
                "ending": {
                    "id": ending_id,
                    "title": title,
                    "summary": summary,
                    "day": int(state["day"]),
                    "key_event_ids": list(dict.fromkeys(key_event_ids)),
                    "metrics": {
                        key: int(company[key]) for key in (
                            "cash", "users", "project_progress", "direction_confidence",
                            "team_morale", "technical_debt", "retention",
                        )
                    },
                },
                "summary": f"短局结局：{title}。{summary}",
            },
            causes=list(dict.fromkeys(key_event_ids)),
            idempotency_key=f"campaign-ending:{ending_id}",
        )

    def _derive_company_status(self, player_id: str, cause_event_id: int) -> None:
        state = self._ensure(player_id)
        company = state["company"]
        if company["status"] == "operating" and float(company["cash"]) <= 0:
            self._commit(
                player_id, "company_failed", "system", ["团队"],
                {"summary": "公司现金耗尽，创业项目宣告失败"}, causes=[cause_event_id],
            )
            self._conclude_campaign(player_id, cause_event_id)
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
