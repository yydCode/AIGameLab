extends CanvasLayer

const VisualTheme = preload("res://scripts/visual_theme.gd")

var panel: PanelContainer
var details: RichTextLabel
var toast: Label
var previous_changes: Array = []
var screen_root: Control
var collapse_button: Button
var collapsed := true

func _ready() -> void:
	layer = 10
	screen_root = VisualTheme.make_screen_root(self)
	panel = PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_TOP_LEFT)
	panel.offset_left = 16
	panel.offset_top = 16
	panel.offset_right = 346
	panel.offset_bottom = 266
	var panel_style := VisualTheme.panel_style()
	panel.add_theme_stylebox_override("panel", panel_style)
	screen_root.add_child(panel)
	collapse_button = _make_toggle_button(VisualTheme.ACCENT)
	collapse_button.position = Vector2(296, 28)
	collapse_button.pressed.connect(_toggle_panel)
	screen_root.add_child(collapse_button)

	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 8)
	panel.add_child(content)
	var heading := Label.new()
	heading.text = "团队进度"
	VisualTheme.apply_heading(heading)
	content.add_child(heading)
	details = RichTextLabel.new()
	details.bbcode_enabled = true
	details.fit_content = false
	details.scroll_active = true
	details.size_flags_vertical = Control.SIZE_EXPAND_FILL
	details.add_theme_font_size_override("normal_font_size", 15)
	content.add_child(details)

	toast = Label.new()
	toast.set_anchors_preset(Control.PRESET_CENTER_TOP)
	toast.offset_left = -260
	toast.offset_top = 306
	toast.offset_right = 260
	toast.offset_bottom = 344
	toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	VisualTheme.apply_heading(toast, 18)
	toast.visible = false
	screen_root.add_child(toast)
	panel.visible = false
	collapse_button.text = "团"
	collapse_button.tooltip_text = "展开团队进度"
	collapse_button.position = Vector2(16, 16)
	collapse_button.size = Vector2(42, 42)
	_apply_compact_layout()

func _make_toggle_button(color: Color) -> Button:
	var button := Button.new()
	button.text = "−"
	button.tooltip_text = "收起团队进度"
	VisualTheme.apply_hud_toggle(button, color)
	return button

func _apply_compact_layout() -> void:
	panel.set_anchors_preset(Control.PRESET_TOP_LEFT)
	panel.offset_left = 16
	panel.offset_top = 64
	panel.offset_right = 284
	panel.offset_bottom = 276
	collapse_button.set_anchors_preset(Control.PRESET_TOP_LEFT)
	collapse_button.offset_left = 16
	collapse_button.offset_top = 16
	collapse_button.offset_right = 52
	collapse_button.offset_bottom = 52
	collapse_button.text = "+" if collapsed else "−"
	collapse_button.tooltip_text = "展开团队进度" if collapsed else "收起团队进度"

func _toggle_panel() -> void:
	collapsed = not collapsed
	panel.visible = not collapsed
	_apply_compact_layout()
	return
	if collapsed:
		collapse_button.text = "团"
		collapse_button.tooltip_text = "展开团队进度"
		collapse_button.position = Vector2(16, 16)
		collapse_button.size = Vector2(42, 42)
	else:
		collapse_button.text = "−"
		collapse_button.tooltip_text = "收起团队进度"
		collapse_button.position = Vector2(296, 28)
		collapse_button.size = Vector2(34, 30)

func update_game_state(state: Dictionary) -> void:
	if not details:
		return
	details.clear()
	for quest_variant in state.get("quests", []):
		if not (quest_variant is Dictionary):
			continue
		var quest: Dictionary = quest_variant
		var quest_state: String = quest.get("state", "locked")
		var color := "aab7c4"
		var state_text := "未解锁"
		if quest_state == "active":
			color = "f4d35e"
			state_text = "进行中"
		elif quest_state == "completed":
			color = "79d279"
			state_text = "已完成"
		details.append_text("[color=#%s]%s  %s[/color]\n" % [color, quest.get("title", "任务"), state_text])
		details.append_text("[color=#b7c3cc]%s[/color]\n" % quest.get("description", ""))
		for objective_variant in quest.get("objectives", []):
			if objective_variant is Dictionary:
				var objective: Dictionary = objective_variant
				var mark := "[x]" if objective.get("completed", false) else "[ ]"
				var objective_color := "79d279" if objective.get("completed", false) else "d7e0e7"
				details.append_text("[color=#%s]  %s %s[/color]\n" % [objective_color, mark, objective.get("text", "")])
		details.append_text("\n")

	details.append_text("[color=#f4d35e]和同事的关系[/color]\n")
	var relationships: Dictionary = state.get("relationships", {})
	for npc_name in Config.NPC_NAMES:
		var relation: Dictionary = relationships.get(npc_name, {})
		var affinity: float = float(relation.get("affinity", 50.0))
		details.append_text("%s  %s  %d/100\n" % [npc_name, relation.get("level", "友好"), roundi(affinity)])

	var changes: Array = state.get("changes", [])
	if not changes.is_empty() and changes != previous_changes:
		show_toast("  ·  ".join(changes))
	previous_changes = changes

func show_toast(message: String) -> void:
	toast.text = message
	toast.visible = true
	toast.modulate.a = 1.0
	var tween := create_tween()
	tween.tween_interval(2.8)
	tween.tween_property(toast, "modulate:a", 0.0, 0.35)
	tween.tween_callback(func(): toast.visible = false)
