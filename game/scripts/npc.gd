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
var command_route: Array[Vector2] = []
var command_collaborating := false
var activity_phase := 0.0
var guidance_active := false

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
	name_label.add_theme_color_override("font_outline_color", Color("10161d"))
	name_label.add_theme_constant_override("outline_size", 4)

	# 连接交互区域信号
	interaction_area.body_entered.connect(_on_body_entered)
	interaction_area.body_exited.connect(_on_body_exited)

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
	if animated_sprite.sprite_frames != null and animated_sprite.sprite_frames.has_animation("idle"):
		animated_sprite.play("idle")

	# 记录出生位置 ⭐ 
	spawn_position = global_position

	# 初始化巡逻计时器 ⭐ 
	if wander_enabled:
		wander_timer = randf_range(wander_interval_min, wander_interval_max)
		choose_new_wander_target()

	Config.log_info("NPC初始化: " + npc_name)

func _on_body_entered(body: Node2D):
	"""玩家进入交互范围"""
	print("[DEBUG] NPC ", npc_name, " 检测到物体进入: ", body.name, " 是否在player组: ", body.is_in_group("player"))

	if body.is_in_group("player"):
		player = body
		print("[INFO] ✅ 玩家进入NPC范围: ", npc_name)

		if player.has_method("set_nearby_npc"):
			player.set_nearby_npc(self)
		else:
			print("[ERROR] 玩家没有set_nearby_npc方法!")

		# 显示提示
		show_interaction_hint()

func _on_body_exited(body: Node2D):
	"""玩家离开交互范围"""
	print("[DEBUG] NPC ", npc_name, " 检测到物体离开: ", body.name)

	if body.is_in_group("player"):
		print("[INFO] ❌ 玩家离开NPC范围: ", npc_name)

		if player != null and player.has_method("set_nearby_npc"):
			player.set_nearby_npc(null)
		player = null

		# 隐藏提示
		hide_interaction_hint()

func show_interaction_hint():
	"""显示交互提示"""
	if interaction_hint:
		interaction_hint.visible = true
		print("[INFO] 显示交互提示: ", npc_name)

func hide_interaction_hint():
	"""隐藏交互提示"""
	if interaction_hint:
		interaction_hint.visible = false
		print("[INFO] 隐藏交互提示: ", npc_name)

func update_dialogue(dialogue: String):
	"""更新NPC对话内容"""
	current_dialogue = dialogue
	dialogue_label.text = dialogue
	dialogue_label.visible = true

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
	z_index = clampi(roundi(global_position.y), 0, 1000)
	_update_guidance_visual()
	queue_redraw()
	# A player can remain inside an NPC's interaction area while issuing an
	# instruction. The command must take precedence so proximity cannot freeze it.
	if command_target != null:
		_process_command_movement()
		return

	# 如果正在与玩家交互,停止移动
	if is_interacting or is_collaborating:
		velocity = Vector2.ZERO
		move_and_slide()
		# 播放idle动画
		if animated_sprite.sprite_frames != null and animated_sprite.sprite_frames.has_animation("idle"):
			animated_sprite.play("idle")
		return

	# 如果未启用巡逻,不移动
	if not wander_enabled:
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
			velocity = Vector2.ZERO
			move_and_slide()
			# 播放idle动画
			if animated_sprite.sprite_frames != null and animated_sprite.sprite_frames.has_animation("idle"):
				animated_sprite.play("idle")
		else:
			# 继续移动到目标
			var direction = (wander_target - global_position).normalized()
			velocity = direction * move_speed
			move_and_slide()
			# 更新动画
			update_animation(direction)
	else:
		# 停止移动
		velocity = Vector2.ZERO
		move_and_slide()
		# 播放idle动画
		if animated_sprite.sprite_frames != null and animated_sprite.sprite_frames.has_animation("idle"):
			animated_sprite.play("idle")

# ⭐ 选择新的巡逻目标
func choose_new_wander_target():
	"""选择新的巡逻目标"""
	# 在出生位置附近随机选择一个点
	var offset = Vector2(
		randf_range(-wander_range, wander_range),
		randf_range(0.0, wander_range * 0.55)
	)
	wander_target = spawn_position + offset
	is_wandering = true

	Config.log_info("NPC %s 选择新目标: %s" % [npc_name, wander_target])

