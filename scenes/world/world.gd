extends Node2D

signal location_changed(title: String, subtitle: String)
signal prompt_changed(text: String)

const MAP_SIZE := Vector2i(30, 18)
const TILE_SIZE := 48
const TILE_TEXTURE_PATH := "res://assets/v1/town_tiles.png"
const DIALOGUE_PATH := "res://content/dialogue/v1/world.dialogue"
const M0_SCENE_PATH := "res://scenes/main/main.tscn"
const WorldSessionClass := preload("res://application/world_session.gd")
const V1ContentClass := preload("res://content/world/v1_content.gd")

var source_id := -1
var interaction_points: Array[Dictionary] = []
var active_interaction_id := ""
var world_session: Node
var farm_session: FarmSession
var dialogue_resource: DialogueResource
var current_dialogue_line: DialogueLine
var pending_v1_completion := false

@onready var ground: TileMapLayer = $Ground
@onready var details: TileMapLayer = $Details
@onready var props: Node2D = $Props
@onready var collision_world: StaticBody2D = $CollisionWorld
@onready var player: WorldPlayer = $Player
@onready var location_label: Label = $UI/SafeArea/LocationPanel/LocationContent/Location
@onready var day_label: Label = $UI/SafeArea/LocationPanel/LocationContent/Day
@onready var objective_label: Label = $UI/SafeArea/StatusPanel/StatusContent/Objective
@onready var progress_label: Label = $UI/SafeArea/StatusPanel/StatusContent/Progress
@onready var prompt_panel: PanelContainer = $UI/SafeArea/PromptPanel
@onready var prompt_label: Label = $UI/SafeArea/PromptPanel/Prompt
@onready var dialogue_panel: PanelContainer = $UI/SafeArea/DialoguePanel
@onready var speaker_label: Label = $UI/SafeArea/DialoguePanel/DialogueContent/Speaker
@onready var dialogue_label: Label = $UI/SafeArea/DialoguePanel/DialogueContent/Line

func _ready() -> void:
	world_session = GameState.world_session
	farm_session = GameState.farm_session
	GameState.sync_world_from_farm()
	dialogue_resource = load(DIALOGUE_PATH)
	_build_tile_set()
	_populate_map()
	_setup_collisions()
	_setup_props()
	_setup_interactions()
	player.moved.connect(_on_player_moved)
	player.interaction_requested.connect(_on_interaction_requested)
	world_session.state_changed.connect(_on_world_state_changed)
	location_changed.connect(_on_location_changed)
	prompt_changed.connect(_on_prompt_changed)
	_refresh_hud()
	_update_nearby_interaction(player.global_position)

func _unhandled_input(event: InputEvent) -> void:
	if dialogue_panel.visible and (event.is_action_pressed("ui_accept") or event.is_action_pressed("return_to_town")):
		_advance_dialogue()
		get_viewport().set_input_as_handled()
		return
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_K:
		GameState.save_game()
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_L:
		GameState.load_game()

func _exit_tree() -> void:
	if current_dialogue_line != null:
		current_dialogue_line.extra_game_states.clear()
	current_dialogue_line = null
	dialogue_resource = null

func snapshot() -> Dictionary:
	return {
		"map_size": MAP_SIZE,
		"ground_cells": ground.get_used_cells().size(),
		"detail_cells": details.get_used_cells().size(),
		"interaction_count": interaction_points.size(),
		"player_position": player.position,
		"assets_loaded": ground.tile_set != null and player.sprite.sprite_frames != null,
		"dialogue_manager_available": Engine.has_singleton("DialogueManager"),
		"dialogue_resource_loaded": dialogue_resource != null,
		"plant_count": _plant_definition_count(),
		"resident_count": V1ContentClass.RESIDENTS.size(),
		"animal_count": 2,
		"world": world_session.snapshot()
	}

func _build_tile_set() -> void:
	var tile_texture: Texture2D = load(TILE_TEXTURE_PATH)
	var tile_set := TileSet.new()
	tile_set.tile_size = Vector2i(TILE_SIZE, TILE_SIZE)
	var atlas := TileSetAtlasSource.new()
	atlas.texture = tile_texture
	atlas.texture_region_size = Vector2i(TILE_SIZE, TILE_SIZE)
	for tile_index in range(20):
		atlas.create_tile(Vector2i(tile_index, 0))
	source_id = tile_set.add_source(atlas)
	ground.tile_set = tile_set
	details.tile_set = tile_set

