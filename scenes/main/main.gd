extends Node2D

const CELL_SIZE := 40
const GRID_ORIGIN := Vector2(24, 24)
const GRID_SIZE := Vector2i(12, 10)
const V1ContentClass := preload("res://content/world/v1_content.gd")
const PLANT_ORDER := V1ContentClass.PLANT_ORDER

var environments: Dictionary
var definitions: Dictionary
var session: FarmSession
var cursor := Vector2i(4, 4)
var selected_index := 0
var last_result: Dictionary = {}
var status_text := "先观察环境，再放置一种生命。"
var notebook_open := false
var wind_chime_player: AudioStreamPlayer

func _ready() -> void:
	session = GameState.farm_session
	environments = session.environments
	definitions = session.definitions
	session.state_changed.connect(_on_session_state_changed)
	session.day_resolved.connect(_on_day_resolved)
	_setup_wind_chime_audio()
	last_result = session.get_result()
	queue_redraw()

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("return_to_town"):
		get_tree().change_scene_to_file("res://scenes/world/world.tscn")
		return
	if event.is_action_pressed("move_up"):
		cursor.y = maxi(cursor.y - 1, 0)
	elif event.is_action_pressed("move_down"):
		cursor.y = mini(cursor.y + 1, GRID_SIZE.y - 1)
	elif event.is_action_pressed("move_left"):
		cursor.x = maxi(cursor.x - 1, 0)
	elif event.is_action_pressed("move_right"):
		cursor.x = mini(cursor.x + 1, GRID_SIZE.x - 1)
	elif event.is_action_pressed("ui_accept"):
		var selected_id: String = PLANT_ORDER[selected_index]
		if session.place(cursor, selected_id):
			status_text = "已放置 %s，可继续调整或按 E 结算。" % definitions[selected_id].display_name
		else:
			status_text = "这里不能放置生命。"
	elif event.is_action_pressed("ui_cancel"):
		if session.has_decoration() and session.decoration_cell == cursor:
			session.clear_decoration()
			status_text = "已收起装饰物。"
		elif session.placements.has(cursor):
			status_text = "已移除 %s。" % definitions[str(session.placements[cursor])].display_name
			session.remove(cursor)
		else:
			status_text = "这里没有可移除的生命或装饰。"
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_TAB:
		selected_index = (selected_index + 1) % PLANT_ORDER.size()
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_E:
		session.end_day()
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_N:
		notebook_open = not notebook_open
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_R:
		if cursor != FarmSession.WIND_CHIME_CELL:
			status_text = "移动到风铃角标记处再进行修复。"
		elif session.repair_wind_chime():
			status_text = "风铃角修复完成，新的声音加入了小镇。"
			wind_chime_player.play()
		elif session.wind_chime_is_repaired:
			status_text = "风铃角已经修复。"
		else:
			status_text = "先完成阿禾的休息角请求。"
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_D:
		if session.place_decoration(cursor):
			status_text = "装饰物已放置，可以随时移动或收起。"
		else:
			status_text = "修复风铃角后，才能在空格放置装饰。"
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_K:
		var save_result := GameState.save_game()
		status_text = "已保存生态园与小镇进度。" if save_result.get("ok", false) else "保存失败：%s" % save_result.get("error", "未知错误")
	elif event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_L:
		var load_result := GameState.load_game()
		if load_result.get("ok", false):
			status_text = "已从%s读取生态园与小镇进度。" % ("备份" if load_result.get("source", "primary") == "backup" else "存档")
		else:
			status_text = "读取失败：%s" % load_result.get("error", "未知错误")
	queue_redraw()

func _on_session_state_changed(_snapshot: Dictionary) -> void:
	last_result = session.get_result()
	queue_redraw()

func _on_day_resolved(result: Dictionary) -> void:
	last_result = result
	var visitor_text := (
		"蜜蜂到访，花源关系已记录。"
		if result.get("visitors", {}).get("bee", false)
		else "今天没有新的访客。"
	)
	if result.get("resident_request_completed_now", false):
		status_text = "阿禾喜欢这处安静的香气角落，风铃角现在可以修复。"
	else:
		status_text = "第 %d 天结算完成。%s" % [session.day - 1, visitor_text]
	queue_redraw()

