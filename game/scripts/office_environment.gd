extends Node2D

const KENNEY_INDOORS := preload("res://assets/open_source/kenney_roguelike_indoor.png")
const WORLD_RECT := Rect2(20, 20, 1240, 680)
const FLOOR_COLOR := Color("202832")
const FLOOR_ALT_COLOR := Color("252f3a")
const WALL_COLOR := Color("5c7180")
const WALL_HIGHLIGHT := Color("8fa6b5")
const CYAN := Color("57d3e6")
const GREEN := Color("69d39b")
const YELLOW := Color("f4d35e")

var pulse := 0.0

func _ready() -> void:
	z_index = -20
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_build_boundaries()
	_add_zone_label("AI 创业公司", Vector2(582, 37), 17, YELLOW)
	_add_zone_label("AI 研发区", Vector2(72, 72), 14, CYAN)
	_add_zone_label("产品实验室", Vector2(720, 72), 14, GREEN)
	_add_zone_label("体验设计区", Vector2(72, 348), 14, Color("d99ee8"))
	_add_zone_label("团队会议室", Vector2(830, 390), 14, YELLOW)

func _process(delta: float) -> void:
	pulse = fmod(pulse + delta, TAU)
	queue_redraw()

func _draw() -> void:
	_draw_floor()
	_draw_glass_room(Rect2(48, 58, 560, 250), Color("203746"))
	_draw_glass_room(Rect2(680, 58, 552, 250), Color("203b38"))
	_draw_glass_room(Rect2(48, 334, 440, 300), Color("382c43"))
	_draw_glass_room(Rect2(804, 374, 428, 260), Color("3c382c"))
	_draw_main_sign()
	_draw_engineering_area()
	_draw_product_area()
	_draw_design_area()
	_draw_meeting_area()
	_draw_coffee_area()
	_draw_open_source_details()

func _draw_floor() -> void:
	draw_rect(Rect2(0, 0, 1280, 720), Color("10161d"))
	draw_rect(WORLD_RECT, FLOOR_COLOR)
	for y in range(20, 700, 40):
		for x in range(20, 1260, 40):
			if ((x + y) / 40 as int) % 2 == 0:
				draw_rect(Rect2(x, y, 40, 40), FLOOR_ALT_COLOR)
	draw_rect(WORLD_RECT, WALL_COLOR, false, 10.0)
	draw_line(Vector2(25, 25), Vector2(1255, 25), WALL_HIGHLIGHT, 2.0)

func _draw_glass_room(rect: Rect2, tint: Color) -> void:
	draw_rect(rect, tint)
	draw_rect(rect, Color("668296"), false, 4.0)
	draw_line(rect.position + Vector2(0, 5), rect.position + Vector2(rect.size.x, 5), Color("91b9cc"), 2.0)
	for x in range(int(rect.position.x) + 96, int(rect.end.x), 96):
		draw_line(Vector2(x, rect.position.y), Vector2(x, rect.position.y + 13), Color("91b9cc"), 2.0)

func _draw_main_sign() -> void:
	draw_rect(Rect2(532, 28, 216, 42), Color("111b24"))
	draw_rect(Rect2(532, 28, 216, 42), CYAN, false, 2.0)
	var glow := 0.55 + sin(pulse * 2.0) * 0.18
	draw_circle(Vector2(552, 49), 7.0, Color(CYAN, glow))
	draw_circle(Vector2(552, 49), 3.0, Color("d9fbff"))

func _draw_engineering_area() -> void:
	_draw_desk(Rect2(244, 92, 246, 52), CYAN, 3)
	_draw_desk(Rect2(76, 218, 190, 46), CYAN, 2)
	_draw_server_rack(Rect2(530, 88, 48, 142))
	_draw_whiteboard(Rect2(302, 224, 220, 52), CYAN)

