extends Node2D

const OFFICE_MAP := preload("res://assets/generated/ai_startup_office_map.png")
const CYAN := Color("62c2bd")
const GREEN := Color("8dbb78")
const YELLOW := Color("f2c66d")
const VIOLET := Color("bb9fc9")
const WORLD_LAYER := 1
const ACTOR_MASK := 6
const NAVIGATION_BOUNDS := Rect2(22, 22, 1236, 676)
const NAVIGATION_AGENT_RADIUS := 9.0
const NAVIGATION_CELL_SIZE := 8.0

const OUTER_BOUNDARIES := {
	"NorthBoundary": Rect2(0, 0, 1280, 22),
	"SouthBoundary": Rect2(0, 698, 1280, 22),
	"WestBoundary": Rect2(0, 0, 22, 720),
	"EastBoundary": Rect2(1258, 0, 22, 720),
}

const SOLID_FURNITURE := {
	# Colliders follow the solid base, not the full sprite, chair, or shadow extents.
	"ResearchServerRack": Rect2(57, 68, 86, 76),
	"ResearchSideCabinet": Rect2(55, 183, 68, 78),
	"ResearchWorkstations": Rect2(180, 72, 340, 82),
	"ProductWorkstations": Rect2(790, 108, 360, 76),
	"ProductSideCabinet": Rect2(1190, 174, 38, 86),
	"DesignWorkstations": Rect2(139, 347, 239, 84),
	"DesignSideStorage": Rect2(55, 365, 39, 174),
	"DesignPlanningTable": Rect2(101, 486, 265, 68),
	"DesignBookshelf": Rect2(86, 590, 208, 48),
	"ConferenceTable": Rect2(938, 422, 208, 114),
	"MeetingRightStorage": Rect2(1195, 393, 33, 216),
	"CoffeeCounter": Rect2(539, 530, 212, 75),
	"CoffeeLeftUnit": Rect2(478, 500, 54, 104),
	"CoffeeRightUnit": Rect2(754, 500, 45, 104),
}

const ROOM_WALLS := {
	# Research room: keep a generous doorway between the wall and sofa.
	"ResearchNorthWall": Rect2(20, 20, 540, 22),
	"ResearchWestWall": Rect2(20, 20, 34, 260),
	"ResearchEastWall": Rect2(528, 20, 32, 208),
	"ResearchSouthWallLeft": Rect2(20, 268, 380, 24),
	"ResearchSouthSofa": Rect2(468, 227, 92, 55),

	# Product room mirrors the research room with the same stable clearance.
	"ProductNorthWall": Rect2(716, 20, 544, 22),
	"ProductWestWall": Rect2(716, 20, 34, 208),
	"ProductEastWall": Rect2(1228, 20, 32, 260),
	"ProductSouthSofa": Rect2(716, 227, 98, 55),
	"ProductSouthWallRight": Rect2(882, 268, 378, 24),

	# Design room uses a wide side doorway so the player can enter from the
	# central aisle without pixel-perfect alignment.
	"DesignNorthWall": Rect2(20, 316, 412, 24),
	"DesignWestWall": Rect2(20, 316, 34, 350),
	"DesignEastWallUpper": Rect2(404, 316, 28, 82),
	"DesignEastWallLower": Rect2(404, 504, 28, 162),
	"DesignSouthWall": Rect2(20, 617, 412, 49),

	# The north side is a glass partition; the west doorway stays open and wide.
	"MeetingNorthGlassWall": Rect2(848, 317, 384, 32),
	"MeetingWestWallUpper": Rect2(848, 317, 30, 81),
	"MeetingWestWallLower": Rect2(848, 504, 30, 162),
	"MeetingEastWall": Rect2(1228, 317, 32, 349),
	"MeetingSouthWall": Rect2(848, 617, 412, 49),

	# Close the decorative exterior strip below the coffee area.
	"CentralSouthBoundary": Rect2(432, 666, 416, 32),
}

const FOREGROUND_FURNITURE := {
	"DesignPlanningTable": Rect2(92, 478, 220, 82),
	"DesignBookshelf": Rect2(85, 578, 205, 62),
	"ConferenceTable": Rect2(942, 432, 208, 100),
	"CoffeeCounter": Rect2(530, 508, 224, 112),
}

var pulse := 0.0
var navigation_grid: AStarGrid2D
var navigation_walkable_bounds := Rect2()

func _ready() -> void:
	z_index = -20
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_build_boundaries_and_furniture()
	_build_navigation_grid()
	add_to_group("office_navigation_provider")
	_build_foreground_occluders()
	_add_zone_label("AI 创业公司", Vector2(582, 37), 17, YELLOW)
	_add_zone_label("AI 研发区", Vector2(72, 62), 14, CYAN)
	_add_zone_label("产品实验室", Vector2(754, 62), 14, GREEN)
	_add_zone_label("体验设计区", Vector2(72, 350), 14, VIOLET)
	_add_zone_label("团队会议室", Vector2(900, 350), 14, YELLOW)

