extends CanvasLayer

const VisualTheme = preload("res://scripts/visual_theme.gd")

var api_client: Node
var panel: PanelContainer
var day_label: Label
var company_label: Label
var metrics: RichTextLabel
var advance_button: Button
var timeline_button: Button
var team_button: Button
var risk_button: Button
var period_action_button: Button
var commitment_button: Button
var timeline_modal: PanelContainer
var timeline_details: RichTextLabel
var team_modal: PanelContainer
var team_details: RichTextLabel
var risk_modal: PanelContainer
var risk_summary: Label
var risk_list: VBoxContainer
var period_action_modal: PanelContainer
var period_action_summary: Label
var period_action_list: VBoxContainer
var commitment_modal: PanelContainer
var commitment_list: VBoxContainer
var error_label: Label
var current_status := "operating"
var has_ending := false
var current_time: Dictionary = {}
var screen_root: Control
var collapse_button: Button
var toolbar: PanelContainer
var collapsed := true

func _ready() -> void:
	layer = 9
	screen_root = VisualTheme.make_screen_root(self)
	_build_company_panel()
	_build_timeline_modal()
	_build_team_modal()
	_build_risk_modal()
	_build_period_action_modal()
	_build_commitment_modal()
	panel.visible = false
	collapse_button.text = "企"
	collapse_button.tooltip_text = "展开公司状态"
	collapse_button.position = Vector2(362, 16)
	collapse_button.size = Vector2(42, 42)
	_apply_compact_layout()

func set_api_client(client: Node) -> void:
	api_client = client

func _apply_compact_layout() -> void:
	# Keep immediate decisions in a narrow top command bar and move dense company
	# data into an optional right-side drawer.
	var viewport_size := screen_root.get_viewport_rect().size
	var right_edge := minf(viewport_size.x, 1024.0) - 16.0
	panel.set_anchors_preset(Control.PRESET_TOP_LEFT)
	panel.position = Vector2(right_edge - 220.0, 112.0)
	panel.size = Vector2(220.0, 236.0)
	var content := panel.get_child(0) as VBoxContainer
	var header := content.get_child(0) as HBoxContainer
	content.remove_child(header)
	toolbar = PanelContainer.new()
	toolbar.set_anchors_preset(Control.PRESET_CENTER_TOP)
	toolbar.offset_left = -318
	toolbar.offset_top = 16
	toolbar.offset_right = 318
	toolbar.offset_bottom = 64
	var toolbar_style := VisualTheme.panel_style(true)
	toolbar_style.content_margin_left = 10
	toolbar_style.content_margin_right = 10
	toolbar_style.content_margin_top = 6
	toolbar_style.content_margin_bottom = 6
	toolbar.add_theme_stylebox_override("panel", toolbar_style)
	screen_root.add_child(toolbar)
	header.add_theme_constant_override("separation", 6)
	day_label.custom_minimum_size = Vector2(150, 0)
	day_label.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	day_label.add_theme_font_size_override("font_size", 18)
	for button in [team_button, risk_button, period_action_button, commitment_button]:
		button.custom_minimum_size = Vector2(54, 32)
	timeline_button.custom_minimum_size = Vector2(64, 32)
	advance_button.custom_minimum_size = Vector2(66, 32)
	toolbar.add_child(header)
	company_label.add_theme_font_size_override("font_size", 15)
	metrics.add_theme_font_size_override("normal_font_size", 13)
	content.add_theme_constant_override("separation", 5)
	collapse_button.set_anchors_preset(Control.PRESET_TOP_LEFT)
	collapse_button.position = Vector2(right_edge - 52.0, 64.0)
	collapse_button.size = Vector2(36.0, 36.0)
	collapse_button.text = "i"
	collapse_button.tooltip_text = "展开公司状态"
	panel.visible = false

