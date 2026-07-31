class_name EcologyRules
extends RefCounted

const NEIGHBOR_OFFSETS := [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT]
const MAX_ENVIRONMENT_VALUE := 2

static func evaluate(
	base_environments: Dictionary,
	placements: Dictionary,
	definitions: Dictionary
) -> Dictionary:
	var effective_environments: Dictionary = {}
	var contributions: Dictionary = {}

	for cell in base_environments.keys():
		var modifiers := {"sun": 0, "moisture": 0, "soil": 0, "sources": []}
		for neighbor in neighbor_cells(cell):
			var life_id := str(placements.get(neighbor, ""))
			var life: LifeDefinition = definitions.get(life_id)
			if life == null:
				continue
			if life.has_trait("tall"):
				modifiers.sun -= 1
				modifiers.sources.append(_reason(life_id, cell, "shadow", {"sun": -1}))
			if life.has_trait("groundcover"):
				modifiers.moisture += 1
				modifiers.sources.append(_reason(life_id, cell, "moisture", {"moisture": 1}))
			if life.has_trait("nitrogen"):
				modifiers.soil += 1
				modifiers.sources.append(_reason(life_id, cell, "nitrogen", {"soil": 1}))
			if life.has_trait("animal_fertility"):
				modifiers.soil += 1
				modifiers.sources.append(_reason(life_id, cell, "animal_fertility", {"soil": 1}))
		var base: EnvironmentProfile = base_environments[cell]
		var effective := base.adjusted(modifiers.sun, modifiers.moisture, modifiers.soil)
		effective_environments[cell] = effective
		contributions[cell] = modifiers

	var cell_results: Dictionary = {}
	for cell in placements.keys():
		var life_id := str(placements[cell])
		var life: LifeDefinition = definitions.get(life_id)
		if life == null:
			continue
		var environment: EnvironmentProfile = effective_environments.get(
			cell,
			base_environments.get(cell, EnvironmentProfile.new())
		)
		var state := life.state_for(environment)
		var growth_delta := 1 if state == "healthy" else (-1 if state == "struggling" else 0)
		cell_results[cell] = {
			"life_id": life_id,
			"state": state,
			"growth_delta": growth_delta,
			"environment": environment,
			"reasons": contributions.get(cell, {}).get("sources", [])
		}

	var animal_states := _evaluate_animal_states(placements, definitions)
	var visitor_result := _evaluate_bee_visitor(placements, definitions, cell_results)
	return {
		"effective_environments": effective_environments,
		"contributions": contributions,
		"cells": cell_results,
		"animals": animal_states,
		"visitors": visitor_result,
		"discoveries": _collect_discoveries(contributions, visitor_result, animal_states)
	}

static func neighbor_cells(cell: Vector2i) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	for offset in NEIGHBOR_OFFSETS:
		result.append(cell + offset)
	return result

static func _evaluate_animal_states(placements: Dictionary, definitions: Dictionary) -> Dictionary:
	var result: Dictionary = {}
	for cell in placements.keys():
		var life_id := str(placements[cell])
		var life: LifeDefinition = definitions.get(life_id)
		if life == null or life.life_type != "animal":
			continue
		var calm := false
		for neighbor in neighbor_cells(cell):
			var neighbor_life: LifeDefinition = definitions.get(str(placements.get(neighbor, "")))
			if neighbor_life != null and neighbor_life.has_trait("aroma"):
				calm = true
				break
		result[cell] = {"life_id": life_id, "state": "calm" if calm else "normal"}
	return result

static func _evaluate_bee_visitor(
	placements: Dictionary,
	definitions: Dictionary,
	cell_results: Dictionary
) -> Dictionary:
	var flower_cells: Array[Vector2i] = []
	for cell in placements.keys():
		var life: LifeDefinition = definitions.get(str(placements[cell]))
		if life != null and life.has_trait("flower"):
			flower_cells.append(cell)

	for anchor in flower_cells:
		var flower_count := 0
		var healthy_flower := false
		for candidate in flower_cells:
			if abs(candidate.x - anchor.x) > 2 or abs(candidate.y - anchor.y) > 2:
				continue
			flower_count += 1
			if cell_results.get(candidate, {}).get("state", "") == "healthy":
				healthy_flower = true
		if flower_count >= 2 and healthy_flower:
			return {"bee": true, "anchor": anchor}
	return {"bee": false}

static func _collect_discoveries(
	contributions: Dictionary,
	visitor_result: Dictionary,
	animal_states: Dictionary
) -> Array[Dictionary]:
	var discoveries: Array[Dictionary] = []
	for cell in contributions.keys():
		for reason in contributions[cell].get("sources", []):
			discoveries.append(reason)
	if visitor_result.get("bee", false):
		discoveries.append({"relation_id": "flower_attracts_bee", "result": "visitor_bee"})
	for cell in animal_states.keys():
		if animal_states[cell].get("state") == "calm":
			discoveries.append({"relation_id": "aroma_calms_rabbit", "target_cell": cell})
	return discoveries

static func _reason(source_id: String, target_cell: Vector2i, relation_id: String, delta: Dictionary) -> Dictionary:
	return {
		"source_id": source_id,
		"target_cell": target_cell,
		"relation_id": relation_id,
		"delta": delta
	}
