# 玩家控制脚本
extends CharacterBody2D

const CharacterAnimationFactoryScript = preload("res://scripts/character_animation_factory.gd")

# 移动速度
@export var speed: float = 200.0
@export var character_texture: Texture2D

# 当前可交互的NPC
var nearby_npc: Node = null
var nearby_npcs: Array[Node] = []

# 交互状态 (交互时禁用移动)
var is_interacting: bool = false
var facing: StringName = &"down"

# 节点引用
@onready var animated_sprite: AnimatedSprite2D = $AnimatedSprite2D
@onready var camera: Camera2D = $Camera2D

# 音效引用 ⭐ 
@onready var interact_sound: AudioStreamPlayer = null  # 交互音效
@onready var running_sound: AudioStreamPlayer = null  # 走路音效

# 走路音效状态 ⭐ 
var is_playing_running_sound: bool = false
var footstep_timer := 0.0

# A softer, less mechanical cadence keeps repeated footsteps from dominating
# the calm office ambience. Keeping the tuning together here makes the feel
# easy to adjust without replacing the licensed source asset.
const FOOTSTEP_BASE_INTERVAL := 0.38
const FOOTSTEP_MIN_INTERVAL := 0.30
const FOOTSTEP_MAX_INTERVAL := 0.56
const FOOTSTEP_PITCH_MIN := 0.985
const FOOTSTEP_PITCH_MAX := 1.015
const FOOTSTEP_BASE_GAIN_DB := -18.0
const FOOTSTEP_GAIN_VARIATION_DB := 1.25

func _ready() -> void:
	# 添加到player组 (重要!NPC需要通过这个组来识别玩家)
	add_to_group("player")
	if character_texture != null:
		animated_sprite.sprite_frames = CharacterAnimationFactoryScript.create_frames(character_texture)

	# 获取音效节点 (可选,如果不存在也不会报错) ⭐ 
	interact_sound = get_node_or_null("InteractSound")
	running_sound = get_node_or_null("RunningSound")

	if interact_sound:
		print("[INFO] 玩家交互音效已启用")
	else:
		print("[WARN] 玩家没有InteractSound节点,交互音效已禁用")

	if running_sound:
		# Keep the source quiet even before the first step is triggered. Runtime
		# variation is deliberately tiny so repeated steps stay behind the music.
		running_sound.volume_db = FOOTSTEP_BASE_GAIN_DB
		running_sound.pitch_scale = 1.0
		running_sound.finished.connect(_on_running_sound_finished)
		print("[INFO] 玩家走路音效已启用")
	else:
		print("[WARN] 玩家没有RunningSound节点,走路音效已禁用")

	Config.log_info("玩家初始化完成")
	# 启用相机
	camera.enabled = true
	# 播放默认动画
	_play_idle_animation()

func _draw() -> void:
	# A small pixel-style contact shadow keeps the character grounded on the map.
	draw_set_transform(Vector2(0, 35), 0.0, Vector2(1.0, 0.42))
	draw_circle(Vector2.ZERO, 15.0, Color(0.04, 0.07, 0.06, 0.28))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

func _physics_process(delta: float):
	footstep_timer = maxf(footstep_timer - delta, 0.0)
	z_index = clampi(roundi(global_position.y), 0, 1000)
	if nearby_npcs.size() > 1:
		_refresh_nearby_npc()
	# 如果正在交互,禁用移动
	if is_interacting:
		velocity = Vector2.ZERO
		move_and_slide()
		_play_work_animation()
		# 停止走路音效 ⭐ 
		stop_running_sound()
		return

	# 获取输入方向
	var input_direction = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")

	# 设置速度
	velocity = input_direction * speed

	# 移动
	move_and_slide()

	# 更新动画和朝向
	update_animation(input_direction)

	# 更新走路音效 ⭐ 
	update_running_sound(input_direction)

func update_animation(direction: Vector2):
	"""更新角色动画 (支持4方向)"""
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
			CharacterAnimationFactoryScript.set_walk_speed(animated_sprite.sprite_frames, animation, speed)
		animated_sprite.flip_h = false
		animated_sprite.play(animation)

