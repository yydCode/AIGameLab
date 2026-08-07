extends CanvasLayer

class OfficeLights:
	extends Node2D

	var intensity := 0.0

	func set_intensity(value: float) -> void:
		intensity = clampf(value, 0.0, 1.0)
		queue_redraw()

	func _draw() -> void:
		if intensity <= 0.01:
			return
		var warm := Color(1.0, 0.76, 0.35, 0.30 * intensity)
		var cool := Color(0.22, 0.86, 1.0, 0.28 * intensity)
		for light_rect in [
			Rect2(114, 177, 66, 4), Rect2(1098, 177, 66, 4),
			Rect2(104, 612, 64, 4), Rect2(1098, 612, 64, 4),
			Rect2(950, 362, 116, 4), Rect2(584, 576, 112, 4),
		]:
			draw_rect(light_rect, warm)
		for screen_rect in [
			Rect2(225, 96, 56, 3), Rect2(334, 96, 56, 3), Rect2(444, 96, 56, 3),
			Rect2(803, 132, 54, 3), Rect2(933, 132, 54, 3), Rect2(1058, 132, 54, 3),
			Rect2(159, 391, 58, 3), Rect2(270, 391, 58, 3),
		]:
			draw_rect(screen_rect, cool)


const PERIOD_COLORS := {
	"morning": Color(1.0, 0.78, 0.42, 0.04),
	"afternoon": Color(0.10, 0.16, 0.20, 0.015),
	"evening": Color(0.12, 0.11, 0.22, 0.16),
	"night": Color(0.03, 0.06, 0.12, 0.32),
}

const LIGHT_INTENSITY := {
	"morning": 0.0,
	"afternoon": 0.08,
	"evening": 0.72,
	"night": 1.0,
}

var overlay: ColorRect
var lights: OfficeLights
var transition_label: Label
var current_slot := ""
var transition_tween: Tween
var banner_tween: Tween

func _ready() -> void:
	layer = 4
	overlay = ColorRect.new()
	overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.color = PERIOD_COLORS["morning"]
	add_child(overlay)

	lights = OfficeLights.new()
	add_child(lights)

	transition_label = Label.new()
	transition_label.set_anchors_preset(Control.PRESET_CENTER_TOP)
	transition_label.position = Vector2(-120, 354)
	transition_label.size = Vector2(240, 36)
	transition_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	transition_label.add_theme_font_size_override("font_size", 21)
	transition_label.add_theme_color_override("font_color", Color("f4d35e"))
	transition_label.add_theme_color_override("font_outline_color", Color("10161d"))
	transition_label.add_theme_constant_override("outline_size", 5)
	transition_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	transition_label.visible = false
	add_child(transition_label)

func update_time(time_state: Dictionary) -> void:
	var slot := str(time_state.get("slot", "morning"))
	if not PERIOD_COLORS.has(slot):
		slot = "morning"
	var first_update := current_slot.is_empty()
	var changed := slot != current_slot
	current_slot = slot

	if transition_tween and transition_tween.is_valid():
		transition_tween.kill()
	transition_tween = create_tween().set_parallel(true)
	transition_tween.set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	transition_tween.tween_property(overlay, "color", PERIOD_COLORS[slot], 0.9)
	transition_tween.tween_method(
		lights.set_intensity,
		lights.intensity,
		float(LIGHT_INTENSITY[slot]),
		0.9,
	)

	if changed and not first_update:
		_show_transition(
			str(time_state.get("label", "上午")),
			int(time_state.get("hour", 9)),
		)

func _show_transition(label: String, hour: int) -> void:
	if banner_tween and banner_tween.is_valid():
		banner_tween.kill()
	transition_label.text = "%s  %02d:00" % [label, hour]
	transition_label.modulate.a = 0.0
	transition_label.visible = true
	banner_tween = create_tween()
	banner_tween.tween_property(transition_label, "modulate:a", 1.0, 0.25)
	banner_tween.tween_interval(1.1)
	banner_tween.tween_property(transition_label, "modulate:a", 0.0, 0.45)
	banner_tween.tween_callback(func(): transition_label.visible = false)
