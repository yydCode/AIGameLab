"""Deterministic reducers for the startup world projection."""

from __future__ import annotations

import copy
from typing import Dict

from game_time import normalize_time_slot, public_time_state


BOUNDED_COMPANY_FIELDS = {
    "reputation", "project_progress", "direction_confidence",
    "technical_debt", "team_morale", "retention",
}
BOUNDED_NPC_FIELDS = {"energy", "stress", "workload"}


def apply_event(current_state: Dict, event: Dict) -> Dict:
    state = copy.deepcopy(current_state)
    company = state["company"]
    event_type = event["event_type"]
    payload = event["payload"]
    changes = []

    if event_type == "day_advanced":
        state["day"] = int(payload["day"])
        state["time_slot"] = "morning"
        daily_burn = round(float(company["monthly_burn"]) / 30.0)
        company["cash"] = int(company["cash"] - daily_burn)
        for npc_name, npc in state["npc_states"].items():
            active_count = sum(
                task.get("owner") == npc_name and task.get("status") == "active"
                for task in state["tasks"]
            )
            if active_count:
                npc["energy"] -= 5 + max(0, active_count - 1) * 2
                npc["stress"] += 2 + active_count
                npc["workload"] += active_count * 2
            else:
                npc["energy"] += 7
                npc["stress"] -= 4
                npc["workload"] -= 7
            for commitment in npc["commitments"]:
                if (
                    commitment.get("status") == "active"
                    and commitment.get("due_day")
                    and int(commitment["due_day"]) < int(payload["day"])
                ):
                    commitment["status"] = "overdue"
                    npc["stress"] += 4
                    _change_relationship(state, npc_name, "player", trust=-2, conflict=2)
        changes.append(f"支付当日运营成本 {daily_burn} 元")
    elif event_type == "time_advanced":
        state["time_slot"] = normalize_time_slot(payload.get("time_slot"))
        changes.append(payload["summary"])
    elif event_type == "strategy_decided":
        state["active_strategy"] = payload["strategy"]
        changes.append(payload["summary"])
    elif event_type == "task_created":
        task = copy.deepcopy(payload["task"])
        if not any(existing["id"] == task["id"] for existing in state["tasks"]):
            state["tasks"].append(task)
            owner_state = state["npc_states"].get(task.get("owner"))
            if owner_state:
                owner_state["workload"] += 18
                owner_state["stress"] += 3
                commitment_id = task.get("commitment_id")
                for commitment in owner_state["commitments"]:
                    if commitment.get("id") == commitment_id:
                        commitment["task_id"] = task["id"]
                        commitment["due_day"] = task["due_day"]
            changes.append(f"新任务：{task['title']}")
    elif event_type == "task_completed":
        task_id = payload["task_id"]
        for task in state["tasks"]:
            if task["id"] == task_id:
                task["status"] = "completed"
                task["completed_day"] = state["day"]
        _apply_effects(company, payload.get("effects", {}))
        completed_task = next(
            (task for task in state["tasks"] if task["id"] == task_id), None
        )
        if completed_task:
            owner_state = state["npc_states"].get(completed_task.get("owner"))
            if owner_state:
                owner_state["workload"] -= 20
                owner_state["stress"] -= 6
                owner_state["energy"] -= 3
                for commitment in owner_state["commitments"]:
                    if commitment.get("task_id") == task_id:
                        commitment["status"] = "fulfilled"
                        commitment["fulfilled_day"] = state["day"]
                        _change_relationship(
                            state, completed_task["owner"], "player", trust=3, respect=2
                        )
        changes.append(payload["summary"])
    elif event_type in {"customer_feedback_received", "launch_support_cost"}:
        _apply_effects(company, payload.get("effects", {}))
        changes.append(payload["summary"])
    elif event_type == "npc_strategy_reaction":
        npc = state["npc_states"].get(event["actor"])
        if npc:
            for key, value in payload.get("npc_effects", {}).items():
                if key in BOUNDED_NPC_FIELDS:
                    npc[key] += value
            relationship_effects = payload.get("relationship_effects", {})
            _change_relationship(
                state,
                event["actor"],
                "player",
                trust=relationship_effects.get("trust", 0),
                respect=relationship_effects.get("respect", 0),
                conflict=relationship_effects.get("conflict", 0),
            )
        _apply_effects(company, payload.get("effects", {}))
        changes.append(payload["summary"])
    elif event_type == "npc_meeting_completed":
        company["team_morale"] += 1
        company["project_progress"] += 3
        actor_state = state["npc_states"].get(event["actor"])
        target_name = event["targets"][0] if event.get("targets") else None
        target_state = state["npc_states"].get(target_name)
        if actor_state:
            actor_state["stress"] -= 3
            actor_state["energy"] -= 2
        if target_state:
            target_state["stress"] -= 2
            target_state["energy"] -= 1
        if target_name:
            _change_relationship(state, event["actor"], target_name, trust=3, respect=2, conflict=-2)
        changes.append(payload.get("summary", "团队完成了一次协作"))
    elif event_type == "policy_proposed":
        policy = copy.deepcopy(payload["policy"])
        if not any(item["id"] == policy["id"] for item in state["pending_policies"]):
            state["pending_policies"].append(policy)
            changes.append(payload["summary"])
    elif event_type == "policy_vote_resolved":
        policy = copy.deepcopy(payload["policy"])
        state["pending_policies"] = [
            item for item in state["pending_policies"] if item["id"] != policy["id"]
        ]
        if payload["adopted"]:
            policy["status"] = "active"
            policy["source_event_id"] = event["id"]
            policy["votes"] = copy.deepcopy(payload["votes"])
            state["policies"] = [
                item for item in state["policies"] if item["id"] != policy["id"]
            ]
            state["policies"].append(policy)
        changes.append(payload["summary"])
    elif event_type == "policy_effect_applied":
        _apply_effects(company, payload.get("effects", {}))
        if payload.get("policy_id") == "sustainable_pace":
            for npc in state["npc_states"].values():
                npc["energy"] += 3
                npc["stress"] -= 2
        changes.append(payload["summary"])
    elif event_type == "npc_focused_work":
        _apply_effects(company, payload.get("effects", {}))
        npc = state["npc_states"].get(event["actor"])
        if npc:
            npc["energy"] -= payload.get("energy_cost", 8)
            npc["stress"] += payload.get("stress_cost", 4)
            npc["workload"] += 2
        changes.append(payload["summary"])
    elif event_type == "npc_recovered":
        _apply_effects(company, payload.get("effects", {}))
        npc = state["npc_states"].get(event["actor"])
        if npc:
            npc["energy"] += payload.get("energy_gain", 18)
            npc["stress"] -= payload.get("stress_relief", 10)
            npc["workload"] -= 5
        changes.append(payload["summary"])
    elif event_type == "commitment_made":
        npc = state["npc_states"].get(event["actor"])
        if npc:
            commitment = copy.deepcopy(payload.get("commitment", {}))
            commitment.setdefault("id", f"commitment-{event['id']}")
            commitment.setdefault("title", payload.get("title", "未命名承诺"))
            commitment.setdefault("status", "active")
            commitment["source_event_id"] = event["id"]
            if not any(item["id"] == commitment["id"] for item in npc["commitments"]):
                npc["commitments"].append(commitment)
            _change_relationship(state, event["actor"], "player", trust=1)
        changes.append(payload["summary"])
    elif event_type == "commitment_rejected":
        _change_relationship(state, event["actor"], "player", conflict=1)
        changes.append(payload["summary"])
    elif event_type == "npc_autonomous_decision":
        npc = state["npc_states"].get(event["actor"])
        if npc:
            npc["last_action"] = {
                "action": payload["chosen_action"],
                "target": payload.get("target"),
                "summary": payload["summary"],
            }
            npc["last_decision_day"] = int(event["tick"])
            goal_id = payload.get("goal_id")
            for goal in npc["goals"]:
                if goal["id"] == goal_id:
                    goal["progress"] = min(100, goal.get("progress", 0) + 2)
        changes.append(payload["summary"])
        state["latest_autonomous_decision"] = {
            **copy.deepcopy(payload), "actor": event["actor"], "day": event["tick"],
        }
    elif event_type == "npc_concern_raised":
        npc = state["npc_states"].get(event["actor"])
        if npc:
            concern = {
                "statement": payload["concern"],
                "day": event["tick"],
                "source_event_id": event["id"],
                "status": "open",
            }
            npc["concerns"].append(concern)
            npc["concerns"] = npc["concerns"][-10:]
            npc["stress"] -= 2
            npc["beliefs"].append({
                "id": f"concern-{event['id']}",
                "statement": payload["concern"],
                "confidence": 0.72,
                "source_event_id": event["id"],
            })
            npc["beliefs"] = npc["beliefs"][-12:]
        changes.append(payload["summary"])
    elif event_type == "npc_action_started":
        npc = state["npc_states"].get(event["actor"])
        if npc:
            npc["energy"] -= 1
        changes.append(payload["summary"])
    elif event_type == "company_failed":
        company["status"] = "failed"
        changes.append(payload["summary"])
    elif event_type == "company_grew":
        company["status"] = "growing"
        changes.append(payload["summary"])

    for key in BOUNDED_COMPANY_FIELDS:
        company[key] = max(0, min(100, round(float(company[key]), 1)))
    company["cash"] = round(float(company["cash"]), 1)
    company["users"] = max(0, int(company["users"]))
    company["revenue"] = max(0, round(float(company["revenue"]), 1))
    for npc in state["npc_states"].values():
        for key in BOUNDED_NPC_FIELDS:
            npc[key] = max(0, min(100, round(float(npc[key]), 1)))
        npc["mood"] = _mood_for(npc)
    _record_observations(state, event)
    state["recent_changes"] = changes or state.get("recent_changes", [])
    state["version"] = int(event["id"])
    return state


