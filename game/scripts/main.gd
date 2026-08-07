# 主场景脚本
extends Node2D

# NPC节点引用
@onready var npc_zhang: Node2D = $NPCs/NPC_Zhang
@onready var npc_li: Node2D = $NPCs/NPC_Li
@onready var npc_wang: Node2D = $NPCs/NPC_Wang
@onready var background_music: AudioStreamPlayer = $BackgroundMusic

# API客户端
var api_client: Node = null
const GameHUD = preload("res://scripts/game_hud.gd")
const TokenHUD = preload("res://scripts/token_hud.gd")
const SettingsHUD = preload("res://scripts/settings_hud.gd")
const WorldHUD = preload("res://scripts/world_hud.gd")
const DayNightController = preload("res://scripts/day_night_controller.gd")
const FirstDayBriefingHUD = preload("res://scripts/first_day_briefing_hud.gd")
var game_hud: CanvasLayer
var token_hud: CanvasLayer
var settings_hud: CanvasLayer
var world_hud: CanvasLayer
var day_night_controller: CanvasLayer
var first_day_briefing_hud: CanvasLayer
var model_configured := false

# NPC状态更新计时器
var status_update_timer: float = 0.0
var action_update_timer: float = 0.0
const ACTION_UPDATE_INTERVAL := 4.0

func _ready():
	print("[INFO] 主场景初始化")
	if background_music.stream is AudioStreamMP3:
		background_music.stream.loop = true
	day_night_controller = DayNightController.new()
	add_child(day_night_controller)
	game_hud = GameHUD.new()
	add_child(game_hud)
	token_hud = TokenHUD.new()
	add_child(token_hud)
	settings_hud = SettingsHUD.new()
	add_child(settings_hud)
	world_hud = WorldHUD.new()
	add_child(world_hud)
	first_day_briefing_hud = FirstDayBriefingHUD.new()
	first_day_briefing_hud.dialogue_requested.connect(_start_guided_dialogue)
	add_child(first_day_briefing_hud)
	
	# 获取API客户端
	api_client = get_node_or_null("/root/APIClient")
	if api_client:
		api_client.npc_status_received.connect(_on_npc_status_received)
		api_client.game_state_received.connect(_on_game_state_received)
		api_client.token_usage_received.connect(_on_token_usage_received)
		api_client.runtime_settings_received.connect(_on_runtime_settings_received)
		api_client.npc_action_received.connect(_on_npc_action_received)
		api_client.active_actions_received.connect(_on_active_actions_received)
		api_client.npc_collaboration_received.connect(_on_npc_collaboration_received)
		api_client.npc_collaboration_failed.connect(_on_npc_collaboration_failed)
		api_client.world_state_received.connect(_on_world_state_received)
		api_client.world_events_received.connect(_on_world_events_received)
		api_client.world_request_failed.connect(_on_world_request_failed)
		settings_hud.set_api_client(api_client)
		world_hud.set_api_client(api_client)
		
		# 立即获取一次NPC状态
		api_client.get_npc_status()
		api_client.get_game_state()
		api_client.get_token_usage()
		api_client.get_runtime_settings()
		api_client.get_active_actions()
		api_client.get_world_state()
	else:
		print("[ERROR] API客户端未找到")
	for npc in [npc_zhang, npc_li, npc_wang]:
		if npc.has_signal("command_action_completed"):
			npc.command_action_completed.connect(_on_npc_action_completed)
		if npc.has_signal("command_collaboration_requested"):
			npc.command_collaboration_requested.connect(_on_npc_collaboration_requested)

func _process(delta: float):
	# 定时更新NPC状态
	status_update_timer += delta
	if status_update_timer >= Config.NPC_STATUS_UPDATE_INTERVAL:
		status_update_timer = 0.0
		if api_client:
			api_client.get_npc_status()
	# Actions are persistent server state. Polling lets an interrupted game
	# resume a command without requiring the player to send the instruction again.
	action_update_timer += delta
	if action_update_timer >= ACTION_UPDATE_INTERVAL:
		action_update_timer = 0.0
		if api_client:
			api_client.get_active_actions()
			api_client.get_world_state()
			api_client.get_token_usage()

func _on_npc_status_received(dialogues: Dictionary):
	"""收到NPC状态更新"""
	print("[INFO] 更新NPC状态: ", dialogues)
	
	# 更新各个NPC的对话
	for npc_name in dialogues:
		var dialogue = dialogues[npc_name]
		update_npc_dialogue(npc_name, dialogue)

func _on_game_state_received(state: Dictionary):
	if game_hud and game_hud.has_method("update_game_state"):
		game_hud.update_game_state(state)

func _on_token_usage_received(usage: Dictionary):
	if token_hud and token_hud.has_method("update_usage"):
		token_hud.update_usage(usage)