func _build_company_panel() -> void:
	panel = PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_TOP_LEFT)
	panel.position = Vector2(362, 16)
	panel.size = Vector2(520, 250)
	var style := VisualTheme.panel_style()
	panel.add_theme_stylebox_override("panel", style)
	screen_root.add_child(panel)
	collapse_button = Button.new()
	collapse_button.text = "−"
	collapse_button.tooltip_text = "收起公司状态"
	VisualTheme.apply_hud_toggle(collapse_button, VisualTheme.ACCENT)
	collapse_button.position = Vector2(838, 216)
	collapse_button.pressed.connect(_toggle_panel)
	screen_root.add_child(collapse_button)

	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 7)
	panel.add_child(content)
	var header := HBoxContainer.new()
	content.add_child(header)
	day_label = Label.new()
	day_label.text = "第 1 天"
	day_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	day_label.add_theme_font_size_override("font_size", 19)
	day_label.add_theme_color_override("font_color", Color("f4d35e"))
	header.add_child(day_label)
	team_button = Button.new()
	team_button.text = "团队"
	team_button.tooltip_text = "查看成员状态、承诺与协作关系"
	team_button.custom_minimum_size = Vector2(62, 32)
	VisualTheme.apply_button(team_button, VisualTheme.TEAL)
	team_button.pressed.connect(_open_team)
	header.add_child(team_button)
	risk_button = Button.new()
	risk_button.text = "风险"
	risk_button.tooltip_text = "查看本时段需要真正关注的事情"
	risk_button.custom_minimum_size = Vector2(64, 32)
	VisualTheme.apply_button(risk_button, VisualTheme.ORANGE)
	risk_button.pressed.connect(_open_risks)
	header.add_child(risk_button)
	period_action_button = Button.new()
	period_action_button.text = "行动"
	period_action_button.tooltip_text = "选择当前时段最值得投入的一件事"
	period_action_button.custom_minimum_size = Vector2(64, 32)
	VisualTheme.apply_button(period_action_button, VisualTheme.ACCENT)
	period_action_button.pressed.connect(_open_period_actions)
	header.add_child(period_action_button)
	commitment_button = Button.new()
	commitment_button.text = "承诺"
	commitment_button.tooltip_text = "查看团队已经达成的安排、期限和完成状态"
	commitment_button.custom_minimum_size = Vector2(64, 32)
	VisualTheme.apply_button(commitment_button, VisualTheme.TEAL)
	commitment_button.pressed.connect(_open_commitments)
	header.add_child(commitment_button)
	timeline_button = Button.new()
	timeline_button.text = "时间线"
	timeline_button.tooltip_text = "查看发生过的事情和前因后果"
	timeline_button.custom_minimum_size = Vector2(72, 32)
	VisualTheme.apply_button(timeline_button, VisualTheme.VIOLET)
	timeline_button.pressed.connect(_open_timeline)
	header.add_child(timeline_button)
	advance_button = Button.new()
	advance_button.text = "推进"
	advance_button.tooltip_text = "推进到下一个时段"
	advance_button.custom_minimum_size = Vector2(64, 32)
	VisualTheme.apply_button(advance_button, VisualTheme.ACCENT)
	advance_button.pressed.connect(_advance_time)
	header.add_child(advance_button)

	company_label = Label.new()
	company_label.add_theme_font_size_override("font_size", 16)
	company_label.add_theme_color_override("font_color", Color("e6edf3"))
	content.add_child(company_label)
	metrics = RichTextLabel.new()
	metrics.bbcode_enabled = true
	metrics.fit_content = false
	metrics.scroll_active = true
	metrics.size_flags_vertical = Control.SIZE_EXPAND_FILL
	metrics.add_theme_font_size_override("normal_font_size", 14)
	content.add_child(metrics)
	error_label = Label.new()
	error_label.add_theme_font_size_override("font_size", 13)
	error_label.add_theme_color_override("font_color", Color("ff8c82"))
	error_label.visible = false
	content.add_child(error_label)

func _toggle_panel() -> void:
	collapsed = not collapsed
	panel.visible = not collapsed
	collapse_button.text = "i" if collapsed else "×"
	collapse_button.tooltip_text = "展开公司状态" if collapsed else "收起公司状态"
	return
	if collapsed:
		collapse_button.text = "公"
		collapse_button.tooltip_text = "展开公司状态"
		collapse_button.position = Vector2(362, 16)
		collapse_button.size = Vector2(42, 42)
	else:
		collapse_button.text = "−"
		collapse_button.tooltip_text = "收起公司状态"
		collapse_button.position = Vector2(838, 216)
		collapse_button.size = Vector2(34, 30)

func _build_timeline_modal() -> void:
	timeline_modal = PanelContainer.new()
	timeline_modal.set_anchors_preset(Control.PRESET_CENTER)
	timeline_modal.position = Vector2(-320, -250)
	timeline_modal.size = Vector2(640, 500)
	var style := VisualTheme.panel_style(true)
	style.content_margin_left = 20
	style.content_margin_right = 20
	style.content_margin_top = 16
	style.content_margin_bottom = 16
	timeline_modal.add_theme_stylebox_override("panel", style)
	timeline_modal.visible = false
	screen_root.add_child(timeline_modal)
	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 10)
	timeline_modal.add_child(content)
	var header := HBoxContainer.new()
	content.add_child(header)
	var title := Label.new()
	title.text = "世界时间线"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", Color("f4d35e"))
	header.add_child(title)
	var close_button := Button.new()
	close_button.text = "×"
	close_button.tooltip_text = "关闭"
	close_button.add_theme_font_size_override("font_size", 22)
	VisualTheme.apply_button(close_button, VisualTheme.DANGER)
	close_button.pressed.connect(func(): timeline_modal.visible = false)
	header.add_child(close_button)
	timeline_details = RichTextLabel.new()
	timeline_details.bbcode_enabled = true
	timeline_details.scroll_active = true
	timeline_details.size_flags_vertical = Control.SIZE_EXPAND_FILL
	timeline_details.add_theme_font_size_override("normal_font_size", 15)
	content.add_child(timeline_details)

func _build_team_modal() -> void:
	team_modal = PanelContainer.new()
	team_modal.set_anchors_preset(Control.PRESET_CENTER)
	team_modal.position = Vector2(-300, -250)
	team_modal.size = Vector2(600, 500)
	var style := VisualTheme.panel_style(true)
	style.content_margin_left = 20
	style.content_margin_right = 20
	style.content_margin_top = 16
	style.content_margin_bottom = 16
	team_modal.add_theme_stylebox_override("panel", style)
	team_modal.visible = false
	screen_root.add_child(team_modal)
	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 10)
	team_modal.add_child(content)
	var header := HBoxContainer.new()
	content.add_child(header)
	var title := Label.new()
	title.text = "团队状态"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", Color("f4d35e"))
	header.add_child(title)
	var close_button := Button.new()
	close_button.text = "×"
	close_button.tooltip_text = "关闭"
	close_button.add_theme_font_size_override("font_size", 22)
	VisualTheme.apply_button(close_button, VisualTheme.DANGER)
	close_button.pressed.connect(func(): team_modal.visible = false)
	header.add_child(close_button)
	team_details = RichTextLabel.new()
	team_details.bbcode_enabled = true
	team_details.scroll_active = true
	team_details.size_flags_vertical = Control.SIZE_EXPAND_FILL
	team_details.add_theme_font_size_override("normal_font_size", 15)
	content.add_child(team_details)

