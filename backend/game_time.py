"""Shared in-game time definitions for simulation and presentation."""

from __future__ import annotations

from typing import Dict, Tuple


TIME_SLOTS: Tuple[str, ...] = ("morning", "afternoon", "evening", "night")
TIME_SLOT_DETAILS: Dict[str, Dict] = {
    "morning": {"label": "上午", "hour": 9, "is_dark": False},
    "afternoon": {"label": "下午", "hour": 14, "is_dark": False},
    "evening": {"label": "傍晚", "hour": 19, "is_dark": True},
    "night": {"label": "深夜", "hour": 23, "is_dark": True},
}

TIME_STORY_HINTS: Dict[str, str] = {
    "morning": "新一天刚开始，适合规划、分工和提出新的安排。",
    "afternoon": "工作进入集中阶段，进展、阻塞和协作问题更容易浮现。",
    "evening": "正常工作时间即将结束，是否继续加班应当成为真实的取舍。",
    "night": "现在已经很晚，疲劳、催促和继续工作的代价必须体现在态度与判断中。",
}


def normalize_time_slot(value: object) -> str:
    slot = str(value or "morning")
    return slot if slot in TIME_SLOT_DETAILS else "morning"


def next_time_slot(current: object) -> Tuple[str, bool]:
    slot = normalize_time_slot(current)
    index = TIME_SLOTS.index(slot)
    next_index = (index + 1) % len(TIME_SLOTS)
    return TIME_SLOTS[next_index], next_index == 0


def public_time_state(current: object) -> Dict:
    slot = normalize_time_slot(current)
    next_slot, crosses_day = next_time_slot(slot)
    return {
        "slot": slot,
        **TIME_SLOT_DETAILS[slot],
        "next_slot": next_slot,
        "next_label": TIME_SLOT_DETAILS[next_slot]["label"],
        "crosses_day": crosses_day,
    }