func _draw() -> void:
	var font := ThemeDB.fallback_font
	for cell in environments.keys():
		var rect := _cell_rect(cell)
		var profile: EnvironmentProfile = last_result.get("effective_environments", {}).get(cell, environments[cell])
		draw_rect(rect, _environment_color(profile), true)
		draw_rect(rect, Color("#46515a"), false, 1.0)
		draw_string(
			font,
			rect.position + Vector2(3, 13),
			"%d/%d/%d" % [profile.sun, profile.moisture, profile.soil],
			HORIZONTAL_ALIGNMENT_LEFT,
			-1,
			9,
			Color("#273238")
		)
	_draw_community_area(font)

	for cell in session.placements.keys():
		var definition: LifeDefinition = definitions.get(str(session.placements[cell]))
		if definition == null:
			continue
		var rect := _cell_rect(cell)
		var state: String = last_result.get("cells", {}).get(cell, {}).get("state", "")
		var glyph := "R" if definition.life_type == "animal" else definition.id.left(1).to_upper()
		draw_circle(rect.get_center(), 12.0, _life_color(state, definition.life_type))
		draw_string(font, rect.get_center() + Vector2(-5, 5), glyph, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("#fff8df"))
	if session.has_decoration():
		var decoration_rect := _cell_rect(session.decoration_cell)
		draw_circle(decoration_rect.get_center(), 8.0, Color("#efcc74"))
		draw_line(decoration_rect.get_center() + Vector2(-5, 0), decoration_rect.get_center() + Vector2(5, 0), Color("#fff8df"), 2.0)
		draw_line(decoration_rect.get_center() + Vector2(0, -5), decoration_rect.get_center() + Vector2(0, 5), Color("#fff8df"), 2.0)

	var cursor_rect := _cell_rect(cursor)
	draw_rect(cursor_rect.grow(-2), Color("#fff4b8"), false, 3.0)

	var selected_id: String = PLANT_ORDER[selected_index]
	var selected: LifeDefinition = definitions[selected_id]
	var visitor_text := "蜜蜂已到访" if last_result.get("visitors", {}).get("bee", false) else "暂未发现蜜蜂"
	var preview_result := session.preview(cursor, selected_id)
	if not session.placements.has(cursor) and not preview_result.is_empty():
		var preview_state := str(preview_result.get("state", ""))
		draw_circle(cursor_rect.get_center(), 12.0, _life_color(preview_state, selected.life_type).darkened(0.35))
		draw_string(font, cursor_rect.get_center() + Vector2(-5, 5), "+", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("#fff8df"))

	var day_text := "第 %d 天" % session.day
	draw_string(
		font,
		Vector2(24, 462),
		" %s | 当前：%s | Enter 放置  Esc 移除  Tab 切换  E 结算  N 笔记" % [day_text, selected.display_name],
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		16,
		Color("#f4e7c2")
	)
	draw_string(
		font,
		Vector2(24, 490),
		"环境：日照/湿度/土壤 | %s | %s" % [visitor_text, status_text],
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		14,
		Color("#b6c8c7")
	)
	if notebook_open:
		_draw_notebook(font)
	else:
		_draw_inspector(font)