func _build_risk_modal() -> void:
	risk_modal = PanelContainer.new()
	risk_modal.set_anchors_preset(Control.PRESET_CENTER)
	risk_modal.position = Vector2(-360, -270)
	risk_modal.size = Vector2(720, 540)
	var style := VisualTheme.panel_style(true)
	style.content_margin_left = 20
	style.content_margin_right = 20
	style.content_margin_top = 16
	style.content_margin_bottom = 16
	risk_modal.add_theme_stylebox_override("panel", style)
	risk_modal.visible = false
	screen_root.add_child(risk_modal)
	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 10)
	risk_modal.add_child(content)
	var header := HBoxContainer.new()
	content.add_child(header)
	var title := Label.new()
	title.text = "本时段风险"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", Color("f4d35e"))
	header.add_child(title)
	var close_button := Button.new()
	close_button.text = "×"
	close_button.tooltip_text = "关闭"
	close_button.add_theme_font_size_override("font_size", 22)
	VisualTheme.apply_button(close_button, VisualTheme.DANGER)
	close_button.pressed.connect(func(): risk_modal.visible = false)
	header.add_child(close_button)
	risk_summary = Label.new()
	risk_summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	risk_summary.add_theme_font_size_override("font_size", 15)
	risk_summary.add_theme_color_override("font_color", Color("b7c3cc"))
	content.add_child(risk_summary)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(scroll)
	risk_list = VBoxContainer.new()
	risk_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	risk_list.add_theme_constant_override("separation", 12)
	scroll.add_child(risk_list)

func _build_period_action_modal() -> void:
	period_action_modal = PanelContainer.new()
	period_action_modal.set_anchors_preset(Control.PRESET_CENTER)
	period_action_modal.position = Vector2(-340, -250)
	period_action_modal.size = Vector2(680, 500)
	var style := VisualTheme.panel_style(true)
	style.content_margin_left = 20
	style.content_margin_right = 20
	style.content_margin_top = 16
	style.content_margin_bottom = 16
	period_action_modal.add_theme_stylebox_override("panel", style)
	period_action_modal.visible = false
	screen_root.add_child(period_action_modal)
	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 10)
	period_action_modal.add_child(content)
	var header := HBoxContainer.new()
	content.add_child(header)
	var title := Label.new()
	title.text = "时段行动"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	VisualTheme.apply_heading(title, 22)
	header.add_child(title)
	var close_button := Button.new()
	close_button.text = "×"
	close_button.tooltip_text = "关闭"
	close_button.add_theme_font_size_override("font_size", 22)
	VisualTheme.apply_button(close_button, VisualTheme.DANGER)
	close_button.pressed.connect(func(): period_action_modal.visible = false)
	header.add_child(close_button)
	period_action_summary = Label.new()
	period_action_summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	VisualTheme.apply_body(period_action_summary, 15)
	content.add_child(period_action_summary)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(scroll)
	period_action_list = VBoxContainer.new()
	period_action_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	period_action_list.add_theme_constant_override("separation", 12)
	scroll.add_child(period_action_list)

func _build_commitment_modal() -> void:
	commitment_modal = PanelContainer.new()
	commitment_modal.set_anchors_preset(Control.PRESET_CENTER)
	commitment_modal.position = Vector2(-330, -250)
	commitment_modal.size = Vector2(660, 500)
	var style := VisualTheme.panel_style(true)
	style.content_margin_left = 20
	style.content_margin_right = 20
	style.content_margin_top = 16
	style.content_margin_bottom = 16
	commitment_modal.add_theme_stylebox_override("panel", style)
	commitment_modal.visible = false
	screen_root.add_child(commitment_modal)
	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 10)
	commitment_modal.add_child(content)
	var header := HBoxContainer.new()
	content.add_child(header)
	var title := Label.new()
	title.text = "团队承诺"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	VisualTheme.apply_heading(title, 22)
	header.add_child(title)
	var close_button := Button.new()
	close_button.text = "×"
	close_button.tooltip_text = "关闭"
	close_button.add_theme_font_size_override("font_size", 22)
	VisualTheme.apply_button(close_button, VisualTheme.DANGER)
	close_button.pressed.connect(func(): commitment_modal.visible = false)
	header.add_child(close_button)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(scroll)
	commitment_list = VBoxContainer.new()
	commitment_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	commitment_list.add_theme_constant_override("separation", 14)
	scroll.add_child(commitment_list)

