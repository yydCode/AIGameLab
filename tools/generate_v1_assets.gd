extends SceneTree

const OUTPUT_DIR := "res://assets/v1"
const BASE_TILE := 16
const SCALE := 3

func _init() -> void:
	var directory_error := DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUTPUT_DIR))
	if directory_error != OK and directory_error != ERR_ALREADY_EXISTS:
		push_error("无法创建 V1 资产目录：%d" % directory_error)
		quit(1)
		return
	_generate_tiles()
	_generate_player()
	_generate_aho()
	_generate_ximu()
	_generate_xiaoman()
	_generate_rabbit()
	_generate_firefly()
	_generate_plants()
	_generate_wind_chime()
	_generate_broken_wind_chime()
	_generate_wetland_bridge()
	print("V1 pixel assets generated")
	quit()

func _generate_tiles() -> void:
	var image := _blank_image(BASE_TILE * 20, BASE_TILE)
	var grass := Color("#6f9f62")
	var grass_dark := Color("#547f53")
	var grass_light := Color("#92b86e")
	var path := Color("#d7bd79")
	var path_dark := Color("#b88f5c")
	var soil := Color("#8a6047")
	var soil_light := Color("#a97955")
	var water := Color("#4f8f9d")
	var water_light := Color("#73b6b0")
	var wood := Color("#b87855")
	var roof := Color("#b6535c")

	_fill_tile(image, 0, grass)
	for point in [Vector2i(2, 3), Vector2i(11, 5), Vector2i(6, 12), Vector2i(14, 10)]:
		_set_tile_pixel(image, 0, point, grass_light)
	_fill_tile(image, 1, grass_dark)
	for point in [Vector2i(4, 2), Vector2i(9, 7), Vector2i(2, 13), Vector2i(13, 11)]:
		_set_tile_pixel(image, 1, point, grass)
	_fill_tile(image, 2, path)
	for point in [Vector2i(2, 4), Vector2i(12, 3), Vector2i(7, 10), Vector2i(14, 13), Vector2i(4, 15)]:
		_set_tile_pixel(image, 2, point, path_dark)
	_fill_tile(image, 3, soil)
	for row in [3, 8, 13]:
		_rect(image, BASE_TILE * 3, row, BASE_TILE, 1, soil_light)
	_fill_tile(image, 4, water)
	for row in [4, 11]:
		_rect(image, BASE_TILE * 4 + 2, row, 6, 1, water_light)
		_rect(image, BASE_TILE * 4 + 10, row, 4, 1, water_light)

	_draw_flower_tile(image, 5)
	_draw_stone_tile(image, 6)
	_fill_tile(image, 7, wood)
	_rect(image, BASE_TILE * 7, 4, BASE_TILE, 2, Color("#9c5f48"))
	_rect(image, BASE_TILE * 7 + 3, 8, 3, 5, Color("#704d42"))
	_fill_tile(image, 8, roof)
	_rect(image, BASE_TILE * 8, 0, BASE_TILE, 3, Color("#d47567"))
	_rect(image, BASE_TILE * 8, 10, BASE_TILE, 2, Color("#913f50"))
	_draw_fence_tile(image, 9)
	_copy_late_autumn_palette(image)
	_save_scaled(image, "town_tiles.png")

func _generate_player() -> void:
	var image := _blank_image(32, 96)
	for direction in range(4):
		for frame in range(2):
			_draw_person(image, Vector2i(frame * 16, direction * 24), direction, frame, Color("#4f8a82"), Color("#e7b56c"))
	_save_scaled(image, "player.png")

func _generate_aho() -> void:
	var image := _blank_image(32, 24)
	for frame in range(2):
		_draw_person(image, Vector2i(frame * 16, 0), 0, frame, Color("#8b6e9c"), Color("#d98369"))
		_rect(image, frame * 16 + 4, 2, 8, 2, Color("#d6c18a"))
	_save_scaled(image, "aho.png")

func _generate_ximu() -> void:
	var image := _blank_image(32, 24)
	for frame in range(2):
		_draw_person(image, Vector2i(frame * 16, 0), 0, frame, Color("#4f7882"), Color("#9fc5bd"))
		_rect(image, frame * 16 + 3, 1, 10, 2, Color("#596c58"))
		_rect(image, frame * 16 + 5, 0, 6, 1, Color("#78916b"))
	_save_scaled(image, "ximu.png")

