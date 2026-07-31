class_name FarmSaveStore
extends RefCounted

const CURRENT_VERSION := 3
const PREVIOUS_VERSION := 2
const LEGACY_VERSION := 1
const DEFAULT_PATH := "user://echo_town_save.json"
const WorldSessionClass := preload("res://application/world_session.gd")

func save(session: FarmSession, path: String = DEFAULT_PATH, world_session: Node = null) -> Dictionary:
	var payload := {
		"version": CURRENT_VERSION,
		"farm": session.export_state(),
		"world": (
			world_session.export_state()
			if world_session != null
			else WorldSessionClass.default_state_data()
		)
	}
	return _write_atomic(path, JSON.stringify(payload, "\t"))

func load_into(session: FarmSession, path: String = DEFAULT_PATH, world_session: Node = null) -> Dictionary:
	var loaded := load_data(path)
	if not loaded.get("ok", false):
		return loaded
	var farm_probe := FarmSession.new()
	farm_probe.setup(session.environments, session.definitions)
	var farm_validation := farm_probe.restore_state(loaded["data"]["farm"])
	farm_probe.free()
	if not farm_validation.get("ok", false):
		return farm_validation
	var world_probe := WorldSessionClass.new()
	var world_validation := world_probe.restore_state(loaded["data"]["world"])
	world_probe.free()
	if not world_validation.get("ok", false):
		return world_validation
	var restore_result := session.restore_state(loaded["data"]["farm"])
	if not restore_result.get("ok", false):
		return restore_result
	if world_session != null:
		var world_restore_result: Dictionary = world_session.restore_state(loaded["data"]["world"])
		if not world_restore_result.get("ok", false):
			return world_restore_result
	return {
		"ok": true,
		"source": loaded.get("source", "primary"),
		"migrated_from": loaded.get("migrated_from", 0)
	}

func load_data(path: String = DEFAULT_PATH) -> Dictionary:
	var absolute_path := ProjectSettings.globalize_path(path)
	var primary := _read_payload(absolute_path)
	if primary.get("ok", false):
		primary["source"] = "primary"
		return primary
	var backup := _read_payload(absolute_path + ".bak")
	if backup.get("ok", false):
		backup["source"] = "backup"
		return backup
	return {
		"ok": false,
		"error": "主存档不可用（%s），备份也不可用（%s）" % [
			primary.get("error", "未知错误"),
			backup.get("error", "未知错误")
		]
	}

func _write_atomic(path: String, content: String) -> Dictionary:
	var absolute_path := ProjectSettings.globalize_path(path)
	var temp_path := absolute_path + ".tmp"
	var backup_path := absolute_path + ".bak"
	var directory_error := DirAccess.make_dir_recursive_absolute(absolute_path.get_base_dir())
	if directory_error != OK and directory_error != ERR_ALREADY_EXISTS:
		return {"ok": false, "error": "无法创建存档目录（%d）" % directory_error}

	var file := FileAccess.open(temp_path, FileAccess.WRITE)
	if file == null:
		return {"ok": false, "error": "无法写入临时存档（%d）" % FileAccess.get_open_error()}
	file.store_string(content)
	file.flush()
	var write_error := file.get_error()
	file.close()
	if write_error != OK:
		DirAccess.remove_absolute(temp_path)
		return {"ok": false, "error": "临时存档写入失败（%d）" % write_error}

	var verification := _read_payload(temp_path)
	if not verification.get("ok", false):
		DirAccess.remove_absolute(temp_path)
		return {"ok": false, "error": "临时存档校验失败：%s" % verification.get("error", "未知错误")}

	if FileAccess.file_exists(absolute_path):
		var current_is_valid: bool = bool(_read_payload(absolute_path).get("ok", false))
		if current_is_valid:
			if FileAccess.file_exists(backup_path):
				var remove_error := DirAccess.remove_absolute(backup_path)
				if remove_error != OK:
					DirAccess.remove_absolute(temp_path)
					return {"ok": false, "error": "无法替换旧备份（%d）" % remove_error}
			var backup_error := DirAccess.rename_absolute(absolute_path, backup_path)
			if backup_error != OK:
				DirAccess.remove_absolute(temp_path)
				return {"ok": false, "error": "无法创建存档备份（%d）" % backup_error}
		else:
			var remove_corrupt_error := DirAccess.remove_absolute(absolute_path)
			if remove_corrupt_error != OK:
				DirAccess.remove_absolute(temp_path)
				return {"ok": false, "error": "无法移除损坏的主存档（%d）" % remove_corrupt_error}

	var replace_error := DirAccess.rename_absolute(temp_path, absolute_path)
	if replace_error != OK:
		if FileAccess.file_exists(backup_path):
			DirAccess.copy_absolute(backup_path, absolute_path)
		return {"ok": false, "error": "无法提交新存档（%d）" % replace_error}
	return {"ok": true}

func _read_payload(absolute_path: String) -> Dictionary:
	if not FileAccess.file_exists(absolute_path):
		return {"ok": false, "error": "文件不存在"}
	var file := FileAccess.open(absolute_path, FileAccess.READ)
	if file == null:
		return {"ok": false, "error": "文件无法读取（%d）" % FileAccess.get_open_error()}
	var content := file.get_as_text()
	file.close()
	var json := JSON.new()
	var parse_error := json.parse(content)
	if parse_error != OK:
		return {"ok": false, "error": "JSON 第 %d 行解析失败：%s" % [json.get_error_line(), json.get_error_message()]}
	var payload: Variant = json.data
	if not payload is Dictionary:
		return {"ok": false, "error": "存档根节点不是对象"}
	if not payload.get("farm", null) is Dictionary:
		return {"ok": false, "error": "缺少农场状态"}
	var migration_result := _migrate_payload(payload)
	if not migration_result.get("ok", false):
		return migration_result
	return {
		"ok": true,
		"data": migration_result["data"],
		"migrated_from": migration_result.get("migrated_from", 0)
	}

func _migrate_payload(payload: Dictionary) -> Dictionary:
	var version_value: Variant = payload.get("version", null)
	if not version_value is float and not version_value is int:
		return {"ok": false, "error": "存档版本字段无效"}
	var version := int(version_value)
	if float(version) != float(version_value):
		return {"ok": false, "error": "存档版本必须是整数"}
	if version not in [LEGACY_VERSION, PREVIOUS_VERSION, CURRENT_VERSION]:
		return {"ok": false, "error": "不支持的存档版本：%d" % version}

	var migrated := payload.duplicate(true)
	var migrated_from := 0
	if version == LEGACY_VERSION:
		migrated_from = LEGACY_VERSION
		var farm: Dictionary = migrated["farm"]
		farm["resident_request_completed"] = false
		farm["wind_chime_repaired"] = false
		farm["decoration_cell"] = null
		version = PREVIOUS_VERSION
	if version == PREVIOUS_VERSION:
		if migrated_from == 0:
			migrated_from = PREVIOUS_VERSION
		migrated["world"] = WorldSessionClass.default_state_data()
		version = CURRENT_VERSION
	if not migrated.get("world", null) is Dictionary:
		return {"ok": false, "error": "缺少世界状态"}
	migrated["version"] = CURRENT_VERSION
	return {
		"ok": true,
		"data": migrated,
		"migrated_from": migrated_from
	}
