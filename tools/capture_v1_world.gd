extends SceneTree

func _init() -> void:
	call_deferred("_capture")

func _capture() -> void:
	var arguments := OS.get_cmdline_user_args()
	var late_autumn := arguments.has("--late-autumn")
	var output_path := "user://v1_world_late.png" if late_autumn else "user://v1_world_early.png"
	for argument in arguments:
		if argument.begins_with("--output="):
			output_path = argument.trim_prefix("--output=")
	var game_state: Node = root.get_node("GameState")
	game_state.autosave_enabled = false
	game_state.start_new_game()
	if late_autumn:
		var restore_result: Dictionary = game_state.world_session.restore_state({
			"season": "late_autumn",
			"active_request": "",
			"completed_requests": ["aho_rest_corner", "ximu_wetland"],
			"repaired_locations": ["wind_chime", "wetland_bridge"],
			"resident_relationships": {"aho": 2, "ximu": 2, "xiaoman": 2},
			"discovered_animals": ["rabbit", "firefly"],
			"v1_completed": true
		})
		if not restore_result.get("ok", false):
			push_error(restore_result.get("error", "无法建立晚秋截图状态"))
			quit(1)
			return
	root.size = Vector2i(960, 540)
	var packed_scene: PackedScene = load("res://scenes/world/world.tscn")
	var world := packed_scene.instantiate()
	root.add_child(world)
	await process_frame
	await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	var error := image.save_png(output_path)
	if error != OK:
		push_error("世界截图写入失败：%d" % error)
		quit(1)
		return
	print(ProjectSettings.globalize_path(output_path))
	world.queue_free()
	await process_frame
	quit()
