# API客户端 - 与FastAPI后端通信
extends Node

# 信号定义
signal chat_response_received(npc_name: String, message: String)
signal chat_error(error_message: String)
signal chat_stream_chunk(npc_name: String, text: String)
signal chat_stream_completed(npc_name: String)
signal npc_status_received(dialogues: Dictionary)
signal npc_list_received(npcs: Array)
signal game_state_received(state: Dictionary)
signal token_usage_received(usage: Dictionary)
signal runtime_settings_received(settings: Dictionary)
signal npc_action_received(action: Dictionary)
signal active_actions_received(actions: Array)
signal npc_collaboration_received(action_id: int, dialogue: Array)
signal npc_collaboration_failed(action_id: int, error_message: String)
signal world_state_received(state: Dictionary)
signal world_events_received(events: Array)
signal world_request_failed(error_message: String)

# HTTP请求节点
var http_chat: HTTPRequest
var http_status: HTTPRequest
var http_npcs: HTTPRequest
var http_game: HTTPRequest
var http_usage: HTTPRequest
var http_settings: HTTPRequest
var http_actions: HTTPRequest
var http_collaboration: HTTPRequest
var http_world: HTTPRequest
var http_world_events: HTTPRequest
var http_world_advance: HTTPRequest
var http_world_risk: HTTPRequest
var http_world_commitment: HTTPRequest
var http_world_period_action: HTTPRequest
var http_world_goal_opportunity: HTTPRequest
var http_world_opportunity: HTTPRequest
var collaboration_action_id: int = -1
var stream_client: HTTPClient = null
var chat_socket: WebSocketPeer = null
var stream_active: bool = false
var stream_request_sent: bool = false
var stream_npc_name: String = ""
var stream_message: String = ""
var stream_buffer: String = ""
var stream_last_activity_msec: int = 0
const STREAM_TIMEOUT_MSEC: int = 25000

func _ready():
	# 创建HTTP请求节点
	http_chat = HTTPRequest.new()
	http_status = HTTPRequest.new()
	http_npcs = HTTPRequest.new()
	http_game = HTTPRequest.new()
	http_usage = HTTPRequest.new()
	http_settings = HTTPRequest.new()
	http_actions = HTTPRequest.new()
	http_collaboration = HTTPRequest.new()
	http_world = HTTPRequest.new()
	http_world_events = HTTPRequest.new()
	http_world_advance = HTTPRequest.new()
	http_world_risk = HTTPRequest.new()
	http_world_commitment = HTTPRequest.new()
	http_world_period_action = HTTPRequest.new()
	http_world_goal_opportunity = HTTPRequest.new()
	http_world_opportunity = HTTPRequest.new()
	
	add_child(http_chat)
	add_child(http_status)
	add_child(http_npcs)
	add_child(http_game)
	add_child(http_usage)
	add_child(http_settings)
	add_child(http_actions)
	add_child(http_collaboration)
	add_child(http_world)
	add_child(http_world_events)
	add_child(http_world_advance)
	add_child(http_world_risk)
	add_child(http_world_commitment)
	add_child(http_world_period_action)
	add_child(http_world_goal_opportunity)
	add_child(http_world_opportunity)
	
	# 连接信号
	http_chat.request_completed.connect(_on_chat_request_completed)
	http_status.request_completed.connect(_on_status_request_completed)
	http_npcs.request_completed.connect(_on_npcs_request_completed)
	http_game.request_completed.connect(_on_game_request_completed)
	http_usage.request_completed.connect(_on_usage_request_completed)
	http_settings.request_completed.connect(_on_settings_request_completed)
	http_actions.request_completed.connect(_on_actions_request_completed)
	http_collaboration.request_completed.connect(_on_collaboration_request_completed)
	http_world.request_completed.connect(_on_world_request_completed)
	http_world_events.request_completed.connect(_on_world_events_request_completed)
	http_world_advance.request_completed.connect(_on_world_advance_request_completed)
	http_world_risk.request_completed.connect(_on_world_risk_request_completed)
	http_world_commitment.request_completed.connect(_on_world_commitment_request_completed)
	http_world_period_action.request_completed.connect(_on_world_period_action_request_completed)
	http_world_goal_opportunity.request_completed.connect(_on_world_goal_opportunity_request_completed)
	http_world_opportunity.request_completed.connect(_on_world_opportunity_request_completed)
	
	print("[INFO] API客户端初始化完成")