func _populate_map() -> void:
	ground.clear()
	details.clear()
	var offset := 10 if world_session.season == WorldSessionClass.SEASON_LATE_AUTUMN else 0
	for y in range(MAP_SIZE.y):
		for x in range(MAP_SIZE.x):
			var cell := Vector2i(x, y)
			ground.set_cell(cell, source_id, Vector2i(_ground_tile_for(cell) + offset, 0))
	for cell in [Vector2i(3, 4), Vector2i(10, 3), Vector2i(18, 4), Vector2i(26, 5), Vector2i(11, 13), Vector2i(17, 15)]:
		details.set_cell(cell, source_id, Vector2i(5 + offset, 0))
	for cell in [Vector2i(9, 5), Vector2i(12, 11), Vector2i(18, 12), Vector2i(27, 8)]:
		details.set_cell(cell, source_id, Vector2i(6 + offset, 0))
	for x in range(20, 29):
		if x != 24:
			details.set_cell(Vector2i(x, 9), source_id, Vector2i(9 + offset, 0))

func _ground_tile_for(cell: Vector2i) -> int:
	if cell.x == 0 or cell.y == 0 or cell.x == MAP_SIZE.x - 1 or cell.y == MAP_SIZE.y - 1:
		return 4
	if cell.x >= 2 and cell.x <= 6 and cell.y >= 11 and cell.y <= 15:
		return 4
	if cell.x >= 20 and cell.x <= 28 and cell.y >= 10 and cell.y <= 16:
		return 3
	if cell.x in [14, 15] or cell.y in [8, 9]:
		return 2
	if cell.x >= 4 and cell.x <= 8 and cell.y >= 3 and cell.y <= 4:
		return 8
	if cell.x >= 4 and cell.x <= 8 and cell.y >= 5 and cell.y <= 7:
		return 7
	return 1 if (cell.x * 3 + cell.y * 5) % 11 == 0 else 0

func _setup_props() -> void:
	for child in props.get_children():
		child.queue_free()
	_create_animated_prop("res://assets/v1/aho.png", Vector2i(48, 72), 2, Vector2(8.5, 8.1) * TILE_SIZE, 2.0)
	_create_animated_prop("res://assets/v1/ximu.png", Vector2i(48, 72), 2, Vector2(7.7, 13.4) * TILE_SIZE, 2.0)
	_create_animated_prop("res://assets/v1/xiaoman.png", Vector2i(48, 72), 2, Vector2(11.2, 5.8) * TILE_SIZE, 2.0)
	_create_animated_prop("res://assets/v1/rabbit.png", Vector2i(48, 48), 2, Vector2(18.4, 11.7) * TILE_SIZE, 2.5)
	if world_session.discovered_animals.has("firefly"):
		_create_animated_prop("res://assets/v1/firefly.png", Vector2i(48, 48), 2, Vector2(6.3, 12.4) * TILE_SIZE, 3.0)
	var chime_path := (
		"res://assets/v1/wind_chime.png"
		if world_session.repaired_locations.has(WorldSessionClass.REPAIR_WIND_CHIME)
		else "res://assets/v1/wind_chime_broken.png"
	)
	var chime_frames := 2 if world_session.repaired_locations.has(WorldSessionClass.REPAIR_WIND_CHIME) else 1
	_create_animated_prop(chime_path, Vector2i(48, 72), chime_frames, Vector2(18.0, 8.0) * TILE_SIZE, 2.0)
	var bridge_frame := 1 if world_session.repaired_locations.has(WorldSessionClass.REPAIR_WETLAND) else 0
	_create_static_prop("res://assets/v1/wetland_bridge.png", Vector2i(48, 48), bridge_frame, Vector2(6.2, 13.0) * TILE_SIZE)
	for prop_position in [Vector2(22.5, 12.2), Vector2(24.5, 13.2), Vector2(26.5, 11.2)]:
		_create_animated_prop("res://assets/v1/plants.png", Vector2i(48, 72), 4, prop_position * TILE_SIZE, 3.0)

func _create_animated_prop(
	texture_path: String,
	frame_size: Vector2i,
	frame_count: int,
	world_position: Vector2,
	fps: float
) -> AnimatedSprite2D:
	var sprite := AnimatedSprite2D.new()
	var texture: Texture2D = load(texture_path)
	var frames := SpriteFrames.new()
	frames.set_animation_speed("default", fps)
	frames.set_animation_loop("default", true)
	for frame_index in range(frame_count):
		var atlas := AtlasTexture.new()
		atlas.atlas = texture
		atlas.region = Rect2(Vector2(frame_index * frame_size.x, 0), Vector2(frame_size))
		frames.add_frame("default", atlas)
	sprite.sprite_frames = frames
	sprite.position = world_position
	sprite.play()
	props.add_child(sprite)
	return sprite

