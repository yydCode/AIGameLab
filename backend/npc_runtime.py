"""Schema validation for NPC autonomous decisions."""

from __future__ import annotations

import json
from typing import Dict

from intent_interpreter import POLICY_TEMPLATES


ALLOWED_ACTIONS = {
    "work_on_task", "request_meeting", "propose_policy", "rest", "raise_concern",
}


def parse_decision(raw_text: str) -> Dict | None:
    text = raw_text.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1]).strip() if len(lines) >= 3 else ""
    try:
        value = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return None
    return value if isinstance(value, dict) else None


def validate_decision(candidate: Dict, npc_name: str, state: Dict) -> Dict | None:
    if not isinstance(candidate, dict):
        return None
    action = candidate.get("chosen_action")
    if action not in ALLOWED_ACTIONS:
        return None
    thought = candidate.get("thought_summary")
    expected = candidate.get("expected_outcome")
    arguments = candidate.get("arguments", {})
    target = candidate.get("target")
    npc = state.get("npc_states", {}).get(npc_name)
    if not npc:
        return None
    if not isinstance(thought, str) or not thought.strip() or len(thought) > 160:
        return None
    if not isinstance(expected, str) or len(expected) > 160 or not isinstance(arguments, dict):
        return None
    if action == "request_meeting":
        if target not in state["npcs"] or target == npc_name:
            return None
    elif target is not None and target not in state["npcs"]:
        return None
    active_tasks = state.get("active_tasks")
    if active_tasks is None:
        active_tasks = [task for task in state.get("tasks", []) if task.get("status") == "active"]
    if action == "work_on_task" and not any(
        task["owner"] == npc_name for task in active_tasks
    ):
        return None
    if action == "work_on_task" and (npc["energy"] < 15 or npc["stress"] >= 90):
        return None
    if action == "propose_policy":
        policy_id = arguments.get("policy_id")
        if policy_id not in POLICY_TEMPLATES:
            return None
        if any(
            policy["id"] == policy_id
            for policy in [*state.get("policies", []), *state.get("pending_policies", [])]
        ):
            return None
    goal_id = candidate.get("goal_id")
    active_goals = [goal for goal in npc["goals"] if goal.get("status") == "active"]
    if goal_id is None and active_goals:
        goal_id = max(active_goals, key=lambda goal: goal.get("priority", 0))["id"]
    if goal_id not in {goal["id"] for goal in active_goals}:
        return None
    if action == "raise_concern":
        concern = arguments.get("concern")
        if not isinstance(concern, str) or not concern.strip() or len(concern) > 120:
            return None
    return {
        "thought_summary": thought.strip(),
        "chosen_action": action,
        "target": target,
        "arguments": arguments,
        "expected_outcome": expected.strip(),
        "goal_id": goal_id,
    }