func update_world_state(state: Dictionary) -> void:
	var company: Dictionary = state.get("company", {})
	current_time = state.get("time", {})
	current_status = str(company.get("status", "operating"))
	var ending_variant = state.get("ending", null)
	has_ending = ending_variant is Dictionary and not ending_variant.is_empty()
	day_label.text = "第 %d 天 · %s %02d:00" % [
		int(state.get("day", 1)),
		current_time.get("label", "上午"),
		int(current_time.get("hour", 9)),
	]
	company_label.text = "%s  ·  %s" % [company.get("name", "创业团队"), _status_text(current_status)]
	metrics.clear()
	metrics.append_text("[color=#b7c3cc]可用资金[/color]  %d 元\n" % int(company.get("cash", 0)))
	metrics.append_text("[color=#b7c3cc]按当前支出还能维持[/color]  约 %.1f 个月\n" % float(company.get("runway_months", 0.0)))
	metrics.append_text("[color=#b7c3cc]用户[/color]  %d    [color=#b7c3cc]收入[/color]  %d 元\n" % [int(company.get("users", 0)), int(company.get("revenue", 0))])
	metrics.append_text("[color=#b7c3cc]产品阶段[/color]  %s    [color=#b7c3cc]完成度[/color]  %d%%\n" % [_product_stage_text(str(company.get("product_stage", "idea"))), int(company.get("project_progress", 0))])
	metrics.append_text("[color=#7dc9f2]产品方向把握 %d/100[/color]   [color=#79d279]团队状态 %d/100[/color]\n" % [int(company.get("direction_confidence", 0)), int(company.get("team_morale", 0))])
	metrics.append_text("[color=#ffb86c]技术维护压力 %d/100[/color]\n\n" % int(company.get("technical_debt", 0)))
	metrics.append_text("[color=#a8d8a8]用户留存 %d/100[/color]\n" % int(company.get("retention", 0)))
	var latest_review_value: Variant = state.get("latest_weekly_review", {})
	var latest_review: Dictionary = latest_review_value if latest_review_value is Dictionary else {}
	if not latest_review.is_empty():
		metrics.append_text("[color=#c792ea]第 %d 周复盘[/color]  %s\n" % [int(latest_review.get("week", 0)), str(latest_review.get("headline", ""))])
	var ending_value: Variant = state.get("ending", {})
	var ending: Dictionary = ending_value if ending_value is Dictionary else {}
	if not ending.is_empty():
		metrics.append_text("[color=#f4d35e]短局结局[/color]  %s\n%s\n" % [str(ending.get("title", "")), str(ending.get("summary", ""))])
	var attention := int(state.get("attention_points", 0))
	var climate: Dictionary = state.get("team_climate", {})
	metrics.append_text("[color=#bb9fc9]团队气候[/color]  %s  [color=#aec0b9]%s[/color]\n" % [str(climate.get("label", "磨合中")), str(climate.get("description", ""))])
	metrics.append_text("[color=#f4d35e]本时段可真正关注[/color]  %d 件事\n" % attention)
	var strategy = state.get("active_strategy", null)
	if strategy != null:
		metrics.append_text("[color=#f4d35e]当前计划[/color]  %s\n" % _strategy_text(str(strategy)))
	var policies: Array = state.get("policies", [])
	if not policies.is_empty():
		var policy_names: Array[String] = []
		for policy_variant in policies:
			if policy_variant is Dictionary:
				policy_names.append(str(policy_variant.get("name", "未命名规则")))
		metrics.append_text("[color=#79d279]正在执行的团队规则[/color]  %s\n" % "、".join(policy_names))
	var pending_policies: Array = state.get("pending_policies", [])
	if not pending_policies.is_empty():
		var pending_names: Array[String] = []
		for policy_variant in pending_policies:
			if policy_variant is Dictionary:
				pending_names.append(str(policy_variant.get("name", "未命名规则")))
		metrics.append_text("[color=#ffb86c]正在讨论的规则[/color]  %s\n" % "、".join(pending_names))
	var latest = state.get("latest_autonomous_decision", null)
	if latest is Dictionary and not latest.is_empty():
		metrics.append_text(
			"[color=#7dc9f2]成员主动安排[/color]  %s · %s\n" % [
				latest.get("actor", "NPC"),
				_action_text(str(latest.get("chosen_action", "")), str(latest.get("target", "")))
			]
		)
	var tasks: Array = state.get("active_tasks", [])
	if tasks.is_empty():
		metrics.append_text("[color=#8796a5]当前没有进行中的项目任务[/color]\n")
	else:
		metrics.append_text("[color=#f4d35e]大家正在做[/color]\n")
		for task_variant in tasks:
			if task_variant is Dictionary:
				metrics.append_text("  %s · %s · 第%d天\n" % [task_variant.get("owner", "团队"), task_variant.get("title", "任务"), int(task_variant.get("due_day", 0))])
	advance_button.disabled = current_status == "failed" or has_ending
	advance_button.text = (
		"已结束" if current_status == "failed" or has_ending
		else "到%s" % current_time.get("next_label", "下一时段")
	)
	advance_button.tooltip_text = (
		"本局已结束，可在时间线回顾这次创业历程" if current_status == "failed" or has_ending
		else
		"结束深夜并进入下一天" if bool(current_time.get("crosses_day", false))
		else "推进到%s" % current_time.get("next_label", "下一时段")
	)
	error_label.visible = false
	_update_team_status(state)
	_update_risk_board(state)
	_update_period_actions(state)
	_update_commitment_board(state)

