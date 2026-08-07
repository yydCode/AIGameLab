extends CanvasLayer

var api_client: Node
var panel: PanelContainer
var day_label: Label
var company_label: Label
var metrics: RichTextLabel
var advance_button: Button
var timeline_button: Button
var team_button: Button
var timeline_modal: PanelContainer
var timeline_details: RichTextLabel
var team_modal: PanelContainer
var team_details: RichTextLabel
var error_label: Label
var current_status := "operating"
var current_time: Dictionary = {}

func _ready() -> void:
	layer = 9
	_build_company_panel()
	_build_timeline_modal()
	_build_team_modal()

func set_api_client(client: Node) -> void:
	api_client = client

func _build_company_panel() -> void:
	panel = PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_TOP_LEFT)
	panel.position = Vector2(372, 16)
	panel.size = Vector2(430, 324)
	var style := StyleBoxFlat.new()
	style.bg_color = Color("17212bee")
	style.border_color = Color("4d6b7c")
	style.set_border_width_all(1)
	style.corner_radius_top_left = 6
	style.corner_radius_top_right = 6
	style.corner_radius_bottom_left = 6
	style.corner_radius_bottom_right = 6
	style.content_margin_left = 14
	style.content_margin_right = 14
	style.content_margin_top = 12
	style.content_margin_bottom = 12
	panel.add_theme_stylebox_override("panel", style)
	add_child(panel)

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
	team_button.pressed.connect(_open_team)
	header.add_child(team_button)
	timeline_button = Button.new()
	timeline_button.text = "时间线"
	timeline_button.tooltip_text = "查看发生过的事情和前因后果"
	timeline_button.custom_minimum_size = Vector2(72, 32)
	timeline_button.pressed.connect(_open_timeline)
	header.add_child(timeline_button)
	advance_button = Button.new()
	advance_button.text = "推进"
	advance_button.tooltip_text = "推进到下一个时段"
	advance_button.custom_minimum_size = Vector2(64, 32)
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

func _build_timeline_modal() -> void:
	timeline_modal = PanelContainer.new()
	timeline_modal.set_anchors_preset(Control.PRESET_CENTER)
	timeline_modal.position = Vector2(-320, -250)
	timeline_modal.size = Vector2(640, 500)
	var style := StyleBoxFlat.new()
	style.bg_color = Color("111a22fa")
	style.border_color = Color("5f879e")
	style.set_border_width_all(1)
	style.corner_radius_top_left = 6
	style.corner_radius_top_right = 6
	style.corner_radius_bottom_left = 6
	style.corner_radius_bottom_right = 6
	style.content_margin_left = 20
	style.content_margin_right = 20
	style.content_margin_top = 16
	style.content_margin_bottom = 16
	timeline_modal.add_theme_stylebox_override("panel", style)
	timeline_modal.visible = false
	add_child(timeline_modal)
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
	var style := StyleBoxFlat.new()
	style.bg_color = Color("111a22fa")
	style.border_color = Color("5f879e")
	style.set_border_width_all(1)
	style.corner_radius_top_left = 6
	style.corner_radius_top_right = 6
	style.corner_radius_bottom_left = 6
	style.corner_radius_bottom_right = 6
	style.content_margin_left = 20
	style.content_margin_right = 20
	style.content_margin_top = 16
	style.content_margin_bottom = 16
	team_modal.add_theme_stylebox_override("panel", style)
	team_modal.visible = false
	add_child(team_modal)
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
	close_button.pressed.connect(func(): team_modal.visible = false)
	header.add_child(close_button)
	team_details = RichTextLabel.new()
	team_details.bbcode_enabled = true
	team_details.scroll_active = true
	team_details.size_flags_vertical = Control.SIZE_EXPAND_FILL
	team_details.add_theme_font_size_override("normal_font_size", 15)
	content.add_child(team_details)

func update_world_state(state: Dictionary) -> void:
	var company: Dictionary = state.get("company", {})
	current_time = state.get("time", {})
	current_status = str(company.get("status", "operating"))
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
	advance_button.disabled = current_status == "failed"
	advance_button.text = (
		"已结束" if current_status == "failed"
		else "到%s" % current_time.get("next_label", "下一时段")
	)
	advance_button.tooltip_text = (
		"结束深夜并进入下一天" if bool(current_time.get("crosses_day", false))
		else "推进到%s" % current_time.get("next_label", "下一时段")
	)
	error_label.visible = false
	_update_team_status(state)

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
	advance_button.disabled = current_status == "failed"
	advance_button.text = (
		"已结束" if current_status == "failed"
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
	timeline_modal.visible = true
	timeline_details.text = "正在读取事件…"
	if api_client:
		api_client.get_world_events()

func _open_team() -> void:
	timeline_modal.visible = false
	team_modal.visible = true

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

func _time_slot_text(slot: String) -> String:
	match slot:
		"afternoon": return "下午"
		"evening": return "傍晚"
		"night": return "深夜"
		_: return "上午"
