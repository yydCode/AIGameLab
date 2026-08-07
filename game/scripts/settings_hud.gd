extends CanvasLayer

const VisualTheme = preload("res://scripts/visual_theme.gd")

var api_client: Node
var settings_button: Button
var gate_overlay: ColorRect
var modal: PanelContainer
var close_button: Button
var configuration_notice: Label
var thinking_toggle: CheckButton
var token_hud_toggle: CheckButton
var response_length: OptionButton
var model_input: LineEdit
var base_url_input: LineEdit
var api_key_input: LineEdit
var save_button: Button
var syncing := false
var model_configured := false
var screen_root: Control

func _ready() -> void:
	layer = 12
	screen_root = VisualTheme.make_screen_root(self)
	settings_button = Button.new()
	settings_button.text = "⚙"
	settings_button.tooltip_text = "设置"
	settings_button.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	settings_button.offset_left = -58
	settings_button.offset_top = 112
	settings_button.offset_right = -16
	settings_button.offset_bottom = 150
	settings_button.set_anchors_preset(Control.PRESET_TOP_LEFT)
	var viewport_size := screen_root.get_viewport_rect().size
	var right_edge := minf(viewport_size.x, 1024.0) - 16.0
	settings_button.position = Vector2(right_edge - 36.0, 112.0)
	settings_button.size = Vector2(36.0, 36.0)
	settings_button.add_theme_font_size_override("font_size", 22)
	VisualTheme.apply_button(settings_button, VisualTheme.TEAL)
	settings_button.pressed.connect(_toggle_modal)
	screen_root.add_child(settings_button)
	_build_modal()

func set_api_client(client: Node) -> void:
	api_client = client

func _build_modal() -> void:
	gate_overlay = ColorRect.new()
	gate_overlay.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	gate_overlay.color = Color(0.025, 0.035, 0.045, 0.88)
	gate_overlay.mouse_filter = Control.MOUSE_FILTER_STOP
	gate_overlay.visible = false
	screen_root.add_child(gate_overlay)

	modal = PanelContainer.new()
	modal.set_anchors_preset(Control.PRESET_CENTER)
	modal.position = Vector2(-260, -325)
	modal.size = Vector2(520, 650)
	var style := VisualTheme.panel_style(true)
	style.content_margin_left = 22
	style.content_margin_right = 22
	style.content_margin_top = 18
	style.content_margin_bottom = 18
	modal.add_theme_stylebox_override("panel", style)
	modal.visible = false
	screen_root.add_child(modal)

	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 15)
	modal.add_child(content)
	var header := HBoxContainer.new()
	content.add_child(header)
	var title := Label.new()
	title.text = "游戏设置"
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.add_theme_font_size_override("font_size", 22)
	title.add_theme_color_override("font_color", Color("f4d35e"))
	header.add_child(title)
	close_button = Button.new()
	close_button.text = "×"
	close_button.tooltip_text = "关闭"
	close_button.add_theme_font_size_override("font_size", 22)
	VisualTheme.apply_button(close_button, VisualTheme.DANGER)
	close_button.pressed.connect(_close_modal)
	header.add_child(close_button)
	configuration_notice = Label.new()
	configuration_notice.text = "配置模型可开启 AI 对话、协作和自主行动；基础模拟可直接游玩。"
	configuration_notice.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	configuration_notice.add_theme_color_override("font_color", Color("ffcb77"))
	configuration_notice.add_theme_font_size_override("font_size", 15)
	content.add_child(configuration_notice)

	thinking_toggle = _make_toggle(content, "深入思考（回复会更慢）")
	response_length = OptionButton.new()
	response_length.add_item("短回复（更省用量）", 128)
	response_length.add_item("标准回复", 256)
	response_length.add_item("长回复（用量更多）", 512)
	_make_option_row(content, "回复长度", response_length)
	token_hud_toggle = _make_toggle(content, "显示 AI 用量面板")
	var separator := HSeparator.new()
	content.add_child(separator)
	var model_section := Label.new()
	model_section.text = "大模型配置"
	model_section.add_theme_font_size_override("font_size", 17)
	model_section.add_theme_color_override("font_color", Color("f4d35e"))
	content.add_child(model_section)
	model_input = _make_input_row(content, "模型名称", "例如：deepseek-chat")
	base_url_input = _make_input_row(content, "接口地址", "例如：https://api.deepseek.com/v1")
	api_key_input = _make_input_row(content, "访问密钥", "留空则保留现有密钥")
	api_key_input.secret = true

	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(spacer)
	save_button = Button.new()
	save_button.text = "保存设置"
	save_button.custom_minimum_size = Vector2(0, 38)
	VisualTheme.apply_button(save_button, VisualTheme.ACCENT)
	save_button.pressed.connect(_save)
	content.add_child(save_button)

