"""Authored, rule-based actions that make each office time period play differently."""

from __future__ import annotations

import copy
from typing import Dict, List


def _team_effects(energy: int = 0, stress: int = 0) -> Dict:
    return {
        name: {key: value for key, value in {"energy": energy, "stress": stress}.items() if value}
        for name in ("张三", "李四", "王五")
    }


ACTION_TEMPLATES: Dict[str, List[Dict]] = {
    "morning": [
        {
            "id": "set_priorities",
            "label": "十分钟定优先级",
            "description": "把今天最重要的一件事说清楚，允许其他事情暂时排队。",
            "effects": {"direction_confidence": 3, "team_morale": 1},
            "npc_effects": _team_effects(stress=-1),
            "summary": "晨会没有演变成四十分钟的词语接龙，团队终于对今天的优先级达成一致。",
        },
        {
            "id": "clarify_commitments",
            "label": "把承诺写进白板",
            "description": "确认范围和期限，减少后来“我以为”的空间。",
            "effects": {"reputation": 1, "direction_confidence": 1, "project_progress": -1},
            "npc_effects": _team_effects(stress=-2),
            "summary": "白板上的箭头终于有了终点；代价是大家少做了一点立刻看得见的工作。",
        },
    ],
    "afternoon": [
        {
            "id": "protect_focus",
            "label": "保护一段专注时间",
            "description": "暂停不必要的打断，让团队推进最难的核心工作。",
            "effects": {"project_progress": 5, "team_morale": 1},
            "npc_effects": _team_effects(energy=-3, stress=1),
            "summary": "下午的消息提醒被暂时按住，最棘手的部分终于往前挪了一截。",
        },
        {
            "id": "pair_on_blocker",
            "label": "两人结对拆阻塞",
            "description": "用一段协作时间换取更稳的解决办法。",
            "effects": {"project_progress": 3, "technical_debt": -2, "team_morale": 2},
            "npc_effects": _team_effects(energy=-2),
            "summary": "两个人盯着同一个问题时，终于没人再把“重启一下”当作架构方案。",
        },
    ],
    "evening": [
        {
            "id": "short_retro",
            "label": "十五分钟复盘",
            "description": "把今天的卡点说出来，及时修正明天的协作方式。",
            "effects": {"team_morale": 3, "technical_debt": -1, "project_progress": -1},
            "npc_effects": _team_effects(stress=-3),
            "summary": "复盘只用了十五分钟，却少了好几句“为什么没人早点说”。",
        },
        {
            "id": "leave_on_time",
            "label": "准时关电脑",
            "description": "今晚不把恢复能力抵押给明天。",
            "effects": {"project_progress": -2, "team_morale": 2},
            "npc_effects": _team_effects(energy=6, stress=-4),
            "summary": "办公室按时熄灯。进度没有奇迹般暴涨，但明天还有能正常思考的人。",
        },
    ],
    "night": [
        {
            "id": "last_push",
            "label": "最后冲刺",
            "description": "趁夜里没人打扰，强行推进一个关键问题。",
            "effects": {"project_progress": 7, "technical_debt": 4, "team_morale": -2},
            "npc_effects": _team_effects(energy=-8, stress=8),
            "summary": "深夜的屏幕还亮着，进度向前冲了一段，明天的疲惫和维护压力也一起记在账上。",
        },
        {
            "id": "close_for_rest",
            "label": "关灯回家",
            "description": "放下最后一项未读消息，把恢复留给下一天。",
            "effects": {"project_progress": -1, "team_morale": 3},
            "npc_effects": _team_effects(energy=9, stress=-6),
            "summary": "没人把熬夜当成勋章。今晚没有多做多少，明天却多了一点余地。",
        },
    ],
}


def build_period_actions(day: int, time_slot: str) -> List[Dict]:
    return [
        {**copy.deepcopy(action), "id": f"period-{day}-{time_slot}-{action['id']}", "status": "open"}
        for action in ACTION_TEMPLATES[time_slot]
    ]


def public_period_actions(actions: List[Dict]) -> List[Dict]:
    return [
        {
            "id": action["id"],
            "label": action["label"],
            "description": action["description"],
            "status": action.get("status", "open"),
            "resolved_action": action.get("resolved_action"),
        }
        for action in actions
    ]
