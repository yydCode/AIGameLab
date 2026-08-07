# NPC脚本
extends CharacterBody2D  # ⭐ 改为CharacterBody2D

const CharacterAnimationFactoryScript = preload("res://scripts/character_animation_factory.gd")

signal command_action_completed(action_id: int)
signal command_collaboration_requested(action_id: int, visitor_name: String, target_name: String)

# NPC信息
@export var npc_name: String = "张三"
@export var npc_title: String = "Python工程师"

# NPC外观配置
@export var character_texture: Texture2D

# NPC移动配置 ⭐ 
@export var move_speed: float = 50.0  # 移动速度
@export var wander_enabled: bool = true  # 是否启用巡逻
@export var wander_range: float = 200.0  # 巡逻范围
@export var wander_interval_min: float = 3.0  # 最小巡逻间隔(秒)
@export var wander_interval_max: float = 8.0  # 最大巡逻间隔(秒)

# 当前对话内容(从后端获取)
var current_dialogue: String = ""

# 节点引用
@onready var animated_sprite: AnimatedSprite2D = $AnimatedSprite2D
@onready var interaction_area: Area2D = $InteractionArea
@onready var name_label: Label = $NameLabel
@onready var dialogue_label: Label = $DialogueLabel
@onready var navigation_agent: NavigationAgent2D = $NavigationAgent2D

# 交互提示 (可选节点,如果不存在也不会报错)
var interaction_hint: Label = null

# 玩家引用
var player: Node = null

# 巡逻相关变量 ⭐ 
var wander_target: Vector2 = Vector2.ZERO  # 巡逻目标位置
var wander_timer: float = 0.0  # 巡逻计时器
var is_wandering: bool = false  # 是否正在巡逻
var is_interacting: bool = false  # 是否正在与玩家交互
var is_collaborating: bool = false  # 是否正在与其他NPC协作
var spawn_position: Vector2 = Vector2.ZERO  # 出生位置
var command_action_id: int = -1
var command_target: Node2D = null
var command_collaborating := false
var activity_phase := 0.0
var guidance_active := false
var facing: StringName = &"down"
var dialogue_activity_remaining := 0.0
var navigation_target := Vector2.ZERO
var has_navigation_target := false
var navigation_provider: Node = null
var navigation_path := PackedVector2Array()
var navigation_path_index := 0
var navigation_motion_requested := false
var navigation_move_speed := 0.0
var stuck_elapsed := 0.0
var repath_attempts := 0
var last_progress_position := Vector2.ZERO

const COMMAND_MOVE_SPEED := 120.0
const NAVIGATION_FOOT_OFFSET := Vector2(0, 27)
const NAVIGATION_TARGET_REFRESH_DISTANCE := 12.0
const NAVIGATION_PROGRESS_DISTANCE := 1.0
const NAVIGATION_STUCK_TIMEOUT := 1.25
const MAX_REPATH_ATTEMPTS := 3

func _ready() -> void:
	# 添加到npcs组 ⭐ 
	add_to_group("npcs")

	# 设置NPC名字
	name_label.text = "%s · %s" % [npc_name, npc_title]
	name_label.offset_left = -76.0
	name_label.offset_right = 76.0
	name_label.offset_top = -66.0
	name_label.offset_bottom = -42.0
	name_label.add_theme_font_size_override("font_size", 12)
	name_label.add_theme_color_override("font_color", Color("f0e7d5"))
	name_label.add_theme_color_override("font_outline_color", Color("10161d"))
	name_label.add_theme_constant_override("outline_size", 4)
	name_label.visible = false

	# 连接交互区域信号
	interaction_area.body_entered.connect(_on_body_entered)
	interaction_area.body_exited.connect(_on_body_exited)
	navigation_agent.velocity_computed.connect(_on_navigation_velocity_computed)
	navigation_agent.max_speed = maxf(move_speed, COMMAND_MOVE_SPEED)
	navigation_provider = get_tree().get_first_node_in_group("office_navigation_provider")

	# 初始化对话标签
	dialogue_label.text = ""
	dialogue_label.visible = false

	# 尝试获取交互提示节点 (可选)
	interaction_hint = get_node_or_null("InteractionHint")
	if interaction_hint:
		interaction_hint.text = "按E交互"
		interaction_hint.visible = false
		print("[INFO] NPC交互提示已启用: ", npc_name)
	else:
		print("[WARN] NPC没有InteractionHint节点,交互提示已禁用: ", npc_name)

	# 从许可清晰的角色图集构建统一动画。
	if character_texture != null:
		animated_sprite.sprite_frames = CharacterAnimationFactoryScript.create_frames(character_texture)
		print("[INFO] NPC使用自定义精灵: ", npc_name)

	# 播放默认动画
	_play_idle_animation()

	# 记录出生位置 ⭐ 
	spawn_position = global_position
	last_progress_position = global_position

	# 初始化巡逻计时器 ⭐ 
	if wander_enabled:
		wander_timer = randf_range(wander_interval_min, wander_interval_max)
		choose_new_wander_target()

	Config.log_info("NPC初始化: " + npc_name)