func _draw_inspector(font: Font) -> void:
	var panel := Rect2(530, 24, 406, 390)
	draw_rect(panel, Color("#19252c", 0.96), true)
	draw_rect(panel, Color("#d6c18a"), false, 2.0)
	draw_string(font, panel.position + Vector2(18, 30), "选中格检查", HORIZONTAL_ALIGNMENT_LEFT, -1, 22, Color("#f4e7c2"))
	draw_string(
		font,
		panel.position + Vector2(18, 58),
		"坐标 (%d, %d)" % [cursor.x, cursor.y],
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		14,
		Color("#b6c8c7")
	)

	var profile: EnvironmentProfile = last_result.get("effective_environments", {}).get(cursor, environments[cursor])
	draw_string(
		font,
		panel.position + Vector2(18, 84),
		"当前环境  日照 %d  湿度 %d  土壤 %d" % [profile.sun, profile.moisture, profile.soil],
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		14,
		Color("#dce8d6")
	)

	var line_y := 116
	if session.placements.has(cursor):
		var placed_id := str(session.placements[cursor])
		var definition: LifeDefinition = definitions[placed_id]
		var cell_result: Dictionary = last_result.get("cells", {}).get(cursor, {})
		draw_string(font, panel.position + Vector2(18, line_y), "生命：%s" % definition.display_name, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color("#f4e7c2"))
		line_y += 24
		draw_string(font, panel.position + Vector2(18, line_y), "状态：%s   成长：%s" % [_state_label(str(cell_result.get("state", ""))), _growth_label(int(cell_result.get("growth_delta", 0)))], HORIZONTAL_ALIGNMENT_LEFT, -1, 14, _state_color(str(cell_result.get("state", ""))))
		line_y += 28
		var reasons: Array = cell_result.get("reasons", [])
		draw_string(font, panel.position + Vector2(18, line_y), "影响原因", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("#d6c18a"))
		line_y += 22
		if reasons.is_empty():
			draw_string(font, panel.position + Vector2(28, line_y), "· 没有相邻修正，结果来自基础环境", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("#b6c8c7"))
			line_y += 22
		else:
			for reason in reasons.slice(0, 4):
				draw_string(font, panel.position + Vector2(28, line_y), "· " + _reason_text(reason), HORIZONTAL_ALIGNMENT_LEFT, 360, 13, Color("#dce8d6"))
				line_y += 22
	else:
		var selected_id: String = PLANT_ORDER[selected_index]
		var selected: LifeDefinition = definitions[selected_id]
		var preview_result := session.preview(cursor, selected_id)
		draw_string(font, panel.position + Vector2(18, line_y), "预览放置：%s" % selected.display_name, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, Color("#f4e7c2"))
		line_y += 24
		draw_string(font, panel.position + Vector2(18, line_y), "预计状态：%s" % _state_label(str(preview_result.get("state", ""))), HORIZONTAL_ALIGNMENT_LEFT, -1, 14, _state_color(str(preview_result.get("state", ""))))
		line_y += 28
		var preview_reasons: Array = preview_result.get("reasons", [])
		if preview_reasons.is_empty():
			draw_string(font, panel.position + Vector2(18, line_y), "· 这里主要受基础环境影响", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("#b6c8c7"))
			line_y += 22
		else:
			draw_string(font, panel.position + Vector2(18, line_y), "相邻影响", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("#d6c18a"))
			line_y += 22
			for reason in preview_reasons.slice(0, 3):
				draw_string(font, panel.position + Vector2(28, line_y), "· " + _reason_text(reason), HORIZONTAL_ALIGNMENT_LEFT, 360, 13, Color("#dce8d6"))
				line_y += 22
		var affected: Array = preview_result.get("affected_neighbors", [])
		if not affected.is_empty() and line_y < 348:
			draw_string(font, panel.position + Vector2(18, line_y), "放置后会改变", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color("#d6c18a"))
			line_y += 22
			for item in affected.slice(0, 3):
				draw_string(font, panel.position + Vector2(28, line_y), "· 邻格 %s：%s" % [_cell_text(item.cell), _delta_text(item.delta)], HORIZONTAL_ALIGNMENT_LEFT, 360, 13, Color("#dce8d6"))
				line_y += 22

	var request_text := "已完成" if session.resident_request_is_completed else "需要香气与柔和日照"
	var repair_text := "已修复" if session.wind_chime_is_repaired else "待修复"
	draw_string(font, panel.position + Vector2(18, 318), "阿禾请求：%s" % request_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("#dce8d6"))
	draw_string(font, panel.position + Vector2(18, 340), "风铃角：%s" % repair_text, HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color("#dce8d6"))
	draw_string(font, panel.position + Vector2(18, 366), "R 修复 · D 装饰 · K 保存 · L 读取 · Q 返回小镇", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("#899b9b"))

func _draw_community_area(font: Font) -> void:
	var area := Rect2(
		GRID_ORIGIN + Vector2(FarmSession.REST_CORNER.position) * CELL_SIZE,
		Vector2(FarmSession.REST_CORNER.size) * CELL_SIZE - Vector2(2, 2)
	)
	draw_rect(area, Color("#d6c18a", 0.14), true)
	draw_rect(area, Color("#d6c18a"), false, 2.0)
	draw_string(font, area.position + Vector2(6, 18), "阿禾的休息角", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color("#fff4b8"))
	if session.resident_request_is_completed:
		var resident_center := area.position + Vector2(area.size.x - 16, 18)
		draw_circle(resident_center, 9.0, Color("#709c86"))
		draw_string(font, resident_center + Vector2(-6, 5), "禾", HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color("#fff8df"))
	var chime_rect := _cell_rect(FarmSession.WIND_CHIME_CELL)
	var chime_color := Color("#8fcf8f") if session.wind_chime_is_repaired else Color("#d8a36e")
	draw_line(chime_rect.get_center() + Vector2(0, -9), chime_rect.get_center() + Vector2(0, 7), chime_color, 2.0)
	draw_circle(chime_rect.get_center() + Vector2(0, 9), 4.0, chime_color)

func _setup_wind_chime_audio() -> void:
	wind_chime_player = AudioStreamPlayer.new()
	add_child(wind_chime_player)
	var stream := AudioStreamWAV.new()
	stream.format = AudioStreamWAV.FORMAT_16_BITS
	stream.mix_rate = 22050
	stream.stereo = false
	var duration := 0.9
	var sample_count := int(float(stream.mix_rate) * duration)
	var audio_data := PackedByteArray()
	audio_data.resize(sample_count * 2)
	for sample_index in range(sample_count):
		var time := float(sample_index) / float(stream.mix_rate)
		var envelope := pow(1.0 - time / duration, 2.0)
		var tone := sin(TAU * 523.25 * time) * 0.58 + sin(TAU * 659.25 * time) * 0.34
		var sample := clampi(int(tone * envelope * 9000.0), -32768, 32767)
		audio_data.encode_s16(sample_index * 2, sample)
	stream.data = audio_data
	wind_chime_player.stream = stream

