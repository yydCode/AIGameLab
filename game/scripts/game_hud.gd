extends CanvasLayer

var panel: PanelContainer
var details: RichTextLabel
var toast: Label
var previous_changes: Array = []

func _ready() -> void:
	layer = 10
	panel = PanelContainer.new()
	panel.position = Vector2(16, 16)
	panel.size = Vector2(340, 324)
	var panel_style := StyleBoxFlat.new()
	panel_style.bg_color = Color("17212be8")
	panel_style.border_color = Color("4d6b7c")
	panel_style.set_border_width_all(1)
	panel_style.corner_radius_top_left = 6
	panel_style.corner_radius_top_right = 6
	panel_style.corner_radius_bottom_left = 6
	panel_style.corner_radius_bottom_right = 6
	panel_style.content_margin_left = 14
	panel_style.content_margin_right = 14
	panel_style.content_margin_top = 12
	panel_style.content_margin_bottom = 12
	panel.add_theme_stylebox_override("panel", panel_style)
	add_child(panel)

	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 8)
	panel.add_child(content)
	var heading := Label.new()
	heading.text = "小镇进度"
	heading.add_theme_font_size_override("font_size", 20)
	heading.add_theme_color_override("font_color", Color("f4d35e"))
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
	toast.position = Vector2(-260, 306)
	toast.size = Vector2(520, 38)
	toast.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	toast.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	toast.add_theme_font_size_override("font_size", 18)
	toast.add_theme_color_override("font_color", Color("f4d35e"))
	toast.visible = false
	add_child(toast)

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