func _on_body_entered(body: Node2D):
	"""玩家进入交互范围"""
	if not body.is_in_group("player"):
		return
	player = body
	if player.has_method("register_nearby_npc"):
		player.register_nearby_npc(self)
	else:
		push_warning("玩家缺少 register_nearby_npc 方法")
	show_interaction_hint()

func _on_body_exited(body: Node2D):
	"""玩家离开交互范围"""
	if not body.is_in_group("player"):
		return
	if player != null and player.has_method("unregister_nearby_npc"):
		player.unregister_nearby_npc(self)
	player = null
	hide_interaction_hint()

func show_interaction_hint():
	"""显示交互提示"""
	name_label.visible = true
	if interaction_hint:
		interaction_hint.visible = true
		print("[INFO] 显示交互提示: ", npc_name)

func hide_interaction_hint():
	"""隐藏交互提示"""
	name_label.visible = false
	if interaction_hint:
		interaction_hint.visible = false
		print("[INFO] 隐藏交互提示: ", npc_name)

func update_dialogue(dialogue: String):
	"""更新NPC对话内容"""
	current_dialogue = dialogue
	dialogue_label.text = dialogue
	dialogue_label.visible = true
	dialogue_activity_remaining = 1.6
	_play_work_animation()

	# 10秒后隐藏对话 (增加显示时间)
	await get_tree().create_timer(10.0).timeout
	dialogue_label.visible = false

func get_npc_name() -> String:
	return npc_name

func get_npc_title() -> String:
	return npc_title

func set_guidance_active(active: bool) -> void:
	guidance_active = active
	if not guidance_active:
		modulate = Color.WHITE

func _update_guidance_visual() -> void:
	if not guidance_active:
		return
	var pulse := 0.82 + sin(activity_phase * 3.0) * 0.18
	modulate = Color(1.0, 0.94, 0.7, pulse)

# ⭐ 物理更新 - 处理移动
func _physics_process(delta: float):
	"""物理更新 - 处理移动"""
	activity_phase = fmod(activity_phase + delta, TAU)
	dialogue_activity_remaining = maxf(dialogue_activity_remaining - delta, 0.0)
	z_index = clampi(roundi(global_position.y), 0, 1000)
	_update_guidance_visual()
	queue_redraw()
	navigation_motion_requested = false
	# A player can remain inside an NPC's interaction area while issuing an
	# instruction. The command must take precedence so proximity cannot freeze it.
	if command_target != null:
		_process_command_movement(delta)
		return

	# 如果正在与玩家交互,停止移动
	if is_interacting or is_collaborating:
		_stop_navigation_motion()
		_play_work_animation()
		return

	# 如果未启用巡逻,不移动
	if not wander_enabled:
		_stop_navigation_motion()
		_play_idle_animation()
		return

	# 更新巡逻计时器
	wander_timer -= delta

	# 如果计时器结束,选择新目标并开始移动
	if wander_timer <= 0:
		choose_new_wander_target()
		wander_timer = randf_range(wander_interval_min, wander_interval_max)

	# 如果正在巡逻,移动到目标
	if is_wandering:
		# 检查是否到达目标
		if global_position.distance_to(wander_target) < 10:
			# 到达目标,停止移动
			is_wandering = false
			_stop_navigation_motion(true)
			_play_idle_animation()
		else:
			_update_navigation_progress(delta, wander_target)
			_request_navigation_motion(wander_target, move_speed)
	else:
		# 停止移动
		_stop_navigation_motion()
		if dialogue_activity_remaining > 0.0:
			_play_work_animation()
		else:
			_play_idle_animation()

