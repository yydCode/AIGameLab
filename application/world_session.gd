class_name WorldSession
extends Node

signal state_changed(snapshot: Dictionary)

const SEASON_EARLY_AUTUMN := "early_autumn"
const SEASON_LATE_AUTUMN := "late_autumn"
const REQUEST_MEET_AHO := "meet_aho"
const REQUEST_AHO_REST := "aho_rest_corner"
const REQUEST_REPAIR_WIND_CHIME := "repair_wind_chime"
const REQUEST_MEET_XIMU := "meet_ximu"
const REQUEST_XIMU_WETLAND := "ximu_wetland"
const REQUEST_CELEBRATE := "celebrate_with_xiaoman"
const REPAIR_WIND_CHIME := "wind_chime"
const REPAIR_WETLAND := "wetland_bridge"
const REQUIRED_WETLAND_SPECIES := 3

const VALID_REQUESTS := [
	"", REQUEST_MEET_AHO, REQUEST_AHO_REST, REQUEST_REPAIR_WIND_CHIME,
	REQUEST_MEET_XIMU, REQUEST_XIMU_WETLAND, REQUEST_CELEBRATE
]
const VALID_REPAIRS := [REPAIR_WIND_CHIME, REPAIR_WETLAND]
const VALID_RESIDENTS := ["aho", "ximu", "xiaoman"]
const VALID_ANIMALS := ["rabbit", "firefly"]

var season := SEASON_EARLY_AUTUMN
var active_request := REQUEST_MEET_AHO
var completed_requests: Array[String] = []
var repaired_locations: Array[String] = []
var resident_relationships := {"aho": 0, "ximu": 0, "xiaoman": 0}
var discovered_animals: Array[String] = ["rabbit"]
var v1_completed := false

static func default_state_data() -> Dictionary:
	return {
		"season": SEASON_EARLY_AUTUMN,
		"active_request": REQUEST_MEET_AHO,
		"completed_requests": [],
		"repaired_locations": [],
		"resident_relationships": {"aho": 0, "ximu": 0, "xiaoman": 0},
		"discovered_animals": ["rabbit"],
		"v1_completed": false
	}

func reset() -> void:
	season = SEASON_EARLY_AUTUMN
	active_request = REQUEST_MEET_AHO
	completed_requests = []
	repaired_locations = []
	resident_relationships = {"aho": 0, "ximu": 0, "xiaoman": 0}
	discovered_animals = ["rabbit"]
	v1_completed = false
	_emit_state()

func begin_aho_request() -> bool:
	if active_request != REQUEST_MEET_AHO:
		return false
	active_request = REQUEST_AHO_REST
	resident_relationships["aho"] = 1
	_emit_state()
	return true

func begin_ximu_request() -> bool:
	if active_request != REQUEST_MEET_XIMU:
		return false
	active_request = REQUEST_XIMU_WETLAND
	resident_relationships["ximu"] = 1
	_emit_state()
	return true

func sync_from_farm(farm_session: FarmSession) -> bool:
	var changed := false
	if farm_session.resident_request_is_completed and not completed_requests.has(REQUEST_AHO_REST):
		completed_requests.append(REQUEST_AHO_REST)
		resident_relationships["aho"] = 2
		if active_request in [REQUEST_MEET_AHO, REQUEST_AHO_REST]:
			active_request = REQUEST_REPAIR_WIND_CHIME
		changed = true
	if farm_session.wind_chime_is_repaired and not repaired_locations.has(REPAIR_WIND_CHIME):
		if not completed_requests.has(REQUEST_AHO_REST):
			completed_requests.append(REQUEST_AHO_REST)
		repaired_locations.append(REPAIR_WIND_CHIME)
		resident_relationships["aho"] = 2
		active_request = REQUEST_MEET_XIMU
		changed = true
	if changed:
		_emit_state()
	return changed

func wetland_species(farm_session: FarmSession) -> Array[String]:
	var species: Array[String] = []
	for life_id_value in farm_session.placements.values():
		var life_id := str(life_id_value)
		var definition: LifeDefinition = farm_session.definitions.get(life_id)
		if definition != null and definition.life_type == "plant" and definition.has_trait("water_loving") and not species.has(life_id):
			species.append(life_id)
	species.sort()
	return species

func wetland_is_ready(farm_session: FarmSession) -> bool:
	return repaired_locations.has(REPAIR_WIND_CHIME) and wetland_species(farm_session).size() >= REQUIRED_WETLAND_SPECIES

func repair_wetland(farm_session: FarmSession) -> bool:
	if active_request != REQUEST_XIMU_WETLAND or repaired_locations.has(REPAIR_WETLAND):
		return false
	if not wetland_is_ready(farm_session):
		return false
	repaired_locations.append(REPAIR_WETLAND)
	completed_requests.append(REQUEST_XIMU_WETLAND)
	resident_relationships["ximu"] = 2
	discovered_animals.append("firefly")
	season = SEASON_LATE_AUTUMN
	active_request = REQUEST_CELEBRATE
	_emit_state()
	return true

func complete_v1() -> bool:
	if active_request != REQUEST_CELEBRATE or not repaired_locations.has(REPAIR_WETLAND):
		return false
	active_request = ""
	resident_relationships["xiaoman"] = 2
	v1_completed = true
	_emit_state()
	return true