func _draw_product_area() -> void:
	_draw_desk(Rect2(930, 92, 248, 52), GREEN, 3)
	_draw_whiteboard(Rect2(706, 112, 174, 92), GREEN)
	_draw_kanban_card(Vector2(726, 135), Color("57d3e6"))
	_draw_kanban_card(Vector2(764, 135), Color("f4d35e"))
	_draw_kanban_card(Vector2(802, 135), Color("69d39b"))
	_draw_kanban_card(Vector2(726, 170), Color("d99ee8"))
	_draw_kanban_card(Vector2(764, 170), Color("ff8c82"))

func _draw_design_area() -> void:
	_draw_desk(Rect2(82, 354, 232, 48), Color("d99ee8"), 2)
	draw_rect(Rect2(340, 370, 116, 82), Color("151c25"))
	draw_rect(Rect2(348, 378, 100, 62), Color("202e3c"))
	draw_circle(Vector2(374, 408), 14, Color("d99ee8"))
	draw_rect(Rect2(394, 393, 40, 8), Color("57d3e6"))
	draw_rect(Rect2(394, 409, 29, 8), Color("69d39b"))
	draw_rect(Rect2(394, 425, 47, 8), Color("f4d35e"))

func _draw_meeting_area() -> void:
	draw_rect(Rect2(868, 466, 298, 96), Color("111820"))
	draw_rect(Rect2(884, 478, 266, 72), Color("795a43"))
	draw_rect(Rect2(892, 486, 250, 56), Color("9c7656"))
	for x in [916, 1008, 1100]:
		_draw_chair(Vector2(x, 455), true)
		_draw_chair(Vector2(x, 573), false)
	draw_rect(Rect2(846, 402, 342, 42), Color("e8edf0"))
	draw_rect(Rect2(854, 410, 326, 26), Color("d8e3e8"))
	draw_line(Vector2(874, 427), Vector2(948, 417), CYAN, 3.0)
	draw_line(Vector2(952, 427), Vector2(1034, 414), GREEN, 3.0)
	draw_line(Vector2(1042, 428), Vector2(1147, 418), YELLOW, 3.0)

func _draw_coffee_area() -> void:
	draw_rect(Rect2(526, 590, 214, 62), Color("111820"))
	draw_rect(Rect2(534, 598, 198, 46), Color("3b4d5b"))
	draw_rect(Rect2(552, 607, 34, 28), Color("151d25"))
	draw_rect(Rect2(559, 612, 20, 10), Color("57d3e6"))
	draw_circle(Vector2(625, 620), 11, Color("f4f0e6"))
	draw_circle(Vector2(625, 620), 6, Color("704b36"))
	_draw_plant(Vector2(690, 614))

func _draw_open_source_details() -> void:
	# Kenney's 16 px CC0 furniture is scaled to the project's 48 px grid.
	_draw_kenney_tile(Vector2i(16, 0), Vector2(190, 246), 3.0)
	_draw_kenney_tile(Vector2i(17, 0), Vector2(1118, 244), 3.0)
	_draw_kenney_tile(Vector2i(16, 0), Vector2(750, 244), 3.0)
	_draw_kenney_tile(Vector2i(19, 17), Vector2(334, 102), 2.0)
	_draw_kenney_tile(Vector2i(20, 17), Vector2(1018, 102), 2.0)
	_draw_kenney_tile(Vector2i(21, 17), Vector2(965, 500), 2.0)

func _draw_kenney_tile(cell: Vector2i, position: Vector2, display_scale: float) -> void:
	var source := Rect2(cell.x * 17, cell.y * 17, 16, 16)
	var destination := Rect2(position, Vector2(16, 16) * display_scale)
	draw_texture_rect_region(KENNEY_INDOORS, destination, source)

func _draw_desk(rect: Rect2, accent: Color, monitor_count: int) -> void:
	draw_rect(rect, Color("111820"))
	draw_rect(rect.grow(-5), Color("77624f"))
	draw_line(rect.position + Vector2(6, 7), Vector2(rect.end.x - 6, rect.position.y + 7), Color("a78b6d"), 2.0)
	var spacing := rect.size.x / float(monitor_count + 1)
	for index in monitor_count:
		var center := Vector2(rect.position.x + spacing * (index + 1), rect.position.y + 18)
		_draw_monitor(center, accent, index)