# ⭐ 选择新的巡逻目标
func choose_new_wander_target():
	"""选择新的巡逻目标"""
	# 在出生位置附近随机选择一个点
	var offset = Vector2(
		randf_range(-wander_range, wander_range),
		randf_range(0.0, wander_range * 0.55)
	)
	wander_target = spawn_position + offset
	if navigation_provider and navigation_provider.has_method("get_closest_walkable_position"):
		var target_foot: Vector2 = wander_target + NAVIGATION_FOOT_OFFSET
		wander_target = navigation_provider.get_closest_walkable_position(target_foot) - NAVIGATION_FOOT_OFFSET
	is_wandering = true

	Config.log_info("NPC %s 选择新目标: %s" % [npc_name, wander_target])

# ⭐ 更新动画
func update_animation(direction: Vector2):
	"""更新动画"""
	if animated_sprite.sprite_frames == null:
		return
	if direction.length() > 0:
		if abs(direction.x) > abs(direction.y):
			facing = &"right" if direction.x > 0 else &"left"
		else:
			facing = &"down" if direction.y > 0 else &"up"
		_play_directional_animation(&"walk")
	else:
		_play_idle_animation()

func _play_directional_animation(prefix: StringName) -> void:
	if animated_sprite.sprite_frames == null:
		return
	var animation := StringName("%s_%s" % [prefix, facing])
	if animated_sprite.sprite_frames.has_animation(animation):
		if prefix == &"walk":
			CharacterAnimationFactoryScript.set_walk_speed(
				animated_sprite.sprite_frames,
				animation,
				maxf(velocity.length(), move_speed),
			)
		animated_sprite.flip_h = false
		animated_sprite.play(animation)

func _play_idle_animation() -> void:
	_play_directional_animation(&"idle")

func _play_work_animation() -> void:
	_play_directional_animation(&"work")

func _draw() -> void:
	# Match the player shadow so all actors share the same ground contact cue.
	draw_set_transform(Vector2(0, 39), 0.0, Vector2(1.0, 0.42))
	draw_circle(Vector2.ZERO, 15.0, Color(0.04, 0.07, 0.06, 0.28))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if guidance_active:
		var accent := _role_accent()
		var alpha := 0.68 + sin(activity_phase * 3.0) * 0.18
		draw_circle(Vector2(27, -25), 4.0, Color("10161dcc"))
		draw_circle(Vector2(27, -25), 2.0, Color(accent, alpha))

func _role_accent() -> Color:
	if "产品" in npc_title:
		return Color("8dbb78")
	if "设计" in npc_title:
		return Color("bb9fc9")
	return Color("62c2bd")

func _draw_role_marker(accent: Color) -> void:
	var center := Vector2(-27, -25)
	draw_circle(center, 7.0, Color("101820e8"))
	if "产品" in npc_title:
		draw_rect(Rect2(center + Vector2(-3, -4), Vector2(6, 8)), accent, false, 2.0)
		draw_line(center + Vector2(-2, -1), center + Vector2(2, -1), accent, 1.0)
	elif "设计" in npc_title:
		draw_circle(center + Vector2(-2, 0), 2.0, accent)
		draw_circle(center + Vector2(2, -2), 1.5, Color("f2c66d"))
		draw_circle(center + Vector2(2, 2), 1.5, Color("e8a15c"))
	else:
		draw_rect(Rect2(center + Vector2(-4, -3), Vector2(8, 6)), accent, false, 2.0)
		draw_line(center + Vector2(-2, 0), center + Vector2(1, 0), accent, 1.0)