func _generate_xiaoman() -> void:
	var image := _blank_image(32, 24)
	for frame in range(2):
		_draw_person(image, Vector2i(frame * 16, 0), 0, frame, Color("#b06b58"), Color("#f0c95d"))
		_rect(image, frame * 16 + 4, 2, 8, 2, Color("#e5b86a"))
		_set_pixel_safe(image, frame * 16 + 3, 11, Color("#f0c95d"))
	_save_scaled(image, "xiaoman.png")

func _generate_rabbit() -> void:
	var image := _blank_image(32, 16)
	for frame in range(2):
		var ox := frame * 16
		var hop := 1 if frame == 1 else 0
		_rect(image, ox + 5, 6 - hop, 7, 6, Color("#d7d2c7"))
		_rect(image, ox + 8, 3 - hop, 5, 6, Color("#eee7d8"))
		_rect(image, ox + 9, 0 - hop, 1, 4, Color("#d7d2c7"))
		_rect(image, ox + 12, 1 - hop, 1, 3, Color("#d7d2c7"))
		_set_pixel_safe(image, ox + 12, 5 - hop, Color("#39474c"))
		_rect(image, ox + 4, 11 - hop, 3, 2, Color("#b8b3ac"))
	_save_scaled(image, "rabbit.png")

func _generate_firefly() -> void:
	var image := _blank_image(32, 16)
	for frame in range(2):
		var ox := frame * 16
		var lift := 1 if frame == 1 else 0
		for point in [Vector2i(4, 9), Vector2i(10, 5), Vector2i(13, 11)]:
			var px: int = ox + point.x
			var py: int = point.y - lift
			_set_pixel_safe(image, px, py, Color("#fff5a8"))
			_set_pixel_safe(image, px - 1, py, Color("#d6d978"))
			_set_pixel_safe(image, px + 1, py, Color("#d6d978"))
	_save_scaled(image, "firefly.png")

func _generate_plants() -> void:
	var image := _blank_image(64, 24)
	for frame in range(4):
		var ox := frame * 16
		var sway := -1 if frame % 2 == 0 else 1
		_rect(image, ox + 7, 9, 2, 12, Color("#3f7650"))
		_rect(image, ox + 4, 14, 4, 3, Color("#57945d"))
		_rect(image, ox + 8, 17, 4, 3, Color("#57945d"))
		_rect(image, ox + 4 + sway, 4, 8, 7, Color("#f0c95d"))
		_rect(image, ox + 6 + sway, 6, 4, 4, Color("#7b5541"))
	_save_scaled(image, "plants.png")

func _generate_wind_chime() -> void:
	var image := _blank_image(32, 24)
	for frame in range(2):
		var ox := frame * 16
		var sway := -1 if frame == 0 else 1
		_rect(image, ox + 7, 1, 2, 5, Color("#59494b"))
		_rect(image, ox + 3, 5, 10, 2, Color("#d7bd79"))
		for chime_x in [5, 8, 11]:
			_rect(image, ox + chime_x + sway, 7, 1, 8, Color("#9fc5bd"))
			_rect(image, ox + chime_x - 1 + sway, 14, 3, 2, Color("#dce8d6"))
		_rect(image, ox + 8 + sway, 16, 1, 4, Color("#d7bd79"))
		_rect(image, ox + 6 + sway, 20, 5, 2, Color("#e79a86"))
	_save_scaled(image, "wind_chime.png")

func _generate_broken_wind_chime() -> void:
	var image := _blank_image(16, 24)
	_rect(image, 7, 1, 2, 6, Color("#59494b"))
	_rect(image, 3, 6, 9, 2, Color("#8f7756"))
	_rect(image, 5, 8, 1, 6, Color("#718784"))
	_rect(image, 10, 9, 1, 4, Color("#718784"))
	_rect(image, 4, 15, 4, 2, Color("#8f6d61"))
	_save_scaled(image, "wind_chime_broken.png")

func _generate_wetland_bridge() -> void:
	var image := _blank_image(32, 16)
	for frame in range(2):
		var ox := frame * 16
		for x in range(2, 15, 4):
			_rect(image, ox + x, 3, 3, 11, Color("#9f7556"))
			_rect(image, ox + x, 4, 3, 2, Color("#d1a66f"))
	_rect(image, 6, 7, 4, 4, Color(0, 0, 0, 0))
	_rect(image, 11, 4, 3, 5, Color(0, 0, 0, 0))
	_save_scaled(image, "wetland_bridge.png")

