"""Rule-bound world opportunities proposed by an optional language model."""

from __future__ import annotations

import copy
from typing import Dict


WORLD_OPPORTUNITY_TEMPLATES: Dict[str, Dict] = {
    "customer_signal": {
        "title_prefix": "用户信号",
        "choices": [
            {
                "id": "listen_closely",
                "label": "停下来核对这条信号",
                "effects": {"direction_confidence": 3, "project_progress": -1, "retention": 2},
                "npc_effects": {"energy": -2, "stress": -1},
                "relationship_effects": {"trust": 1, "respect": 1},
                "summary": "团队暂缓了一点速度，换来更可靠的用户判断。",
            },
            {
                "id": "keep_course",
                "label": "记录下来，先保持当前方向",
                "effects": {"project_progress": 2, "direction_confidence": -2, "retention": -1},
                "npc_effects": {"stress": 1},
                "relationship_effects": {"respect": 1},
                "summary": "团队保住了当前节奏，但这条信号留下了下一次复盘的追问。",
            },
        ],
    },
    "scope_pressure": {
        "title_prefix": "范围压力",
        "choices": [
            {
                "id": "reduce_scope",
                "label": "砍掉一部分，先把基础做稳",
                "effects": {"technical_debt": -3, "project_progress": -2, "team_morale": 1},
                "npc_effects": {"stress": -2},
                "relationship_effects": {"trust": 1, "respect": 1},
                "summary": "团队把一部分野心留在白板上，换回了可以继续维护的节奏。",
            },
            {
                "id": "push_schedule",
                "label": "先冲过去，之后再补救",
                "effects": {"project_progress": 3, "technical_debt": 3, "team_morale": -2},
                "npc_effects": {"energy": -3, "stress": 2},
                "relationship_effects": {"conflict": 1},
                "summary": "进度条动得很快，代价也被安静地写进了之后的日程。",
            },
        ],
    },
    "team_opening": {
        "title_prefix": "团队机会",
        "choices": [
            {
                "id": "make_room",
                "label": "留出时间一起把问题讲透",
                "effects": {"team_morale": 3, "project_progress": -1},
                "npc_effects": {"energy": -2, "stress": -2},
                "relationship_effects": {"trust": 2, "respect": 1},
                "summary": "会议没有制造奇迹，但团队少了一层互相猜测的隔板。",
            },
            {
                "id": "protect_focus",
                "label": "暂不展开，先守住手头交付",
                "effects": {"project_progress": 2, "team_morale": -1},
                "npc_effects": {"stress": 1},
                "relationship_effects": {"respect": 1},
                "summary": "交付没有停下，只是那段没有说完的话还留在办公室里。",
            },
        ],
    },
}


def build_world_opportunity(candidate: Dict, npc_name: str, state: Dict, source_event_id: int) -> Dict | None:
    """Accept model-authored presentation only after template and state validation."""
    if not isinstance(candidate, dict):
        return None
    template_id = candidate.get("template_id")
    template = WORLD_OPPORTUNITY_TEMPLATES.get(template_id)
    if not template or not _template_is_available(template_id, state):
        return None
    headline = _clean_text(candidate.get("headline"), 72)
    summary = _clean_text(candidate.get("summary"), 180)
    if not headline or not summary:
        return None
    return {
        "id": f"world-opportunity-{int(source_event_id)}",
        "template_id": template_id,
        "source_npc": npc_name,
        "source_event_id": int(source_event_id),
        "day": int(state["day"]),
        "status": "open",
        "title": f"{template['title_prefix']}：{headline}",
        "description": summary,
        "choices": copy.deepcopy(template["choices"]),
    }


def public_world_opportunities(opportunities: list[Dict]) -> list[Dict]:
    return [
        {
            "id": opportunity["id"],
            "template_id": opportunity["template_id"],
            "source_npc": opportunity["source_npc"],
            "day": opportunity["day"],
            "title": opportunity["title"],
            "description": opportunity["description"],
            "status": opportunity.get("status", "open"),
            "resolved_action": opportunity.get("resolved_action"),
            "choices": [
                {"id": choice["id"], "label": choice["label"]}
                for choice in opportunity.get("choices", [])
            ],
        }
        for opportunity in opportunities
    ]


def _template_is_available(template_id: str, state: Dict) -> bool:
    company = state.get("company", {})
    if template_id == "customer_signal":
        return int(company.get("retention", 0)) <= 75 or int(company.get("direction_confidence", 0)) <= 65
    if template_id == "scope_pressure":
        return int(company.get("technical_debt", 0)) >= 10
    if template_id == "team_opening":
        return int(company.get("team_morale", 0)) <= 70
    return False


def _clean_text(value: object, maximum: int) -> str:
    if not isinstance(value, str):
        return ""
    return " ".join(value.split())[:maximum]
