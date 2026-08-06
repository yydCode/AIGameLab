"""Conservative rule-first interpretation of gameplay dialogue."""

from __future__ import annotations

from typing import Dict


RESEARCH_WORDS = ("用户调研", "用户访谈", "先调研", "先验证", "验证需求", "用户研究")
FAST_WORDS = ("快速上线", "尽快上线", "先上线", "赶紧上线", "快速发布", "先做出来")
REJECTION_WORDS = ("不同意", "不赞成", "不能这样", "不行", "风险太大", "先别", "拒绝")
POLICY_CUES = ("以后", "规定", "制度", "流程", "必须", "每次", "每天")
ASSIGNMENT_CUES = ("请你", "你负责", "帮我", "麻烦你", "你来", "能不能")

POLICY_TEMPLATES = {
    "quality_gate": {
        "id": "quality_gate",
        "name": "上线前质量审查",
        "description": "所有产品版本上线前必须进行技术质量审查。",
        "effects": {"technical_debt": -2, "project_progress": -1},
    },
    "user_validation": {
        "id": "user_validation",
        "name": "用户验证优先",
        "description": "重要产品决策必须先获得真实用户反馈。",
        "effects": {"direction_confidence": 1, "cash": -300},
    },
    "sustainable_pace": {
        "id": "sustainable_pace",
        "name": "可持续工作节奏",
        "description": "团队不以长期加班换取项目进度。",
        "effects": {"team_morale": 2, "project_progress": -1},
    },
    "daily_sync": {
        "id": "daily_sync",
        "name": "每日同步",
        "description": "团队每天同步一次进展、阻塞和下一步计划。",
        "effects": {"team_morale": 1, "project_progress": 1},
    },
}


def interpret_strategy_dialogue(
    npc_name: str, player_message: str, npc_response: str
) -> Dict | None:
    """Recognize the first vertical slice without allowing arbitrary state edits."""
    if npc_name != "李四":
        return None
    normalized = player_message.replace(" ", "")
    strategy = None
    if any(word in normalized for word in RESEARCH_WORDS):
        strategy = "research_first"
    elif any(word in normalized for word in FAST_WORDS):
        strategy = "fast_launch"
    if not strategy:
        return None
    rejected = any(word in npc_response for word in REJECTION_WORDS)
    return {
        "strategy": strategy,
        "accepted": not rejected,
        "player_message": player_message,
        "npc_response": npc_response,
    }


def interpret_policy_dialogue(
    npc_name: str, player_message: str, npc_response: str
) -> Dict | None:
    normalized = player_message.replace(" ", "")
    if not any(cue in normalized for cue in POLICY_CUES):
        return None
    policy_id = None
    if any(word in normalized for word in ("代码审查", "质量审查", "上线审查", "评审代码")):
        policy_id = "quality_gate"
    elif any(word in normalized for word in ("用户验证", "用户调研", "用户访谈", "真实用户")):
        policy_id = "user_validation"
    elif any(word in normalized for word in ("不加班", "少加班", "可持续", "休息")):
        policy_id = "sustainable_pace"
    elif any(word in normalized for word in ("每天同步", "每日同步", "每日站会", "每天站会")):
        policy_id = "daily_sync"
    if not policy_id:
        return None
    return {
        "policy": dict(POLICY_TEMPLATES[policy_id]),
        "sponsor": npc_name,
        "accepted": not any(word in npc_response for word in REJECTION_WORDS),
    }


def interpret_task_commitment(
    npc_name: str, player_message: str, npc_response: str
) -> Dict | None:
    normalized = player_message.replace(" ", "")
    if not any(cue in normalized for cue in ASSIGNMENT_CUES):
        return None
    if any(word in npc_response for word in REJECTION_WORDS):
        return {"accepted": False, "owner": npc_name}

    template = None
    if npc_name == "张三" and any(word in normalized for word in ("开发", "代码", "bug", "优化", "接口")):
        template = {
            "kind": "engineering-commitment", "title": "处理工程开发事项",
            "duration_days": 2,
            "effects": {"project_progress": 8, "technical_debt": -2},
        }
    elif npc_name == "王五" and any(word in normalized for word in ("设计", "界面", "交互", "原型", "视觉")):
        template = {
            "kind": "design-commitment", "title": "完成产品设计事项",
            "duration_days": 2,
            "effects": {"project_progress": 6, "direction_confidence": 2},
        }
    elif npc_name == "李四" and any(word in normalized for word in ("需求", "调研", "用户", "方案", "规划")):
        template = {
            "kind": "product-commitment", "title": "完成产品需求事项",
            "duration_days": 2,
            "effects": {"direction_confidence": 8, "cash": -2000},
        }
    if not template:
        return None
    return {"accepted": True, "owner": npc_name, **template}
