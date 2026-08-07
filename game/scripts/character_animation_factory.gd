class_name CharacterAnimationFactory
extends RefCounted

const CELL_SIZE := Vector2(64.0, 64.0)
const WALK_FRAME_COUNT := 9
const WORK_FRAME_COUNT := 7
const HURT_FRAME_COUNT := 6
const WALK_SPEED := 10.0
const WORK_SPEED := 8.0
const MIN_WALK_SPEED := 5.5
const MAX_WALK_SPEED := 12.0

const DIRECTION_ROWS := {
	&"walk_up": 0,
	&"walk_left": 1,
	&"walk_down": 2,
	&"walk_right": 3,
}

const WORK_ROWS := {
	&"work_up": 4,
	&"work_left": 5,
	&"work_down": 6,
	&"work_right": 7,
}

const IDLE_ROWS := {
	&"idle_up": 0,
	&"idle_left": 1,
	&"idle_down": 2,
	&"idle_right": 3,
}


static func create_frames(texture: Texture2D) -> SpriteFrames:
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	_add_animation(frames, &"idle", texture, 2, 1, 1.0)
	for animation_name: StringName in IDLE_ROWS:
		_add_animation(frames, animation_name, texture, int(IDLE_ROWS[animation_name]), 1, 1.0)
	for animation_name: StringName in DIRECTION_ROWS:
		_add_animation(
			frames,
			animation_name,
			texture,
			int(DIRECTION_ROWS[animation_name]),
			WALK_FRAME_COUNT,
			WALK_SPEED,
		)
	for animation_name: StringName in WORK_ROWS:
		_add_animation(
			frames,
			animation_name,
			texture,
			int(WORK_ROWS[animation_name]),
			WORK_FRAME_COUNT,
			WORK_SPEED,
		)
	_add_animation(frames, &"hurt", texture, 8, HURT_FRAME_COUNT, 10.0, false)
	return frames


static func set_walk_speed(frames: SpriteFrames, animation: StringName, movement_speed: float) -> void:
	if frames == null or not frames.has_animation(animation):
		return
	# Slower NPCs should plant their feet instead of sliding through the loop.
	frames.set_animation_speed(animation, clampf(movement_speed / 12.0, MIN_WALK_SPEED, MAX_WALK_SPEED))


static func _add_animation(
	frames: SpriteFrames,
	animation_name: StringName,
	texture: Texture2D,
	row: int,
	frame_count: int,
	speed: float,
	loop := true,
) -> void:
	frames.add_animation(animation_name)
	frames.set_animation_loop(animation_name, loop)
	frames.set_animation_speed(animation_name, speed)
	for column in range(frame_count):
		var frame := AtlasTexture.new()
		frame.atlas = texture
		frame.region = Rect2(Vector2(column * 64, row * 64), CELL_SIZE)
		frames.add_frame(animation_name, frame)
