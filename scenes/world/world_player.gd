class_name WorldPlayer
extends CharacterBody2D

signal moved(world_position: Vector2)
signal interaction_requested(world_position: Vector2)

const FRAME_SIZE := Vector2i(48, 72)
const MOVE_SPEED := 150.0
const INTERACTION_DISTANCE := 54.0

@export var movement_bounds := Rect2(72, 72, 1296, 720)
var controls_enabled := true
var facing := Vector2.DOWN

@onready var sprite: AnimatedSprite2D = $Sprite

func _ready() -> void:
	_setup_animations()
	sprite.play("down")
	sprite.pause()

func _physics_process(_delta: float) -> void:
	var previous_position := position
	var input_vector := Vector2.ZERO
	if controls_enabled:
		input_vector = Input.get_vector("move_left", "move_right", "move_up", "move_down")
	velocity = input_vector.normalized() * MOVE_SPEED
	move_and_slide()
	position.x = clampf(position.x, movement_bounds.position.x, movement_bounds.end.x)
	position.y = clampf(position.y, movement_bounds.position.y, movement_bounds.end.y)
	_update_animation(input_vector)
	if not position.is_equal_approx(previous_position):
		moved.emit(global_position)

func _unhandled_input(event: InputEvent) -> void:
	if controls_enabled and event.is_action_pressed("ui_accept"):
		interaction_requested.emit(global_position + facing * INTERACTION_DISTANCE)
		get_viewport().set_input_as_handled()

func _setup_animations() -> void:
	var texture: Texture2D = load("res://assets/v1/player.png")
	var frames := SpriteFrames.new()
	frames.remove_animation("default")
	var directions := ["down", "left", "right", "up"]
	for row in range(directions.size()):
		var animation_name: String = directions[row]
		frames.add_animation(animation_name)
		frames.set_animation_speed(animation_name, 5.0)
		frames.set_animation_loop(animation_name, true)
		for column in range(2):
			var atlas := AtlasTexture.new()
			atlas.atlas = texture
			atlas.region = Rect2(Vector2(column * FRAME_SIZE.x, row * FRAME_SIZE.y), Vector2(FRAME_SIZE))
			frames.add_frame(animation_name, atlas)
	sprite.sprite_frames = frames

func _update_animation(input_vector: Vector2) -> void:
	if input_vector != Vector2.ZERO:
		if abs(input_vector.x) > abs(input_vector.y):
			facing = Vector2.RIGHT if input_vector.x > 0 else Vector2.LEFT
		else:
			facing = Vector2.DOWN if input_vector.y > 0 else Vector2.UP
	var animation_name := _facing_animation()
	if sprite.animation != animation_name:
		sprite.play(animation_name)
	if input_vector == Vector2.ZERO:
		sprite.pause()
		sprite.frame = 0
	elif not sprite.is_playing():
		sprite.play(animation_name)

func _facing_animation() -> String:
	if facing == Vector2.LEFT:
		return "left"
	if facing == Vector2.RIGHT:
		return "right"
	if facing == Vector2.UP:
		return "up"
	return "down"
