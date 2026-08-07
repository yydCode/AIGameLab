"""Authored, model-free story choices unlocked by public goal milestones."""

from __future__ import annotations

import copy
from typing import Dict


GOAL_OPPORTUNITY_TEMPLATES: Dict[tuple[str, str], Dict] = {
    ("张三", "stable_product"): {
        "title": "那张终于肯承认自己是技术债的便签",
        "description": "张三把它贴在显示器边上：现在修，会慢；不修，它会在最会挑时间的时候回来。",
        "choices": [
            {"id": "pay_down", "label": "留出时间把它还掉", "effects": {"technical_debt": -3, "project_progress": -2}, "npc_effects": {"stress": -3, "energy": -2}, "relationship_effects": {"trust": 2, "respect": 2}, "goal_progress": 5, "summary": "团队把一段不体面的捷径换回了可维护性，进度条很克制，代码库松了口气。"},
            {"id": "document", "label": "先写清风险再继续", "effects": {"project_progress": 2, "technical_debt": 1}, "npc_effects": {"stress": 1}, "relationship_effects": {"respect": 1}, "goal_progress": 2, "summary": "风险没有消失，但它不再假装自己不存在；发布计划多了一行诚实的小字。"},
        ],
    },
    ("张三", "control_debt"): {
        "title": "债务清单第一次拥有了自己的栏目",
        "description": "张三建议给每项遗留问题标上主人。白板看起来突然像一张很严肃的购物清单。",
        "choices": [
            {"id": "assign_owners", "label": "给每项债务指定负责人", "effects": {"technical_debt": -2, "team_morale": -1}, "npc_effects": {"stress": -1}, "relationship_effects": {"trust": 1, "respect": 2}, "goal_progress": 5, "summary": "责任被写了下来，大家少了一点轻松，多了一点终于能下手的确定感。"},
            {"id": "keep_visible", "label": "先公开列入发布说明", "effects": {"reputation": 1, "technical_debt": 1}, "npc_effects": {"stress": 1}, "relationship_effects": {"respect": 1}, "goal_progress": 2, "summary": "团队没有假装完美；问题还在，但外部期待终于有了边界。"},
        ],
    },
    ("李四", "validate_need"): {
        "title": "用户终于说了句不客气的真话",
        "description": "李四拿着访谈记录回来：这句话不适合放进融资演示，却很适合拿来做决定。",
        "choices": [
            {"id": "share_evidence", "label": "让团队一起看原始证据", "effects": {"direction_confidence": 4, "team_morale": 1}, "npc_effects": {"energy": -2, "stress": -2}, "relationship_effects": {"trust": 2, "respect": 1}, "goal_progress": 5, "summary": "录音和笔记被摆到桌上，最响亮的主张安静了一会儿，方向反而清楚了。"},
            {"id": "distill_signal", "label": "先压缩成一页结论", "effects": {"project_progress": 2, "direction_confidence": 1}, "npc_effects": {"stress": 1}, "relationship_effects": {"respect": 1}, "goal_progress": 2, "summary": "结论传播得更快，细节也少了一些；团队拿到了下一步，但留下了追问。"},
        ],
    },
    ("李四", "align_team"): {
        "title": "优先级终于只剩三条",
        "description": "李四盯着白板确认了两遍，仿佛担心需求会趁没人注意再长出一条分支。",
        "choices": [
            {"id": "publish_board", "label": "把取舍公开写在白板上", "effects": {"direction_confidence": 3, "team_morale": 1}, "npc_effects": {"stress": -2}, "relationship_effects": {"trust": 2}, "goal_progress": 5, "summary": "每个人都能看见今天不做什么，协作少了一点猜测，多了一点可讨论的边界。"},
            {"id": "move_quickly", "label": "不再开会，直接推进", "effects": {"project_progress": 3, "direction_confidence": -1}, "npc_effects": {"energy": -1}, "relationship_effects": {"respect": 1}, "goal_progress": 2, "summary": "团队立刻动了起来；速度很好，下一次分歧也会来得更快一些。"},
        ],
    },
    ("王五", "usable_experience"): {
        "title": "第一个顺着走完流程的人",
        "description": "王五看着录屏停在终点：用户没有夸界面，只是自然地完成了操作。这已经很难得。",
        "choices": [
            {"id": "test_again", "label": "再找一位真实用户走查", "effects": {"retention": 4, "project_progress": -1}, "npc_effects": {"energy": -2, "stress": -2}, "relationship_effects": {"trust": 2, "respect": 1}, "goal_progress": 5, "summary": "又一次走查没有制造烟花，但少了一处误解；体验被认真地多验证了一遍。"},
            {"id": "polish_demo", "label": "把这段体验收进演示稿", "effects": {"project_progress": 2, "retention": -1}, "npc_effects": {"stress": 1}, "relationship_effects": {"respect": 1}, "goal_progress": 2, "summary": "演示更顺了，真实用户的下一处卡顿则被留给了以后。"},
        ],
    },
    ("王五", "design_consistency"): {
        "title": "组件库终于有了共同的口音",
        "description": "王五把几个长得各有想法的按钮排在一起，沉默地等大家承认它们确实不太像一家人。",
        "choices": [
            {"id": "document_system", "label": "写下统一规则", "effects": {"retention": 2, "project_progress": -1}, "npc_effects": {"energy": -2, "stress": -2}, "relationship_effects": {"trust": 1, "respect": 2}, "goal_progress": 5, "summary": "规则被写进了文档，之后每个新界面都少了一次从头争论。"},
            {"id": "ship_patch", "label": "先把最显眼的不一致修掉", "effects": {"project_progress": 2, "retention": 1}, "npc_effects": {"energy": -1}, "relationship_effects": {"respect": 1}, "goal_progress": 2, "summary": "最显眼的棱角被磨平了；系统化的工作还在排队。"},
        ],
    },
}


def build_goal_opportunity(npc_name: str, goal: Dict, milestone_event_id: int) -> Dict | None:
    template = GOAL_OPPORTUNITY_TEMPLATES.get((npc_name, goal.get("id", "")))
    if not template:
        return None
    return {
        "id": f"goal-opportunity-{milestone_event_id}",
        "npc_name": npc_name,
        "goal_id": goal["id"],
        "goal_description": goal["description"],
        "milestone_event_id": int(milestone_event_id),
        "status": "open",
        **copy.deepcopy(template),
    }


def public_goal_opportunities(opportunities: list[Dict]) -> list[Dict]:
    return [
        {
            "id": opportunity["id"],
            "npc_name": opportunity["npc_name"],
            "goal_id": opportunity["goal_id"],
            "goal_description": opportunity["goal_description"],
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
