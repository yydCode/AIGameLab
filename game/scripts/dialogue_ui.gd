# 对话UI脚本
extends CanvasLayer

const VisualTheme = preload("res://scripts/visual_theme.gd")

# 节点引用
@onready var panel: Panel = $Panel
@onready var npc_name_label: Label = $Panel/NPCName
@onready var npc_title_label: Label = $Panel/NPCTitle
@onready var dialogue_text: RichTextLabel = $Panel/DialogueText
@onready var player_input: LineEdit = $Panel/PlayerInput
@onready var send_button: Button = $Panel/SendButton
@onready var close_button: Button = $Panel/CloseButton

# 当前对话的NPC
var current_npc_name: String = ""
var is_streaming: bool = false
var stream_has_content: bool = false
var stream_pending_text: String = ""
var stream_finish_pending: bool = false
var stream_reveal_budget: float = 0.0
var dialogue_history: Array[Dictionary] = []
var current_response_text: String = ""
var model_configured := false
const STREAM_CHARS_PER_SECOND: float = 60.0

# API客户端引用
var api_client: Node = null

func _ready():
	panel.add_theme_stylebox_override("panel", VisualTheme.panel_style(true))
	VisualTheme.apply_heading(npc_name_label, 22)
	npc_title_label.add_theme_color_override("font_color", VisualTheme.TEXT_MUTED)
	dialogue_text.add_theme_color_override("default_color", VisualTheme.TEXT)
	VisualTheme.apply_line_edit(player_input)
	VisualTheme.apply_button(send_button, VisualTheme.TEAL)
	VisualTheme.apply_button(close_button, VisualTheme.DANGER)

	# 添加到对话系统组
	add_to_group("dialogue_system")

	# 初始隐藏
	visible = false

	# 连接按钮信号
	send_button.pressed.connect(_on_send_button_pressed)
	close_button.pressed.connect(_on_close_button_pressed)
	player_input.text_submitted.connect(_on_text_submitted)

	# 获取API客户端
	api_client = get_node_or_null("/root/APIClient")
	if api_client:
		api_client.chat_response_received.connect(_on_chat_response_received)
		api_client.chat_error.connect(_on_chat_error)
		api_client.chat_stream_chunk.connect(_on_chat_stream_chunk)
		api_client.chat_stream_completed.connect(_on_chat_stream_completed)

	print("[INFO] 对话UI初始化完成")

func _process(delta: float) -> void:
	# WebSocket packets can arrive together in one Godot frame. Reveal queued
	# text at a steady rate so a burst still looks like a live response.
	if stream_pending_text.is_empty():
		if stream_finish_pending:
			_complete_stream_display()
		return

	stream_reveal_budget += delta * STREAM_CHARS_PER_SECOND
	var reveal_count := mini(int(stream_reveal_budget), stream_pending_text.length())
	if reveal_count <= 0:
		return

	var visible_text := stream_pending_text.substr(0, reveal_count)
	stream_pending_text = stream_pending_text.substr(reveal_count)
	stream_reveal_budget -= reveal_count
	dialogue_text.add_text(visible_text)
	current_response_text += visible_text
	dialogue_text.scroll_to_line(dialogue_text.get_line_count() - 1)