# ⭐ 更新动画
func update_animation(direction: Vector2):
	"""更新动画"""
	if animated_sprite.sprite_frames == null:
		return
	# 王五的精灵图只提供 default 帧序列；将其作为行走动画，
	# 并按水平方向翻转，避免行动时停在静止帧。
	if animated_sprite.sprite_frames.has_animation("default") and not (
		animated_sprite.sprite_frames.has_animation("walk") or
		animated_sprite.sprite_frames.has_animation("walk_left") or
		animated_sprite.sprite_frames.has_animation("walk_right") or
		animated_sprite.sprite_frames.has_animation("walk_up") or
		animated_sprite.sprite_frames.has_animation("walk_down")
	):
		animated_sprite.play("default")
		if abs(direction.x) > 0.05:
			animated_sprite.flip_h = direction.x < 0.0
		return

	if direction.length() > 0:
		# 移动动画
		if abs(direction.x) > abs(direction.y):
			# 左右移动
			if direction.x > 0:
				if animated_sprite.sprite_frames.has_animation("walk_right"):
					animated_sprite.play("walk_right")
				elif animated_sprite.sprite_frames.has_animation("walk"):
					animated_sprite.play("walk")
					animated_sprite.flip_h = false
			else:
				if animated_sprite.sprite_frames.has_animation("walk_left"):
					animated_sprite.play("walk_left")
				elif animated_sprite.sprite_frames.has_animation("walk"):
					animated_sprite.play("walk")
					animated_sprite.flip_h = true
		else:
			# 上下移动
			if direction.y > 0:
				if animated_sprite.sprite_frames.has_animation("walk_down"):
					animated_sprite.play("walk_down")
				elif animated_sprite.sprite_frames.has_animation("walk"):
					animated_sprite.play("walk")
			else:
				if animated_sprite.sprite_frames.has_animation("walk_up"):
					animated_sprite.play("walk_up")
				elif animated_sprite.sprite_frames.has_animation("walk"):
					animated_sprite.play("walk")
	else:
		# 静止动画
		if animated_sprite.sprite_frames.has_animation("idle"):
			animated_sprite.play("idle")

func _draw() -> void:
	if is_interacting or is_collaborating or command_target != null or is_wandering:
		return
	var accent := Color("57d3e6")
	if "产品" in npc_title:
		accent = Color("69d39b")
	elif "设计" in npc_title:
		accent = Color("d99ee8")
	var alpha := 0.55 + sin(activity_phase * 3.5) * 0.25
	draw_circle(Vector2(27, -25), 5.0, Color("10161dcc"))
	draw_circle(Vector2(27, -25), 3.0, Color(accent, alpha))
	draw_line(Vector2(-16, 39), Vector2(16, 39), Color("10161dcc"), 5.0)
	draw_line(Vector2(-14, 39), Vector2(-14 + 28.0 * (0.55 + alpha * 0.35), 39), accent, 2.0)

# ⭐ 设置交互状态
func set_interacting(interacting: bool):
	"""设置交互状态"""
	is_interacting = interacting
	if interacting:
		Config.log_info("NPC %s 进入交互状态,停止移动" % npc_name)
	else:
		Config.log_info("NPC %s 退出交互状态,恢复移动" % npc_name)

func start_go_to_npc(action: Dictionary, target: Node2D, route: Array[Vector2]) -> void:
	command_action_id = int(action.get("id", -1))
	command_target = target
	command_route = route.duplicate()
	is_wandering = false
	update_dialogue("正在去找" + str(action.get("target_npc", "同事")) + "。")

func is_executing_action(action_id: int) -> bool:
	return command_action_id == action_id and command_target != null

func _process_command_movement() -> void:
	var destination := command_target.global_position
	if not command_route.is_empty():
		destination = command_route[0]
	# NPC collision bodies cannot overlap. Treat a nearby colleague as reached
	# once they are inside natural conversation range rather than forcing overlap.
	if global_position.distance_to(destination) <= 72.0:
		if not command_route.is_empty():
			command_route.pop_front()
			return
		if not command_collaborating:
			_begin_collaboration()
		return
	var direction := (destination - global_position).normalized()
	velocity = direction * maxf(move_speed, 120.0)
	move_and_slide()
	update_animation(direction)

func _begin_collaboration() -> void:
	command_collaborating = true
	velocity = Vector2.ZERO
	move_and_slide()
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
	command_action_completed.emit(completed_id)

func _collaboration_line(dialogue: Array, speaker: String) -> String:
	for line in dialogue:
		if line is Dictionary and str(line.get("speaker", "")) == speaker:
			return str(line.get("text", "")).strip_edges()
	return ""

func set_collaborating(active: bool) -> void:
	is_collaborating = active
	velocity = Vector2.ZERO
	if animated_sprite.sprite_frames != null:
		if active and animated_sprite.sprite_frames.has_animation("default"):
			animated_sprite.play("default")
		elif animated_sprite.sprite_frames.has_animation("idle"):
			animated_sprite.play("idle")