func _process(_delta: float) -> void:
	if stream_active and Time.get_ticks_msec() - stream_last_activity_msec > STREAM_TIMEOUT_MSEC:
		chat_error.emit("对话响应超时，请重试")
		_finish_stream()
		return

	if chat_socket:
		_poll_chat_socket()

	if not stream_active or stream_client == null:
		return

	stream_client.poll()
	var status = stream_client.get_status()
	if status == HTTPClient.STATUS_CONNECTED and not stream_request_sent:
		stream_request_sent = true
		var headers: PackedStringArray = ["Content-Type: application/json", "Accept: application/x-ndjson"]
		var error = stream_client.request(
			HTTPClient.METHOD_POST,
			"/chat/stream",
			headers,
			JSON.stringify({"npc_name": stream_npc_name, "message": stream_message, "player_id": Config.PLAYER_ID})
		)
		if error != OK:
			chat_error.emit("流式请求发送失败")
			_finish_stream()
	elif status == HTTPClient.STATUS_BODY:
		if stream_client.get_response_code() != 200:
			chat_error.emit("服务器错误: " + str(stream_client.get_response_code()))
			_finish_stream()
			return
		var chunk = stream_client.read_response_body_chunk()
		if chunk.size() > 0:
			_consume_stream_chunk(chunk.get_string_from_utf8())
	elif status == HTTPClient.STATUS_DISCONNECTED:
		_finish_stream()
	elif status in [HTTPClient.STATUS_CANT_CONNECT, HTTPClient.STATUS_CONNECTION_ERROR, HTTPClient.STATUS_TLS_HANDSHAKE_ERROR]:
		chat_error.emit("流式连接失败")
		_finish_stream()

# ==================== 对话API ====================
func send_chat(npc_name: String, message: String) -> void:
	"""发送对话请求"""
	var data = {
		"npc_name": npc_name,
		"message": message,
		"player_id": Config.PLAYER_ID
	}
	
	var json_string = JSON.stringify(data)
	var headers = ["Content-Type: application/json"]
	
	print("[API] POST /chat -> ", data)
	
	var error = http_chat.request(
		Config.API_CHAT,
		headers,
		HTTPClient.METHOD_POST,
		json_string
	)
	
	if error != OK:
		print("[ERROR] 发送对话请求失败: ", error)
		chat_error.emit("网络请求失败")

func _on_chat_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	"""处理对话响应"""
	if response_code != 200:
		print("[ERROR] 对话请求失败: HTTP ", response_code)
		chat_error.emit("服务器错误: " + str(response_code))
		if stream_active:
			_finish_stream()
		return
	
	var json = JSON.new()
	var parse_result = json.parse(body.get_string_from_utf8())
	
	if parse_result != OK:
		print("[ERROR] 解析响应失败")
		chat_error.emit("响应解析失败")
		if stream_active:
			_finish_stream()
		return
	
	var response = json.data
	
	if response.has("success") and response["success"]:
		var npc_name = response["npc_name"]
		var msg = response["message"]
		print("[INFO] 收到NPC回复: ", npc_name, " -> ", msg)
		if stream_active:
			chat_stream_chunk.emit(npc_name, msg)
			_finish_stream()
		else:
			chat_response_received.emit(npc_name, msg)
	else:
		chat_error.emit("对话失败")
		if stream_active:
			_finish_stream()

