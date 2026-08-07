"""Deterministic relationship rules for player and NPC interactions."""

from __future__ import annotations

from typing import Dict, Iterable


DEFAULT_NPC_NAMES = ("张三", "李四", "王五")


class RelationshipManager:
    """Own the authoritative 0-100 affinity score without an LLM call."""

    def __init__(self, progress_store=None, npc_names: Iterable[str] = DEFAULT_NPC_NAMES):
        self.affinity_scores: Dict[str, Dict[str, float]] = {}
        self.progress_store = progress_store
        self.npc_names = tuple(npc_names)
        print("💖 好感度系统已初始化（确定性规则）")

    def get_affinity(self, npc_name: str, player_id: str = "player") -> float:
        if self.progress_store:
            return self.progress_store.get_affinity(npc_name, player_id)
        npc_scores = self.affinity_scores.setdefault(npc_name, {})
        return npc_scores.setdefault(player_id, 50.0)

    def set_affinity(
        self, npc_name: str, affinity: float, player_id: str = "player"
    ) -> None:
        affinity = max(0.0, min(100.0, float(affinity)))
        if self.progress_store:
            self.progress_store.set_affinity(npc_name, affinity, player_id)
            return
        self.affinity_scores.setdefault(npc_name, {})[player_id] = affinity

    def analyze_and_update_affinity(
        self,
        npc_name: str,
        player_message: str,
        npc_response: str,
        player_id: str = "player",
    ) -> Dict:
        """Apply transparent keyword rules; NPC prose cannot write the score."""
        del npc_response
        text = player_message.lower()
        rules = (
            (-12, "恶意攻击", "negative", ("去死", "垃圾", "废物", "蠢", "傻逼", "滚", "fuck")),
            (-6, "负面批评", "negative", ("讨厌", "太差", "很差", "烂", "无聊", "糟糕", "恶心")),
            (6, "感谢赞美", "positive", ("谢谢", "感谢", "厉害", "真棒", "优秀", "喜欢你", "佩服", "请教", "教教")),
            (2, "友好问候", "positive", ("你好", "嗨", "早上好", "晚上好", "很高兴", "哈哈")),
        )

        change_amount = 0
        reason = "普通交流"
        sentiment = "neutral"
        for amount, rule_reason, rule_sentiment, keywords in rules:
            if any(keyword in text for keyword in keywords):
                change_amount = amount
                reason = rule_reason
                sentiment = rule_sentiment
                break

        current = self.get_affinity(npc_name, player_id)
        if change_amount == 0:
            return {
                "changed": False,
                "affinity": current,
                "reason": reason,
                "sentiment": sentiment,
            }

        updated = max(0.0, min(100.0, current + change_amount))
        self.set_affinity(npc_name, updated, player_id)
        return {
            "changed": True,
            "old_affinity": current,
            "new_affinity": updated,
            "change_amount": change_amount,
            "reason": reason,
            "sentiment": sentiment,
            "old_level": self.get_affinity_level(current),
            "new_level": self.get_affinity_level(updated),
        }

    @staticmethod
    def get_affinity_level(affinity: float) -> str:
        if affinity >= 80:
            return "挚友"
        if affinity >= 60:
            return "亲密"
        if affinity >= 40:
            return "友好"
        if affinity >= 20:
            return "熟悉"
        return "陌生"

    @staticmethod
    def get_affinity_modifier(affinity: float) -> str:
        if affinity >= 80:
            return "像信任已久的同伴，愿意坦率讨论私人感受和工作分歧"
        if affinity >= 60:
            return "明显亲近，会主动关心近况，也愿意多解释几句"
        if affinity >= 40:
            return "友善而专业，正常交流，但不会无条件赞同"
        if affinity >= 20:
            return "礼貌但谨慎，回答简短，暂时不分享敏感想法"
        return "保持距离，只回应必要信息，并明确表达不信任"

    def get_all_affinities(self, player_id: str = "player") -> Dict[str, Dict]:
        result = {}
        for npc_name in self.npc_names:
            affinity = self.get_affinity(npc_name, player_id)
            result[npc_name] = {
                "affinity": affinity,
                "level": self.get_affinity_level(affinity),
                "modifier": self.get_affinity_modifier(affinity),
            }
        return result
