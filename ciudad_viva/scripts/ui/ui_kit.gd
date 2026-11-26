class_name UiKit
extends RefCounted
## Utilidades para construir la interfaz tactil por codigo (sin escenas .tscn).

const TEXT := Color(0.96, 0.97, 0.98)
const MUTED := Color(0.62, 0.69, 0.77)
const PANEL := Color(0.11, 0.15, 0.20, 0.97)
const PANEL_LIGHT := Color(0.17, 0.23, 0.30)
const GREEN := Color(0.25, 0.68, 0.48)
const BLUE := Color(0.23, 0.51, 0.77)
const GOLD := Color(0.91, 0.72, 0.14)
const RED := Color(0.85, 0.26, 0.23)
const GRAY := Color(0.33, 0.39, 0.48)


static func style(color: Color, radius: int = 16, margin: float = 0.0) -> StyleBoxFlat:
	var sb: StyleBoxFlat = StyleBoxFlat.new()
	sb.bg_color = color
	sb.set_corner_radius_all(radius)
	if margin > 0.0:
		sb.set_content_margin_all(margin)
	return sb


## Estilo con la piel de assets/ui (tintada) o, si falta el PNG, el plano de siempre.
static func skinned(skin_name: String, margin: Vector4, color: Color, boost: float, content: float, radius: int) -> StyleBox:
	var tint: Color = Color(minf(color.r * boost, 1.0), minf(color.g * boost, 1.0), minf(color.b * boost, 1.0), color.a)
	var sb: StyleBoxTexture = Art.skin(skin_name, margin, tint, content)
	if sb != null:
		return sb
	return style(color, radius, content)


static func btn_style(color: Color) -> StyleBox:
	return skinned("btn", Vector4(24.0, 22.0, 24.0, 28.0), color, 1.0, 14.0, 18)


static func button(text: String, color: Color = GREEN, min_size: Vector2 = Vector2(0.0, 84.0), font_size: int = 30) -> Button:
	var b: Button = Button.new()
	b.text = text
	b.custom_minimum_size = min_size
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", font_size)
	b.add_theme_color_override("font_color", TEXT)
	b.add_theme_color_override("font_hover_color", TEXT)
	b.add_theme_color_override("font_pressed_color", TEXT)
	b.add_theme_color_override("font_disabled_color", Color(1.0, 1.0, 1.0, 0.4))
	b.add_theme_stylebox_override("normal", btn_style(color))
	b.add_theme_stylebox_override("hover", btn_style(color.lightened(0.08)))
	b.add_theme_stylebox_override("pressed", btn_style(color.darkened(0.25)))
	b.add_theme_stylebox_override("disabled", btn_style(GRAY.darkened(0.25)))
	b.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	return b


