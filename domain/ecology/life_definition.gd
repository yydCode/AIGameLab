class_name LifeDefinition
extends RefCounted

var id: String
var display_name: String
var life_type: String
var traits: PackedStringArray
var sun_range: Vector2i
var moisture_range: Vector2i
var soil_range: Vector2i

func _init(data: Dictionary = {}) -> void:
	id = str(data.get("id", ""))
	display_name = str(data.get("display_name", id))
	life_type = str(data.get("life_type", "plant"))
	traits = PackedStringArray(data.get("traits", []))
	sun_range = _read_range(data.get("sun_range", [0, 2]))
	moisture_range = _read_range(data.get("moisture_range", [0, 2]))
	soil_range = _read_range(data.get("soil_range", [0, 2]))

func has_trait(trait_id: String) -> bool:
	return traits.has(trait_id)

func mismatch_count(environment: EnvironmentProfile) -> int:
	return environment.mismatch_count(sun_range, moisture_range, soil_range)

func state_for(environment: EnvironmentProfile) -> String:
	var mismatches := mismatch_count(environment)
	if mismatches == 0:
		return "healthy"
	if mismatches == 1:
		return "strained"
	return "struggling"

func to_dictionary() -> Dictionary:
	return {
		"id": id,
		"display_name": display_name,
		"life_type": life_type,
		"traits": Array(traits),
		"sun_range": [sun_range.x, sun_range.y],
		"moisture_range": [moisture_range.x, moisture_range.y],
		"soil_range": [soil_range.x, soil_range.y]
	}

static func _read_range(value: Variant) -> Vector2i:
	if value is Vector2i:
		return value
	var values: Array = value if value is Array else [0, 2]
	return Vector2i(int(values[0]), int(values[1]))
