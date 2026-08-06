from game_progress import GameProgressStore


def test_quest_flow_and_affinity_persist(tmp_path):
    store = GameProgressStore(tmp_path / "game.db")
    player = "test-player"
    for npc in ("张三", "李四", "王五"):
        state = store.record_chat(player, npc, "你好")
    assert state["quests"][0]["state"] == "completed"
    assert state["quests"][1]["state"] == "active"

    store.record_chat(player, "李四", "我们确认一下原型需求和功能方案")
    store.record_chat(player, "张三", "技术实现怎么安排？")
    state = store.record_chat(player, "王五", "请评审界面设计")
    assert state["quests"][1]["state"] == "completed"

    store.set_affinity("张三", 68, player)
    assert GameProgressStore(tmp_path / "game.db").get_affinity("张三", player) == 68