func send_stream_chat(npc_name: String, message: String) -> void:
	"""Start a true token stream over WebSocket."""
	if stream_active:
		chat_error.emit("上一条回复尚未完成")
		return

	stream_active = true
	stream_request_sent = false
	stream_npc_name = npc_name
	stream_message = message
	stream_buffer = ""
	stream_last_activity_msec = Time.get_ticks_msec()
	chat_socket = WebSocketPeer.new()
	var error = chat_socket.connect_to_url(Config.WS_CHAT_URL)
	if error != OK:
		chat_error.emit("无法连接到实时对话服务")
		_finish_stream()

func _poll_chat_socket() -> void:
	var socket := chat_socket
	socket.poll()
	var state = socket.get_ready_state()
	if state == WebSocketPeer.STATE_OPEN:
		if not stream_request_sent:
			stream_request_sent = true
			stream_last_activity_msec = Time.get_ticks_msec()
			socket.send_text(JSON.stringify({"npc_name": stream_npc_name, "message": stream_message, "player_id": Config.PLAYER_ID}))
		while chat_socket == socket and socket.get_available_packet_count() > 0:
			var json = JSON.new()
			if json.parse(socket.get_packet().get_string_from_utf8()) != OK:
				chat_error.emit("实时响应解析失败")
				_finish_stream()
				return
			stream_last_activity_msec = Time.get_ticks_msec()
			_handle_stream_event(json.data)
	elif state == WebSocketPeer.STATE_CLOSED:
		if stream_active:
			chat_error.emit("实时对话连接提前关闭")
			_finish_stream()

func _consume_stream_chunk(data: String) -> void:
	stream_buffer += data
	while true:
		var newline_index = stream_buffer.find("\n")
		if newline_index == -1:
			return
		var line = stream_buffer.substr(0, newline_index).strip_edges()
		stream_buffer = stream_buffer.substr(newline_index + 1)
		if line.is_empty():
			continue

		var json = JSON.new()
		if json.parse(line) != OK:
			chat_error.emit("流式响应解析失败")
			_finish_stream()
			return
		_handle_stream_event(json.data)

func _handle_stream_event(event: Dictionary) -> void:
	match event.get("type", ""):
		"token":
			chat_stream_chunk.emit(event.get("npc_name", stream_npc_name), event.get("text", ""))
		"done":
			if chat_socket and chat_socket.get_ready_state() == WebSocketPeer.STATE_OPEN:
				chat_socket.send_text(JSON.stringify({"type": "ack"}))
				chat_socket.poll()
			_finish_stream()
		"error":
			chat_error.emit(event.get("message", "生成失败"))
			_finish_stream()
		"game_state":
			var state = event.get("state", {})
			if state is Dictionary:
				game_state_received.emit(state)
		"token_usage":
			var usage = event.get("usage", {})
			if usage is Dictionary:
				token_usage_received.emit(usage)
		"npc_action":
			var action = event.get("action", {})
			if action is Dictionary:
				npc_action_received.emit(action)
		"world_state":
			var world_state = event.get("state", {})
			if world_state is Dictionary:
				world_state_received.emit(world_state)

func _finish_stream() -> void:
	if not stream_active:
		return
	var completed_npc = stream_npc_name
	stream_active = false
	stream_request_sent = false
	stream_npc_name = ""
	stream_message = ""
	stream_buffer = ""
	stream_last_activity_msec = 0
	if stream_client:
		stream_client.close()
	stream_client = null
	if chat_socket:
		chat_socket.close()
	chat_socket = null
	chat_stream_completed.emit(completed_npc)

# ==================== NPC状态API ====================
func get_npc_status() -> void:
	"""获取NPC状态"""
	# 检查是否正在处理请求
	if http_status.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		print("[WARN] NPC状态请求正在处理中,跳过本次请求")
		return

	print("[API] GET /npcs/status")

	var error = http_status.request(Config.API_NPC_STATUS)

	if error != OK:
		print("[ERROR] 获取NPC状态失败: ", error)

