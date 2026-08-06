# 赛博小镇 - 全局配置
extends Node

# ==================== API配置 ====================
const API_HOST = "localhost"
const API_PORT = 8001
const API_BASE_URL = "http://localhost:8001"
const API_CHAT = API_BASE_URL + "/chat"
const API_CHAT_STREAM = API_BASE_URL + "/chat/stream"
const WS_CHAT_URL = "ws://127.0.0.1:8001/ws/chat"
const API_NPCS = API_BASE_URL + "/npcs"
const API_NPC_STATUS = API_BASE_URL + "/npcs/status"
const API_GAME_STATE = API_BASE_URL + "/game/state"
const API_TOKEN_USAGE = API_BASE_URL + "/usage"
const API_SETTINGS = API_BASE_URL + "/settings"
const PLAYER_ID = "local_player"

# ==================== NPC配置 ====================
const NPC_NAMES = ["张三", "李四", "王五"]
const NPC_TITLES = {
	"张三": "Python工程师",
	"李四": "产品经理",
	"王五": "UI设计师"
}

# ==================== 游戏配置 ====================
const PLAYER_SPEED = 200.0  # 玩家移动速度
const INTERACTION_DISTANCE = 80.0  # 交互距离
const NPC_STATUS_UPDATE_INTERVAL = 30.0  # NPC状态更新间隔(秒)

# ==================== UI配置 ====================
const DIALOGUE_FADE_TIME = 0.3  # 对话框淡入淡出时间
const NPC_LABEL_OFFSET = Vector2(0, -60)  # NPC名字标签偏移

# ==================== 调试配置 ====================
const DEBUG_MODE = false  # 正式运行默认关闭详细日志
const SHOW_INTERACTION_RANGE = false  # 正式运行默认隐藏交互范围

# ==================== 工具函数 ====================
func log_info(message: String) -> void:
	if DEBUG_MODE:
		print("[INFO] ", message)

func log_error(message: String) -> void:
	print("[ERROR] ", message)

func log_api(endpoint: String, data: Dictionary) -> void:
	if DEBUG_MODE:
		print("[API] ", endpoint, " -> ", JSON.stringify(data))