def _apply_effects(company: Dict, effects: Dict) -> None:
    for key, value in effects.items():
        if key == "product_stage":
            company[key] = str(value)
        elif key in company and isinstance(company[key], (int, float)):
            company[key] += value


def _relationship_key(left: str, right: str) -> str:
    return "|".join(sorted((left, right)))


def _change_relationship(
    state: Dict, left: str, right: str, trust: float = 0,
    respect: float = 0, conflict: float = 0,
) -> None:
    if left == right:
        return
    relation = state["relationships"].setdefault(
        _relationship_key(left, right),
        {"trust": 50.0, "respect": 50.0, "conflict": 0.0},
    )
    relation["trust"] = max(0, min(100, relation["trust"] + trust))
    relation["respect"] = max(0, min(100, relation["respect"] + respect))
    relation["conflict"] = max(0, min(100, relation["conflict"] + conflict))


def _mood_for(npc: Dict) -> str:
    if npc["energy"] <= 20:
        return "exhausted"
    if npc["stress"] >= 75:
        return "overwhelmed"
    if npc["stress"] >= 55:
        return "tense"
    if npc["energy"] >= 65 and npc["stress"] <= 35:
        return "focused"
    return "steady"


def _record_observations(state: Dict, event: Dict) -> None:
    visibility = set(event.get("visibility", []))
    summary = event.get("payload", {}).get("summary")
    if not summary:
        return
    for npc_name, npc in state["npc_states"].items():
        if npc_name not in visibility and "团队" not in visibility:
            continue
        if any(item["event_id"] == event["id"] for item in npc["observations"]):
            continue
        npc["observations"].append({
            "event_id": event["id"],
            "day": event["tick"],
            "event_type": event["event_type"],
            "actor": event["actor"],
            "summary": summary,
        })
        npc["observations"] = npc["observations"][-30:]