func _on_status_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	"""处理NPC状态响应"""
	if response_code != 200:
		print("[ERROR] NPC状态请求失败: HTTP ", response_code)
		return
	
	var json = JSON.new()
	var parse_result = json.parse(body.get_string_from_utf8())
	
	if parse_result != OK:
		print("[ERROR] 解析NPC状态失败")
		return
	
	var response = json.data
	
	if response.has("dialogues"):
		var dialogues = response["dialogues"]
		print("[INFO] 收到NPC状态更新: ", dialogues.size(), "个NPC")
		npc_status_received.emit(dialogues)

# ==================== NPC列表API ====================
func get_npc_list() -> void:
	"""获取NPC列表"""
	print("[API] GET /npcs")
	
	var error = http_npcs.request(Config.API_NPCS)
	
	if error != OK:
		print("[ERROR] 获取NPC列表失败: ", error)

func _on_npcs_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	"""处理NPC列表响应"""
	if response_code != 200:
		print("[ERROR] NPC列表请求失败: HTTP ", response_code)
		return
	
	var json = JSON.new()
	var parse_result = json.parse(body.get_string_from_utf8())
	
	if parse_result != OK:
		print("[ERROR] 解析NPC列表失败")
		return
	
	var response = json.data
	
	if response.has("npcs"):
		var npcs = response["npcs"]
		print("[INFO] 收到NPC列表: ", npcs.size(), "个NPC")
		npc_list_received.emit(npcs)

# ==================== 游戏进度API ====================
func get_game_state() -> void:
	if http_game.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url = Config.API_GAME_STATE + "?player_id=" + Config.PLAYER_ID.uri_encode()
	var error = http_game.request(url)
	if error != OK:
		print("[ERROR] 获取游戏进度失败: ", error)

func _on_game_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	if response_code != 200:
		print("[ERROR] 游戏进度请求失败: HTTP ", response_code)
		return
	var json = JSON.new()
	if json.parse(body.get_string_from_utf8()) != OK or not (json.data is Dictionary):
		print("[ERROR] 解析游戏进度失败")
		return
	game_state_received.emit(json.data)

func get_token_usage() -> void:
	if http_usage.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url = Config.API_TOKEN_USAGE + "?player_id=" + Config.PLAYER_ID.uri_encode()
	var error = http_usage.request(url)
	if error != OK:
		print("[ERROR] 获取Token统计失败: ", error)

func _on_usage_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	if response_code != 200:
		print("[ERROR] Token统计请求失败: HTTP ", response_code)
		return
	var json = JSON.new()
	if json.parse(body.get_string_from_utf8()) != OK or not (json.data is Dictionary):
		print("[ERROR] 解析Token统计失败")
		return
	token_usage_received.emit(json.data)

# ==================== 运行设置API ====================
func get_runtime_settings() -> void:
	if http_settings.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url = Config.API_SETTINGS + "?player_id=" + Config.PLAYER_ID.uri_encode()
	var error = http_settings.request(url)
	if error != OK:
		print("[ERROR] 获取设置失败: ", error)

func update_runtime_settings(changes: Dictionary) -> void:
	if http_settings.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var payload = changes.duplicate()
	payload["player_id"] = Config.PLAYER_ID
	var error = http_settings.request(
		Config.API_SETTINGS,
		["Content-Type: application/json"],
		HTTPClient.METHOD_PUT,
		JSON.stringify(payload)
	)
	if error != OK:
		print("[ERROR] 保存设置失败: ", error)

func _on_settings_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	if response_code != 200:
		print("[ERROR] 设置请求失败: HTTP ", response_code)
		return
	var json = JSON.new()
	if json.parse(body.get_string_from_utf8()) != OK or not (json.data is Dictionary):
		print("[ERROR] 解析设置失败")
		return
	runtime_settings_received.emit(json.data)

func get_active_actions() -> void:
	if http_actions.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url = Config.API_BASE_URL + "/actions?player_id=" + Config.PLAYER_ID.uri_encode()
	print("[API] GET /actions")
	if http_actions.request(url) != OK:
		print("[ERROR] 获取NPC行动失败")

