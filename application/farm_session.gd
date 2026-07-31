class_name FarmSession
extends Node

signal state_changed(snapshot: Dictionary)
signal day_resolved(result: Dictionary)
signal notebook_changed(entries: Array[Dictionary])
signal resident_request_completed
signal wind_chime_repaired

const REST_CORNER := Rect2i(8, 0, 4, 4)
const WIND_CHIME_CELL := Vector2i(10, 1)
const INVALID_CELL := Vector2i(-1, -1)

var day := 1
var environments: Dictionary = {}
var definitions: Dictionary = {}
var placements: Dictionary = {}
var growth: Dictionary = {}
var discoveries: Array[Dictionary] = []
var resident_request_is_completed := false
var wind_chime_is_repaired := false
var decoration_cell := INVALID_CELL

var _last_result: Dictionary = {}
var _discovery_keys: Dictionary = {}

func setup(p_environments: Dictionary, p_definitions: Dictionary) -> void:
	environments = p_environments
	definitions = p_definitions
	placements.clear()
	growth.clear()
	discoveries.clear()
	resident_request_is_completed = false
	wind_chime_is_repaired = false
	decoration_cell = INVALID_CELL
	_discovery_keys.clear()
	_last_result = EcologyRules.evaluate(environments, placements, definitions)
	_emit_state()

func place(cell: Vector2i, life_id: String) -> bool:
	if not environments.has(cell) or not definitions.has(life_id):
		return false
	placements[cell] = life_id
	if not growth.has(cell):
		growth[cell] = 0
	_refresh_result()
	_emit_state()
	return true

func remove(cell: Vector2i) -> bool:
	if not placements.has(cell):
		return false
	placements.erase(cell)
	growth.erase(cell)
	_refresh_result()
	_emit_state()
	return true

func preview(cell: Vector2i, life_id: String) -> Dictionary:
	if not environments.has(cell) or not definitions.has(life_id):
		return {}
	var preview_placements := placements.duplicate()
	preview_placements[cell] = life_id
	var result := EcologyRules.evaluate(environments, preview_placements, definitions)
	var preview_cell: Dictionary = result.get("cells", {}).get(cell, {}).duplicate(true)
	var affected_neighbors: Array[Dictionary] = []
	var current_environments: Dictionary = _last_result.get("effective_environments", {})
	var preview_environments: Dictionary = result.get("effective_environments", {})
	for neighbor in EcologyRules.neighbor_cells(cell):
		if not environments.has(neighbor):
			continue
		var before: EnvironmentProfile = current_environments.get(neighbor, environments[neighbor])
		var after: EnvironmentProfile = preview_environments.get(neighbor, environments[neighbor])
		var delta := {
			"sun": after.sun - before.sun,
			"moisture": after.moisture - before.moisture,
			"soil": after.soil - before.soil
		}
		if delta.sun != 0 or delta.moisture != 0 or delta.soil != 0:
			affected_neighbors.append({"cell": neighbor, "delta": delta})
	preview_cell["affected_neighbors"] = affected_neighbors
	return preview_cell

func end_day() -> void:
	_last_result = EcologyRules.evaluate(environments, placements, definitions)
	_apply_growth(_last_result)
	_record_discoveries(_last_result.get("discoveries", []))
	var request_completed_now := _evaluate_resident_request(_last_result)
	_last_result["resident_request_completed_now"] = request_completed_now
	if request_completed_now:
		_record_discoveries([{
			"relation_id": "environment_suits_rest",
			"result": "resident_aho_arrived"
		}])
	day += 1
	if request_completed_now:
		resident_request_completed.emit()
	day_resolved.emit(_last_result)
	notebook_changed.emit(discoveries)
	_emit_state()

func repair_wind_chime() -> bool:
	if not resident_request_is_completed or wind_chime_is_repaired:
		return false
	wind_chime_is_repaired = true
	wind_chime_repaired.emit()
	_emit_state()
	return true

func place_decoration(cell: Vector2i) -> bool:
	if not wind_chime_is_repaired or not environments.has(cell) or placements.has(cell):
		return false
	decoration_cell = cell
	_emit_state()
	return true

func clear_decoration() -> bool:
	if decoration_cell == INVALID_CELL:
		return false
	decoration_cell = INVALID_CELL
	_emit_state()
	return true

func has_decoration() -> bool:
	return decoration_cell != INVALID_CELL

func get_result() -> Dictionary:
	return _last_result