func _copy_late_autumn_palette(image: Image) -> void:
	for y in range(BASE_TILE):
		for x in range(BASE_TILE * 10):
			var color := image.get_pixel(x, y)
			if color.a == 0.0:
				continue
			var target := Color("#cf995d")
			if color.b > color.r * 1.08:
				target = Color("#5f9b91")
			elif color.g > color.r * 1.12:
				target = Color("#a48f55")
			image.set_pixel(x + BASE_TILE * 10, y, color.lerp(target, 0.34))

func _draw_person(
	image: Image,
	origin: Vector2i,
	direction: int,
	frame: int,
	clothes: Color,
	accent: Color
) -> void:
	var skin := Color("#e8b58d")
	var hair := Color("#4a3b3c")
	var boots := Color("#39474c")
	var step := 1 if frame == 1 else 0
	_rect(image, origin.x + 5, origin.y + 3, 6, 6, skin)
	_rect(image, origin.x + 4, origin.y + 2, 8, 3, hair)
	if direction == 3:
		_rect(image, origin.x + 5, origin.y + 4, 6, 4, hair)
	else:
		_set_pixel_safe(image, origin.x + 6, origin.y + 6, Color("#39474c"))
		_set_pixel_safe(image, origin.x + 9, origin.y + 6, Color("#39474c"))
	_rect(image, origin.x + 4, origin.y + 9, 8, 9, clothes)
	_rect(image, origin.x + 6, origin.y + 10, 4, 3, accent)
	_rect(image, origin.x + 3, origin.y + 10, 2, 7, skin)
	_rect(image, origin.x + 11, origin.y + 10, 2, 7, skin)
	_rect(image, origin.x + 5 - step, origin.y + 18, 3, 4, boots)
	_rect(image, origin.x + 8 + step, origin.y + 18, 3, 4, boots)

func _draw_flower_tile(image: Image, tile: int) -> void:
	var ox := tile * BASE_TILE
	for point in [Vector2i(4, 5), Vector2i(11, 10)]:
		_rect(image, ox + point.x, point.y + 2, 1, 5, Color("#46734e"))
		_rect(image, ox + point.x - 1, point.y, 3, 3, Color("#e79a86"))
		_set_pixel_safe(image, ox + point.x, point.y + 1, Color("#f3d36b"))

func _draw_stone_tile(image: Image, tile: int) -> void:
	var ox := tile * BASE_TILE
	_rect(image, ox + 3, 8, 6, 4, Color("#788487"))
	_rect(image, ox + 4, 7, 4, 1, Color("#a5ada8"))
	_rect(image, ox + 10, 4, 3, 3, Color("#69777b"))

func _draw_fence_tile(image: Image, tile: int) -> void:
	var ox := tile * BASE_TILE
	_rect(image, ox + 1, 7, 14, 3, Color("#d1a66f"))
	_rect(image, ox + 3, 3, 3, 10, Color("#9f7556"))
	_rect(image, ox + 11, 3, 3, 10, Color("#9f7556"))

func _blank_image(width: int, height: int) -> Image:
	var image := Image.create_empty(width, height, false, Image.FORMAT_RGBA8)
	image.fill(Color(0, 0, 0, 0))
	return image

func _fill_tile(image: Image, tile: int, color: Color) -> void:
	_rect(image, tile * BASE_TILE, 0, BASE_TILE, BASE_TILE, color)

func _set_tile_pixel(image: Image, tile: int, point: Vector2i, color: Color) -> void:
	_set_pixel_safe(image, tile * BASE_TILE + point.x, point.y, color)

func _rect(image: Image, x: int, y: int, width: int, height: int, color: Color) -> void:
	for py in range(y, y + height):
		for px in range(x, x + width):
			_set_pixel_safe(image, px, py, color)

func _set_pixel_safe(image: Image, x: int, y: int, color: Color) -> void:
	if x >= 0 and y >= 0 and x < image.get_width() and y < image.get_height():
		image.set_pixel(x, y, color)

func _save_scaled(image: Image, filename: String) -> void:
	image.resize(image.get_width() * SCALE, image.get_height() * SCALE, Image.INTERPOLATE_NEAREST)
	var error := image.save_png(OUTPUT_DIR.path_join(filename))
	if error != OK:
		push_error("无法保存像素资产 %s：%d" % [filename, error])
		quit(1)