func _draw_monitor(center: Vector2, accent: Color, index: int) -> void:
	draw_rect(Rect2(center.x - 24, center.y - 13, 48, 28), Color("0c1117"))
	draw_rect(Rect2(center.x - 20, center.y - 9, 40, 20), Color("172c38"))
	var scan := 5.0 + sin(pulse * 3.0 + index) * 3.0
	draw_rect(Rect2(center.x - 15, center.y - 5, 24, 3), Color(accent, 0.9))
	draw_rect(Rect2(center.x - 15, center.y + scan, 31, 2), Color(accent, 0.55))
	draw_line(center + Vector2(0, 15), center + Vector2(0, 21), Color("627583"), 3.0)

func _draw_server_rack(rect: Rect2) -> void:
	draw_rect(rect, Color("0d1319"))
	draw_rect(rect, Color("617481"), false, 3.0)
	for y in range(int(rect.position.y) + 12, int(rect.end.y) - 6, 18):
		draw_rect(Rect2(rect.position.x + 7, y, rect.size.x - 14, 11), Color("263541"))
		draw_circle(Vector2(rect.position.x + 13, y + 5), 2.0, GREEN if (y / 18 as int) % 2 == 0 else CYAN)

func _draw_whiteboard(rect: Rect2, accent: Color) -> void:
	draw_rect(rect, Color("e7edf0"))
	draw_rect(rect, Color("6d8491"), false, 3.0)
	for index in 3:
		var width := rect.size.x * (0.42 + index * 0.12)
		draw_rect(Rect2(rect.position.x + 14, rect.position.y + 13 + index * 11, width, 3), Color(accent, 0.8))

func _draw_kanban_card(position: Vector2, color: Color) -> void:
	draw_rect(Rect2(position, Vector2(24, 22)), color)
	draw_rect(Rect2(position + Vector2(4, 5), Vector2(16, 2)), Color("ffffffaa"))
	draw_rect(Rect2(position + Vector2(4, 11), Vector2(11, 2)), Color("ffffff77"))

func _draw_chair(position: Vector2, faces_up: bool) -> void:
	var back_y := position.y + (-9 if faces_up else 9)
	draw_rect(Rect2(position.x - 14, position.y - 9, 28, 18), Color("2b3a46"))
	draw_rect(Rect2(position.x - 16, back_y - 4, 32, 8), Color("668092"))

func _draw_plant(position: Vector2) -> void:
	draw_rect(Rect2(position.x - 8, position.y + 8, 16, 18), Color("9a6547"))
	draw_circle(position + Vector2(-7, 2), 10, Color("4f9b6e"))
	draw_circle(position + Vector2(7, 0), 11, Color("69b87f"))
	draw_circle(position + Vector2(0, -9), 10, Color("58a973"))

func _add_zone_label(text: String, position: Vector2, font_size: int, color: Color) -> void:
	var label := Label.new()
	label.text = text
	label.position = position
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_outline_color", Color("10161d"))
	label.add_theme_constant_override("outline_size", 4)
	add_child(label)

func _build_boundaries() -> void:
	_add_collision(Rect2(0, 0, 1280, 24))
	_add_collision(Rect2(0, 696, 1280, 24))
	_add_collision(Rect2(0, 0, 24, 720))
	_add_collision(Rect2(1256, 0, 24, 720))
	_add_collision(Rect2(244, 92, 246, 52))
	_add_collision(Rect2(930, 92, 248, 52))
	_add_collision(Rect2(82, 354, 232, 48))
	_add_collision(Rect2(868, 466, 298, 96))
	_add_collision(Rect2(526, 590, 214, 62))

func _add_collision(rect: Rect2) -> void:
	var body := StaticBody2D.new()
	var shape_node := CollisionShape2D.new()
	var shape := RectangleShape2D.new()
	shape.size = rect.size
	shape_node.shape = shape
	shape_node.position = rect.position + rect.size * 0.5
	body.add_child(shape_node)
	add_child(body)