func get_notebook() -> Array[Dictionary]:
	var copy: Array[Dictionary] = []
	for entry in discoveries:
		copy.append(entry.duplicate(true))
	return copy

func get_growth(cell: Vector2i) -> int:
	return int(growth.get(cell, 0))

func export_state() -> Dictionary:
	var placement_entries: Array[Dictionary] = []
	var growth_entries: Array[Dictionary] = []
	for cell in environments.keys():
		if placements.has(cell):
			placement_entries.append({
				"x": cell.x,
				"y": cell.y,
				"life_id": str(placements[cell])
			})
		if growth.has(cell):
			growth_entries.append({
				"x": cell.x,
				"y": cell.y,
				"value": get_growth(cell)
			})
	var discovery_entries: Array[Dictionary] = []
	for entry in discoveries:
		discovery_entries.append(_discovery_to_data(entry))
	return {
		"day": day,
		"placements": placement_entries,
		"growth": growth_entries,
		"discoveries": discovery_entries,
		"resident_request_completed": resident_request_is_completed,
		"wind_chime_repaired": wind_chime_is_repaired,
		"decoration_cell": (
			{"x": decoration_cell.x, "y": decoration_cell.y}
			if has_decoration()
			else null
		)
	}

func restore_state(data: Dictionary) -> Dictionary:
	var next_day := int(data.get("day", 0))
	if next_day < 1:
		return {"ok": false, "error": "存档天数无效"}
	var placement_entries: Variant = data.get("placements", null)
	var growth_entries: Variant = data.get("growth", null)
	var discovery_entries: Variant = data.get("discoveries", null)
	if not placement_entries is Array or not growth_entries is Array or not discovery_entries is Array:
		return {"ok": false, "error": "存档字段类型无效"}
	var request_value: Variant = data.get("resident_request_completed", null)
	var repair_value: Variant = data.get("wind_chime_repaired", null)
	if not request_value is bool or not repair_value is bool:
		return {"ok": false, "error": "居民请求或风铃状态字段无效"}
	var next_request_completed: bool = request_value
	var next_wind_chime_repaired: bool = repair_value
	if next_wind_chime_repaired and not next_request_completed:
		return {"ok": false, "error": "风铃修复状态缺少居民请求前置"}

	var next_placements: Dictionary = {}
	for item in placement_entries:
		if not item is Dictionary:
			return {"ok": false, "error": "放置记录格式无效"}
		var cell := Vector2i(int(item.get("x", -1)), int(item.get("y", -1)))
		var life_id := str(item.get("life_id", ""))
		if not environments.has(cell) or not definitions.has(life_id):
			return {"ok": false, "error": "放置记录引用了无效格子或生命"}
		if next_placements.has(cell):
			return {"ok": false, "error": "放置记录包含重复格子"}
		next_placements[cell] = life_id

	var next_growth: Dictionary = {}
	for item in growth_entries:
		if not item is Dictionary:
			return {"ok": false, "error": "成长记录格式无效"}
		var cell := Vector2i(int(item.get("x", -1)), int(item.get("y", -1)))
		var value := int(item.get("value", -1))
		if not next_placements.has(cell) or value < 0 or value > 3:
			return {"ok": false, "error": "成长记录引用无效或超出范围"}
		if next_growth.has(cell):
			return {"ok": false, "error": "成长记录包含重复格子"}
		next_growth[cell] = value
	if next_growth.size() != next_placements.size():
		return {"ok": false, "error": "成长记录与放置记录不完整"}

	var next_discoveries: Array[Dictionary] = []
	for item in discovery_entries:
		if not item is Dictionary:
			return {"ok": false, "error": "笔记记录格式无效"}
		var restored_entry := _discovery_from_data(item)
		if restored_entry.is_empty():
			return {"ok": false, "error": "笔记记录内容无效"}
		next_discoveries.append(restored_entry)

	var next_decoration_cell := INVALID_CELL
	var decoration_data: Variant = data.get("decoration_cell", null)
	if decoration_data is Dictionary:
		next_decoration_cell = Vector2i(
			int(decoration_data.get("x", -1)),
			int(decoration_data.get("y", -1))
		)
		if not next_wind_chime_repaired or not environments.has(next_decoration_cell) or next_placements.has(next_decoration_cell):
			return {"ok": false, "error": "装饰物状态无效"}
	elif decoration_data != null:
		return {"ok": false, "error": "装饰物字段类型无效"}

	day = next_day
	placements = next_placements
	growth = next_growth
	discoveries = next_discoveries
	resident_request_is_completed = next_request_completed
	wind_chime_is_repaired = next_wind_chime_repaired
	decoration_cell = next_decoration_cell
	_discovery_keys.clear()
	for entry in discoveries:
		_discovery_keys[_discovery_key(entry)] = true
	_refresh_result()
	notebook_changed.emit(discoveries)
	_emit_state()
	return {"ok": true}