# ⭐ 设置交互状态
func set_interacting(interacting: bool):
	"""设置交互状态"""
	is_interacting = interacting
	if interacting:
		Config.log_info("NPC %s 进入交互状态,停止移动" % npc_name)
	else:
		Config.log_info("NPC %s 退出交互状态,恢复移动" % npc_name)

func start_go_to_npc(action: Dictionary, target: Node2D) -> void:
	command_action_id = int(action.get("id", -1))
	command_target = target
	is_wandering = false
	_reset_navigation_progress()
	update_dialogue("正在去找" + str(action.get("target_npc", "同事")) + "。")

func is_executing_action(action_id: int) -> bool:
	return command_action_id == action_id and command_target != null

func _process_command_movement(delta: float) -> void:
	if command_collaborating:
		_stop_navigation_motion()
		_play_work_animation()
		return
	var destination := command_target.global_position
	# NPC collision bodies cannot overlap. Treat a nearby colleague as reached
	# once they are inside natural conversation range rather than forcing overlap.
	if global_position.distance_to(destination) <= 72.0:
		if not command_collaborating:
			_begin_collaboration()
		return
	_update_navigation_progress(delta, destination)
	_request_navigation_motion(destination, maxf(move_speed, COMMAND_MOVE_SPEED))

func _request_navigation_motion(target_body_position: Vector2, speed: float) -> void:
	if navigation_provider == null:
		navigation_provider = get_tree().get_first_node_in_group("office_navigation_provider")
	if navigation_provider == null:
		velocity = Vector2.ZERO
		return
	if not has_navigation_target or navigation_target.distance_to(target_body_position) > NAVIGATION_TARGET_REFRESH_DISTANCE:
		navigation_target = target_body_position
		has_navigation_target = true
		_refresh_navigation_path(target_body_position)
	while (
		navigation_path_index < navigation_path.size()
		and (global_position + NAVIGATION_FOOT_OFFSET).distance_to(navigation_path[navigation_path_index])
		<= navigation_agent.path_desired_distance
	):
		navigation_path_index += 1
	if navigation_path_index >= navigation_path.size():
		velocity = Vector2.ZERO
		return
	var next_path_position: Vector2 = navigation_path[navigation_path_index]
	var direction: Vector2 = (global_position + NAVIGATION_FOOT_OFFSET).direction_to(next_path_position)
	if direction.is_zero_approx():
		velocity = Vector2.ZERO
		return
	navigation_motion_requested = true
	navigation_move_speed = speed
	navigation_agent.max_speed = speed
	var desired_velocity: Vector2 = _apply_local_avoidance(direction * speed, speed)
	if navigation_agent.avoidance_enabled:
		navigation_agent.velocity = desired_velocity
	else:
		_on_navigation_velocity_computed(desired_velocity)

func _apply_local_avoidance(desired_velocity: Vector2, speed: float) -> Vector2:
	var adjusted := desired_velocity
	for other in get_tree().get_nodes_in_group("npcs"):
		if other == self or not other is Node2D:
			continue
		var offset: Vector2 = global_position - other.global_position
		var distance := offset.length()
		if distance <= 0.001 or distance >= 44.0:
			continue
		var separation_strength := (44.0 - distance) / 44.0
		adjusted += offset / distance * speed * separation_strength * 0.85
	return adjusted.limit_length(speed)

func _refresh_navigation_path(target_body_position: Vector2) -> void:
	navigation_path = PackedVector2Array()
	navigation_path_index = 0
	if navigation_provider == null or not navigation_provider.has_method("get_navigation_path"):
		return
	var path_variant: Variant = navigation_provider.get_navigation_path(
		global_position + NAVIGATION_FOOT_OFFSET,
		target_body_position + NAVIGATION_FOOT_OFFSET,
	)
	if path_variant is PackedVector2Array:
		navigation_path = path_variant