func _update_team_status(state: Dictionary) -> void:
	if not team_details:
		return
	team_details.clear()
	var team: Dictionary = state.get("team_status", {})
	for npc_name in team:
		var npc_variant = team[npc_name]
		if not (npc_variant is Dictionary):
			continue
		var npc: Dictionary = npc_variant
		team_details.append_text("[color=#f4d35e][font_size=18]%s[/font_size][/color]  [color=#b7c3cc]%s · %s[/color]\n" % [npc_name, npc.get("role", "团队成员"), _mood_text(str(npc.get("mood", "steady")))])
		team_details.append_text("精力 [color=#79d279]%d/100[/color]   压力 [color=#ff8c82]%d/100[/color]   工作量 [color=#7dc9f2]%d/100[/color]\n" % [int(npc.get("energy", 0)), int(npc.get("stress", 0)), int(npc.get("workload", 0))])
		team_details.append_text("[color=#b7c3cc]目标[/color]  %s\n" % npc.get("public_goal", ""))
		var goal_threads: Array = npc.get("goal_threads", [])
		for goal_variant in goal_threads:
			if not (goal_variant is Dictionary):
				continue
			var goal: Dictionary = goal_variant
			var goal_color := "#79d279" if str(goal.get("status", "active")) == "completed" else "#7dc9f2"
			team_details.append_text("  [color=%s]%d%%[/color]  %s [color=#8796a5](%s)[/color]\n" % [
				goal_color,
				int(goal.get("progress", 0)),
				goal.get("description", ""),
				goal.get("milestone", ""),
			])
		var commitments: Array = npc.get("active_commitments", [])
		if not commitments.is_empty():
			team_details.append_text("[color=#ffb86c]答应要做[/color]  %s\n" % "、".join(commitments))
		var last_action = npc.get("last_action", null)
		if last_action is Dictionary and not last_action.is_empty():
			team_details.append_text("[color=#7dc9f2]最近[/color]  %s\n" % last_action.get("summary", ""))
		team_details.append_text("\n")
	var relations: Array = state.get("team_relationships", [])
	if not relations.is_empty():
		team_details.append_text("[color=#f4d35e][font_size=17]协作关系[/font_size][/color]\n")
		for relation_variant in relations:
			if relation_variant is Dictionary:
				var members: Array = relation_variant.get("members", [])
				if members.size() == 2:
					team_details.append_text("%s ↔ %s  [color=#b7c3cc]%s[/color]\n" % [members[0], members[1], _relationship_text(str(relation_variant.get("status", "working")))])

func _update_risk_board(state: Dictionary) -> void:
	if not risk_list:
		return
	for child in risk_list.get_children():
		child.queue_free()
	var attention := int(state.get("attention_points", 0))
	var risks: Array = state.get("current_risks", [])
	risk_button.text = "风险 %d" % attention
	risk_summary.text = "本时段还有 %d 点关注。你可以处理其中两件事；未处理的事情会由当事人自己决定怎么收场。" % attention
	if risks.is_empty():
		var empty := Label.new()
		empty.text = "暂时没有需要处理的风险。"
		risk_list.add_child(empty)
		return
	for risk_variant in risks:
		if not (risk_variant is Dictionary):
			continue
		var risk: Dictionary = risk_variant
		var title := Label.new()
		title.text = "%s · %s" % [risk.get("npc_name", "团队"), risk.get("title", "未命名风险")]
		title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		title.add_theme_font_size_override("font_size", 18)
		title.add_theme_color_override("font_color", _risk_color(str(risk.get("severity", "medium"))))
		risk_list.add_child(title)
		var description := Label.new()
		description.text = str(risk.get("description", ""))
		description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		description.add_theme_font_size_override("font_size", 15)
		description.add_theme_color_override("font_color", Color("d7e0e8"))
		risk_list.add_child(description)
		var status := str(risk.get("status", "open"))
		if status != "open":
			var done := Label.new()
			done.text = "已处理：%s" % str(risk.get("resolved_action", "当事人已自行应对")) if status == "resolved" else "已放任：当事人自行应对"
			done.add_theme_font_size_override("font_size", 14)
			done.add_theme_color_override("font_color", Color("8796a5"))
			risk_list.add_child(done)
			continue
		var actions: Array = risk.get("actions", [])
		for action_variant in actions:
			if not (action_variant is Dictionary):
				continue
			var action: Dictionary = action_variant
			var button := Button.new()
			button.text = "%s  ·  消耗 %d 点关注" % [action.get("label", "处理"), int(action.get("cost", 1))]
			button.tooltip_text = "由规则系统结算直接影响，完整后果会在之后的时间线中呈现"
			VisualTheme.apply_button(button, VisualTheme.ORANGE)
			button.disabled = attention < int(action.get("cost", 1))
			button.pressed.connect(_resolve_risk.bind(str(risk.get("id", "")), str(action.get("id", ""))))
			risk_list.add_child(button)

func _resolve_risk(risk_id: String, action_id: String) -> void:
	if not api_client or risk_id.is_empty() or action_id.is_empty():
		return
	api_client.resolve_world_risk(risk_id, action_id)

func _resolve_period_action(action_id: String) -> void:
	if not api_client or action_id.is_empty():
		return
	api_client.resolve_world_period_action(action_id)

