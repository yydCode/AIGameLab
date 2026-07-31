class_name M0Content
extends RefCounted

static func definitions() -> Dictionary:
	return {
		"sunflower": _plant("sunflower", "向日葵", ["tall", "flower"], [2, 2], [1, 1], [1, 2]),
		"clover": _plant("clover", "三叶草", ["flower", "nitrogen", "groundcover"], [1, 2], [1, 2], [0, 1]),
		"mint": _plant("mint", "薄荷", ["aroma"], [1, 1], [1, 2], [0, 1]),
		"lavender": _plant("lavender", "薰衣草", ["flower", "aroma"], [2, 2], [0, 1], [1, 2]),
		"moss": _plant("moss", "苔藓", ["groundcover", "water_loving"], [0, 1], [2, 2], [0, 1]),
		"reed": _plant("reed", "芦苇", ["tall", "water_loving"], [1, 2], [2, 2], [0, 1]),
		"bean": _plant("bean", "菜豆", ["nitrogen"], [2, 2], [1, 1], [0, 1]),
		"fern": _plant("fern", "蕨类", ["groundcover", "water_loving"], [0, 0], [1, 2], [0, 1]),
		"rabbit": LifeDefinition.new({
			"id": "rabbit",
			"display_name": "小兔",
			"life_type": "animal",
			"traits": ["animal_fertility"],
			"sun_range": [0, 2],
			"moisture_range": [1, 2],
			"soil_range": [0, 2]
		})
	}

static func default_environments() -> Dictionary:
	var result: Dictionary = {}
	for y in range(10):
		for x in range(12):
			var sun := 2 if x < 4 else (1 if x < 8 else 0)
			var moisture := 0 if y < 3 else (1 if y < 7 else 2)
			var soil := 0 if (x + y) % 3 == 0 else (2 if (x * 2 + y) % 5 == 0 else 1)
			result[Vector2i(x, y)] = EnvironmentProfile.new(sun, moisture, soil)
	return result

static func _plant(
	id: String,
	display_name: String,
	traits: Array,
	sun_range: Array,
	moisture_range: Array,
	soil_range: Array
) -> LifeDefinition:
	return LifeDefinition.new({
		"id": id,
		"display_name": display_name,
		"life_type": "plant",
		"traits": traits,
		"sun_range": sun_range,
		"moisture_range": moisture_range,
		"soil_range": soil_range
	})

