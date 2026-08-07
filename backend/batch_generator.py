"""Authored ambient NPC barks that do not spend model requests."""

from __future__ import annotations

from datetime import datetime
from typing import Dict, Optional


class NPCBatchGenerator:
    """Provide short ambient lines while active dialogue remains model-driven."""

    def __init__(self) -> None:
        self.ambient_dialogues = {
            "morning": {
                "张三": "编译器刚醒，脾气比我大，先从最小复现开始。",
                "李四": "今天只开必要的会，这句话我先写进会议纪要。",
                "王五": "先把核心流程理顺，科技蓝晚一点也不会逃跑。",
            },
            "noon": {
                "张三": "上午抓到一个故障，名字暂定为‘偶尔稳定’。",
                "李四": "用户的原话比十页猜测值钱，下午继续核对。",
                "王五": "午饭回来再看一眼，也许那个按钮会自己冷静。",
            },
            "afternoon": {
                "张三": "临时方案开始长根了，我去补一张技术债单。",
                "李四": "优先级都说自己最优先，得让证据来排队。",
                "王五": "这个流程少一步，用户就能少怀疑一次人生。",
            },
            "evening": {
                "张三": "先留好恢复点，深夜灵感通常自带隐藏费用。",
                "李四": "今天的结论够用了，剩下的焦虑明天再排期。",
                "王五": "保存、关灯、下班，审美也需要睡眠。",
            },
        }

    def generate_batch_dialogues(self, context: Optional[str] = None) -> Dict[str, str]:
        del context
        return self.get_ambient_dialogues()

    def get_ambient_dialogues(self) -> Dict[str, str]:
        hour = datetime.now().hour
        if 6 <= hour < 12:
            period = "morning"
        elif 12 <= hour < 14:
            period = "noon"
        elif 14 <= hour < 18:
            period = "afternoon"
        else:
            period = "evening"
        return dict(self.ambient_dialogues[period])

    # Compatibility for the current state manager; remove after its API migration.
    def _get_preset_dialogues(self) -> Dict[str, str]:
        return self.get_ambient_dialogues()


_batch_generator: NPCBatchGenerator | None = None


def get_batch_generator() -> NPCBatchGenerator:
    global _batch_generator
    if _batch_generator is None:
        _batch_generator = NPCBatchGenerator()
    return _batch_generator