func _state_label(state: String) -> String:
	match state:
		"healthy":
			return "舒展"
		"strained":
			return "吃力"
		"struggling":
			return "低迷"
		_:
			return "未知"

func _state_color(state: String) -> Color:
	match state:
		"healthy":
			return Color("#8fcf8f")
		"strained":
			return Color("#e4c16a")
		"struggling":
			return Color("#df8585")
		_:
			return Color("#b6c8c7")

func _growth_label(delta: int) -> String:
	if delta > 0:
		return "本日 +1"
	if delta < 0:
		return "本日 -1"
	return "保持"

func _reason_text(reason: Dictionary) -> String:
	var source_id := str(reason.get("source_id", "邻居"))
	var relation_id := str(reason.get("relation_id", "影响"))
	var source: LifeDefinition = definitions.get(source_id)
	var source_name: String = source.display_name if source != null else source_id
	var relation_name: String = {
		"shadow": "提供阴影",
		"moisture": "保持湿度",
		"nitrogen": "改善土壤",
		"animal_fertility": "贡献肥力"
	}.get(relation_id, relation_id)
	return "%s：%s" % [source_name, relation_name]

func _cell_text(cell: Vector2i) -> String:
	return "(%d,%d)" % [cell.x, cell.y]

func _delta_text(delta: Dictionary) -> String:
	var parts: Array[String] = []
	for field in ["sun", "moisture", "soil"]:
		var amount := int(delta.get(field, 0))
		if amount == 0:
			continue
		var label: String = {"sun": "日照", "moisture": "湿度", "soil": "土壤"}[field]
		parts.append("%s %s%d" % [label, "+" if amount > 0 else "", amount])
	return "、".join(parts) if not parts.is_empty() else "无变化"

func _draw_notebook(font: Font) -> void:
	var panel := Rect2(530, 24, 406, 390)
	draw_rect(panel, Color("#19252c", 0.96), true)
	draw_rect(panel, Color("#d6c18a"), false, 2.0)
	draw_string(
		font,
		panel.position + Vector2(18, 30),
		"农场笔记",
		HORIZONTAL_ALIGNMENT_LEFT,
		-1,
		22,
		Color("#f4e7c2")
	)
	var entries: Array[Dictionary] = session.get_notebook()
	if entries.is_empty():
		draw_string(
			font,
			panel.position + Vector2(18, 68),
			"还没有记录。先放置并结束一天。",
			HORIZONTAL_ALIGNMENT_LEFT,
			-1,
			14,
			Color("#b6c8c7")
		)
		return
	var line_y := 68
	for entry in entries.slice(maxi(entries.size() - 7, 0), entries.size()):
		draw_string(
			font,
			panel.position + Vector2(18, line_y),
			"· " + _notebook_entry_text(entry),
			HORIZONTAL_ALIGNMENT_LEFT,
			360,
			14,
			Color("#dce8d6")
		)
		line_y += 34

func _notebook_entry_text(entry: Dictionary) -> String:
	var source_id := str(entry.get("source_id", ""))
	var source: LifeDefinition = definitions.get(source_id)
	var source_name := source.display_name if source != null else "相邻生命"
	match str(entry.get("relation_id", "")):
		"shadow":
			return "%s为邻格遮挡了日照" % source_name
		"moisture":
			return "%s帮助邻格保持湿度" % source_name
		"nitrogen":
			return "%s改善了邻格土壤" % source_name
		"animal_fertility":
			return "%s为邻格补充了肥力" % source_name
		"flower_attracts_bee":
			return "相近的花朵吸引了蜜蜂"
		"aroma_calms_rabbit":
			return "芳香让相邻的小兔安静下来"
		"environment_suits_rest":
			return "芳香与柔和日照吸引阿禾停留"
		_:
			return "记录了一种新的生态关系"

func _cell_rect(cell: Vector2i) -> Rect2:
	return Rect2(GRID_ORIGIN + Vector2(cell) * CELL_SIZE, Vector2(CELL_SIZE - 2, CELL_SIZE - 2))

func _environment_color(profile: EnvironmentProfile) -> Color:
	var sunlight := float(profile.sun) / 2.0
	var moisture := float(profile.moisture) / 2.0
	var soil := float(profile.soil) / 2.0
	return Color(0.25 + sunlight * 0.25, 0.28 + moisture * 0.28, 0.25 + soil * 0.22)

func _life_color(state: String, life_type: String) -> Color:
	if life_type == "animal":
		return Color("#a86d4f")
	if state == "healthy":
		return Color("#5d9c68")
	if state == "strained":
		return Color("#c39b4e")
	return Color("#a55b5b")
