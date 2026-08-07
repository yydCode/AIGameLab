"""Load and validate developer-authored initial world scenarios."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Dict

from game_time import normalize_time_slot


REQUIRED_COMPANY_FIELDS = {
    "name", "status", "cash", "monthly_burn", "users", "revenue",
    "reputation", "product_stage", "project_progress",
    "direction_confidence", "technical_debt", "team_morale", "retention",
}


def load_scenario(path: str | Path) -> Dict:
    scenario_path = Path(path)
    with scenario_path.open("r", encoding="utf-8") as handle:
        scenario = json.load(handle)
    missing = {"scenario_id", "title", "initial_goal", "day", "company", "npcs"} - scenario.keys()
    if missing:
        raise ValueError(f"场景缺少字段: {', '.join(sorted(missing))}")
    company_missing = REQUIRED_COMPANY_FIELDS - scenario["company"].keys()
    if company_missing:
        raise ValueError(f"公司初始状态缺少字段: {', '.join(sorted(company_missing))}")
    if int(scenario["day"]) < 1:
        raise ValueError("场景日期必须从第1天或之后开始")
    if not isinstance(scenario["npcs"], dict) or not scenario["npcs"]:
        raise ValueError("场景至少需要一个NPC配置")
    for npc_name, npc in scenario["npcs"].items():
        if not isinstance(npc, dict) or not npc.get("role") or not npc.get("goal"):
            raise ValueError(f"NPC {npc_name} 缺少role或goal")
        if "goals" in npc and not all(
            isinstance(goal, dict) and goal.get("id") and goal.get("description")
            for goal in npc["goals"]
        ):
            raise ValueError(f"NPC {npc_name} 的goals格式无效")
        for field in ("initial_energy", "initial_stress"):
            if field in npc and not 0 <= float(npc[field]) <= 100:
                raise ValueError(f"NPC {npc_name} 的{field}必须在0到100之间")
    for field in REQUIRED_COMPANY_FIELDS - {"name", "status", "product_stage"}:
        if not isinstance(scenario["company"][field], (int, float)):
            raise ValueError(f"公司字段 {field} 必须是数值")
    return scenario


def build_npc_states(scenario: Dict) -> Dict:
    result = {}
    for npc_name, profile in scenario["npcs"].items():
        goals = copy.deepcopy(profile.get("goals") or [
            {"id": "primary", "description": profile["goal"], "priority": 80}
        ])
        for goal in goals:
            goal.setdefault("priority", 70)
            goal.setdefault("progress", 0)
            goal.setdefault("status", "active")
        beliefs = copy.deepcopy(profile.get("beliefs", []))
        for belief in beliefs:
            belief.setdefault("confidence", 0.7)
            belief.setdefault("source_event_id", None)
        result[npc_name] = {
            "role": profile["role"],
            "public_goal": profile["goal"],
            "values": copy.deepcopy(profile.get("values", [])),
            "bottom_line": profile.get("bottom_line", "不违背已经确认的世界事实"),
            "goals": goals,
            "energy": float(profile.get("initial_energy", 80)),
            "stress": float(profile.get("initial_stress", 20)),
            "workload": 0.0,
            "mood": "focused",
            "commitments": [],
            "observations": [],
            "beliefs": beliefs,
            "concerns": [],
            "last_action": None,
            "last_decision_day": 0,
        }
    return result


def build_relationships(scenario: Dict) -> Dict:
    names = ["player", *scenario["npcs"].keys()]
    result = {}
    for left_index, left in enumerate(names):
        for right in names[left_index + 1:]:
            key = relationship_key(left, right)
            result[key] = {"trust": 55.0, "respect": 55.0, "conflict": 0.0}
    return result


def relationship_key(left: str, right: str) -> str:
    return "|".join(sorted((left, right)))


def initial_world_state(scenario: Dict, player_id: str) -> Dict:
    return {
        "player_id": player_id,
        "scenario_id": scenario["scenario_id"],
        "title": scenario["title"],
        "initial_goal": scenario["initial_goal"],
        "day": int(scenario["day"]),
        "time_slot": normalize_time_slot(scenario.get("time_slot")),
        "company": copy.deepcopy(scenario["company"]),
        "npcs": copy.deepcopy(scenario["npcs"]),
        "npc_states": build_npc_states(scenario),
        "relationships": build_relationships(scenario),
        "active_strategy": None,
        "tasks": [],
        "policies": [],
        "pending_policies": [],
        "attention_points": 0,
        "current_risks": [],
        "current_period_actions": [],
        "open_goal_opportunities": [],
        "open_world_opportunities": [],
        "weekly_reviews": [],
        "latest_weekly_review": None,
        "ending": None,
        "team_climate": "forming",
        "latest_autonomous_decision": None,
        "recent_changes": ["创业团队正式开始运作"],
        "version": 0,
    }