func complete_npc_action(action_id: int) -> void:
	if http_actions.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url = Config.API_BASE_URL + "/actions/%d/complete?player_id=%s" % [action_id, Config.PLAYER_ID.uri_encode()]
	if http_actions.request(url, [], HTTPClient.METHOD_POST) != OK:
		print("[ERROR] 完成NPC行动失败")

func generate_npc_collaboration(action_id: int) -> void:
	if http_collaboration.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	collaboration_action_id = action_id
	var url = Config.API_BASE_URL + "/actions/%d/collaborate?player_id=%s" % [action_id, Config.PLAYER_ID.uri_encode()]
	print("[API] POST /actions/", action_id, "/collaborate")
	if http_collaboration.request(url, [], HTTPClient.METHOD_POST) != OK:
		npc_collaboration_failed.emit(action_id, "协作对话请求未能发出")
		collaboration_action_id = -1

func _on_actions_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	if response_code != 200:
		print("[ERROR] NPC行动请求失败: HTTP ", response_code)
		return
	var json = JSON.new()
	if json.parse(body.get_string_from_utf8()) != OK or not (json.data is Dictionary):
		return
	if json.data.has("actions"):
		print("[INFO] 收到NPC行动: ", json.data["actions"].size(), " 条")
		active_actions_received.emit(json.data["actions"])

func _on_collaboration_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	var action_id := collaboration_action_id
	collaboration_action_id = -1
	if response_code != 200:
		npc_collaboration_failed.emit(action_id, "协作对话生成失败: HTTP " + str(response_code))
		return
	var json = JSON.new()
	if json.parse(body.get_string_from_utf8()) != OK or not (json.data is Dictionary):
		npc_collaboration_failed.emit(action_id, "协作对话响应无法解析")
		return
	var dialogue = json.data.get("dialogue", [])
	if not (dialogue is Array) or dialogue.size() < 2:
		npc_collaboration_failed.emit(action_id, "协作对话内容不完整")
		return
	npc_collaboration_received.emit(action_id, dialogue)
	get_token_usage()

func get_world_state() -> void:
	if http_world.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url = Config.API_BASE_URL + "/world/state?player_id=" + Config.PLAYER_ID.uri_encode()
	if http_world.request(url) != OK:
		world_request_failed.emit("世界状态请求未能发出")

func get_world_events(limit: int = 50) -> void:
	if http_world_events.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url = Config.API_BASE_URL + "/world/events?player_id=%s&limit=%d" % [Config.PLAYER_ID.uri_encode(), limit]
	if http_world_events.request(url) != OK:
		world_request_failed.emit("世界时间线请求未能发出")

func advance_world_day() -> void:
	if http_world_advance.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url = Config.API_BASE_URL + "/world/advance"
	var payload = JSON.stringify({"player_id": Config.PLAYER_ID})
	if http_world_advance.request(url, ["Content-Type: application/json"], HTTPClient.METHOD_POST, payload) != OK:
		world_request_failed.emit("时间推进请求未能发出")

func advance_world_time() -> void:
	if http_world_advance.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url = Config.API_BASE_URL + "/world/time/advance"
	var payload = JSON.stringify({"player_id": Config.PLAYER_ID})
	if http_world_advance.request(
		url, ["Content-Type: application/json"], HTTPClient.METHOD_POST, payload
	) != OK:
		world_request_failed.emit("时段推进请求未能发出")

func resolve_world_risk(risk_id: String, action_id: String) -> void:
	if http_world_risk.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url = Config.API_BASE_URL + "/world/risks/" + risk_id.uri_encode() + "/resolve"
	var payload = JSON.stringify({"player_id": Config.PLAYER_ID, "action_id": action_id})
	if http_world_risk.request(url, ["Content-Type: application/json"], HTTPClient.METHOD_POST, payload) != OK:
		world_request_failed.emit("风险处理请求未能发出")