# ⭐ 处理对话框快捷键
func _input(event: InputEvent):
	# 如果对话框不可见,不处理
	if not visible:
		return

	if event is InputEventKey and event.pressed and not event.echo:
		# ESC键 - 关闭对话框 
		if event.keycode == KEY_ESCAPE:
			hide_dialogue()
			get_viewport().set_input_as_handled()
			print("[DEBUG] ESC键关闭对话框")
			return

		# 回车键 - 发送消息 (仅当输入框有焦点时) 
		if event.keycode == KEY_ENTER or event.keycode == KEY_KP_ENTER:
			if player_input.has_focus():
				send_message()
				get_viewport().set_input_as_handled()
				print("[DEBUG] 回车键发送消息")
			return

		# 屏蔽移动键和交互键,防止触发游戏操作 ⭐ WASD键
		if event.keycode in [KEY_E, KEY_SPACE, KEY_W, KEY_A, KEY_S, KEY_D]:
			get_viewport().set_input_as_handled()
			# 只在第一次屏蔽时打印,避免刷屏
			match event.keycode:
				KEY_E:
					print("[DEBUG] 对话框中屏蔽了E键输入")
				KEY_SPACE:
					print("[DEBUG] 对话框中屏蔽了空格键输入")
				KEY_W:
					print("[DEBUG] 对话框中屏蔽了W键输入")
				KEY_A:
					print("[DEBUG] 对话框中屏蔽了A键输入")
				KEY_S:
					print("[DEBUG] 对话框中屏蔽了S键输入")
				KEY_D:
					print("[DEBUG] 对话框中屏蔽了D键输入")

func start_dialogue(npc_name: String):
	"""开始与NPC对话"""
	current_npc_name = npc_name

	# 通知NPC进入交互状态 (停止移动) 
	var npc = get_npc_by_name(npc_name)
	if npc and npc.has_method("set_interacting"):
		npc.set_interacting(true)

	# 设置NPC信息
	npc_name_label.text = npc_name
	npc_title_label.text = Config.NPC_TITLES.get(npc_name, "")

	# Start a fresh structured conversation history.
	dialogue_history.clear()
	current_response_text = ""
	_render_dialogue_history()

	# 清空输入框
	player_input.text = ""

	# 显示对话框
	show_dialogue()
	if not model_configured:
		dialogue_text.clear()
		dialogue_text.append_text("[color=#ffcb77]和角色进行自然语言对话需要先配置大模型。[/color]\n请在右上角设置中填写模型名称、接口地址和访问密钥。\n\n办公室探索、风险处理和时间推进仍可直接体验。")
		player_input.editable = false
		send_button.disabled = true
		return

	# 聚焦输入框
	player_input.grab_focus()

	print("[INFO] 开始对话: ", npc_name)

func show_dialogue():
	"""显示对话框"""
	visible = true

	# 通知玩家进入交互状态 (禁用移动)
	var player = get_tree().get_first_node_in_group("player")
	if player and player.has_method("set_interacting"):
		player.set_interacting(true)

func hide_dialogue():
	"""隐藏对话框"""
	visible = false

	# 通知NPC退出交互状态 (恢复移动) 
	if current_npc_name != "":
		var npc = get_npc_by_name(current_npc_name)
		if npc and npc.has_method("set_interacting"):
			npc.set_interacting(false)

	current_npc_name = ""

	# 通知玩家退出交互状态 (启用移动)
	var player = get_tree().get_first_node_in_group("player")
	if player and player.has_method("set_interacting"):
		player.set_interacting(false)

func _on_send_button_pressed():
	"""发送按钮点击"""
	send_message()

func _on_text_submitted(_text: String):
	"""输入框回车"""
	send_message()

func send_message():
	"""发送消息"""
	if is_streaming:
		return

	var message = player_input.text.strip_edges()
	
	if message.is_empty():
		return
	
	if current_npc_name.is_empty():
		print("[ERROR] 没有选择NPC")
		return
	
	# Store and redraw the player's message before starting the request.
	dialogue_history.append({"speaker": "player", "text": message})
	current_response_text = ""
	_render_dialogue_history()
	
	# 清空输入框
	player_input.text = ""
	
	# Give immediate feedback before the first model token arrives.
	dialogue_text.push_color(Color.YELLOW)
	dialogue_text.add_text(current_npc_name + ":")
	dialogue_text.pop()
	dialogue_text.push_color(Color.GRAY)
	dialogue_text.add_text(" 正在输入...")
	dialogue_text.pop()
	is_streaming = true
	stream_has_content = false
	stream_pending_text = ""
	stream_finish_pending = false
	stream_reveal_budget = 0.0
	send_button.disabled = true
	
	# 发送流式API请求
	if api_client:
		api_client.send_stream_chat(current_npc_name, message)
	else:
		is_streaming = false
		send_button.disabled = false
		print("[ERROR] API客户端未找到")

