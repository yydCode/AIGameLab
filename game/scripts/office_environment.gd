extends Node2D

const OFFICE_MAP := preload("res://assets/generated/ai_startup_office_map.png")
const CYAN := Color("62c2bd")
const GREEN := Color("8dbb78")
const YELLOW := Color("f2c66d")
const VIOLET := Color("bb9fc9")

var pulse := 0.0

func _ready() -> void:
	z_index = -20
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_build_boundaries_and_furniture()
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
	# Outer shell.
	_add_collision(Rect2(0, 0, 1280, 22))
	_add_collision(Rect2(0, 698, 1280, 22))
	_add_collision(Rect2(0, 0, 22, 720))
	_add_collision(Rect2(1258, 0, 22, 720))

	# Workstations, conference table and coffee counter. Interior glass remains
	# traversal-friendly so AI-directed actors cannot deadlock at a doorway.
	_add_collision(Rect2(180, 70, 340, 90))
	_add_collision(Rect2(790, 100, 360, 72))
	_add_collision(Rect2(76, 344, 300, 104))
	_add_collision(Rect2(92, 478, 220, 82))
	_add_collision(Rect2(942, 432, 208, 100))
	_add_collision(Rect2(530, 562, 224, 96))

func _add_collision(rect: Rect2) -> void:
	var body := StaticBody2D.new()
	var shape_node := CollisionShape2D.new()
	var shape := RectangleShape2D.new()
	shape.size = rect.size
	shape_node.shape = shape
	shape_node.position = rect.position + rect.size * 0.5
	body.add_child(shape_node)
	add_child(body)