def public_world_state(state: Dict, event_count: int) -> Dict:
    result = copy.deepcopy(state)
    result["time_slot"] = normalize_time_slot(result.get("time_slot"))
    result["time"] = public_time_state(result["time_slot"])
    company = result["company"]
    monthly_burn = max(1.0, float(company["monthly_burn"]))
    company["runway_months"] = round(max(0.0, float(company["cash"])) / monthly_burn, 1)
    result["event_count"] = event_count
    result["active_tasks"] = [task for task in result["tasks"] if task["status"] == "active"]
    result["npcs"] = {
        name: {"role": profile.get("role", "团队成员"), "goal": profile.get("goal", "")}
        for name, profile in result["npcs"].items()
    }
    result["team_status"] = {
        name: {
            "role": npc["role"],
            "public_goal": npc["public_goal"],
            "energy": npc["energy"],
            "stress": npc["stress"],
            "workload": npc["workload"],
            "mood": npc["mood"],
            "active_commitments": [
                item["title"] for item in npc["commitments"]
                if item.get("status") in {"active", "overdue"}
            ],
            "last_action": copy.deepcopy(npc.get("last_action")),
        }
        for name, npc in result["npc_states"].items()
    }
    result["team_relationships"] = [
        {
            "members": key.split("|"),
            "status": _relationship_status(value),
        }
        for key, value in result["relationships"].items()
        if "player" not in key.split("|")
    ]
    result.pop("npc_states", None)
    result.pop("relationships", None)
    return result


def _relationship_status(relation: Dict) -> str:
    if relation["conflict"] >= 50:
        return "conflicted"
    if relation["trust"] >= 70 and relation["respect"] >= 65:
        return "trusted"
    if relation["trust"] < 35:
        return "distant"
    return "working"