func _process(delta: float) -> void:
	pulse = fmod(pulse + delta, TAU)
	queue_redraw()

func _draw() -> void:
	draw_texture_rect(OFFICE_MAP, Rect2(0, 0, 1280, 720), false)
	_draw_room_accents()
	_draw_company_sign()
	_draw_live_equipment()

func _draw_room_accents() -> void:
	var alpha := 0.28 + sin(pulse * 1.8) * 0.05
	draw_line(Vector2(52, 35), Vector2(520, 35), Color(CYAN, alpha), 2.0)
	draw_line(Vector2(752, 35), Vector2(1225, 35), Color(GREEN, alpha), 2.0)
	draw_line(Vector2(52, 334), Vector2(380, 334), Color(VIOLET, alpha), 2.0)
	draw_line(Vector2(900, 334), Vector2(1225, 334), Color(YELLOW, alpha), 2.0)
	# Door thresholds make the two side entrances readable against the wall art.
	var doorway := Color(0.95, 0.78, 0.42, 0.52)
	draw_rect(Rect2(405, 398, 26, 106), doorway, false, 2.0)
	draw_rect(Rect2(849, 398, 28, 106), doorway, false, 2.0)

func _draw_company_sign() -> void:
	draw_rect(Rect2(548, 28, 184, 42), Color("101820e8"))
	draw_rect(Rect2(548, 28, 184, 42), CYAN, false, 2.0)
	var glow := 0.42 + sin(pulse * 2.2) * 0.12
	draw_circle(Vector2(566, 49), 7.0, Color(CYAN, glow))
	draw_circle(Vector2(566, 49), 3.0, Color("d9fbff"))

func _draw_live_equipment() -> void:
	var activity := 0.34 + sin(pulse * 4.0) * 0.18
	for light_position in [Vector2(72, 79), Vector2(72, 91), Vector2(84, 79), Vector2(84, 91)]:
		draw_circle(light_position, 2.0, Color(GREEN, activity))
	for screen_position in [Vector2(250, 95), Vector2(360, 95), Vector2(470, 95)]:
		draw_line(screen_position, screen_position + Vector2(28, 0), Color(CYAN, activity), 2.0)
	for screen_position in [Vector2(830, 132), Vector2(960, 132), Vector2(1085, 132)]:
		draw_line(screen_position, screen_position + Vector2(25, 0), Color(GREEN, activity), 2.0)

func _add_zone_label(text: String, position: Vector2, font_size: int, color: Color) -> void:
	var label := Label.new()
	label.text = text
	label.position = position
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_outline_color", Color("10161d"))
	label.add_theme_constant_override("outline_size", 4)
	add_child(label)

func _build_boundaries_and_furniture() -> void:
	for collision_name in OUTER_BOUNDARIES:
		_add_collision(collision_name, OUTER_BOUNDARIES[collision_name], &"outer_boundary_collision")
	for collision_name in SOLID_FURNITURE:
		_add_collision(collision_name, SOLID_FURNITURE[collision_name], &"furniture_collision")
	for collision_name in ROOM_WALLS:
		_add_collision(collision_name, ROOM_WALLS[collision_name], &"room_wall_collision")

func _build_foreground_occluders() -> void:
	for furniture_name in FOREGROUND_FURNITURE:
		var rect: Rect2 = FOREGROUND_FURNITURE[furniture_name]
		var region := AtlasTexture.new()
		region.atlas = OFFICE_MAP
		region.region = rect
		var foreground := Sprite2D.new()
		foreground.name = "Foreground_%s" % furniture_name
		foreground.texture = region
		foreground.position = rect.position + rect.size * 0.5
		foreground.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		foreground.z_as_relative = false
		foreground.z_index = roundi(rect.end.y)
		foreground.add_to_group("foreground_occluder")
		add_child(foreground)

func _build_navigation_grid() -> void:
	navigation_walkable_bounds = NAVIGATION_BOUNDS.grow(-NAVIGATION_AGENT_RADIUS)
	var columns := floori(navigation_walkable_bounds.size.x / NAVIGATION_CELL_SIZE)
	var rows := floori(navigation_walkable_bounds.size.y / NAVIGATION_CELL_SIZE)
	navigation_grid = AStarGrid2D.new()
	navigation_grid.region = Rect2i(0, 0, columns, rows)
	navigation_grid.cell_size = Vector2.ONE * NAVIGATION_CELL_SIZE
	navigation_grid.offset = navigation_walkable_bounds.position + Vector2.ONE * NAVIGATION_CELL_SIZE * 0.5
	navigation_grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	navigation_grid.update()
	for cell_y in rows:
		for cell_x in columns:
			var cell_position := navigation_walkable_bounds.position + Vector2(cell_x, cell_y) * NAVIGATION_CELL_SIZE
			if _navigation_cell_blocked(Rect2(cell_position, Vector2.ONE * NAVIGATION_CELL_SIZE)):
				navigation_grid.set_point_solid(Vector2i(cell_x, cell_y), true)