func snapshot() -> Dictionary:
	return {
		"day": day,
		"placements": placements.duplicate(),
		"growth": growth.duplicate(),
		"notebook_size": discoveries.size(),
		"visitors": _last_result.get("visitors", {}),
		"resident_request_completed": resident_request_is_completed,
		"wind_chime_repaired": wind_chime_is_repaired,
		"decoration_cell": decoration_cell
	}

func _apply_growth(result: Dictionary) -> void:
	for cell in result.get("cells", {}).keys():
		var cell_result: Dictionary = result["cells"][cell]
		var next_growth := get_growth(cell) + int(cell_result.get("growth_delta", 0))
		growth[cell] = clampi(next_growth, 0, 3)

func _refresh_result() -> void:
	_last_result = EcologyRules.evaluate(environments, placements, definitions)

func _record_discoveries(entries: Array) -> void:
	for entry in entries:
		var key := _discovery_key(entry)
		if _discovery_keys.has(key):
			continue
		_discovery_keys[key] = true
		var recorded: Dictionary = entry.duplicate(true)
		recorded["observed_day"] = day
		discoveries.append(recorded)

func _evaluate_resident_request(result: Dictionary) -> bool:
	if resident_request_is_completed:
		return false
	var aroma_found := false
	var sun_total := 0
	var cell_count := 0
	var effective_environments: Dictionary = result.get("effective_environments", {})
	for y in range(REST_CORNER.position.y, REST_CORNER.end.y):
		for x in range(REST_CORNER.position.x, REST_CORNER.end.x):
			var cell := Vector2i(x, y)
			if not environments.has(cell):
				continue
			var profile: EnvironmentProfile = effective_environments.get(cell, environments[cell])
			sun_total += profile.sun
			cell_count += 1
			var life: LifeDefinition = definitions.get(str(placements.get(cell, "")))
			if life != null and life.has_trait("aroma"):
				aroma_found = true
	if cell_count == 0:
		return false
	var average_sun := float(sun_total) / float(cell_count)
	if aroma_found and average_sun <= 1.0:
		resident_request_is_completed = true
		return true
	return false

func _discovery_key(entry: Dictionary) -> String:
	return "%s|%s|%s|%s" % [
		str(entry.get("relation_id", "")),
		str(entry.get("source_id", "")),
		str(entry.get("target_cell", "")),
		str(entry.get("result", ""))
	]

func _emit_state() -> void:
	state_changed.emit(snapshot())

func _discovery_to_data(entry: Dictionary) -> Dictionary:
	var target_data: Variant = null
	var target: Variant = entry.get("target_cell", null)
	if target is Vector2i:
		target_data = {"x": target.x, "y": target.y}
	return {
		"relation_id": str(entry.get("relation_id", "")),
		"source_id": str(entry.get("source_id", "")),
		"target_cell": target_data,
		"result": str(entry.get("result", "")),
		"delta": entry.get("delta", {}).duplicate(true),
		"observed_day": int(entry.get("observed_day", day))
	}

func _discovery_from_data(data: Dictionary) -> Dictionary:
	var relation_id := str(data.get("relation_id", ""))
	if relation_id.is_empty():
		return {}
	var result := {
		"relation_id": relation_id,
		"observed_day": maxi(int(data.get("observed_day", 1)), 1)
	}
	var source_id := str(data.get("source_id", ""))
	if not source_id.is_empty():
		result["source_id"] = source_id
	var result_id := str(data.get("result", ""))
	if not result_id.is_empty():
		result["result"] = result_id
	var delta: Variant = data.get("delta", {})
	if delta is Dictionary and not delta.is_empty():
		var normalized_delta: Dictionary = {}
		for field in ["sun", "moisture", "soil"]:
			if delta.has(field):
				normalized_delta[field] = int(delta[field])
		if not normalized_delta.is_empty():
			result["delta"] = normalized_delta
	var target: Variant = data.get("target_cell", null)
	if target is Dictionary:
		var target_cell := Vector2i(int(target.get("x", -1)), int(target.get("y", -1)))
		if not environments.has(target_cell):
			return {}
		result["target_cell"] = target_cell
	elif target != null:
		return {}
	return result
