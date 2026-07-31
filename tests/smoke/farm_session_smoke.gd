extends SceneTree

func _init() -> void:
	var session := FarmSession.new()
	session.setup(M0Content.default_environments(), M0Content.definitions())
	_assert(session.day == 1, "new farm session starts on day 1")
	_assert(session.place(Vector2i(2, 2), "rabbit"), "rabbit can be placed on a valid cell")
	_assert(session.place(Vector2i(1, 2), "mint"), "mint can be placed on a valid cell")
	_assert(session.get_result()["cells"].has(Vector2i(1, 2)), "placing life refreshes immediate result")

	var preview := session.preview(Vector2i(1, 1), "sunflower")
	_assert(preview.get("life_id", "") == "sunflower", "preview evaluates the candidate life")
	_assert(preview.get("affected_neighbors", []).size() > 0, "preview reports affected neighbors")
	_assert(session.get_notebook().is_empty(), "preview must not write notebook entries")

	session.end_day()
	_assert(session.day == 2, "ending a day advances the session")
	_assert(session.get_notebook().size() >= 1, "day resolution records observed relations")
	_assert(session.get_growth(Vector2i(1, 2)) >= 0, "day resolution stores growth")

	_assert(session.remove(Vector2i(1, 2)), "placed life can be removed")
	_assert(not session.placements.has(Vector2i(1, 2)), "removed life is absent from layout")
	_assert(not session.repair_wind_chime(), "wind chime cannot be repaired before the request")
	_assert(not session.place_decoration(Vector2i(9, 0)), "decoration requires a repaired wind chime")
	_assert(session.place(Vector2i(8, 0), "mint"), "aroma can be placed in the rest corner")
	session.end_day()
	_assert(session.resident_request_is_completed, "rest corner completes the resident request on day end")
	_assert(_has_discovery(session.get_notebook(), "environment_suits_rest"), "resident request writes a notebook discovery")
	_assert(session.repair_wind_chime(), "completed request unlocks wind chime repair")
	_assert(not session.repair_wind_chime(), "wind chime repair cannot be repeated")
	_assert(not session.place_decoration(Vector2i(8, 0)), "decoration cannot overlap placed life")
	_assert(not session.place_decoration(Vector2i(12, 0)), "decoration cannot be placed outside the map")
	_assert(session.place_decoration(Vector2i(9, 0)), "decoration can be placed on an empty cell")
	_assert(session.place_decoration(Vector2i(9, 1)), "the single decoration can be moved")
	_assert(session.decoration_cell == Vector2i(9, 1), "moving decoration updates its cell")
	_assert(session.clear_decoration(), "decoration can be cleared")
	_assert(not session.has_decoration(), "cleared decoration is absent")
	session.free()
	print("M0 farm session smoke passed")
	quit()

func _has_discovery(entries: Array[Dictionary], relation_id: String) -> bool:
	for entry in entries:
		if entry.get("relation_id", "") == relation_id:
			return true
	return false

func _assert(condition: bool, message: String) -> void:
	if not condition:
		push_error(message)
		quit(1)
