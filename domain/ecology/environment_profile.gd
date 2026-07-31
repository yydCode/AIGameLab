class_name EnvironmentProfile
extends RefCounted

const MIN_VALUE := 0
const MAX_VALUE := 2

var sun: int
var moisture: int
var soil: int

func _init(p_sun: int = 0, p_moisture: int = 0, p_soil: int = 0) -> void:
	sun = _clamp_value(p_sun)
	moisture = _clamp_value(p_moisture)
	soil = _clamp_value(p_soil)

func adjusted(sun_delta: int = 0, moisture_delta: int = 0, soil_delta: int = 0) -> EnvironmentProfile:
	return EnvironmentProfile.new(sun + sun_delta, moisture + moisture_delta, soil + soil_delta)

func mismatch_count(sun_range: Vector2i, moisture_range: Vector2i, soil_range: Vector2i) -> int:
	var mismatches := 0
	if sun < sun_range.x or sun > sun_range.y:
		mismatches += 1
	if moisture < moisture_range.x or moisture > moisture_range.y:
		mismatches += 1
	if soil < soil_range.x or soil > soil_range.y:
		mismatches += 1
	return mismatches

func to_dictionary() -> Dictionary:
	return {"sun": sun, "moisture": moisture, "soil": soil}

static func from_dictionary(data: Dictionary) -> EnvironmentProfile:
	return EnvironmentProfile.new(
		int(data.get("sun", 0)),
		int(data.get("moisture", 0)),
		int(data.get("soil", 0))
	)

static func _clamp_value(value: int) -> int:
	return mini(maxi(value, MIN_VALUE), MAX_VALUE)

