extends Node

const OfficeEnvironmentScript := preload("res://scripts/office_environment.gd")
const NpcScene := preload("res://scenes/npc.tscn")
const FOOT_OFFSET := Vector2(0, 27)
const BODY_POINTS: Array[Vector2] = [
	Vector2(430, 220),
	Vector2(850, 220),
	Vector2(390, 450),
	Vector2(900, 450),
]
const ROUTE_PAIRS: Array[Vector2i] = [
	Vector2i(0, 1), Vector2i(1, 0),
	Vector2i(0, 2), Vector2i(2, 0),
	Vector2i(0, 3), Vector2i(3, 0),
	Vector2i(1, 2), Vector2i(2, 1),
	Vector2i(1, 3), Vector2i(3, 1),
	Vector2i(2, 3), Vector2i(3, 2),
]

var failures: Array[String] = []

func _ready() -> void:
	var world := Node2D.new()
	world.name = "NavigationContractWorld"
	add_child(world)

	var environment := Node2D.new()
	environment.name = "OfficeEnvironment"
	environment.set_script(OfficeEnvironmentScript)
	world.add_child(environment)

	var visitor := NpcScene.instantiate() as CharacterBody2D
	visitor.set("npc_name", "导航测试访客")
	visitor.set("wander_enabled", false)
	visitor.set("move_speed", 600.0)
	visitor.position = BODY_POINTS[0]
	world.add_child(visitor)

	var host := NpcScene.instantiate() as CharacterBody2D
	host.set("npc_name", "导航测试目标")
	host.set("wander_enabled", false)
	host.position = BODY_POINTS[1]
	world.add_child(host)

	for _frame in 4:
		await get_tree().physics_frame

	var visitor_agent := visitor.get_node("NavigationAgent2D") as NavigationAgent2D
	var host_agent := host.get_node("NavigationAgent2D") as NavigationAgent2D
	var navigation_provider := get_tree().get_first_node_in_group("office_navigation_provider")
	_expect(navigation_provider != null, "办公室必须提供 AStarGrid2D 正式导航服务")

	for trip in 20:
		var pair := ROUTE_PAIRS[trip % ROUTE_PAIRS.size()]
		var start := BODY_POINTS[pair.x] + FOOT_OFFSET
		var destination := BODY_POINTS[pair.y] + FOOT_OFFSET
		var path: PackedVector2Array = navigation_provider.get_navigation_path(start, destination)
		_expect(
			path.size() >= 2,
			"第 %d 条跨房间路径 %s 必须连通，当前路径点数：%d" % [trip + 1, pair, path.size()],
		)
		if path.size() >= 2:
			_expect(path[0].distance_to(start) <= 12.0, "第 %d 条路径起点偏差过大" % (trip + 1))
			_expect(path[-1].distance_to(destination) <= 12.0, "第 %d 条路径终点偏差过大" % (trip + 1))

	for trip in 20:
		var pair := ROUTE_PAIRS[trip % ROUTE_PAIRS.size()]
		visitor.position = BODY_POINTS[pair.x]
		host.position = BODY_POINTS[pair.y]
		visitor_agent.set_velocity_forced(Vector2.ZERO)
		host_agent.set_velocity_forced(Vector2.ZERO)
		visitor.call("set_collaborating", false)
		host.call("set_collaborating", true)
		await get_tree().physics_frame
		visitor.call(
			"start_go_to_npc",
			{"id": trip + 1, "target_npc": "导航测试目标"},
			host,
		)
		var arrived := false
		for _frame in 240:
			await get_tree().physics_frame
			if bool(visitor.get("command_collaborating")):
				arrived = true
				break
		_expect(
			arrived,
			"第 %d 次 NPC 路线 %s 必须到达；访客=%s，目标=%s，导航完成=%s" % [
				trip + 1,
				pair,
				visitor.position,
				host.position,
				"%d/%d" % [visitor.get("navigation_path_index"), visitor.get("navigation_path").size()],
			],
		)
		if arrived:
			_expect(visitor.position.distance_to(host.position) <= 72.0, "NPC 到达后必须处于自然交谈距离")
			visitor.call("_finish_collaboration")
		else:
			visitor.set("command_target", null)
			host.call("set_collaborating", false)

	world.queue_free()
	await get_tree().process_frame
	if failures.is_empty():
		print("[PASS] NPC 正式导航合同测试通过（20 条路径 + 20 次移动）")
		get_tree().quit(0)
		return
	for failure in failures:
		push_error(failure)
	print("[FAIL] NPC 正式导航合同测试失败，共 %d 项" % failures.size())
	get_tree().quit(1)

func _expect(condition: bool, message: String) -> void:
	if not condition:
		failures.append(message)
