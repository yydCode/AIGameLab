extends SceneTree

func _init() -> void:
	var environments := M0Content.default_environments()
	var definitions := M0Content.definitions()
	_assert(definitions.size() == 9, "M0 must contain 8 plants and 1 animal")
	_assert(environments.size() == 120, "M0 map must contain 12 x 10 cells")
	var expected_ids := ["sunflower", "clover", "mint", "lavender", "moss", "reed", "bean", "fern", "rabbit"]
	for life_id in expected_ids:
		_assert(definitions.has(life_id), "missing M0 definition: " + life_id)
	var expected_traits := ["tall", "flower", "nitrogen", "aroma", "groundcover", "water_loving", "animal_fertility"]
	for trait_id in expected_traits:
		var trait_found := false
		for life in definitions.values():
			if life.has_trait(trait_id):
				trait_found = true
				break
		_assert(trait_found, "missing M0 trait: " + trait_id)
	for life in definitions.values():
		_assert(life.sun_range.x >= 0 and life.sun_range.y <= 2, "sun range out of bounds")
		_assert(life.moisture_range.x >= 0 and life.moisture_range.y <= 2, "moisture range out of bounds")
		_assert(life.soil_range.x >= 0 and life.soil_range.y <= 2, "soil range out of bounds")

	var placements := {
		Vector2i(1, 1): "sunflower",
		Vector2i(2, 1): "clover",
		Vector2i(2, 2): "rabbit"
	}
	var result := EcologyRules.evaluate(environments, placements, definitions)
	var clover_result: Dictionary = result["cells"][Vector2i(2, 1)]
	_assert(clover_result["life_id"] == "clover", "placed life must be present in result")
	_assert(result["animals"][Vector2i(2, 2)]["state"] == "normal", "rabbit without aroma is normal")

	placements[Vector2i(1, 2)] = "mint"
	result = EcologyRules.evaluate(environments, placements, definitions)
	_assert(result["animals"][Vector2i(2, 2)]["state"] == "calm", "aroma calms adjacent rabbit")
	placements.erase(Vector2i(1, 2))
	result = EcologyRules.evaluate(environments, placements, definitions)
	_assert(result["animals"][Vector2i(2, 2)]["state"] == "normal", "rabbit returns to normal after aroma removal")

	var shifted := {
		Vector2i(1, 1): "sunflower",
		Vector2i(2, 1): "clover"
	}
	var shifted_result := EcologyRules.evaluate(environments, shifted, definitions)
	var diagonal_only := {
		Vector2i(1, 1): "sunflower",
		Vector2i(2, 2): "clover"
	}
	var diagonal_result := EcologyRules.evaluate(environments, diagonal_only, definitions)
	var shifted_sun: EnvironmentProfile = shifted_result["effective_environments"][Vector2i(2, 1)]
	var diagonal_sun: EnvironmentProfile = diagonal_result["effective_environments"][Vector2i(2, 2)]
	_assert(shifted_sun.sun == 1, "orthogonal tall life changes sunlight")
	_assert(diagonal_sun.sun == environments[Vector2i(2, 2)].sun, "diagonal life does not change sunlight")

	var clover_pair := {
		Vector2i(3, 4): "clover",
		Vector2i(4, 4): "clover",
		Vector2i(4, 5): "bean"
	}
	var clover_pair_result := EcologyRules.evaluate(environments, clover_pair, definitions)
	var bounded_soil: EnvironmentProfile = clover_pair_result["effective_environments"][Vector2i(4, 4)]
	_assert(bounded_soil.soil <= 2, "effective soil must be clamped to 2")

	var reversed_order := {
		Vector2i(4, 5): "bean",
		Vector2i(4, 4): "clover",
		Vector2i(3, 4): "clover"
	}
	var reversed_result := EcologyRules.evaluate(environments, reversed_order, definitions)
	_assert(
		clover_pair_result["effective_environments"][Vector2i(4, 4)].to_dictionary()
		== reversed_result["effective_environments"][Vector2i(4, 4)].to_dictionary(),
		"evaluation must not depend on placement iteration order"
	)

	var moisture_support := {
		Vector2i(4, 4): "clover",
		Vector2i(5, 4): "moss"
	}
	var supported_result := EcologyRules.evaluate(environments, moisture_support, definitions)
	var supported_moisture: EnvironmentProfile = supported_result["effective_environments"][Vector2i(5, 4)]
	moisture_support.erase(Vector2i(4, 4))
	var unsupported_result := EcologyRules.evaluate(environments, moisture_support, definitions)
	var unsupported_moisture: EnvironmentProfile = unsupported_result["effective_environments"][Vector2i(5, 4)]
	_assert(supported_moisture.moisture == unsupported_moisture.moisture + 1, "removing groundcover lowers adjacent water-loving moisture")

	var healthy_flowers := {
		Vector2i(1, 3): "lavender",
		Vector2i(2, 3): "clover"
	}
	var healthy_flower_result := EcologyRules.evaluate(environments, healthy_flowers, definitions)
	_assert(healthy_flower_result["visitors"]["bee"], "two nearby flowers with a healthy flower attract a bee")

	var one_flower := {Vector2i(1, 3): "lavender"}
	var one_flower_result := EcologyRules.evaluate(environments, one_flower, definitions)
	_assert(not one_flower_result["visitors"]["bee"], "one flower does not attract a bee")

	var unhealthy_flowers := {
		Vector2i(8, 0): "sunflower",
		Vector2i(9, 0): "lavender"
	}
	var unhealthy_flower_result := EcologyRules.evaluate(environments, unhealthy_flowers, definitions)
	_assert(not unhealthy_flower_result["visitors"]["bee"], "two unhealthy flowers do not attract a bee")

	var distant_flowers := {
		Vector2i(1, 3): "lavender",
		Vector2i(7, 4): "clover"
	}
	var distant_flower_result := EcologyRules.evaluate(environments, distant_flowers, definitions)
	_assert(not distant_flower_result["visitors"]["bee"], "flowers outside one 5 by 5 neighborhood do not attract a bee")

	print("M0 ecology smoke passed")
	quit()

func _assert(condition: bool, message: String) -> void:
	if not condition:
		push_error(message)
		quit(1)