func _update_period_actions(state: Dictionary) -> void:
	if not period_action_list:
		return
	for child in period_action_list.get_children():
		child.queue_free()
	var actions: Array = state.get("current_period_actions", [])
	var resolved := actions.any(func(item): return item is Dictionary and str(item.get("status", "")) == "resolved")
	period_action_button.text = "行动 已选" if resolved else "行动"
	period_action_summary.text = "每个时段只能投入一件事。行动会留下真实后果，完整结果将在时间线中呈现。"
	if actions.is_empty():
		var empty := Label.new()
		empty.text = "当前时段没有可用行动。"
		VisualTheme.apply_body(empty, 16)
		period_action_list.add_child(empty)
	for action_variant in actions:
		if not (action_variant is Dictionary):
			continue
		var action: Dictionary = action_variant
		var title := Label.new()
		title.text = str(action.get("label", "未命名行动"))
		title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		VisualTheme.apply_heading(title, 18)
		period_action_list.add_child(title)
		var description := Label.new()
		description.text = str(action.get("description", ""))
		description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		VisualTheme.apply_body(description, 15)
		period_action_list.add_child(description)
		var action_status := str(action.get("status", "open"))
		var button := Button.new()
		button.text = "已投入" if action_status == "resolved" else "投入这个时段"
		button.tooltip_text = "每个时段只能选择一次；选择后会刷新世界状态和时间线"
		VisualTheme.apply_button(button, VisualTheme.TEAL if action_status == "open" else VisualTheme.TEXT_MUTED)
		button.disabled = resolved or action_status != "open"
		button.pressed.connect(_resolve_period_action.bind(str(action.get("id", ""))))
		period_action_list.add_child(button)
	_update_goal_opportunities(state)
	_update_world_opportunities(state)

func _resolve_goal_opportunity(opportunity_id: String, choice_id: String) -> void:
	if not api_client or opportunity_id.is_empty() or choice_id.is_empty():
		return
	api_client.resolve_world_goal_opportunity(opportunity_id, choice_id)

func _resolve_world_opportunity(opportunity_id: String, choice_id: String) -> void:
	if not api_client or opportunity_id.is_empty() or choice_id.is_empty():
		return
	api_client.resolve_world_opportunity(opportunity_id, choice_id)

func _update_goal_opportunities(state: Dictionary) -> void:
	var opportunities: Array = state.get("goal_opportunities", [])
	var open_count := 0
	for opportunity_variant in opportunities:
		if not (opportunity_variant is Dictionary):
			continue
		var opportunity: Dictionary = opportunity_variant
		if str(opportunity.get("status", "open")) != "open":
			continue
		open_count += 1
		var separator := HSeparator.new()
		period_action_list.add_child(separator)
		var heading := Label.new()
		heading.text = "个人故事机会 · %s" % str(opportunity.get("npc_name", "团队成员"))
		VisualTheme.apply_heading(heading, 18)
		period_action_list.add_child(heading)
		var title := Label.new()
		title.text = str(opportunity.get("title", "新的决定"))
		title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		VisualTheme.apply_body(title, 15)
		period_action_list.add_child(title)
		var description := Label.new()
		description.text = str(opportunity.get("description", ""))
		description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		VisualTheme.apply_body(description, 14)
		period_action_list.add_child(description)
		for choice_variant in opportunity.get("choices", []):
			if not (choice_variant is Dictionary):
				continue
			var choice: Dictionary = choice_variant
			var choice_button := Button.new()
			choice_button.text = str(choice.get("label", "做出选择"))
			choice_button.tooltip_text = "这是一次有代价的团队取舍，结果会进入时间线"
			VisualTheme.apply_button(choice_button, VisualTheme.VIOLET)
			choice_button.pressed.connect(_resolve_goal_opportunity.bind(
				str(opportunity.get("id", "")), str(choice.get("id", ""))
			))
			period_action_list.add_child(choice_button)
	if open_count > 0:
		period_action_summary.text += "\n有 %d 个个人故事机会等待你的取舍。" % open_count

func _update_world_opportunities(state: Dictionary) -> void:
	var opportunities: Array = state.get("world_opportunities", [])
	var open_count := 0
	for opportunity_variant in opportunities:
		if not (opportunity_variant is Dictionary):
			continue
		var opportunity: Dictionary = opportunity_variant
		if str(opportunity.get("status", "open")) != "open":
			continue
		open_count += 1
		var separator := HSeparator.new()
		period_action_list.add_child(separator)
		var heading := Label.new()
		heading.text = "AI 发现的世界机会 · %s" % str(opportunity.get("source_npc", "团队成员"))
		VisualTheme.apply_heading(heading, 18)
		period_action_list.add_child(heading)
		var title := Label.new()
		title.text = str(opportunity.get("title", "新的世界机会"))
		title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		VisualTheme.apply_body(title, 15)
		period_action_list.add_child(title)
		var description := Label.new()
		description.text = str(opportunity.get("description", ""))
		description.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		VisualTheme.apply_body(description, 14)
		period_action_list.add_child(description)
		for choice_variant in opportunity.get("choices", []):
			if not (choice_variant is Dictionary):
				continue
			var choice: Dictionary = choice_variant
			var choice_button := Button.new()
			choice_button.text = str(choice.get("label", "做出选择"))
			choice_button.tooltip_text = "结果由规则结算，并记录在时间线中"
			VisualTheme.apply_button(choice_button, VisualTheme.ORANGE)
			choice_button.pressed.connect(_resolve_world_opportunity.bind(
				str(opportunity.get("id", "")), str(choice.get("id", ""))
			))
			period_action_list.add_child(choice_button)
	if open_count > 0:
		period_action_summary.text += "\n有 %d 个 AI 发现的世界机会等待你的取舍。" % open_count

