from runtime_settings import RuntimeSettingsStore


def test_settings_persist_and_validate(tmp_path):
    store = RuntimeSettingsStore(tmp_path / "settings.db")
    assert store.get("player")["thinking_enabled"] is False
    updated = store.update("player", {"thinking_enabled": True, "max_tokens": 512})
    assert updated["thinking_enabled"] is True
    assert RuntimeSettingsStore(tmp_path / "settings.db").get("player")["max_tokens"] == 512

    try:
        store.update("player", {"max_tokens": 200})
    except ValueError:
        pass
    else:
        raise AssertionError("unsupported max token option should fail")