func _make_toggle(parent: VBoxContainer, text: String) -> CheckButton:
	var row := HBoxContainer.new()
	parent.add_child(row)
	var label := Label.new()
	label.text = text
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.add_theme_font_size_override("font_size", 16)
	row.add_child(label)
	var toggle := CheckButton.new()
	VisualTheme.apply_button(toggle, VisualTheme.TEAL)
	row.add_child(toggle)
	return toggle

func _make_option_row(parent: VBoxContainer, text: String, option: OptionButton) -> void:
	var row := HBoxContainer.new()
	parent.add_child(row)
	var label := Label.new()
	label.text = text
	label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	label.add_theme_font_size_override("font_size", 16)
	row.add_child(label)
	option.custom_minimum_size = Vector2(186, 32)
	VisualTheme.apply_button(option, VisualTheme.VIOLET)
	row.add_child(option)

func _make_input_row(parent: VBoxContainer, text: String, placeholder: String) -> LineEdit:
	var row := HBoxContainer.new()
	parent.add_child(row)
	var label := Label.new()
	label.text = text
	label.custom_minimum_size = Vector2(88, 0)
	label.add_theme_font_size_override("font_size", 15)
	row.add_child(label)
	var input := LineEdit.new()
	input.placeholder_text = placeholder
	input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	input.custom_minimum_size = Vector2(0, 30)
	VisualTheme.apply_line_edit(input)
	row.add_child(input)
	return input

func _toggle_modal() -> void:
	modal.visible = not modal.visible
	if modal.visible and api_client:
		api_client.get_runtime_settings()

func _close_modal() -> void:
	modal.visible = false

func set_model_configured(configured: bool) -> void:
	model_configured = configured
	gate_overlay.visible = false
	configuration_notice.visible = not configured
	close_button.disabled = false
	settings_button.disabled = false

func update_settings(settings: Dictionary) -> void:
	syncing = true
	thinking_toggle.button_pressed = bool(settings.get("thinking_enabled", false))
	token_hud_toggle.button_pressed = bool(settings.get("token_hud_visible", true))
	model_input.text = str(settings.get("model_id", ""))
	base_url_input.text = str(settings.get("base_url", ""))
	api_key_input.text = ""
	api_key_input.placeholder_text = "已配置，留空则保持不变" if settings.get("has_api_key", false) else "请输入访问密钥"
	set_model_configured(bool(settings.get("configured", false)))
	var wanted = int(settings.get("max_tokens", 256))
	for index in response_length.item_count:
		if response_length.get_item_id(index) == wanted:
			response_length.select(index)
			break
	syncing = false

func _save() -> void:
	if syncing or not api_client:
		return
	api_client.update_runtime_settings({
		"thinking_enabled": thinking_toggle.button_pressed,
		"max_tokens": response_length.get_selected_id(),
		"token_hud_visible": token_hud_toggle.button_pressed,
		"model_id": model_input.text.strip_edges(),
		"base_url": base_url_input.text.strip_edges(),
		"api_key": api_key_input.text.strip_edges(),
	})
	modal.visible = false