func _on_navigation_velocity_computed(safe_velocity: Vector2) -> void:
	if not navigation_motion_requested:
		velocity = Vector2.ZERO
		return
	velocity = safe_velocity.limit_length(navigation_move_speed)
	move_and_slide()
	if velocity.is_zero_approx():
		_play_idle_animation()
	else:
		update_animation(velocity.normalized())

func _stop_navigation_motion(reset_target: bool = false) -> void:
	navigation_motion_requested = false
	velocity = Vector2.ZERO
	if navigation_agent.avoidance_enabled:
		navigation_agent.velocity = Vector2.ZERO
	if reset_target:
		has_navigation_target = false
		navigation_path = PackedVector2Array()
		navigation_path_index = 0

func _update_navigation_progress(delta: float, destination: Vector2) -> void:
	if global_position.distance_to(last_progress_position) >= NAVIGATION_PROGRESS_DISTANCE:
		last_progress_position = global_position
		stuck_elapsed = 0.0
		repath_attempts = 0
		return
	stuck_elapsed += delta
	if stuck_elapsed < NAVIGATION_STUCK_TIMEOUT:
		return
	stuck_elapsed = 0.0
	repath_attempts += 1
	has_navigation_target = false
	navigation_path = PackedVector2Array()
	navigation_path_index = 0
	if repath_attempts <= MAX_REPATH_ATTEMPTS:
		Config.log_info("NPC %s 卡住，重新规划路径 %d/%d" % [npc_name, repath_attempts, MAX_REPATH_ATTEMPTS])
		return
	# Keep the action alive, but reset local avoidance so a temporary crowd jam can clear.
	repath_attempts = 0
	navigation_agent.set_velocity_forced(Vector2.ZERO)
	navigation_target = destination

func _reset_navigation_progress() -> void:
	stuck_elapsed = 0.0
	repath_attempts = 0
	last_progress_position = global_position
	has_navigation_target = false
	navigation_path = PackedVector2Array()
	navigation_path_index = 0

func _begin_collaboration() -> void:
	command_collaborating = true
	_stop_navigation_motion(true)
	set_collaborating(true)
	if command_target and command_target.has_method("set_collaborating"):
		command_target.set_collaborating(true)
	update_dialogue("正在与" + command_target.npc_name + "沟通…")
	if command_target and command_target.has_method("update_dialogue"):
		command_target.update_dialogue("正在与" + npc_name + "沟通…")
	command_collaboration_requested.emit(command_action_id, npc_name, command_target.npc_name)

func present_ai_collaboration(dialogue: Array) -> void:
	if not command_collaborating or command_target == null:
		return
	var visitor_line := _collaboration_line(dialogue, npc_name)
	var host_line := _collaboration_line(dialogue, command_target.npc_name)
	if visitor_line.is_empty() or host_line.is_empty():
		fail_ai_collaboration("协作对话内容不完整")
		return
	update_dialogue(visitor_line)
	await get_tree().create_timer(2.4).timeout
	if command_target and command_target.has_method("update_dialogue"):
		command_target.update_dialogue(host_line)
	await get_tree().create_timer(2.8).timeout
	_finish_collaboration()

func fail_ai_collaboration(error_message: String) -> void:
	update_dialogue("协作对话暂时无法生成。")
	push_warning("NPC协作对话失败: " + error_message)
	await get_tree().create_timer(2.0).timeout
	_finish_collaboration()

func _finish_collaboration() -> void:
	var completed_id := command_action_id
	if command_target and command_target.has_method("set_collaborating"):
		command_target.set_collaborating(false)
	set_collaborating(false)
	command_action_id = -1
	command_target = null
	command_collaborating = false
	_reset_navigation_progress()
	command_action_completed.emit(completed_id)

func _collaboration_line(dialogue: Array, speaker: String) -> String:
	for line in dialogue:
		if line is Dictionary and str(line.get("speaker", "")) == speaker:
			return str(line.get("text", "")).strip_edges()
	return ""

func set_collaborating(active: bool) -> void:
	is_collaborating = active
	velocity = Vector2.ZERO
	if active:
		_play_work_animation()
	else:
		_play_idle_animation()
