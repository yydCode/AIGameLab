extends Node

const SAVE_PATH := "user://echo_town_save.json"
const FarmSaveStoreClass := preload("res://infrastructure/persistence/farm_save_store.gd")
const WorldSessionClass := preload("res://application/world_session.gd")
const V1ContentClass := preload("res://content/world/v1_content.gd")

var farm_session: FarmSession
var world_session: Node
var autosave_enabled := true
var _loading := false
var _store := FarmSaveStoreClass.new()

func _ready() -> void:
	start_new_game()
	if FileAccess.file_exists(SAVE_PATH):
		load_game()

func start_new_game() -> void:
	_loading = true
	if farm_session != null:
		farm_session.queue_free()
	if world_session != null:
		world_session.queue_free()
	farm_session = FarmSession.new()
	world_session = WorldSessionClass.new()
	add_child(farm_session)
	add_child(world_session)
	farm_session.setup(M0Content.default_environments(), V1ContentClass.definitions())
	farm_session.place(Vector2i(1, 1), "sunflower")
	farm_session.place(Vector2i(2, 1), "clover")
	farm_session.place(Vector2i(2, 2), "rabbit")
	farm_session.state_changed.connect(_on_farm_state_changed)
	world_session.state_changed.connect(_on_world_state_changed)
	_loading = false

func save_game(path: String = SAVE_PATH) -> Dictionary:
	return _store.save(farm_session, path, world_session)

func load_game(path: String = SAVE_PATH) -> Dictionary:
	_loading = true
	var result := _store.load_into(farm_session, path, world_session)
	if result.get("ok", false):
		world_session.sync_from_farm(farm_session)
	_loading = false
	return result

func sync_world_from_farm() -> void:
	world_session.sync_from_farm(farm_session)

func _on_farm_state_changed(_snapshot: Dictionary) -> void:
	if _loading:
		return
	world_session.sync_from_farm(farm_session)
	_autosave()

func _on_world_state_changed(_snapshot: Dictionary) -> void:
	if not _loading:
		_autosave()

func _autosave() -> void:
	if autosave_enabled:
		save_game()
