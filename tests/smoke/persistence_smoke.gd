extends SceneTree

const SAVE_PATH := "user://echo_town_m0_persistence_test.json"
const FarmSaveStoreClass := preload("res://infrastructure/persistence/farm_save_store.gd")

func _init() -> void:
	_cleanup()
	var environments := M0Content.default_environments()
	var definitions := M0Content.definitions()
	var store := FarmSaveStoreClass.new()

	var first := FarmSession.new()
	first.setup(environments, definitions)
	first.place(Vector2i(1, 1), "sunflower")
	first.place(Vector2i(2, 1), "clover")
	first.place(Vector2i(8, 0), "mint")
	first.end_day()
	_assert(first.resident_request_is_completed, "resident request is complete before save")
	_assert(first.repair_wind_chime(), "wind chime is repaired before save")
	_assert(first.place_decoration(Vector2i(9, 0)), "decoration is placed before save")
	var first_state := first.export_state()
	_assert(store.save(first, SAVE_PATH).get("ok", false), "first save succeeds")

	first.place(Vector2i(1, 2), "mint")
	first.end_day()
	_assert(store.save(first, SAVE_PATH).get("ok", false), "second save creates a backup")

	var restored := FarmSession.new()
	restored.setup(environments, definitions)
	var load_result := store.load_into(restored, SAVE_PATH)
	_assert(load_result.get("ok", false), "primary save loads")
	_assert(load_result.get("source", "") == "primary", "primary save is preferred")
	_assert(restored.export_state() == first.export_state(), "save round trip preserves farm state")

	var primary := FileAccess.open(SAVE_PATH, FileAccess.WRITE)
	_assert(primary != null, "test can corrupt primary save")
	primary.store_string("{broken")
	primary.close()
	var recovered := FarmSession.new()
	recovered.setup(environments, definitions)
	var recovery_result := store.load_into(recovered, SAVE_PATH)
	_assert(recovery_result.get("ok", false), "backup recovery succeeds")
	_assert(recovery_result.get("source", "") == "backup", "corrupt primary falls back to backup")
	_assert(recovered.export_state() == first_state, "backup contains previous valid state")
	recovered.place(Vector2i(3, 1), "lavender")
	_assert(store.save(recovered, SAVE_PATH).get("ok", false), "saving after recovery repairs the primary")
	var repaired := FarmSession.new()
	repaired.setup(environments, definitions)
	var repaired_result := store.load_into(repaired, SAVE_PATH)
	_assert(repaired_result.get("ok", false), "repaired primary loads")
	_assert(repaired_result.get("source", "") == "primary", "recovery save restores the primary path")
	_assert(repaired.export_state() == recovered.export_state(), "repaired primary preserves recovered changes")

	var invalid_path := SAVE_PATH + ".invalid"
	var invalid := FileAccess.open(invalid_path, FileAccess.WRITE)
	_assert(invalid != null, "test can create invalid save")
	invalid.store_string("[]")
	invalid.close()
	var unchanged := recovered.export_state()
	var invalid_result := store.load_into(recovered, invalid_path)
	_assert(not invalid_result.get("ok", false), "invalid save is rejected")
	_assert(recovered.export_state() == unchanged, "invalid save does not mutate the session")

	var legacy_path := SAVE_PATH + ".legacy"
	var legacy_farm := first_state.duplicate(true)
	legacy_farm.erase("resident_request_completed")
	legacy_farm.erase("wind_chime_repaired")
	legacy_farm.erase("decoration_cell")
	var legacy := FileAccess.open(legacy_path, FileAccess.WRITE)
	_assert(legacy != null, "test can create a v1 save")
	legacy.store_string(JSON.stringify({"version": 1, "farm": legacy_farm}))
	legacy.close()
	var migrated := FarmSession.new()
	migrated.setup(environments, definitions)
	var migration_result := store.load_into(migrated, legacy_path)
	_assert(migration_result.get("ok", false), "v1 save migrates into the current session")
	_assert(migration_result.get("migrated_from", 0) == 1, "v1 migration reports its source version")
	_assert(not migrated.resident_request_is_completed, "v1 migration defaults resident request state")
	_assert(not migrated.wind_chime_is_repaired, "v1 migration defaults wind chime state")
	_assert(not migrated.has_decoration(), "v1 migration defaults decoration state")
	var expected_migrated_state := legacy_farm.duplicate(true)
	expected_migrated_state["resident_request_completed"] = false
	expected_migrated_state["wind_chime_repaired"] = false
	expected_migrated_state["decoration_cell"] = null
	_assert(migrated.export_state() == expected_migrated_state, "v1 migration preserves legacy farm data")

	var future_path := SAVE_PATH + ".future"
	var future := FileAccess.open(future_path, FileAccess.WRITE)
	_assert(future != null, "test can create a future-version save")
	future.store_string(JSON.stringify({"version": 999, "farm": first.export_state()}))
	future.close()
	_assert(not store.load_into(migrated, future_path).get("ok", false), "unknown future save version is rejected")

	var malformed_version_path := SAVE_PATH + ".badversion"
	var malformed_version := FileAccess.open(malformed_version_path, FileAccess.WRITE)
	_assert(malformed_version != null, "test can create a malformed-version save")
	malformed_version.store_string(JSON.stringify({"version": 1.5, "farm": first.export_state()}))
	malformed_version.close()
	_assert(not store.load_into(migrated, malformed_version_path).get("ok", false), "fractional save version is rejected")

	first.free()
	restored.free()
	recovered.free()
	repaired.free()
	migrated.free()
	_cleanup()
	print("M0 persistence smoke passed")
	quit()

func _cleanup() -> void:
	for suffix in ["", ".tmp", ".bak", ".invalid", ".invalid.bak", ".legacy", ".legacy.bak", ".future", ".future.bak", ".badversion", ".badversion.bak"]:
		var path := ProjectSettings.globalize_path(SAVE_PATH + suffix)
		if FileAccess.file_exists(path):
			DirAccess.remove_absolute(path)

func _assert(condition: bool, message: String) -> void:
	if not condition:
		_cleanup()
		assert(condition, message)
