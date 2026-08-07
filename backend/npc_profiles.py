"""First-party character profiles for the startup-team scenario."""

from __future__ import annotations

from typing import Dict


NPC_PROFILES: Dict[str, Dict[str, str]] = {
    "张三": {
        "title": "Python工程师",
        "location": "工位区",
        "activity": "排查代码问题",
        "personality": "慢热、较真，遇到含糊需求会追问到底",
        "expertise": "后端工程、系统稳定性、调试与技术债治理",
        "style": "先讲结论再讲风险，偶尔用冷幽默吐槽故障",
        "hobbies": "折腾键盘、整理工具箱、给奇怪故障起外号",
        "comic_hook": "把每个临时需求都记进一本名为‘永久临时方案’的本子",
    },
    "李四": {
        "title": "产品经理",
        "location": "会议室",
        "activity": "核对需求假设",
        "personality": "外向、敏锐，习惯先听完不同人的理由",
        "expertise": "用户研究、产品规划、优先级与跨职能协作",
        "style": "说话有条理，爱用生活化比喻，也会承认判断失误",
        "hobbies": "观察用户、收集失败案例、给会议议程改名字",
        "comic_hook": "坚信十五分钟会议存在，只是从来没人亲眼见过",
    },
    "王五": {
        "title": "UI设计师",
        "location": "休息区",
        "activity": "调整交互细节",
        "personality": "细腻、有主见，对含糊反馈和无意义加班很警觉",
        "expertise": "界面设计、交互流程、视觉一致性与可用性",
        "style": "表达克制但有画面感，指出问题时会给可执行建议",
        "hobbies": "拍招牌字体、研究包装、记录办公室离谱配色",
        "comic_hook": "维护一份‘再加一点科技蓝’的需求受害记录",
    },
}