static func label(text: String, size: int = 28, color: Color = TEXT, align: HorizontalAlignment = HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l: Label = Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.horizontal_alignment = align
	return l


static func panel(color: Color = PANEL, radius: int = 24, margin: float = 20.0) -> PanelContainer:
	var p: PanelContainer = PanelContainer.new()
	if radius >= 24:
		p.add_theme_stylebox_override("panel", skinned("panel", Vector4(36.0, 36.0, 36.0, 36.0), color, 1.28, margin, radius))
	else:
		p.add_theme_stylebox_override("panel", skinned("chip", Vector4(16.0, 16.0, 16.0, 16.0), color, 1.15, margin, radius))
	return p


static func hbox(sep: int = 12) -> HBoxContainer:
	var h: HBoxContainer = HBoxContainer.new()
	h.add_theme_constant_override("separation", sep)
	return h


static func vbox(sep: int = 12) -> VBoxContainer:
	var v: VBoxContainer = VBoxContainer.new()
	v.add_theme_constant_override("separation", sep)
	return v


static func grid(columns: int, sep: int = 12) -> GridContainer:
	var g: GridContainer = GridContainer.new()
	g.columns = columns
	g.add_theme_constant_override("h_separation", sep)
	g.add_theme_constant_override("v_separation", sep)
	return g


static func spacer() -> Control:
	var c: Control = Control.new()
	c.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	c.size_flags_vertical = Control.SIZE_EXPAND_FILL
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return c


static func scroll(horizontal: bool, min_size: Vector2) -> ScrollContainer:
	var s: ScrollContainer = ScrollContainer.new()
	s.custom_minimum_size = min_size
	s.scroll_deadzone = 10
	if horizontal:
		s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
		s.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	else:
		s.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
		s.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_SHOW_NEVER
	return s


static func progress(color: Color, height: float = 18.0) -> ProgressBar:
	var p: ProgressBar = ProgressBar.new()
	p.min_value = 0.0
	p.max_value = 1.0
	p.step = 0.001
	p.value = 0.0
	p.show_percentage = false
	p.custom_minimum_size = Vector2(0.0, height)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var r: int = int(height * 0.5)
	p.add_theme_stylebox_override("background", style(Color(0.0, 0.0, 0.0, 0.45), r))
	p.add_theme_stylebox_override("fill", style(color, r))
	return p


## Pastilla con el color y la cantidad de un bien. have >= 0 marca si alcanza.
static func good_chip(good_id: String, qty: int, have: int = -1) -> Control:
	var g: Dictionary = GameData.GOODS[good_id]
	var enough: bool = have < 0 or have >= qty
	var p: PanelContainer = PanelContainer.new()
	var chip_col: Color = PANEL_LIGHT if enough else Color(0.42, 0.17, 0.17)
	p.add_theme_stylebox_override("panel", skinned("chip", Vector4(16.0, 16.0, 16.0, 16.0), chip_col, 1.15, 8.0, 12))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h: HBoxContainer = hbox(8)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(h)
	var icon_tex: Texture2D = Art.good_icon(good_id)
	if icon_tex != null:
		var ic: TextureRect = TextureRect.new()
		ic.texture = icon_tex
		ic.custom_minimum_size = Vector2(40.0, 40.0)
		ic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		ic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		ic.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		ic.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
		h.add_child(ic)
	else:
		var sw: ColorRect = ColorRect.new()
		sw.color = g["color"]
		sw.custom_minimum_size = Vector2(24.0, 24.0)
		sw.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		sw.mouse_filter = Control.MOUSE_FILTER_IGNORE
		h.add_child(sw)
	var msg: String = "%dx %s" % [qty, g["name"]]
	if have >= 0:
		msg = "%d/%d %s" % [have, qty, g["name"]]
	h.add_child(label(msg, 24))
	return p


## Pastilla para un material de expansion (excavadora, camara, candado...).
static func special_chip(spec_id: String, qty: int, have: int = -1) -> Control:
	var s: Dictionary = GameData.SPECIALS[spec_id]
	var enough: bool = have < 0 or have >= qty
	var p: PanelContainer = PanelContainer.new()
	var chip_col: Color = Color(0.20, 0.28, 0.22) if enough else Color(0.42, 0.17, 0.17)
	p.add_theme_stylebox_override("panel", skinned("chip", Vector4(16.0, 16.0, 16.0, 16.0), chip_col, 1.15, 8.0, 12))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h: HBoxContainer = hbox(8)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(h)
	var icon_tex: Texture2D = Art.good_icon(spec_id)
	if icon_tex != null:
		var ic: TextureRect = TextureRect.new()
		ic.texture = icon_tex
		ic.custom_minimum_size = Vector2(38.0, 38.0)
		ic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		ic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		ic.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		ic.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		ic.mouse_filter = Control.MOUSE_FILTER_IGNORE
		h.add_child(ic)
	else:
		var sw: ColorRect = ColorRect.new()
		sw.color = s["color"]
		sw.custom_minimum_size = Vector2(24.0, 24.0)
		sw.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		sw.mouse_filter = Control.MOUSE_FILTER_IGNORE
		h.add_child(sw)
	var msg: String = "%dx %s" % [qty, s["name"]]
	if have >= 0:
		msg = "%d/%d %s" % [have, qty, s["name"]]
	h.add_child(label(msg, 23))
	return p


static func clear(node: Node) -> void:
	for c in node.get_children():
		node.remove_child(c)
		c.queue_free()


static func fmt_num(n: int) -> String:
	var s: String = str(absi(n))
	var out: String = ""
	var count: int = 0
	for i in range(s.length() - 1, -1, -1):
		out = s[i] + out
		count += 1
		if count % 3 == 0 and i > 0:
			out = "." + out
	return ("-" + out) if n < 0 else out


@warning_ignore("integer_division")
static func fmt_time(seconds: float) -> String:
	var s: int = maxi(0, ceili(seconds))
	if s >= 3600:
		return "%dh %02dm" % [s / 3600, (s % 3600) / 60]
	return "%d:%02d" % [s / 60, s % 60]