func _create_static_prop(texture_path: String, frame_size: Vector2i, frame: int, world_position: Vector2) -> Sprite2D:
	var sprite := Sprite2D.new()
	var atlas := AtlasTexture.new()
	atlas.atlas = load(texture_path)
	atlas.region = Rect2(Vector2(frame * frame_size.x, 0), Vector2(frame_size))
	sprite.texture = atlas
	sprite.position = world_position
	props.add_child(sprite)
	return sprite

func _setup_collisions() -> void:
	_add_collision_rect(Vector2(MAP_SIZE.x * TILE_SIZE * 0.5, TILE_SIZE * 0.5), Vector2(MAP_SIZE.x * TILE_SIZE, TILE_SIZE))
	_add_collision_rect(Vector2(MAP_SIZE.x * TILE_SIZE * 0.5, (MAP_SIZE.y - 0.5) * TILE_SIZE), Vector2(MAP_SIZE.x * TILE_SIZE, TILE_SIZE))
	_add_collision_rect(Vector2(TILE_SIZE * 0.5, MAP_SIZE.y * TILE_SIZE * 0.5), Vector2(TILE_SIZE, MAP_SIZE.y * TILE_SIZE))
	_add_collision_rect(Vector2((MAP_SIZE.x - 0.5) * TILE_SIZE, MAP_SIZE.y * TILE_SIZE * 0.5), Vector2(TILE_SIZE, MAP_SIZE.y * TILE_SIZE))
	_add_collision_rect(Vector2(4.5, 13.5) * TILE_SIZE, Vector2(5, 5) * TILE_SIZE)
	_add_collision_rect(Vector2(6.5, 5.5) * TILE_SIZE, Vector2(5, 5) * TILE_SIZE)
	_add_collision_rect(Vector2(22, 9.5) * TILE_SIZE, Vector2(4, 1) * TILE_SIZE)
	_add_collision_rect(Vector2(27, 9.5) * TILE_SIZE, Vector2(4, 1) * TILE_SIZE)

func _add_collision_rect(center: Vector2, size: Vector2) -> void:
	var shape := RectangleShape2D.new()
	shape.size = size
	var collision := CollisionShape2D.new()
	collision.position = center
	collision.shape = shape
	collision_world.add_child(collision)

func _setup_interactions() -> void:
	interaction_points = [
		{"id": "aho", "position": Vector2(8.5, 8.1) * TILE_SIZE, "prompt": "Enter  和阿禾聊聊"},
		{"id": "ximu", "position": Vector2(7.7, 13.4) * TILE_SIZE, "prompt": "Enter  和溪木聊聊"},
		{"id": "xiaoman", "position": Vector2(11.2, 5.8) * TILE_SIZE, "prompt": "Enter  和小满聊聊"},
		{"id": "wind_chime", "position": Vector2(18.0, 8.0) * TILE_SIZE, "prompt": _wind_chime_prompt()},
		{"id": "wetland", "position": Vector2(7.3, 13.0) * TILE_SIZE, "prompt": _wetland_prompt()},
		{"id": "ecology", "position": Vector2(24.0, 9.5) * TILE_SIZE, "prompt": "Enter  进入生态园"}
	]

func _on_player_moved(world_position: Vector2) -> void:
	_update_nearby_interaction(world_position)

func _update_nearby_interaction(world_position: Vector2) -> void:
	if dialogue_panel.visible:
		return
	var nearest: Dictionary = {}
	var nearest_distance := 82.0
	for point in interaction_points:
		var distance := world_position.distance_to(point["position"])
		if distance < nearest_distance:
			nearest_distance = distance
			nearest = point
	active_interaction_id = str(nearest.get("id", ""))
	prompt_changed.emit(str(nearest.get("prompt", "")))

func _on_interaction_requested(_world_position: Vector2) -> void:
	match active_interaction_id:
		"ecology":
			get_tree().change_scene_to_file(M0_SCENE_PATH)
		"aho":
			_interact_aho()
		"ximu":
			_interact_ximu()
		"xiaoman":
			_interact_xiaoman()
		"wind_chime":
			_show_dialogue_title("wind_fixed" if world_session.repaired_locations.has(WorldSessionClass.REPAIR_WIND_CHIME) else "wind_broken")
		"wetland":
			_interact_wetland()

func _interact_aho() -> void:
	if world_session.v1_completed or world_session.season == WorldSessionClass.SEASON_LATE_AUTUMN:
		_show_dialogue_title("aho_late")
	elif world_session.repaired_locations.has(WorldSessionClass.REPAIR_WIND_CHIME):
		_show_dialogue_title("aho_repaired")
	elif world_session.begin_aho_request():
		_show_dialogue_title("aho_intro")
	else:
		_show_dialogue_title("aho_wait")

