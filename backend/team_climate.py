"""Public team-climate projection and small deterministic consequence modifiers."""

from __future__ import annotations

from typing import Dict


CLIMATE_TEXT = {
    "forming": {"label": "磨合中", "description": "每个人都在找自己的节奏，误会还没有变成冲突。"},
    "steady": {"label": "稳住节奏", "description": "团队可以正常推进，但还不能把协作当成理所当然。"},
    "cohesive": {"label": "配合默契", "description": "成员愿意互相补位，短期波动不容易变成长期问题。"},
    "fatigued_support": {"label": "疲惫互助", "description": "大家都累了，但仍在互相兜底；继续透支会打破这种平衡。"},
    "tense": {"label": "气氛紧绷", "description": "压力和摩擦开始影响判断，同样的风险会付出更高的协作代价。"},
}


def derive_team_climate(state: Dict) -> str:
    company = state["company"]
    npcs = list(state.get("npc_states", {}).values())
    if not npcs:
        return "forming"
    average_energy = sum(float(npc.get("energy", 0)) for npc in npcs) / len(npcs)
    average_stress = sum(float(npc.get("stress", 0)) for npc in npcs) / len(npcs)
    average_workload = sum(float(npc.get("workload", 0)) for npc in npcs) / len(npcs)
    conflicts = sum(float(relation.get("conflict", 0)) for relation in state.get("relationships", {}).values())
    morale = float(company.get("team_morale", 0))
    if average_stress >= 68 or morale < 38 or conflicts >= 35:
        return "tense"
    if average_energy <= 48 and morale >= 42:
        return "fatigued_support"
    if morale >= 78 and average_stress <= 32 and conflicts <= 12:
        return "cohesive"
    if int(state.get("day", 1)) == 1 and not state.get("tasks"):
        return "forming"
    if average_workload <= 32 and morale >= 62:
        return "steady"
    return "steady"


def public_team_climate(climate_id: str) -> Dict:
    text = CLIMATE_TEXT.get(climate_id, CLIMATE_TEXT["forming"])
    return {"id": climate_id, **text}


def action_climate_effects(action_id: str, climate_id: str) -> Dict:
    if climate_id == "tense" and action_id in {"pair_on_blocker", "short_retro"}:
        return {"effects": {"team_morale": -1}, "npc_effects": {"stress": 1}}
    if climate_id == "fatigued_support" and action_id in {"leave_on_time", "close_for_rest"}:
        return {"effects": {"team_morale": 1}, "npc_effects": {"energy": 3, "stress": -1}}
    return {"effects": {}, "npc_effects": {}}


def unattended_risk_effects(climate_id: str) -> Dict:
    if climate_id == "tense":
        return {"effects": {"team_morale": -2}, "npc_effects": {"stress": 3}}
    if climate_id == "fatigued_support":
        return {"effects": {"team_morale": -1}, "npc_effects": {"stress": 1}}
    return {"effects": {}, "npc_effects": {}}