func resolve_world_period_action(action_id: String) -> void:
	if http_world_period_action.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url := Config.API_BASE_URL + "/world/period-actions/" + action_id.uri_encode() + "/resolve"
	var payload := JSON.stringify({"player_id": Config.PLAYER_ID})
	if http_world_period_action.request(url, ["Content-Type: application/json"], HTTPClient.METHOD_POST, payload) != OK:
		world_request_failed.emit("时段行动请求未能发出")

func resolve_world_goal_opportunity(opportunity_id: String, choice_id: String) -> void:
	if http_world_goal_opportunity.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url := Config.API_BASE_URL + "/world/goal-opportunities/" + opportunity_id.uri_encode() + "/resolve"
	var payload := JSON.stringify({"player_id": Config.PLAYER_ID, "choice_id": choice_id})
	if http_world_goal_opportunity.request(url, ["Content-Type: application/json"], HTTPClient.METHOD_POST, payload) != OK:
		world_request_failed.emit("涓汉鏁呬簨璇锋眰鏈兘鍙戝嚭")

func resolve_world_opportunity(opportunity_id: String, choice_id: String) -> void:
	if http_world_opportunity.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url := Config.API_BASE_URL + "/world/opportunities/" + opportunity_id.uri_encode() + "/resolve"
	var payload := JSON.stringify({"player_id": Config.PLAYER_ID, "choice_id": choice_id})
	if http_world_opportunity.request(url, ["Content-Type: application/json"], HTTPClient.METHOD_POST, payload) != OK:
		world_request_failed.emit("世界机会请求未能发出")

func renegotiate_world_commitment(commitment_id: String, change_id: String) -> void:
	if http_world_commitment.get_http_client_status() != HTTPClient.STATUS_DISCONNECTED:
		return
	var url := Config.API_BASE_URL + "/world/commitments/" + commitment_id.uri_encode() + "/renegotiate"
	var payload := JSON.stringify({"player_id": Config.PLAYER_ID, "change_id": change_id})
	if http_world_commitment.request(url, ["Content-Type: application/json"], HTTPClient.METHOD_POST, payload) != OK:
		world_request_failed.emit("承诺协商请求未能发出")

func _on_world_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	_emit_world_state_response(response_code, body)

func _on_world_advance_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	_emit_world_state_response(response_code, body)
	if response_code == 200:
		get_world_events()

func _on_world_risk_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	_emit_world_state_response(response_code, body)
	if response_code == 200:
		get_world_events()

func _on_world_period_action_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	_emit_world_state_response(response_code, body)
	if response_code == 200:
		get_world_events()

func _on_world_commitment_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	_emit_world_state_response(response_code, body)
	if response_code == 200:
		get_world_events()

func _on_world_goal_opportunity_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	_emit_world_state_response(response_code, body)
	if response_code == 200:
		get_world_events()

func _on_world_opportunity_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	_emit_world_state_response(response_code, body)
	if response_code == 200:
		get_world_events()

func _emit_world_state_response(response_code: int, body: PackedByteArray) -> void:
	if response_code != 200:
		world_request_failed.emit("世界状态请求失败: HTTP " + str(response_code))
		return
	var json = JSON.new()
	if json.parse(body.get_string_from_utf8()) != OK or not (json.data is Dictionary):
		world_request_failed.emit("世界状态响应无法解析")
		return
	world_state_received.emit(json.data)

func _on_world_events_request_completed(_result: int, response_code: int, _headers: PackedStringArray, body: PackedByteArray) -> void:
	if response_code != 200:
		world_request_failed.emit("世界时间线请求失败: HTTP " + str(response_code))
		return
	var json = JSON.new()
	if json.parse(body.get_string_from_utf8()) != OK or not (json.data is Dictionary):
		world_request_failed.emit("世界时间线响应无法解析")
		return
	var events = json.data.get("events", [])
	if events is Array:
		world_events_received.emit(events)