func _interact_ximu() -> void:
	if world_session.repaired_locations.has(WorldSessionClass.REPAIR_WETLAND):
		_show_dialogue_title("ximu_done")
	elif world_session.begin_ximu_request():
		_show_dialogue_title("ximu_intro")
	elif world_session.active_request == WorldSessionClass.REQUEST_XIMU_WETLAND:
		_show_dialogue_title("ximu_wait")
	else:
		_show_dialogue_title("ximu_before")

func _interact_xiaoman() -> void:
	if world_session.v1_completed:
		_show_dialogue_title("xiaoman_complete")
	elif world_session.active_request == WorldSessionClass.REQUEST_CELEBRATE:
		pending_v1_completion = true
		_show_dialogue_title("xiaoman_finish")
	elif world_session.active_request == WorldSessionClass.REQUEST_XIMU_WETLAND:
		_show_dialogue_title("xiaoman_wait")
	else:
		_show_dialogue_title("xiaoman_early")

func _interact_wetland() -> void:
	if world_session.repaired_locations.has(WorldSessionClass.REPAIR_WETLAND):
		_show_dialogue_title("wetland_repaired")
	elif world_session.active_request != WorldSessionClass.REQUEST_XIMU_WETLAND:
		_show_dialogue_title("wetland_locked")
	elif world_session.repair_wetland(farm_session):
		_show_dialogue_title("wetland_repaired")
	else:
		_show_dialogue_title("wetland_not_ready")

func _show_dialogue_title(title: String) -> void:
	player.controls_enabled = false
	player.velocity = Vector2.ZERO
	prompt_panel.hide()
	current_dialogue_line = await dialogue_resource.get_next_dialogue_line(title, [world_session])
	_release_dialogue_resource_cycles()
	_show_current_dialogue_line()

func _show_current_dialogue_line() -> void:
	if current_dialogue_line == null:
		_close_dialogue()
		return
	speaker_label.text = current_dialogue_line.character
	dialogue_label.text = current_dialogue_line.text
	dialogue_panel.show()

func _advance_dialogue() -> void:
	if current_dialogue_line == null or current_dialogue_line.next_id.is_empty():
		_close_dialogue()
		return
	var next_id := current_dialogue_line.next_id
	current_dialogue_line.extra_game_states.clear()
	current_dialogue_line = await dialogue_resource.get_next_dialogue_line(next_id, [world_session])
	_release_dialogue_resource_cycles()
	_show_current_dialogue_line()

func _close_dialogue() -> void:
	if current_dialogue_line != null:
		current_dialogue_line.extra_game_states.clear()
	current_dialogue_line = null
	dialogue_panel.hide()
	player.controls_enabled = true
	if pending_v1_completion:
		pending_v1_completion = false
		world_session.complete_v1()
	_update_nearby_interaction(player.global_position)

func _release_dialogue_resource_cycles() -> void:
	# Dialogue Manager 3.10.5 adds a transient self-reference while resolving direct API lines.
	for line_data_value in dialogue_resource.lines.values():
		var line_data: Dictionary = line_data_value
		line_data.erase("resource")

func _on_world_state_changed(_snapshot: Dictionary) -> void:
	_populate_map()
	_setup_props()
	_setup_interactions()
	_refresh_hud()
	_update_nearby_interaction(player.global_position)

func _refresh_hud() -> void:
	var late_autumn: bool = world_session.season == WorldSessionClass.SEASON_LATE_AUTUMN
	location_changed.emit("回响小镇", "%s · 晴朗的午后" % ("晚秋" if late_autumn else "初秋"))
	objective_label.text = world_session.objective_text(farm_session)
	progress_label.text = world_session.progress_text()

func _wind_chime_prompt() -> String:
	return "Enter  聆听修好的风铃" if world_session.repaired_locations.has(WorldSessionClass.REPAIR_WIND_CHIME) else "Enter  查看沉默的风铃"

func _wetland_prompt() -> String:
	return "Enter  走上湿地栈桥" if world_session.repaired_locations.has(WorldSessionClass.REPAIR_WETLAND) else "Enter  检查旧栈桥"

func _plant_definition_count() -> int:
	var count := 0
	for definition_value in farm_session.definitions.values():
		var definition: LifeDefinition = definition_value
		if definition.life_type == "plant":
			count += 1
	return count

func _on_location_changed(title: String, subtitle: String) -> void:
	location_label.text = title
	day_label.text = subtitle

func _on_prompt_changed(text: String) -> void:
	prompt_label.text = text
	prompt_panel.visible = not text.is_empty()