func _renegotiate_commitment(commitment_id: String, change_id: String) -> void:
	if not api_client or commitment_id.is_empty():
		return
	api_client.renegotiate_world_commitment(commitment_id, change_id)

func _update_commitment_board(state: Dictionary) -> void:
	if not commitment_list:
		return
	for child in commitment_list.get_children():
		child.queue_free()
	var commitments: Array = state.get("commitment_board", [])
	var open_count := 0
	for commitment_variant in commitments:
		if commitment_variant is Dictionary and str(commitment_variant.get("status", "")) in ["active", "overdue"]:
			open_count += 1
	commitment_button.text = "承诺 %d" % open_count
	if commitments.is_empty():
		var empty := Label.new()
		empty.text = "当前还没有团队承诺。"
		VisualTheme.apply_body(empty, 16)
		commitment_list.add_child(empty)
		return
	for commitment_variant in commitments:
		if not (commitment_variant is Dictionary):
			continue
		var commitment: Dictionary = commitment_variant
		var title := Label.new()
		title.text = "%s · %s" % [commitment.get("owner", "团队"), commitment.get("title", "未命名承诺")]
		title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		title.add_theme_font_size_override("font_size", 18)
		title.add_theme_color_override("font_color", _commitment_color(str(commitment.get("status", "active"))))
		commitment_list.add_child(title)
		var scope := Label.new()
		scope.text = "范围：%s" % str(commitment.get("scope", "未说明范围"))
		scope.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		VisualTheme.apply_body(scope, 15)
		commitment_list.add_child(scope)
		var metadata := Label.new()
		metadata.text = _commitment_metadata(commitment)
		metadata.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		metadata.add_theme_font_size_override("font_size", 14)
		metadata.add_theme_color_override("font_color", VisualTheme.TEXT_MUTED)
		commitment_list.add_child(metadata)
		if str(commitment.get("status", "")) in ["active", "overdue"]:
			var action_group := VBoxContainer.new()
			action_group.add_theme_constant_override("separation", 6)
			var actions := HBoxContainer.new()
			actions.add_theme_constant_override("separation", 8)
			var revision_count := int(commitment.get("renegotiation_count", 0))
			if revision_count < 2:
				var reduce_scope := Button.new()
				reduce_scope.text = "缩小范围"
				reduce_scope.tooltip_text = "只交付核心部分，后续收益会相应减少"
				VisualTheme.apply_button(reduce_scope, VisualTheme.TEAL)
				reduce_scope.pressed.connect(_renegotiate_commitment.bind(str(commitment.get("id", "")), "reduce_scope"))
				actions.add_child(reduce_scope)
				var delay_one_day := Button.new()
				delay_one_day.text = "延后一天"
				delay_one_day.tooltip_text = "多争取一天，团队获得喘息，但信誉会略受影响"
				VisualTheme.apply_button(delay_one_day, VisualTheme.ORANGE)
				delay_one_day.pressed.connect(_renegotiate_commitment.bind(str(commitment.get("id", "")), "delay_one_day"))
				actions.add_child(delay_one_day)
				var reassignment_options: Array = commitment.get("reassignment_options", [])
				for owner_variant in reassignment_options:
					var new_owner := str(owner_variant)
					var handoff := Button.new()
					handoff.text = "交给%s" % new_owner
					handoff.tooltip_text = "经职责、精力和当前负荷核定后交接；会占用接手者的工作量"
					VisualTheme.apply_button(handoff, VisualTheme.VIOLET)
					handoff.pressed.connect(_renegotiate_commitment.bind(str(commitment.get("id", "")), "reassign:" + new_owner))
					actions.add_child(handoff)
			if actions.get_child_count() > 0:
				action_group.add_child(actions)
			var cancel := Button.new()
			cancel.text = "撤回承诺"
			cancel.tooltip_text = "取消未完成的任务；会损失信誉和团队士气"
			VisualTheme.apply_button(cancel, VisualTheme.DANGER)
			cancel.pressed.connect(_renegotiate_commitment.bind(str(commitment.get("id", "")), "cancel"))
			action_group.add_child(cancel)
			commitment_list.add_child(action_group)

func update_timeline(events: Array) -> void:
	timeline_details.clear()
	if events.is_empty():
		timeline_details.append_text("[color=#8796a5]还没有世界事件[/color]")
		return
	for event_variant in events:
		if not (event_variant is Dictionary):
			continue
		var event: Dictionary = event_variant
		var payload: Dictionary = event.get("payload", {})
		var event_slot := str(payload.get("time_slot", "morning"))
		timeline_details.append_text(
			"[color=#f4d35e]#%d  第%d天 · %s[/color]  [color=#7dc9f2]%s[/color]\n"
			% [
				int(event.get("id", 0)),
				int(event.get("tick", 0)),
				_time_slot_text(event_slot),
				event.get("actor", "system"),
			]
		)
		timeline_details.append_text("%s\n" % payload.get("summary", event.get("event_type", "事件")))
		var effects: Dictionary = payload.get("effects", {})
		if not effects.is_empty():
			timeline_details.append_text("[color=#b7c3cc]影响：%s[/color]\n" % _effects_text(effects))
		var causes: Array = event.get("cause_event_ids", [])
		if not causes.is_empty():
			timeline_details.append_text("[color=#8796a5]由记录 %s 引起[/color]\n" % ", ".join(causes.map(func(value): return "#" + str(value))))
		timeline_details.append_text("\n")