func _on_runtime_settings_received(settings: Dictionary):
	if settings_hud and settings_hud.has_method("update_settings"):
		settings_hud.update_settings(settings)
	model_configured = bool(settings.get("configured", false))
	_set_model_availability(model_configured)
	if first_day_briefing_hud:
		first_day_briefing_hud.set_model_ready(model_configured)
	if token_hud:
		token_hud.visible = bool(settings.get("token_hud_visible", true))

func _set_model_availability(configured: bool) -> void:
	if settings_hud and settings_hud.has_method("set_model_configured"):
		settings_hud.set_model_configured(configured)
	for dialogue_system in get_tree().get_nodes_in_group("dialogue_system"):
		if dialogue_system.has_method("set_model_configured"):
			dialogue_system.set_model_configured(configured)

func _on_world_state_received(state: Dictionary):
	if day_night_controller and day_night_controller.has_method("update_time"):
		day_night_controller.update_time(state.get("time", {}))
	if world_hud:
		world_hud.update_world_state(state)
	if first_day_briefing_hud:
		first_day_briefing_hud.update_world_state(state)
	if npc_li and npc_li.has_method("set_guidance_active"):
		npc_li.set_guidance_active(
			model_configured
			and int(state.get("day", 0)) == 1
			and state.get("active_strategy", null) == null
		)

func _start_guided_dialogue(npc_name: String) -> void:
	for dialogue_system in get_tree().get_nodes_in_group("dialogue_system"):
		if dialogue_system.has_method("start_dialogue"):
			dialogue_system.start_dialogue(npc_name)
			return

func _on_world_events_received(events: Array):
	if world_hud:
		world_hud.update_timeline(events)

func _on_world_request_failed(error_message: String):
	if world_hud:
		world_hud.show_error(error_message)

func _on_active_actions_received(actions: Array):
	print("[INFO] 恢复NPC行动: ", actions.size(), " 条")
	for action_variant in actions:
		if action_variant is Dictionary:
			_on_npc_action_received(action_variant)

func _on_npc_action_received(action: Dictionary):
	if action.get("action_type", "") != "go_to_npc":
		return
	var actor = get_npc_node(str(action.get("npc_name", "")))
	var target = get_npc_node(str(action.get("target_npc", "")))
	if actor and target and actor != target and actor.has_method("start_go_to_npc"):
		if actor.has_method("is_executing_action") and actor.is_executing_action(int(action.get("id", -1))):
			return
		print("[INFO] 开始NPC行动: ", action)
		# A moving destination can make an arrival action chase forever. Reserve
		# the colleague at their current position until the short meeting ends.
		if target.has_method("set_collaborating"):
			target.set_collaborating(true)
		actor.start_go_to_npc(action, target, _route_between(actor.global_position, target.global_position))

func _route_between(origin: Vector2, destination: Vector2) -> Array[Vector2]:
	var origin_gate := _office_gate(origin)
	var destination_gate := _office_gate(destination)
	if origin_gate == destination_gate:
		return []
	var route: Array[Vector2] = []
	if origin_gate != Vector2.ZERO:
		route.append(origin_gate)
	route.append(Vector2(640, 340))
	if destination_gate != Vector2.ZERO:
		route.append(destination_gate)
	return route

func _office_gate(point: Vector2) -> Vector2:
	if point.x < 560.0 and point.y < 310.0:
		return Vector2(520, 300)
	if point.x > 700.0 and point.y < 310.0:
		return Vector2(760, 300)
	if point.x < 430.0 and point.y > 310.0:
		return Vector2(420, 480)
	if point.x > 850.0 and point.y > 310.0:
		return Vector2(850, 480)
	return Vector2.ZERO

func _on_npc_action_completed(action_id: int):
	if api_client and action_id > 0:
		api_client.complete_npc_action(action_id)

func _on_npc_collaboration_requested(action_id: int, _visitor_name: String, _target_name: String):
	if api_client and action_id > 0:
		api_client.generate_npc_collaboration(action_id)

func _on_npc_collaboration_received(action_id: int, dialogue: Array):
	for npc in [npc_zhang, npc_li, npc_wang]:
		if npc.has_method("is_executing_action") and npc.is_executing_action(action_id):
			npc.present_ai_collaboration(dialogue)
			return

func _on_npc_collaboration_failed(action_id: int, error_message: String):
	for npc in [npc_zhang, npc_li, npc_wang]:
		if npc.has_method("is_executing_action") and npc.is_executing_action(action_id):
			npc.fail_ai_collaboration(error_message)
			return

func update_npc_dialogue(npc_name: String, dialogue: String):
	"""更新指定NPC的对话"""
	var npc_node = get_npc_node(npc_name)
	if npc_node and npc_node.has_method("update_dialogue"):
		npc_node.update_dialogue(dialogue)

func get_npc_node(npc_name: String) -> Node2D:
	"""根据名字获取NPC节点"""
	match npc_name:
		"张三":
			return npc_zhang
		"李四":
			return npc_li
		"王五":
			return npc_wang
		_:
			return null
