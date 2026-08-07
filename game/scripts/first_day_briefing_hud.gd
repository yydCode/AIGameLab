extends CanvasLayer

const VisualTheme = preload("res://scripts/visual_theme.gd")

signal dialogue_requested(npc_name: String)

var panel: PanelContainer
var situation_label: Label
var discussion_label: Label
var talk_button: Button
var model_ready := false
var world_state: Dictionary = {}
var was_visible := false
var screen_root: Control
var collapse_button: Button
var collapsed := false

func _ready() -> void:
	layer = 7
	screen_root = VisualTheme.make_screen_root(self)
	_build()

func set_model_ready(ready: bool) -> void:
	model_ready = ready
	_refresh()

func update_world_state(state: Dictionary) -> void:
	world_state = state
	_refresh()

func _build() -> void:
	panel = PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	panel.offset_left = 16
	panel.offset_top = -330
	panel.offset_right = 276
	panel.offset_bottom = -176
	var style := StyleBoxFlat.new()
	style.bg_color = Color("17212bf4")
	style.border_color = Color("e7b95a")
	style.set_border_width_all(1)
	style.corner_radius_top_left = 6
	style.corner_radius_top_right = 6
	style.corner_radius_bottom_left = 6
	style.corner_radius_bottom_right = 6
	style.content_margin_left = 12
	style.content_margin_right = 12
	style.content_margin_top = 10
	style.content_margin_bottom = 10
	panel.add_theme_stylebox_override("panel", style)
	panel.visible = false
	screen_root.add_child(panel)
	collapse_button = Button.new()
	collapse_button.text = "−"
	collapse_button.tooltip_text = "收起首日议程"
	VisualTheme.apply_hud_toggle(collapse_button, VisualTheme.ACCENT)
	collapse_button.position = Vector2(302, 488)
	collapse_button.pressed.connect(_toggle_panel)
	collapse_button.visible = false
	screen_root.add_child(collapse_button)

	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 6)
	panel.add_child(content)

	var title := Label.new()
	title.text = "首日议程"
	title.add_theme_font_size_override("font_size", 18)
	title.add_theme_color_override("font_color", Color("f4d35e"))
	content.add_child(title)

	situation_label = Label.new()
	situation_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	situation_label.add_theme_font_size_override("font_size", 13)
	situation_label.add_theme_color_override("font_color", Color("e6edf3"))
	content.add_child(situation_label)

	discussion_label = Label.new()
	discussion_label.text = "李四在等你确认方向：先验证真实需求，还是尽快做出可用版本？"
	discussion_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	discussion_label.add_theme_font_size_override("font_size", 13)
	discussion_label.add_theme_color_override("font_color", Color("ffcb77"))
	content.add_child(discussion_label)

	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(spacer)

	talk_button = Button.new()
	talk_button.text = "和李四讨论方向"
	talk_button.tooltip_text = "进入与李四的自由对话"
	talk_button.custom_minimum_size = Vector2(0, 32)
	talk_button.pressed.connect(func(): dialogue_requested.emit("李四"))
	content.add_child(talk_button)
	_apply_compact_layout()

func _apply_compact_layout() -> void:
	panel.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	panel.offset_left = 16
	panel.offset_top = -330
	panel.offset_right = 276
	panel.offset_bottom = -176
	collapse_button.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	collapse_button.offset_left = 16
	collapse_button.offset_top = -52
	collapse_button.offset_right = 52
	collapse_button.offset_bottom = -16
	collapse_button.text = "!" if collapsed else "−"
	collapse_button.tooltip_text = "展开首日议程" if collapsed else "收起首日议程"

func _refresh() -> void:
	if not panel:
		return
	var active_strategy = world_state.get("active_strategy", null)
	var should_show := (
		model_ready
		and int(world_state.get("day", 0)) == 1
		and active_strategy == null
	)
	panel.visible = should_show
	collapse_button.visible = should_show
	if collapsed:
		panel.visible = false
		collapse_button.text = "议"
		collapse_button.tooltip_text = "展开首日议程"
		collapse_button.position = Vector2(18, 484)
		collapse_button.size = Vector2(42, 42)
	if should_show:
		var company: Dictionary = world_state.get("company", {})
		var daily_burn := roundi(float(company.get("monthly_burn", 0)) / 30.0)
		situation_label.text = "可用资金 %d 元，每天会消耗约 %d 元。第一天不能什么都不决定。" % [
			int(company.get("cash", 0)),
			daily_burn,
		]
		if not was_visible:
			talk_button.grab_focus()
	was_visible = should_show
	_apply_compact_layout()

func _toggle_panel() -> void:
	collapsed = not collapsed
	panel.visible = not collapsed and model_ready and int(world_state.get("day", 0)) == 1 and world_state.get("active_strategy", null) == null
	_apply_compact_layout()
	return
	if collapsed:
		collapse_button.text = "议"
		collapse_button.tooltip_text = "展开首日议程"
		collapse_button.position = Vector2(18, 484)
		collapse_button.size = Vector2(42, 42)
	else:
		collapse_button.text = "−"
		collapse_button.tooltip_text = "收起首日议程"
		collapse_button.position = Vector2(302, 488)
		collapse_button.size = Vector2(34, 30)
