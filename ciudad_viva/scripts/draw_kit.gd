class_name DrawKit
extends RefCounted
## Primitivas de dibujo isometrico. Todas reciben el CanvasItem sobre el que se
## dibuja y deben llamarse desde su funcion _draw().


static func shade(c: Color, f: float) -> Color:
	return Color(clampf(c.r * f, 0.0, 1.0), clampf(c.g * f, 0.0, 1.0), clampf(c.b * f, 0.0, 1.0), c.a)


static func with_alpha(c: Color, a: float) -> Color:
	return Color(c.r, c.g, c.b, a)


## Rombo (huella) de un rectangulo de casillas. Devuelve N, E, S, W.
static func diamond(gx: float, gy: float, sw: float = 1.0, sh: float = 1.0, lift: float = 0.0) -> PackedVector2Array:
	var up: Vector2 = Vector2(0.0, -lift)
	return PackedVector2Array([
		GameData.iso(gx, gy) + up, GameData.iso(gx + sw, gy) + up,
		GameData.iso(gx + sw, gy + sh) + up, GameData.iso(gx, gy + sh) + up,
	])


static func fill_diamond(cv: CanvasItem, gx: float, gy: float, sw: float, sh: float, color: Color, lift: float = 0.0) -> void:
	cv.draw_colored_polygon(diamond(gx, gy, sw, sh, lift), color)


static func outline_diamond(cv: CanvasItem, gx: float, gy: float, sw: float, sh: float, color: Color, width: float = 3.0) -> void:
	var pts: PackedVector2Array = diamond(gx, gy, sw, sh)
	pts.append(pts[0])
	cv.draw_polyline(pts, color, width)


## Caja isometrica: cara izquierda, cara derecha y tapa.
static func box(cv: CanvasItem, gx: float, gy: float, sw: float, sh: float, height: float, color: Color, lift: float = 0.0) -> void:
	var n: Vector2 = GameData.iso(gx, gy)
	var e: Vector2 = GameData.iso(gx + sw, gy)
	var s: Vector2 = GameData.iso(gx + sw, gy + sh)
	var w: Vector2 = GameData.iso(gx, gy + sh)
	var base: Vector2 = Vector2(0.0, -lift)
	var up: Vector2 = base + Vector2(0.0, -height)
	cv.draw_colored_polygon(PackedVector2Array([w + base, s + base, s + up, w + up]), shade(color, 0.80))
	cv.draw_colored_polygon(PackedVector2Array([s + base, e + base, e + up, s + up]), shade(color, 0.62))
	cv.draw_colored_polygon(PackedVector2Array([n + up, e + up, s + up, w + up]), shade(color, 1.05))


## Punto sobre una cara vertical: u recorre la cara (0..1), v sube (0..1).
static func face_pt(a: Vector2, b: Vector2, u: float, v: float, height: float, lift: float = 0.0) -> Vector2:
	return a.lerp(b, u) + Vector2(0.0, -(lift + v * height))


static func face_rect(cv: CanvasItem, a: Vector2, b: Vector2, u0: float, v0: float, u1: float, v1: float, height: float, color: Color, lift: float = 0.0) -> void:
	cv.draw_colored_polygon(PackedVector2Array([
		face_pt(a, b, u0, v0, height, lift), face_pt(a, b, u1, v0, height, lift),
		face_pt(a, b, u1, v1, height, lift), face_pt(a, b, u0, v1, height, lift),
	]), color)


## Esquinas S, W, E de un rectangulo (para colocar elementos en las caras).
static func corner_s(gx: float, gy: float, sw: float, sh: float) -> Vector2:
	return GameData.iso(gx + sw, gy + sh)


static func corner_w(gx: float, gy: float, sw: float, sh: float) -> Vector2:
	return GameData.iso(gx, gy + sh)


static func corner_e(gx: float, gy: float, sw: float, sh: float) -> Vector2:
	return GameData.iso(gx + sw, gy)


static func ellipse(cv: CanvasItem, center: Vector2, rx: float, ry: float, color: Color, points: int = 18) -> void:
	var pts: PackedVector2Array = PackedVector2Array()
	for i in range(points):
		var a: float = TAU * float(i) / float(points)
		pts.append(center + Vector2(cos(a) * rx, sin(a) * ry))
	cv.draw_colored_polygon(pts, color)


static func ellipse_outline(cv: CanvasItem, center: Vector2, rx: float, ry: float, color: Color, width: float = 3.0, points: int = 40) -> void:
	var pts: PackedVector2Array = PackedVector2Array()
	for i in range(points + 1):
		var a: float = TAU * float(i) / float(points)
		pts.append(center + Vector2(cos(a) * rx, sin(a) * ry))
	cv.draw_polyline(pts, color, width)


## Circulo de radio r (en casillas) proyectado en isometrico.
static func radius_outline(cv: CanvasItem, center_cell: Vector2, r: float, color: Color) -> void:
	var c: Vector2 = GameData.iso(center_cell.x, center_cell.y)
	var rx: float = GameData.TILE_W * 0.5 * 1.41421 * r
	var ry: float = GameData.TILE_H * 0.5 * 1.41421 * r
	ellipse(cv, c, rx, ry, with_alpha(color, 0.12), 40)
	ellipse_outline(cv, c, rx, ry, with_alpha(color, 0.8), 3.0, 48)


## Arbol sencillo (tronco + copa) con la base en 'pos'.
static func tree(cv: CanvasItem, pos: Vector2, size: float, leaf: Color) -> void:
	cv.draw_rect(Rect2(pos.x - size * 0.08, pos.y - size * 0.45, size * 0.16, size * 0.45), Color("6b4a2b"))
	cv.draw_circle(pos + Vector2(0.0, -size * 0.62), size * 0.38, shade(leaf, 0.85))
	cv.draw_circle(pos + Vector2(-size * 0.12, -size * 0.72), size * 0.30, leaf)
	cv.draw_circle(pos + Vector2(size * 0.14, -size * 0.66), size * 0.26, shade(leaf, 1.1))


## Texto centrado en 'pos' (centro vertical aproximado).
static func text(cv: CanvasItem, pos: Vector2, msg: String, size: int, color: Color) -> void:
	var font: Font = ThemeDB.fallback_font
	cv.draw_string(font, Vector2(pos.x - 120.0, pos.y + size * 0.36), msg, HORIZONTAL_ALIGNMENT_CENTER, 240.0, size, color)


## Burbuja de aviso (circulo con borde) con texto.
static func bubble(cv: CanvasItem, pos: Vector2, color: Color, msg: String, radius: float = 24.0) -> void:
	cv.draw_circle(pos + Vector2(0.0, 4.0), radius + 3.0, Color(0, 0, 0, 0.25))
	cv.draw_circle(pos, radius + 3.0, Color.WHITE)
	cv.draw_circle(pos, radius, color)
	text(cv, pos, msg, int(radius * 1.05), Color.WHITE)


static func progress_bar(cv: CanvasItem, pos: Vector2, width: float, frac: float, color: Color) -> void:
	var r: Rect2 = Rect2(pos.x - width * 0.5, pos.y, width, 10.0)
	cv.draw_rect(r.grow(2.0), Color(0, 0, 0, 0.6))
	cv.draw_rect(Rect2(r.position, Vector2(width * clampf(frac, 0.0, 1.0), r.size.y)), color)
