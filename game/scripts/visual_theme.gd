class_name VisualTheme
extends RefCounted

const INK := Color("101820")
const PANEL := Color("14242be8")
const PANEL_RAISED := Color("1c3035f2")
const BORDER := Color("6b8c83")
const BORDER_FOCUS := Color("f2c66d")
const TEXT := Color("edf2e8")
const TEXT_MUTED := Color("aec0b9")
const ACCENT := Color("f2c66d")
const TEAL := Color("62c2bd")
const ORANGE := Color("e8a15c")
const VIOLET := Color("bb9fc9")
const DANGER := Color("e17878")

static func panel_style(raised := false) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = PANEL_RAISED if raised else PANEL
	style.border_color = BORDER
	style.set_border_width_all(2)
	style.corner_radius_top_left = 2
	style.corner_radius_top_right = 2
	style.corner_radius_bottom_left = 2
	style.corner_radius_bottom_right = 2
	style.shadow_color = Color(INK, 0.55)
	style.shadow_size = 4
	style.shadow_offset = Vector2(0, 2)
	style.content_margin_left = 14
	style.content_margin_right = 14
	style.content_margin_top = 12
	style.content_margin_bottom = 12
	return style

static func make_screen_root(canvas_layer: CanvasLayer) -> Control:
	var root := Control.new()
	root.name = "ScreenRoot"
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	canvas_layer.add_child(root)
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	return root

static func button_style(color: Color, pressed := false) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color.darkened(0.28) if pressed else color.darkened(0.48)
	style.border_color = color
	style.set_border_width_all(2)
	style.corner_radius_top_left = 2
	style.corner_radius_top_right = 2
	style.corner_radius_bottom_left = 2
	style.corner_radius_bottom_right = 2
	style.content_margin_left = 10
	style.content_margin_right = 10
	style.content_margin_top = 5
	style.content_margin_bottom = 5
	return style

static func apply_button(button: Button, color := ACCENT) -> void:
	button.add_theme_stylebox_override("normal", button_style(color))
	button.add_theme_stylebox_override("hover", button_style(color.lightened(0.10)))
	button.add_theme_stylebox_override("pressed", button_style(color, true))
	button.add_theme_stylebox_override("focus", button_style(BORDER_FOCUS))
	button.add_theme_color_override("font_color", TEXT)
	button.add_theme_color_override("font_hover_color", TEXT)
	button.add_theme_color_override("font_pressed_color", INK)
	button.add_theme_color_override("font_focus_color", TEXT)
	button.add_theme_color_override("font_disabled_color", TEXT_MUTED)

static func apply_hud_toggle(button: Button, color := ACCENT) -> void:
	# These buttons are direct children of the full-screen Control root, so give
	# them a concrete size instead of relying on container minimum sizing.
	button.size = Vector2(34, 30)
	button.custom_minimum_size = button.size
	button.add_theme_font_size_override("font_size", 17)
	apply_button(button, color)

static func apply_line_edit(input: LineEdit) -> void:
	input.add_theme_stylebox_override("normal", button_style(TEAL))
	input.add_theme_stylebox_override("focus", button_style(ACCENT))
	input.add_theme_color_override("font_color", TEXT)
	input.add_theme_color_override("caret_color", ACCENT)
	input.add_theme_color_override("font_placeholder_color", Color(TEXT_MUTED, 0.78))

static func apply_heading(label: Label, size := 20) -> void:
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", ACCENT)
	label.add_theme_color_override("font_outline_color", Color(INK, 0.9))
	label.add_theme_constant_override("outline_size", 3)

static func apply_body(label: Label, size := 15) -> void:
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", TEXT)
