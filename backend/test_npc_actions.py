from npc_actions import NPCActionStore


def test_dialogue_action_lifecycle(tmp_path):
    store = NPCActionStore(tmp_path / "actions.db")
    assert store.target_from_message("王五", "你去找张三吧") == "张三"
    action = store.create_go_to_npc("player", "王五", "张三")
    assert store.get_active("player")[0]["id"] == action["id"]
    assert store.complete(action["id"], "player")["status"] == "completed"
    assert store.get_active("player") == []


def test_collaboration_is_saved_and_reused(tmp_path):
    store = NPCActionStore(tmp_path / "actions.db")
    action = store.create_go_to_npc("player", "王五", "张三")
    dialogue = [
        {"speaker": "王五", "text": "我想和你确认界面的实现边界。"},
        {"speaker": "张三", "text": "我会按组件接口给你一份约束清单。"},
    ]
    store.save_collaboration(action["id"], "player", dialogue)
    assert store.get_collaboration(action["id"], "player") == dialogue
