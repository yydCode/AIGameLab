"""Deterministic capacity and role rules for changing a task owner."""

from __future__ import annotations

from typing import Dict, List


TRANSFERABLE_OWNERS = {
    "engineering-commitment": (),
    "product-commitment": ("王五",),
    "design-commitment": ("李四",),
}


def available_reassignment_owners(task: Dict, npc_states: Dict) -> List[str]:
    candidates = TRANSFERABLE_OWNERS.get(str(task.get("kind", "")), ())
    return [
        name for name in candidates
        if name != task.get("owner")
        and name in npc_states
        and int(npc_states[name].get("energy", 0)) >= 35
        and int(npc_states[name].get("stress", 100)) <= 65
        and int(npc_states[name].get("workload", 100)) <= 55
    ]
