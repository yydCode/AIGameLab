extends SceneTree

func _init() -> void:
	call_deferred("_run")

func _run() -> void:
	var game_state: Node = root.get_node("GameState")
	game_state.autosave_enabled = false
	game_state.start_new_game()
	var packed_scene: PackedScene = load("res://scenes/world/world.tscn")
	_assert(packed_scene != null, "world scene loads")
	var world := packed_scene.instantiate()
	root.add_child(world)
	await process_frame
	await process_frame
	var snapshot: Dictionary = world.snapshot()
	_assert(snapshot.get("map_size") == Vector2i(30, 18), "world uses the V1 slice map size")
	_assert(snapshot.get("ground_cells", 0) == 540, "world populates every ground cell")
	_assert(snapshot.get("detail_cells", 0) >= 10, "world includes a separate detail layer")
	_assert(snapshot.get("interaction_count", 0) == 6, "world exposes residents, repairs, and ecology interactions")
	_assert(snapshot.get("assets_loaded", false), "world pixel assets and animations load")
	_assert(snapshot.get("dialogue_manager_available", false), "Dialogue Manager autoload is available")
	_assert(snapshot.get("dialogue_resource_loaded", false), "project-owned V1 dialogue resource loads")
	_assert(snapshot.get("plant_count", 0) == 12, "V1 exposes twelve configurable plants")
	_assert(snapshot.get("resident_count", 0) == 3, "V1 world contains three residents")
	_assert(snapshot.get("animal_count", 0) == 2, "V1 defines two animal types")
	_assert(world.get_node("Props").get_child_count() == 9, "initial world props include residents, rabbit, repairs, and plants")
	_assert(world.get_node("CollisionWorld").get_child_count() == 8, "world obstacles have matching collision regions")
	_assert(world.get_node("Player/Sprite").sprite_frames.get_animation_names().size() == 4, "player has four-direction animation")
	world._update_nearby_interaction(Vector2(8.5, 8.1) * 48.0)
	_assert(world.active_interaction_id == "aho", "Aho interaction is selected by proximity")
	world._on_interaction_requested(Vector2.ZERO)
	await process_frame
	_assert(world.get_node("UI/SafeArea/DialoguePanel").visible, "Dialogue Manager content opens in the world dialogue panel")
	_assert(world.get_node("UI/SafeArea/DialoguePanel/DialogueContent/Speaker").text == "阿禾", "dialogue resource provides the speaker")
	_assert(not world.get_node("Player").controls_enabled, "dialogue temporarily locks player movement")
	var continue_event := InputEventAction.new()
	continue_event.action = "ui_accept"
	continue_event.pressed = true
	world._unhandled_input(continue_event)
	await process_frame
	world._unhandled_input(continue_event)
	await process_frame
	_assert(not world.get_node("UI/SafeArea/DialoguePanel").visible, "last dialogue line closes the panel")
	_assert(world.get_node("Player").controls_enabled, "closing dialogue restores player movement")
	_assert(ResourceLoader.exists("res://scenes/main/main.tscn"), "ecology garden scene remains available")
	world.queue_free()
	await process_frame
	await process_frame
	packed_scene = null
	await process_frame
	print("V1 world slice smoke passed")
	quit()

func _assert(condition: bool, message: String) -> void:
	if not condition:
		push_error(message)
		quit(1)