func show_error(message: String) -> void:
	error_label.text = message
	error_label.visible = true
	advance_button.disabled = current_status == "failed" or has_ending
	advance_button.text = (
		"已结束" if current_status == "failed" or has_ending
		else "到%s" % current_time.get("next_label", "下一时段")
	)

func _advance_time() -> void:
	if not api_client:
		return
	advance_button.disabled = true
	advance_button.text = "推进中"
	api_client.advance_world_time()

func _open_timeline() -> void:
	team_modal.visible = false
	risk_modal.visible = false
	period_action_modal.visible = false
	commitment_modal.visible = false
	timeline_modal.visible = true
	timeline_details.text = "正在读取事件…"
	if api_client:
		api_client.get_world_events()

func _open_team() -> void:
	timeline_modal.visible = false
	risk_modal.visible = false
	period_action_modal.visible = false
	commitment_modal.visible = false
	team_modal.visible = true

func _open_risks() -> void:
	timeline_modal.visible = false
	team_modal.visible = false
	period_action_modal.visible = false
	commitment_modal.visible = false
	risk_modal.visible = true
	for child in risk_list.get_children():
		if child is Button and not child.disabled:
			child.grab_focus()
			break

func _open_period_actions() -> void:
	timeline_modal.visible = false
	team_modal.visible = false
	risk_modal.visible = false
	commitment_modal.visible = false
	period_action_modal.visible = true
	for child in period_action_list.get_children():
		if child is Button and not child.disabled:
			child.grab_focus()
			break

func _open_commitments() -> void:
	timeline_modal.visible = false
	team_modal.visible = false
	risk_modal.visible = false
	period_action_modal.visible = false
	commitment_modal.visible = true

func _status_text(status: String) -> String:
	match status:
		"growing": return "发展较快"
		"failed": return "已停止运营"
		_: return "正常运营"

func _strategy_text(strategy: String) -> String:
	return "先了解真实用户需求" if strategy == "research_first" else "先尽快做出可用版本"

func _product_stage_text(stage: String) -> String:
	match stage:
		"idea": return "构思阶段"
		"prototype": return "原型阶段"
		"beta": return "试用阶段"
		"released": return "已正式发布"
		_: return stage

func _action_text(action: String, target: String) -> String:
	match action:
		"work_on_task": return "推进任务"
		"request_meeting": return "去找%s协作" % target
		"propose_policy": return "提议新的团队规则"
		"rest": return "调整工作节奏"
		"raise_concern": return "提出风险提醒"
		_: return "观察团队局面"

func _mood_text(mood: String) -> String:
	match mood:
		"focused": return "专注"
		"tense": return "紧张"
		"overwhelmed": return "压力很大"
		"exhausted": return "非常疲惫"
		_: return "平稳"

func _relationship_text(status: String) -> String:
	match status:
		"trusted": return "相互信任"
		"conflicted": return "存在冲突"
		"distant": return "关系疏远"
		_: return "正常协作"

func _effects_text(effects: Dictionary) -> String:
	var labels := {
		"cash": "资金", "users": "用户", "revenue": "收入", "reputation": "口碑",
		"project_progress": "进度", "direction_confidence": "方向把握",
		"technical_debt": "维护压力", "team_morale": "团队状态", "retention": "用户留存",
	}
	var parts: Array[String] = []
	for key_variant in effects:
		var key := str(key_variant)
		if not labels.has(key):
			continue
		var value = effects[key]
		if not (value is int or value is float):
			continue
		var amount := float(value)
		var sign := "+" if amount > 0.0 else ""
		parts.append("%s%s%d" % [labels[key], sign, int(amount)])
	return "，".join(parts)

func _risk_color(severity: String) -> Color:
	return Color("ff8c82") if severity == "high" else Color("ffb86c")

func _commitment_color(status: String) -> Color:
	match status:
		"overdue": return VisualTheme.DANGER
		"fulfilled": return VisualTheme.TEAL
		"cancelled": return VisualTheme.TEXT_MUTED
		_: return VisualTheme.ACCENT

func _commitment_metadata(commitment: Dictionary) -> String:
	var status := str(commitment.get("status", "active"))
	var status_text: String = str({
		"active": "进行中", "overdue": "已逾期", "fulfilled": "已完成", "cancelled": "已撤回",
	}.get(status, status))
	var parts: Array[String] = ["状态：%s" % status_text]
	var due_day: Variant = commitment.get("due_day", null)
	if due_day != null:
		parts.append("期限：第%d天" % int(due_day))
	var fulfilled_day: Variant = commitment.get("fulfilled_day", null)
	if fulfilled_day != null:
		parts.append("完成：第%d天" % int(fulfilled_day))
	var revision_count := int(commitment.get("renegotiation_count", 0))
	if revision_count > 0:
		parts.append("已协商%d/2次" % revision_count)
	parts.append(str(commitment.get("source_summary", "团队达成的安排")))
	return "  ·  ".join(parts)

func _time_slot_text(slot: String) -> String:
	match slot:
		"afternoon": return "下午"
		"evening": return "傍晚"
		"night": return "深夜"
		_: return "上午"
