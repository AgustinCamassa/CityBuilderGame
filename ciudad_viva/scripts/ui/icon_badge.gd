class_name IconBadge
extends Control
## Icono pequeno dibujado por codigo: coin, simcash, pop, power, water, star,
## smile y level (circulo con un numero).

var kind: String = "coin"
var label_text: String = ""


func _init(p_kind: String = "coin", p_size: float = 36.0) -> void:
	kind = p_kind
	custom_minimum_size = Vector2(p_size, p_size)
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	size_flags_vertical = Control.SIZE_SHRINK_CENTER
	mouse_filter = Control.MOUSE_FILTER_IGNORE


func set_label(t: String) -> void:
	label_text = t
	queue_redraw()


func _draw() -> void:
	var r: float = minf(size.x, size.y) * 0.5
	var c: Vector2 = size * 0.5
	var tex: Texture2D = Art.icon(kind)
	if tex != null:
		draw_texture_rect(tex, Rect2(c - Vector2(r, r), Vector2(r, r) * 2.0), false)
		if kind == "level":
			DrawKit.text(self, c, label_text, int(r * 1.0), Color.WHITE)
		return
	if kind == "coin":
		draw_circle(c, r, Color(0.72, 0.52, 0.06))
		draw_circle(c, r * 0.86, Color(0.96, 0.78, 0.18))
		DrawKit.text(self, c, "$", int(r * 1.25), Color(0.45, 0.30, 0.0))
	elif kind == "simcash":
		var pts: PackedVector2Array = PackedVector2Array([
			c + Vector2(0.0, -r), c + Vector2(r * 0.85, 0.0), c + Vector2(0.0, r), c + Vector2(-r * 0.85, 0.0),
		])
		draw_colored_polygon(pts, Color(0.14, 0.56, 0.86))
		var inner: PackedVector2Array = PackedVector2Array([
			c + Vector2(0.0, -r * 0.7), c + Vector2(r * 0.6, 0.0), c + Vector2(0.0, r * 0.7), c + Vector2(-r * 0.6, 0.0),
		])
		draw_colored_polygon(inner, Color(0.45, 0.88, 1.0))
	elif kind == "pop":
		draw_circle(c + Vector2(0.0, -r * 0.35), r * 0.38, Color(0.62, 0.80, 0.98))
		DrawKit.ellipse(self, c + Vector2(0.0, r * 0.6), r * 0.8, r * 0.5, Color(0.62, 0.80, 0.98), 14)
	elif kind == "power":
		var bolt: PackedVector2Array = PackedVector2Array([
			c + Vector2(r * 0.15, -r), c + Vector2(-r * 0.55, r * 0.1), c + Vector2(-r * 0.05, r * 0.1),
			c + Vector2(-r * 0.2, r), c + Vector2(r * 0.6, -r * 0.2), c + Vector2(r * 0.05, -r * 0.2),
		])
		draw_colored_polygon(bolt, Color(1.0, 0.84, 0.2))
	elif kind == "water":
		draw_circle(c + Vector2(0.0, r * 0.25), r * 0.62, Color(0.36, 0.70, 0.92))
		draw_colored_polygon(PackedVector2Array([
			c + Vector2(0.0, -r), c + Vector2(-r * 0.56, r * 0.1), c + Vector2(r * 0.56, r * 0.1),
		]), Color(0.36, 0.70, 0.92))
	elif kind == "star":
		var star: PackedVector2Array = PackedVector2Array()
		for i in range(10):
			var rad: float = r if i % 2 == 0 else r * 0.45
			var a: float = -PI * 0.5 + TAU * float(i) / 10.0
			star.append(c + Vector2(cos(a) * rad, sin(a) * rad))
		draw_colored_polygon(star, Color(1.0, 0.82, 0.25))
	elif kind == "smile":
		draw_circle(c, r, Color(1.0, 0.82, 0.25))
		draw_circle(c + Vector2(-r * 0.32, -r * 0.2), r * 0.11, Color(0.3, 0.2, 0.0))
		draw_circle(c + Vector2(r * 0.32, -r * 0.2), r * 0.11, Color(0.3, 0.2, 0.0))
		draw_arc(c + Vector2(0.0, r * 0.05), r * 0.5, 0.25 * PI, 0.75 * PI, 12, Color(0.3, 0.2, 0.0), 3.0)
	elif kind == "level":
		draw_circle(c, r, Color(0.9, 0.9, 0.95))
		draw_circle(c, r * 0.88, Color(0.23, 0.51, 0.77))
		DrawKit.text(self, c, label_text, int(r * 1.05), Color.WHITE)
	elif kind == "sewage":
		draw_circle(c + Vector2(0.0, r * 0.25), r * 0.62, Color(0.45, 0.68, 0.42))
		draw_colored_polygon(PackedVector2Array([
			c + Vector2(0.0, -r), c + Vector2(-r * 0.56, r * 0.1), c + Vector2(r * 0.56, r * 0.1),
		]), Color(0.45, 0.68, 0.42))
	elif kind == "waste":
		draw_rect(Rect2(c.x - r * 0.55, c.y - r * 0.45, r * 1.1, r * 1.25), Color(0.68, 0.62, 0.48))
		draw_rect(Rect2(c.x - r * 0.7, c.y - r * 0.68, r * 1.4, r * 0.22), Color(0.82, 0.76, 0.60))
	elif kind == "fire":
		draw_circle(c + Vector2(0.0, r * 0.25), r * 0.62, Color(0.95, 0.36, 0.18))
		draw_colored_polygon(PackedVector2Array([
			c + Vector2(0.0, -r), c + Vector2(-r * 0.56, r * 0.15), c + Vector2(r * 0.56, r * 0.15),
		]), Color(1.0, 0.68, 0.20))
	elif kind == "admin":
		draw_rect(Rect2(c.x - r * 0.52, c.y - r * 0.78, r * 1.04, r * 1.56), Color(0.28, 0.54, 0.82))
		draw_rect(Rect2(c.x - r * 0.36, c.y - r * 0.58, r * 0.72, r * 0.24), Color(0.76, 0.90, 1.0))
		draw_rect(Rect2(c.x - r * 0.36, c.y - r * 0.18, r * 0.72, r * 0.24), Color(0.76, 0.90, 1.0))
		draw_rect(Rect2(c.x - r * 0.36, c.y + r * 0.22, r * 0.72, r * 0.24), Color(0.76, 0.90, 1.0))
