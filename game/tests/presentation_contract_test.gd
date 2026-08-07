extends Node

const GameHUD := preload("res://scripts/game_hud.gd")
const TokenHUD := preload("res://scripts/token_hud.gd")
const WorldHUD := preload("res://scripts/world_hud.gd")
const OfficeEnvironment := preload("res://scripts/office_environment.gd")
const PlayerScene := preload("res://scenes/player.tscn")
const NpcScene := preload("res://scenes/npc.tscn")

var failures: Array[String] = []

func _ready() -> void:
	var huds: Array[CanvasLayer] = [GameHUD.new(), WorldHUD.new(), TokenHUD.new()]
	for hud in huds:
		add_child(hud)
	await get_tree().process_frame

	for hud in huds:
		_expect(bool(hud.get("collapsed")), "%s should start collapsed" % hud.get_script().resource_path)
		var panel := hud.get("panel") as PanelContainer
		var button := hud.get("collapse_button") as Button
		_expect(panel != null and not panel.visible, "collapsed HUD panel should be hidden")
		_expect(button != null and button.visible, "collapsed HUD should keep its launcher visible")
		hud.call("_toggle_panel")
		_expect(panel.visible, "HUD launcher should expand its panel")

	var environment := Node2D.new()
	environment.set_script(OfficeEnvironment)
	add_child(environment)
	await get_tree().process_frame
	var occluders := get_tree().get_nodes_in_group("foreground_occluder")
	_expect(occluders.size() == 4, "office should create four safe foreground occluders")
	for occluder in occluders:
		_expect(occluder is Sprite2D and not occluder.z_as_relative, "foreground occluders need world Y sorting")

	var actor_scenes: Array[PackedScene] = [PlayerScene, NpcScene]
	for scene: PackedScene in actor_scenes:
		var actor: Node = scene.instantiate()
		add_child(actor)
		var sprite := actor.get_node("AnimatedSprite2D") as AnimatedSprite2D
		var material := sprite.material as ShaderMaterial
		_expect(material != null and material.shader != null, "actor sprite should use the atmosphere shader")

	if failures.is_empty():
		print("[PASS] Presentation contract test passed")
		get_tree().quit(0)
		return
	for failure in failures:
		push_error(failure)
	print("[FAIL] Presentation contract test failed: %d issue(s)" % failures.size())
	get_tree().quit(1)

func _expect(condition: bool, message: String) -> void:
	if not condition:
		failures.append(message)
