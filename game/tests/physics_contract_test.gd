extends Node

const PlayerScene := preload("res://scenes/player.tscn")
const NpcScene := preload("res://scenes/npc.tscn")
const OfficeEnvironmentScript := preload("res://scripts/office_environment.gd")

var failures: Array[String] = []

func _ready() -> void:
	var test_world := Node2D.new()
	test_world.name = "PhysicsContractWorld"
	add_child(test_world)

	var environment := Node2D.new()
	environment.name = "OfficeEnvironment"
	environment.set_script(OfficeEnvironmentScript)
	test_world.add_child(environment)

	var player := PlayerScene.instantiate() as CharacterBody2D
	player.position = Vector2(500, 300)
	test_world.add_child(player)

	var first_npc := NpcScene.instantiate() as CharacterBody2D
	first_npc.set("npc_name", "测试甲")
	first_npc.set("wander_enabled", false)
	first_npc.position = Vector2(500, 300)
	test_world.add_child(first_npc)

	var second_npc := NpcScene.instantiate() as CharacterBody2D
	second_npc.set("npc_name", "测试乙")
	second_npc.set("wander_enabled", false)
	second_npc.position = Vector2(535, 300)
	test_world.add_child(second_npc)

	var wall_probe := PlayerScene.instantiate() as CharacterBody2D
	wall_probe.position = Vector2(1000, 270)
	test_world.add_child(wall_probe)

	await get_tree().process_frame
	await get_tree().physics_frame
	await get_tree().physics_frame

	_expect(player.collision_layer == 2, "玩家必须位于 Player 层")
	_expect(player.collision_mask == 5, "玩家只应扫描 World 和 NPC")
	_expect(player.motion_mode == CharacterBody2D.MOTION_MODE_FLOATING, "玩家必须使用俯视移动模式")
	var player_shape_node := player.get_node("CollisionShape2D") as CollisionShape2D
	var player_shape := player_shape_node.shape as RectangleShape2D
	_expect(player_shape.size == Vector2(18, 12), "玩家碰撞体应只覆盖脚部，不应覆盖整个人物")
	_expect(player_shape_node.position == Vector2(0, 27), "玩家碰撞体必须对齐角色脚底")

	for npc in [first_npc, second_npc]:
		_expect(npc.collision_layer == 4, "%s 必须位于 NPC 层" % npc.name)
		_expect(npc.collision_mask == 7, "%s 必须扫描 World、Player 和 NPC" % npc.name)
		_expect(npc.motion_mode == CharacterBody2D.MOTION_MODE_FLOATING, "%s 必须使用俯视移动模式" % npc.name)
		var interaction_area := npc.get_node("InteractionArea") as Area2D
		_expect(interaction_area.collision_layer == 8, "%s 的交互区必须位于 Interaction 层" % npc.name)
		_expect(interaction_area.collision_mask == 2, "%s 的交互区只能扫描 Player" % npc.name)
		_expect(not interaction_area.monitorable, "%s 的交互区不应被其他 Area 扫描" % npc.name)
		for body in interaction_area.get_overlapping_bodies():
			_expect(body.is_in_group("player"), "%s 的交互区检测到了非玩家物体 %s" % [npc.name, body.name])

	var world_colliders := get_tree().get_nodes_in_group("world_collision")
	_expect(world_colliders.size() == 39, "办公室应创建完整的边界、家具和房间墙体碰撞")
	_expect(get_tree().get_nodes_in_group("outer_boundary_collision").size() == 4, "办公室应保留 4 个外边界")
	_expect(get_tree().get_nodes_in_group("furniture_collision").size() == 14, "办公室应创建 14 个主要家具碰撞")
	_expect(get_tree().get_nodes_in_group("room_wall_collision").size() == 21, "办公室应创建 21 段房间墙体碰撞")
	for collider in world_colliders:
		_expect(collider is StaticBody2D, "%s 必须是 StaticBody2D" % collider.name)
		_expect(collider.collision_layer == 1, "%s 必须位于 World 层" % collider.name)
		_expect(collider.collision_mask == 6, "%s 只应扫描 Player 和 NPC" % collider.name)
		var shape_node := collider.get_child(0) as CollisionShape2D
		_expect(shape_node != null and shape_node.shape != null, "%s 必须具有有效碰撞形状" % collider.name)
	var navigation_providers := get_tree().get_nodes_in_group("office_navigation_provider")
	_expect(navigation_providers.size() == 1, "办公室必须创建一个正式导航网格")
	if navigation_providers.size() == 1:
		_expect(
			navigation_providers[0].has_navigation_path(Vector2(430, 247), Vector2(850, 247)),
			"办公室导航网格必须连通研发区和产品区",
		)

	var glass_hit := wall_probe.move_and_collide(Vector2(0, 100))
	_expect(glass_hit != null, "会议室北侧玻璃墙必须阻挡角色")
	wall_probe.position = Vector2(800, 430)
	var meeting_door_hit := wall_probe.move_and_collide(Vector2(80, 0))
	_expect(meeting_door_hit == null, "会议室西侧门洞必须保持可通行")
	wall_probe.position = Vector2(200, 280)
	var design_wall_hit := wall_probe.move_and_collide(Vector2(0, 100))
	_expect(design_wall_hit != null, "设计室北墙必须阻挡角色")
	wall_probe.position = Vector2(390, 430)
	var design_door_hit := wall_probe.move_and_collide(Vector2(60, 0))
	_expect(design_door_hit == null, "设计室东侧门洞必须保持可通行")
	wall_probe.position = Vector2(446, 320)
	var research_door_hit := wall_probe.move_and_collide(Vector2(0, -80))
	_expect(
		research_door_hit == null,
		"研发室南侧门洞必须保持可通行，当前阻挡：%s" % _collision_name(research_door_hit),
	)
	wall_probe.position = Vector2(830, 320)
	var product_door_hit := wall_probe.move_and_collide(Vector2(0, -80))
	_expect(
		product_door_hit == null,
		"产品室南侧门洞必须保持可通行，当前阻挡：%s" % _collision_name(product_door_hit),
	)
	wall_probe.position = Vector2(455, 440)
	var coffee_left_corridor_hit := wall_probe.move_and_collide(Vector2(0, 180))
	_expect(coffee_left_corridor_hit == null, "咖啡区左侧走廊必须保持可通行")
	wall_probe.position = Vector2(824, 440)
	var coffee_right_corridor_hit := wall_probe.move_and_collide(Vector2(0, 180))
	_expect(coffee_right_corridor_hit == null, "咖啡区右侧走廊必须保持可通行")
	wall_probe.position = Vector2(150, 200)
	var research_aisle_hit := wall_probe.move_and_collide(Vector2(300, 0))
	_expect(research_aisle_hit == null, "研发区桌前通道不应被工作台整图碰撞占用")
	wall_probe.position = Vector2(760, 195)
	var product_aisle_hit := wall_probe.move_and_collide(Vector2(410, 0))
	_expect(product_aisle_hit == null, "产品区桌前通道不应被工作台整图碰撞占用")

	player.call("register_nearby_npc", first_npc)
	player.call("register_nearby_npc", second_npc)
	player.position = Vector2(532, 300)
	player.call("_refresh_nearby_npc")
	_expect(player.call("get_nearby_npc") == second_npc, "多个交互区重叠时必须选择距离最近的 NPC")
	player.call("unregister_nearby_npc", second_npc)
	_expect(player.call("get_nearby_npc") == first_npc, "离开一个交互区后应保留其他可交互 NPC")

	test_world.queue_free()
	await get_tree().process_frame

	if failures.is_empty():
		print("[PASS] 物理层契约测试通过")
		get_tree().quit(0)
		return

	for failure in failures:
		push_error(failure)
	print("[FAIL] 物理层契约测试失败，共 %d 项" % failures.size())
	get_tree().quit(1)

func _expect(condition: bool, message: String) -> void:
	if not condition:
		failures.append(message)

func _collision_name(collision: KinematicCollision2D) -> String:
	if collision == null:
		return "none"
	var collider := collision.get_collider()
	return str(collider.name) if collider is Node else str(collider)
