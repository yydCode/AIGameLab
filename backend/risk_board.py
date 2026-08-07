"""Author-authored, deterministic short-term dilemmas for each office period."""

from __future__ import annotations

import copy
from typing import Dict, List


# Presentation and outcomes deliberately live together here, but only the presentation fields
# are exposed to clients. The reducer remains the sole authority for applying outcomes.
RISK_TEMPLATES: Dict[str, List[Dict]] = {
    "morning": [
        {
            "id": "zhang_patch_map", "npc_name": "张三", "severity": "high",
            "title": "临时补丁开始长根", "description": "张三发现昨天的临时方案正在把维护成本藏进每一个新功能里。",
            "actions": [{"id": "pair_review", "label": "一起排雷", "cost": 1,
                         "summary": "你和张三砍掉一段危险捷径，进度慢了一点，但问题没有继续扩散。",
                         "effects": {"technical_debt": -4, "project_progress": -1},
                         "npc_effects": {"stress": -5, "energy": -2},
                         "relationship_effects": {"trust": 2, "respect": 2}}],
            "unattended": {"summary": "张三先把补丁记进维护清单：它还没爆炸，但下一次修改会更难。",
                            "effects": {"technical_debt": 4}, "npc_effects": {"stress": 4},
                            "relationship_effects": {"conflict": 1}},
        },
        {
            "id": "li_feedback_noise", "npc_name": "李四", "severity": "medium",
            "title": "三份访谈，四个结论", "description": "李四拿着互相矛盾的用户反馈，白板上的箭头已经开始互相指责。",
            "actions": [{"id": "sort_evidence", "label": "一起核对证据", "cost": 1,
                         "summary": "你和李四把好听的话和真实证据分开，方向终于没再原地打转。",
                         "effects": {"direction_confidence": 5}, "npc_effects": {"stress": -4},
                         "relationship_effects": {"trust": 2, "respect": 1}}],
            "unattended": {"summary": "李四先按最响亮的反馈写了结论，方向暂时更热闹，也更模糊。",
                            "effects": {"direction_confidence": -4}, "npc_effects": {"stress": 3},
                            "relationship_effects": {"conflict": 1}},
        },
        {
            "id": "wang_flow_label", "npc_name": "王五", "severity": "medium",
            "title": "图标看起来很懂，其实谁也不懂", "description": "王五把三个会误导用户的图标贴满白板，给它们统一命名为“自信的错误”。",
            "actions": [{"id": "walkthrough", "label": "陪用户走一遍", "cost": 1,
                         "summary": "你和王五走了一遍关键流程，产品少了一点花哨，多了一点清楚。",
                         "effects": {"retention": 4, "project_progress": -1},
                         "npc_effects": {"stress": -3}, "relationship_effects": {"trust": 2}}],
            "unattended": {"summary": "王五把问题先标记为“以后优化”，核心流程的误解继续留在原型里。",
                            "effects": {"retention": -3}, "npc_effects": {"stress": 3},
                            "relationship_effects": {"conflict": 1}},
        },
    ],
    "afternoon": [
        {
            "id": "zhang_integration_gap", "npc_name": "张三", "severity": "high",
            "title": "接口在礼貌地互相沉默", "description": "张三发现两个模块都说自己没问题，却谁也没把话说到对方能听懂。",
            "actions": [{"id": "trace_request", "label": "一起追一次请求", "cost": 1,
                         "summary": "你和张三追完一条请求链，下午少了一点速度，之后少了一次事故。",
                         "effects": {"technical_debt": -3}, "npc_effects": {"stress": -4, "energy": -2},
                         "relationship_effects": {"respect": 2}}],
            "unattended": {"summary": "张三先绕过了接口问题，功能继续向前，边缘处多了一条看不见的裂缝。",
                            "effects": {"technical_debt": 3, "project_progress": 1}, "npc_effects": {"stress": 3},
                            "relationship_effects": {"conflict": 1}},
        },
        {
            "id": "li_priority_drift", "npc_name": "李四", "severity": "medium",
            "title": "需求列表学会了自己繁殖", "description": "李四发现上午的三个优先级，下午已经变成六个“绝对不能少”。",
            "actions": [{"id": "cut_scope", "label": "一起砍范围", "cost": 1,
                         "summary": "你和李四删掉几个“顺手加上”的需求，团队终于知道今天到底要完成什么。",
                         "effects": {"project_progress": 3, "direction_confidence": 2},
                         "npc_effects": {"stress": -3}, "relationship_effects": {"trust": 2}}],
            "unattended": {"summary": "李四先把所有需求都保留，大家都很忙，但没有人能解释今天的完成标准。",
                            "effects": {"project_progress": -2, "direction_confidence": -2}, "npc_effects": {"stress": 4},
                            "relationship_effects": {"conflict": 1}},
        },
        {
            "id": "wang_prototype_confusion", "npc_name": "王五", "severity": "medium",
            "title": "原型正在向用户眨眼，但不是友好的那种", "description": "王五收到试玩录屏：用户连续点了四次同一个错误入口。",
            "actions": [{"id": "clarify_path", "label": "优先改清入口", "cost": 1,
                         "summary": "你和王五先改清了入口，原型看起来朴素了些，用户少迷路了一次。",
                         "effects": {"retention": 3}, "npc_effects": {"stress": -3},
                         "relationship_effects": {"respect": 2}}],
            "unattended": {"summary": "王五截下录屏准备晚点再改，误解继续被当成用户“不够熟悉”。",
                            "effects": {"retention": -3}, "npc_effects": {"stress": 3},
                            "relationship_effects": {"conflict": 1}},
        },
    ],
    "evening": [
        {
            "id": "zhang_release_shortcut", "npc_name": "张三", "severity": "high",
            "title": "上线按钮正在发光，也在威胁人", "description": "张三说现在能上线，但那枚按钮后面还跟着两项没有测试的风险。",
            "actions": [{"id": "reduce_release", "label": "缩小这次发布", "cost": 1,
                         "summary": "你和张三收回了最危险的部分，发布小了一点，承诺更站得住。",
                         "effects": {"technical_debt": -3, "reputation": 1}, "npc_effects": {"stress": -4},
                         "relationship_effects": {"trust": 2, "respect": 2}}],
            "unattended": {"summary": "张三把风险写进发布说明，今晚的速度保住了，维护压力也一起带走了。",
                            "effects": {"technical_debt": 4, "project_progress": 2}, "npc_effects": {"stress": 5},
                            "relationship_effects": {"conflict": 2}},
        },
        {
            "id": "li_customer_promise", "npc_name": "李四", "severity": "medium",
            "title": "客户想要的“就一点点”", "description": "李四收到一条消息：客户说只加一个小功能，附件有十七页。",
            "actions": [{"id": "reset_expectation", "label": "一起重谈预期", "cost": 1,
                         "summary": "你和李四重谈了交付边界，客户没有立刻鼓掌，但团队终于能呼吸。",
                         "effects": {"direction_confidence": 3, "team_morale": 2}, "npc_effects": {"stress": -4},
                         "relationship_effects": {"trust": 2}}],
            "unattended": {"summary": "李四先答应了“尽量做”，团队多了一份没有边界的期待。",
                            "effects": {"team_morale": -3, "direction_confidence": -2}, "npc_effects": {"stress": 4},
                            "relationship_effects": {"conflict": 1}},
        },
        {
            "id": "wang_review_gap", "npc_name": "王五", "severity": "medium",
            "title": "评审会缺了最会问为什么的人", "description": "王五发现关键流程准备直接通过，却没有人替第一次使用它的用户发言。",
            "actions": [{"id": "hold_review", "label": "补一轮体验评审", "cost": 1,
                         "summary": "你参加了体验评审，会议延长了一会儿，之后少了很多“原来是这个意思”。",
                         "effects": {"retention": 4, "project_progress": -1}, "npc_effects": {"stress": -3},
                         "relationship_effects": {"respect": 2}}],
            "unattended": {"summary": "王五把疑问留在评审记录里，流程通过了，用户视角没有。",
                            "effects": {"retention": -3}, "npc_effects": {"stress": 3},
                            "relationship_effects": {"conflict": 1}},
        },
    ],
    "night": [
        {
            "id": "zhang_demo_alert", "npc_name": "张三", "severity": "high",
            "title": "演示环境发出了很有礼貌的报警声", "description": "张三盯着深夜报警日志：它暂时不影响所有人，只影响明天最重要的演示。",
            "actions": [{"id": "stabilize_demo", "label": "一起稳住演示", "cost": 1,
                         "summary": "你和张三稳住了演示环境。今晚少睡一点，明天少一次当众冒冷汗。",
                         "effects": {"technical_debt": -2, "reputation": 2}, "npc_effects": {"energy": -6, "stress": -2},
                         "relationship_effects": {"trust": 2, "respect": 2}}],
            "unattended": {"summary": "张三设置了临时重试，报警暂时安静下来，明天的演示仍带着不确定性。",
                            "effects": {"technical_debt": 3, "reputation": -2}, "npc_effects": {"stress": 5},
                            "relationship_effects": {"conflict": 2}},
        },
        {
            "id": "li_late_feedback", "npc_name": "李四", "severity": "medium",
            "title": "用户在深夜说了句“我没看懂”", "description": "李四想现在就改方向，又担心把疲劳当成紧急。",
            "actions": [{"id": "log_for_morning", "label": "先定明早验证", "cost": 1,
                         "summary": "你和李四记下假设，约定明早验证；没有假装答案会在深夜自动变清楚。",
                         "effects": {"direction_confidence": 2, "team_morale": 1}, "npc_effects": {"stress": -3},
                         "relationship_effects": {"trust": 2}}],
            "unattended": {"summary": "李四带着这句反馈继续猜测，明早需要花更多时间重新对齐。",
                            "effects": {"direction_confidence": -3}, "npc_effects": {"stress": 4},
                            "relationship_effects": {"conflict": 1}},
        },
        {
            "id": "wang_error_copy", "npc_name": "王五", "severity": "medium",
            "title": "错误提示很诚实，但完全不帮忙", "description": "王五把报错文案念了一遍，办公室里没有一个人敢承认自己听懂了。",
            "actions": [{"id": "rewrite_error", "label": "改成用户能懂的话", "cost": 1,
                         "summary": "你和王五改清了报错提示。它没有解决故障，但用户终于知道下一步能做什么。",
                         "effects": {"retention": 3}, "npc_effects": {"energy": -3, "stress": -2},
                         "relationship_effects": {"respect": 2}}],
            "unattended": {"summary": "王五把文案留到明天，用户依旧只能和一串错误代码面面相觑。",
                            "effects": {"retention": -2}, "npc_effects": {"stress": 3},
                            "relationship_effects": {"conflict": 1}},
        },
    ],
}


def build_risk_board(day: int, time_slot: str) -> List[Dict]:
    """Build one immutable-looking board instance from authored templates."""
    templates = RISK_TEMPLATES.get(time_slot, RISK_TEMPLATES["morning"])
    risks: List[Dict] = []
    for template in templates:
        risk = copy.deepcopy(template)
        risk["id"] = f"risk-{day}-{time_slot}-{template['id']}"
        risk["time_slot"] = time_slot
        risk["day"] = int(day)
        risk["status"] = "open"
        risk["source_event_id"] = None
        risks.append(risk)
    return risks


def public_risk_board(risks: List[Dict]) -> List[Dict]:
    """Return only information a player may know before choosing an action."""
    return [
        {
            "id": risk["id"],
            "npc_name": risk["npc_name"],
            "severity": risk["severity"],
            "title": risk["title"],
            "description": risk["description"],
            "time_slot": risk["time_slot"],
            "status": risk.get("status", "open"),
            "resolved_action": risk.get("resolved_action"),
            "actions": [
                {"id": action["id"], "label": action["label"], "cost": action["cost"]}
                for action in risk.get("actions", [])
            ],
        }
        for risk in risks
    ]
