extends CanvasLayer

var panel: PanelContainer
var date_label: Label
var total_label: Label
var cache_hit_label: Label
var cache_miss_label: Label
var output_label: Label
var cumulative_label: Label

func _ready() -> void:
	layer = 11
	panel = PanelContainer.new()
	panel.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	panel.position = Vector2(-294, 16)
	panel.size = Vector2(278, 184)
	var style := StyleBoxFlat.new()
	style.bg_color = Color("17212be8")
	style.border_color = Color("4d6b7c")
	style.set_border_width_all(1)
	style.corner_radius_top_left = 6
	style.corner_radius_top_right = 6
	style.corner_radius_bottom_left = 6
	style.corner_radius_bottom_right = 6
	style.content_margin_left = 14
	style.content_margin_right = 14
	style.content_margin_top = 12
	style.content_margin_bottom = 12
	panel.add_theme_stylebox_override("panel", style)
	add_child(panel)

	var content := VBoxContainer.new()
	content.add_theme_constant_override("separation", 7)
	panel.add_child(content)
	var headline := HBoxContainer.new()
	content.add_child(headline)
	date_label = _make_label(16, Color("e6edf3"))
	date_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	headline.add_child(date_label)
	total_label = _make_label(18, Color("f4d35e"), HORIZONTAL_ALIGNMENT_RIGHT)
	headline.add_child(total_label)
	cache_hit_label = _make_row(content, Color("7dc9f2"), "输入（命中缓存）")
	cache_miss_label = _make_row(content, Color("55a8f6"), "输入（未命中缓存）")
	output_label = _make_row(content, Color("2e7bf3"), "输出")
	var divider := HSeparator.new()
	content.add_child(divider)
	cumulative_label = _make_row(content, Color("f4d35e"), "累计")
	update_usage({})

func _make_label(font_size: int, color: Color, alignment := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var label := Label.new()
	label.add_theme_font_size_override("font_size", font_size)
	label.add_theme_color_override("font_color", color)
	label.horizontal_alignment = alignment
	return label

func _make_row(parent: VBoxContainer, color: Color, title: String) -> Label:
	var row := HBoxContainer.new()
	parent.add_child(row)
	var swatch := ColorRect.new()
	swatch.color = color
	swatch.custom_minimum_size = Vector2(12, 12)
	row.add_child(swatch)
	var title_label := _make_label(15, Color("c4d0d9"))
	title_label.text = "  " + title
	title_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(title_label)
	var value := _make_label(16, Color("e6edf3"), HORIZONTAL_ALIGNMENT_RIGHT)
	row.add_child(value)
	return value

func update_usage(usage: Dictionary) -> void:
	var today: Dictionary = usage.get("today", {})
	var total: Dictionary = usage.get("total", {})
	date_label.text = str(usage.get("date", Time.get_date_string_from_system()))
	total_label.text = _format_count(int(today.get("total_tokens", 0)))
	cache_hit_label.text = _format_count(int(today.get("input_cache_hit", 0)))
	cache_miss_label.text = _format_count(int(today.get("input_cache_miss", 0)))
	output_label.text = _format_count(int(today.get("output_tokens", 0)))
	cumulative_label.text = _format_count(int(total.get("total_tokens", 0)))

func _format_count(value: int) -> String:
	return "%s" % value if value < 1000 else "%s,%03d" % [value / 1000, value % 1000]