func _play_idle_animation() -> void:
	_play_directional_animation(&"idle")

func _play_work_animation() -> void:
	_play_directional_animation(&"work")

func _input(event: InputEvent):
	# 按E键与NPC交互
	# 检查E键 (KEY_E = 69)
	if event is InputEventKey:
		if event.pressed and not event.echo:
			# 调试: 打印所有按键
			print("[DEBUG] 按键: ", event.keycode, " (E=69, Enter=4194309)")

			if event.keycode == KEY_E or event.keycode == KEY_ENTER or event.is_action_pressed("ui_accept"):
				print("[DEBUG] 检测到E键, nearby_npc=", nearby_npc)
				if nearby_npc != null:
					interact_with_npc()
					print("[INFO] E键触发交互")
				else:
					print("[WARN] 没有附近的NPC可以交互")

func interact_with_npc():
	"""与附近的NPC交互"""
	if nearby_npc != null:
		# 播放交互音效 ⭐ 
		if interact_sound:
			interact_sound.play()

		Config.log_info("与NPC交互: " + nearby_npc.npc_name)
		# 发送信号给对话系统
		get_tree().call_group("dialogue_system", "start_dialogue", nearby_npc.npc_name)

func register_nearby_npc(npc: Node) -> void:
	if not is_instance_valid(npc) or nearby_npcs.has(npc):
		return
	nearby_npcs.append(npc)
	_refresh_nearby_npc()
	Config.log_info("进入NPC范围: " + npc.npc_name)

func unregister_nearby_npc(npc: Node) -> void:
	nearby_npcs.erase(npc)
	_refresh_nearby_npc()
	if is_instance_valid(npc):
		Config.log_info("离开NPC范围: " + npc.npc_name)

func set_nearby_npc(npc: Node) -> void:
	"""兼容旧调用；新交互区应使用 register/unregister。"""
	nearby_npcs.clear()
	if is_instance_valid(npc):
		nearby_npcs.append(npc)
	_refresh_nearby_npc()

func _refresh_nearby_npc() -> void:
	for index in range(nearby_npcs.size() - 1, -1, -1):
		if not is_instance_valid(nearby_npcs[index]):
			nearby_npcs.remove_at(index)

	nearby_npc = null
	var nearest_distance := INF
	for npc in nearby_npcs:
		var distance := global_position.distance_squared_to(npc.global_position)
		if distance < nearest_distance:
			nearest_distance = distance
			nearby_npc = npc

func get_nearby_npc() -> Node:
	"""获取附近的NPC"""
	return nearby_npc

func set_interacting(interacting: bool):
	"""设置交互状态"""
	is_interacting = interacting
	if interacting:
		print("[INFO] 🔒 玩家进入交互状态,移动已禁用")
		# 停止走路音效 ⭐ 
		stop_running_sound()
	else:
		print("[INFO] 🔓 玩家退出交互状态,移动已启用")

# ⭐ 更新走路音效
func update_running_sound(direction: Vector2) -> void:
	"""更新走路音效"""
	if running_sound == null:
		return

	if direction.length() > 0:
		var cadence := clampf(FOOTSTEP_BASE_INTERVAL * 200.0 / maxf(speed, 1.0), FOOTSTEP_MIN_INTERVAL, FOOTSTEP_MAX_INTERVAL)
		if footstep_timer <= 0.0 and not running_sound.playing:
			running_sound.pitch_scale = randf_range(FOOTSTEP_PITCH_MIN, FOOTSTEP_PITCH_MAX)
			running_sound.volume_db = FOOTSTEP_BASE_GAIN_DB + randf_range(-FOOTSTEP_GAIN_VARIATION_DB, FOOTSTEP_GAIN_VARIATION_DB)
			running_sound.play()
			is_playing_running_sound = true
			footstep_timer = cadence
	else:
		footstep_timer = 0.0
		stop_running_sound()

# ⭐ 停止走路音效
func stop_running_sound() -> void:
	"""停止走路音效"""
	if running_sound and is_playing_running_sound:
		running_sound.stop()
		is_playing_running_sound = false
	footstep_timer = 0.0

func _on_running_sound_finished() -> void:
	is_playing_running_sound = false
