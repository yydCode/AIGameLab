class_name CharacterAnimationFactory
extends RefCounted

const CELL_SIZE := Vector2(64.0, 64.0)
const FRAME_COUNT := 4
const WALK_SPEED := 8.0

const DIRECTION_ROWS := {
	&"walk_down": 0,
	&"walk_left": 1,
	&"walk_right": 2,
	&"walk_up": 3,
}


static func create_frames(texture: Texture2D) -> SpriteFrames:
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	_add_animation(frames, &"idle", texture, 0, 1, 1.0)
	for animation_name: StringName in DIRECTION_ROWS:
		_add_animation(
			frames,
			animation_name,
			texture,
			int(DIRECTION_ROWS[animation_name]),
			FRAME_COUNT,
			WALK_SPEED,
		)
	return frames


static func _add_animation(
	frames: SpriteFrames,
	animation_name: StringName,
	texture: Texture2D,
	row: int,
	frame_count: int,
	speed: float,
) -> void:
	frames.add_animation(animation_name)
	frames.set_animation_loop(animation_name, true)
	frames.set_animation_speed(animation_name, speed)
	for column in range(frame_count):
		var frame := AtlasTexture.new()
		frame.atlas = texture
		frame.region = Rect2(Vector2(column * 64, row * 64), CELL_SIZE)
		frames.add_frame(animation_name, frame)