func _on_chat_response_received(npc_name: String, message: String):
	"""收到NPC回复"""
	if npc_name != current_npc_name:
		return
	dialogue_history.append({"speaker": "npc", "text": message})
	_render_dialogue_history()
	
	# 滚动到底部
	dialogue_text.scroll_to_line(dialogue_text.get_line_count() - 1)

func _on_chat_stream_chunk(npc_name: String, text: String):
	if npc_name != current_npc_name:
		return
	if not stream_has_content:
		_replace_typing_indicator(npc_name)
		stream_has_content = true
	stream_pending_text += text

func _on_chat_stream_completed(npc_name: String):
	if npc_name != current_npc_name:
		return
	if not stream_has_content:
		_replace_typing_indicator(npc_name)
		var fallback_text := "刚才走神了，你再说一遍？"
		dialogue_text.push_color(Color.GRAY)
		dialogue_text.add_text(fallback_text)
		dialogue_text.pop()
		current_response_text = fallback_text
		stream_has_content = true
	stream_finish_pending = true
	if not stream_pending_text.is_empty():
		return
	_complete_stream_display()

func _complete_stream_display() -> void:
	is_streaming = false
	stream_has_content = false
	stream_finish_pending = false
	stream_reveal_budget = 0.0
	send_button.disabled = false
	dialogue_text.add_text("\n")
	if not current_response_text.is_empty():
		dialogue_history.append({"speaker": "npc", "text": current_response_text})
	current_response_text = ""
	dialogue_text.scroll_to_line(dialogue_text.get_line_count() - 1)

func _on_chat_error(error_message: String):
	"""对话错误"""
	is_streaming = false
	stream_has_content = false
	stream_pending_text = ""
	stream_finish_pending = false
	stream_reveal_budget = 0.0
	current_response_text = ""
	send_button.disabled = false
	var message := error_message
	if error_message.contains("配置模型") or error_message.contains("模型名称"):
		message += " 请在右上角设置中完成模型配置后再试。"
	dialogue_text.append_text("[color=red]错误: " + message + "[/color]\n")

func set_model_configured(configured: bool) -> void:
	model_configured = configured
	if not visible:
		return
	player_input.editable = configured
	send_button.disabled = not configured
	if configured:
		player_input.grab_focus()

func _replace_typing_indicator(npc_name: String):
	_render_dialogue_history()
	dialogue_text.push_color(Color.YELLOW)
	dialogue_text.add_text(npc_name + ":")
	dialogue_text.pop()
	dialogue_text.add_text(" ")

func _render_dialogue_history() -> void:
	dialogue_text.clear()
	dialogue_text.push_color(Color.GRAY)
	dialogue_text.add_text("与 " + current_npc_name + " 的对话开始...\n")
	dialogue_text.pop()

	for entry in dialogue_history:
		dialogue_text.add_text("\n")
		if entry.get("speaker", "") == "player":
			dialogue_text.push_color(Color.CYAN)
			dialogue_text.add_text("玩家:")
		else:
			dialogue_text.push_color(Color.YELLOW)
			dialogue_text.add_text(current_npc_name + ":")
		dialogue_text.pop()
		dialogue_text.add_text(" " + str(entry.get("text", "")) + "\n")

func _on_close_button_pressed():
	"""关闭按钮点击"""
	hide_dialogue()

# ⭐ 根据名字获取NPC节点
func get_npc_by_name(npc_name: String) -> Node:
	"""根据名字获取NPC节点"""
	var npcs = get_tree().get_nodes_in_group("npcs")
	for npc in npcs:
		if npc.npc_name == npc_name:
			return npc
	return null
