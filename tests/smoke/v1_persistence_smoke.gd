extends SceneTree

const SAVE_PATH := "user://echo_town_v1_persistence_test.json"
const FarmSaveStoreClass := preload("res://infrastructure/persistence/farm_save_store.gd")
const WorldSessionClass := preload("res://application/world_session.gd")
const V1ContentClass := preload("res://content/world/v1_content.gd")

func _init() -> void:
	_cleanup()
	var store := FarmSaveStoreClass.new()
	var farm := _new_farm()
	var world := WorldSessionClass.new()
	_complete_slice(farm, world)
	_assert(store.save(farm, SAVE_PATH, world).get("ok", false), "v3 combined save succeeds")
	var restored_farm := _new_farm()
	var restored_world := WorldSessionClass.new()
	var load_result := store.load_into(restored_farm, SAVE_PATH, restored_world)
	_assert(load_result.get("ok", false), "v3 combined save loads")
	_assert(restored_farm.export_state() == farm.export_state(), "v3 preserves farm state")
	_assert(restored_world.export_state() == world.export_state(), "v3 preserves world progression")

	var v2_path := SAVE_PATH + ".v2"
	var v2_file := FileAccess.open(v2_path, FileAccess.WRITE)
	_assert(v2_file != null, "test can create a v2 save")
	v2_file.store_string(JSON.stringify({"version": 2, "farm": farm.export_state()}))
	v2_file.close()
	var migrated_farm := _new_farm()
	var migrated_world := WorldSessionClass.new()
	var migration_result := store.load_into(migrated_farm, v2_path, migrated_world)
	_assert(migration_result.get("ok", false), "v2 save migrates to v3")
	_assert(migration_result.get("migrated_from", 0) == 2, "v2 migration reports its source")
	_assert(migrated_world.active_request == WorldSessionClass.REQUEST_MEET_AHO, "v2 migration uses a valid initial world")

	var invalid_path := SAVE_PATH + ".invalid_world"
	var invalid_payload := {"version": 3, "farm": farm.export_state(), "world": world.export_state()}
	invalid_payload["world"]["repaired_locations"] = [WorldSessionClass.REPAIR_WETLAND]
	var invalid_file := FileAccess.open(invalid_path, FileAccess.WRITE)
	_assert(invalid_file != null, "test can create an invalid world save")
	invalid_file.store_string(JSON.stringify(invalid_payload))
	invalid_file.close()
	var unchanged_farm := restored_farm.export_state()
	var unchanged_world := restored_world.export_state()
	_assert(not store.load_into(restored_farm, invalid_path, restored_world).get("ok", false), "invalid world progression is rejected")
	_assert(restored_farm.export_state() == unchanged_farm, "invalid combined save does not mutate farm")
	_assert(restored_world.export_state() == unchanged_world, "invalid combined save does not mutate world")

	for node in [farm, world, restored_farm, restored_world, migrated_farm, migrated_world]:
		node.free()
	_cleanup()
	print("V1 persistence smoke passed")
	quit()

func _new_farm() -> FarmSession:
	var farm := FarmSession.new()
	farm.setup(M0Content.default_environments(), V1ContentClass.definitions())
	return farm

func _complete_slice(farm: FarmSession, world: Node) -> void:
	world.begin_aho_request()
	farm.place(Vector2i(8, 0), "mint")
	farm.end_day()
	world.sync_from_farm(farm)
	farm.repair_wind_chime()
	world.sync_from_farm(farm)
	world.begin_ximu_request()
	farm.place(Vector2i(1, 7), "moss")
	farm.place(Vector2i(2, 7), "reed")
	farm.place(Vector2i(3, 7), "sedge")
	world.repair_wetland(farm)
	world.complete_v1()

func _cleanup() -> void:
	for suffix in ["", ".tmp", ".bak", ".v2", ".v2.tmp", ".v2.bak", ".invalid_world", ".invalid_world.tmp", ".invalid_world.bak"]:
		var path := ProjectSettings.globalize_path(SAVE_PATH + suffix)
		if FileAccess.file_exists(path):
			DirAccess.remove_absolute(path)

func _assert(condition: bool, message: String) -> void:
	if not condition:
		_cleanup()
		push_error(message)
		quit(1)