func objective_text(farm_session: FarmSession = null) -> String:
	match active_request:
		REQUEST_MEET_AHO:
			return "去镇西和阿禾打招呼"
		REQUEST_AHO_REST:
			return "在生态园完成阿禾的香气休息角"
		REQUEST_REPAIR_WIND_CHIME:
			return "回生态园，在标记处修好风铃"
		REQUEST_MEET_XIMU:
			return "风铃响了，去池塘边找溪木"
		REQUEST_XIMU_WETLAND:
			var count := wetland_species(farm_session).size() if farm_session != null else 0
			return "种下 3 种喜水植物，再修湿地栈桥（%d/3）" % mini(count, REQUIRED_WETLAND_SPECIES)
		REQUEST_CELEBRATE:
			return "去种子亭把晚秋的消息告诉小满"
		_:
			return "V1 已完成 · 慢慢逛一逛晚秋的小镇"

func progress_text() -> String:
	return "公共空间 %d/2 · 居民 %d/3 · 动物 %d/2" % [
		repaired_locations.size(),
		_resident_progress(),
		discovered_animals.size()
	]

func export_state() -> Dictionary:
	return {
		"season": season,
		"active_request": active_request,
		"completed_requests": completed_requests.duplicate(),
		"repaired_locations": repaired_locations.duplicate(),
		"resident_relationships": resident_relationships.duplicate(true),
		"discovered_animals": discovered_animals.duplicate(),
		"v1_completed": v1_completed
	}

func restore_state(data: Dictionary) -> Dictionary:
	var next_season := str(data.get("season", ""))
	var next_request := str(data.get("active_request", ""))
	if next_season not in [SEASON_EARLY_AUTUMN, SEASON_LATE_AUTUMN] or next_request not in VALID_REQUESTS:
		return {"ok": false, "error": "世界季节或请求状态无效"}
	var completed_value: Variant = data.get("completed_requests", null)
	var repairs_value: Variant = data.get("repaired_locations", null)
	var relationships_value: Variant = data.get("resident_relationships", null)
	var animals_value: Variant = data.get("discovered_animals", null)
	var completed_value_flag: Variant = data.get("v1_completed", null)
	if not completed_value is Array or not repairs_value is Array or not relationships_value is Dictionary or not animals_value is Array or not completed_value_flag is bool:
		return {"ok": false, "error": "世界状态字段类型无效"}
	var next_completed: Variant = _validated_unique_strings(completed_value, [REQUEST_AHO_REST, REQUEST_XIMU_WETLAND])
	var next_repairs: Variant = _validated_unique_strings(repairs_value, VALID_REPAIRS)
	var next_animals: Variant = _validated_unique_strings(animals_value, VALID_ANIMALS)
	if next_completed == null or next_repairs == null or next_animals == null:
		return {"ok": false, "error": "世界状态包含未知或重复内容"}
	var next_relationships: Dictionary = {}
	for resident_id in VALID_RESIDENTS:
		var value: Variant = relationships_value.get(resident_id, null)
		if not value is float and not value is int:
			return {"ok": false, "error": "居民关系字段无效"}
		var level: int = int(value)
		if float(level) != float(value) or level < 0 or level > 2:
			return {"ok": false, "error": "居民关系超出范围"}
		next_relationships[resident_id] = level
	if relationships_value.size() != VALID_RESIDENTS.size() or not next_animals.has("rabbit"):
		return {"ok": false, "error": "居民或动物状态不完整"}
	var next_v1_completed: bool = completed_value_flag
	if next_repairs.has(REPAIR_WETLAND) and not next_repairs.has(REPAIR_WIND_CHIME):
		return {"ok": false, "error": "湿地修复缺少风铃前置"}
	if next_repairs.has(REPAIR_WIND_CHIME) and not next_completed.has(REQUEST_AHO_REST):
		return {"ok": false, "error": "风铃修复缺少阿禾请求前置"}
	if next_repairs.has(REPAIR_WETLAND) and not next_completed.has(REQUEST_XIMU_WETLAND):
		return {"ok": false, "error": "湿地修复缺少溪木请求前置"}
	if next_season == SEASON_LATE_AUTUMN and next_repairs.size() != 2:
		return {"ok": false, "error": "晚秋状态缺少两处修复"}
	if next_repairs.has(REPAIR_WETLAND) and next_season != SEASON_LATE_AUTUMN:
		return {"ok": false, "error": "湿地修复后季节必须进入晚秋"}
	if next_animals.has("firefly") != next_repairs.has(REPAIR_WETLAND):
		return {"ok": false, "error": "萤火虫发现状态与湿地不一致"}
	if next_v1_completed and (next_request != "" or next_season != SEASON_LATE_AUTUMN):
		return {"ok": false, "error": "V1 完成状态不一致"}
	if not next_v1_completed and next_request.is_empty():
		return {"ok": false, "error": "未完成的 V1 缺少当前请求"}
	if next_request in [REQUEST_MEET_XIMU, REQUEST_XIMU_WETLAND] and not next_repairs.has(REPAIR_WIND_CHIME):
		return {"ok": false, "error": "溪木请求缺少风铃修复前置"}
	if next_request == REQUEST_CELEBRATE and not next_repairs.has(REPAIR_WETLAND):
		return {"ok": false, "error": "庆祝请求缺少湿地修复前置"}
	season = next_season
	active_request = next_request
	completed_requests.assign(next_completed)
	repaired_locations.assign(next_repairs)
	resident_relationships = next_relationships
	discovered_animals.assign(next_animals)
	v1_completed = next_v1_completed
	_emit_state()
	return {"ok": true}

func snapshot() -> Dictionary:
	return export_state()

func _validated_unique_strings(values: Array, allowed: Array) -> Variant:
	var result: Array[String] = []
	for value in values:
		if not value is String or not allowed.has(value) or result.has(value):
			return null
		result.append(value)
	return result

func _resident_progress() -> int:
	var count := 0
	for value in resident_relationships.values():
		if int(value) > 0:
			count += 1
	return count

func _emit_state() -> void:
	state_changed.emit(snapshot())