func get_navigation_path(from_foot_position: Vector2, to_foot_position: Vector2) -> PackedVector2Array:
	if navigation_grid == null:
		return PackedVector2Array()
	var start := _nearest_walkable_cell(_world_to_navigation_cell(from_foot_position))
	var destination := _nearest_walkable_cell(_world_to_navigation_cell(to_foot_position))
	if start.x < 0 or destination.x < 0:
		return PackedVector2Array()
	var raw_path := navigation_grid.get_point_path(start, destination, true)
	return _simplify_navigation_path(raw_path)

func has_navigation_path(from_foot_position: Vector2, to_foot_position: Vector2) -> bool:
	return get_navigation_path(from_foot_position, to_foot_position).size() >= 2

func get_closest_walkable_position(foot_position: Vector2) -> Vector2:
	if navigation_grid == null:
		return foot_position
	var cell := _nearest_walkable_cell(_world_to_navigation_cell(foot_position))
	return navigation_grid.get_point_position(cell) if cell.x >= 0 else foot_position

func _world_to_navigation_cell(point: Vector2) -> Vector2i:
	var local_point := (point - navigation_grid.offset) / NAVIGATION_CELL_SIZE
	return Vector2i(roundi(local_point.x), roundi(local_point.y))

func _nearest_walkable_cell(cell: Vector2i) -> Vector2i:
	var clamped := Vector2i(
		clampi(cell.x, navigation_grid.region.position.x, navigation_grid.region.end.x - 1),
		clampi(cell.y, navigation_grid.region.position.y, navigation_grid.region.end.y - 1),
	)
	if not navigation_grid.is_point_solid(clamped):
		return clamped
	for radius in 12:
		var distance := radius + 1
		for y in range(clamped.y - distance, clamped.y + distance + 1):
			for x in range(clamped.x - distance, clamped.x + distance + 1):
				if abs(x - clamped.x) != distance and abs(y - clamped.y) != distance:
					continue
				var candidate := Vector2i(x, y)
				if navigation_grid.region.has_point(candidate) and not navigation_grid.is_point_solid(candidate):
					return candidate
	return Vector2i(-1, -1)

func _simplify_navigation_path(raw_path: PackedVector2Array) -> PackedVector2Array:
	if raw_path.size() <= 2:
		return raw_path
	var simplified := PackedVector2Array([raw_path[0]])
	var anchor := 0
	while anchor < raw_path.size() - 1:
		var next_index := raw_path.size() - 1
		while next_index > anchor + 1 and not _navigation_segment_clear(raw_path[anchor], raw_path[next_index]):
			next_index -= 1
		simplified.append(raw_path[next_index])
		anchor = next_index
	return simplified

func _navigation_segment_clear(from: Vector2, to: Vector2) -> bool:
	var steps := maxi(1, ceili(from.distance_to(to) / (NAVIGATION_CELL_SIZE * 0.5)))
	for step in steps + 1:
		var point := from.lerp(to, float(step) / float(steps))
		var cell := _world_to_navigation_cell(point)
		if not navigation_grid.region.has_point(cell) or navigation_grid.is_point_solid(cell):
			return false
	return true

func _navigation_cell_blocked(cell_rect: Rect2) -> bool:
	for rect in SOLID_FURNITURE.values():
		if cell_rect.intersects((rect as Rect2).grow(NAVIGATION_AGENT_RADIUS)):
			return true
	for rect in ROOM_WALLS.values():
		if cell_rect.intersects((rect as Rect2).grow(NAVIGATION_AGENT_RADIUS)):
			return true
	return false

func _add_collision(collision_name: String, rect: Rect2, category: StringName) -> void:
	var body := StaticBody2D.new()
	body.name = collision_name
	body.collision_layer = WORLD_LAYER
	body.collision_mask = ACTOR_MASK
	body.add_to_group("world_collision")
	body.add_to_group(category)
	var shape_node := CollisionShape2D.new()
	var shape := RectangleShape2D.new()
	shape.size = rect.size
	shape_node.shape = shape
	shape_node.position = rect.position + rect.size * 0.5
	body.add_child(shape_node)
	add_child(body)
