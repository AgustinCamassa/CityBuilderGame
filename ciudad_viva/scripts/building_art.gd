class_name BuildingArt
extends RefCounted
## Dibujo procedural de cada tipo de edificio (sin imagenes externas).
## Para usar sprites propios basta con sustituir estas funciones.


static func draw(cv: CanvasItem, b: Dictionary, built: bool, progress: float) -> void:
	var d: Dictionary = GameData.BUILDINGS[b["type"]]
	var s: Vector2i = GameData.size_of(String(b["type"]), int(b.get("level", 1)))
	var gx: float = float(b["x"])
	var gy: float = float(b["y"])
	var sw: float = float(s.x)
	var sh: float = float(s.y)
	var kind: String = d["kind"]
	if kind != "park":
		DrawKit.fill_diamond(cv, gx + 0.12, gy + 0.2, sw, sh, Color(0, 0, 0, 0.16))
	if not built:
		_construction(cv, d, gx, gy, sw, sh, progress)
		return
	match kind:
		"house", "office":
			_house(cv, b, gx, gy)
		"factory":
			_factory(cv, d, b, gx, gy, sw, sh)
		"shop":
			_shop(cv, d, gx, gy)
		"service":
			_service(cv, d, gx, gy, sw, sh)
		"utility":
			_utility(cv, b, d, gx, gy, sw, sh)
		"park":
			_park(cv, b, gx, gy, sw, sh)
		"special", "transit", "transit_hub", "tourism_agency":
			_service(cv, d, gx, gy, sw, sh)
		"hall":
			_hall(cv, d, gx, gy, sw, sh)


## Posiciones (en el mundo) de las chimeneas que echan humo.
static func smoke_sources(b: Dictionary) -> Array:
	var d: Dictionary = GameData.BUILDINGS[b["type"]]
	var s: Vector2i = GameData.size_of(String(b["type"]), int(b.get("level", 1)))
	var out: Array = []
	for c in chimneys(b["type"], float(b["x"]), float(b["y"]), float(s.x)):
		var cx: float = float(c[0]) + float(c[2]) * 0.5
		var cy: float = float(c[1]) + float(c[2]) * 0.5
		out.append(GameData.iso(cx, cy) + Vector2(0.0, -(float(d["height"]) + float(c[3]))))
	return out


## Cada chimenea: [x, y, ancho, alto].
static func chimneys(type: String, gx: float, gy: float, sw: float) -> Array:
	if GameData.BUILDINGS[type]["kind"] == "factory":
		return [[gx + sw * 0.55, gy + 0.2, 0.34, 30.0]]
	if type == "planta_electrica":
		return [[gx + 0.2, gy + 0.2, 0.3, 36.0], [gx + 0.75, gy + 0.2, 0.3, 36.0]]
	return []


static func _construction(cv: CanvasItem, d: Dictionary, gx: float, gy: float, sw: float, sh: float, progress: float) -> void:
	var h: float = float(d["height"])
	DrawKit.fill_diamond(cv, gx, gy, sw, sh, Color("8a6d4b"))
	var cur: float = maxf(6.0, h * (0.2 + 0.6 * progress))
	DrawKit.box(cv, gx + 0.1, gy + 0.1, sw - 0.2, sh - 0.2, cur, Color(0.86, 0.83, 0.75, 0.95))
	var pole: float = h * 0.95
	var tops: PackedVector2Array = PackedVector2Array()
	for corner in [Vector2(gx, gy + sh), Vector2(gx + sw, gy + sh), Vector2(gx + sw, gy), Vector2(gx, gy)]:
		var base: Vector2 = GameData.iso(corner.x, corner.y)
		cv.draw_line(base, base + Vector2(0.0, -pole), Color("f2a33a"), 4.0)
		tops.append(base + Vector2(0.0, -pole))
	tops.append(tops[0])
	cv.draw_polyline(tops, Color("f2a33a"), 3.0)


static func _house(cv: CanvasItem, b: Dictionary, gx: float, gy: float) -> void:
	var lvl: int = clampi(int(b["level"]), 1, GameData.HOUSE_STYLE.size())
	var st: Dictionary = GameData.HOUSE_STYLE[lvl - 1]
	var wall: Color = st["wall"]
	var roof: Color = st["roof"]
	var i: float = 0.14
	var w: float = 1.0 - 2.0 * i
	var x: float = gx + i
	var y: float = gy + i
	var h: float = 20.0 + 8.0 * lvl
	DrawKit.box(cv, x, y, w, w, h, wall)
	var up: Vector2 = Vector2(0.0, -h)
	var ec: Vector2 = DrawKit.corner_e(x, y, w, w)
	var sc: Vector2 = DrawKit.corner_s(x, y, w, w)
	var wc: Vector2 = DrawKit.corner_w(x, y, w, w)
	var apex: Vector2 = GameData.iso(x + w * 0.5, y + w * 0.5) + up + Vector2(0.0, -(14.0 + 3.0 * lvl))
	cv.draw_colored_polygon(PackedVector2Array([wc + up + Vector2(-6.0, 3.0), sc + up + Vector2(0.0, 6.0), apex]), DrawKit.shade(roof, 0.9))
	cv.draw_colored_polygon(PackedVector2Array([sc + up + Vector2(0.0, 6.0), ec + up + Vector2(6.0, 3.0), apex]), DrawKit.shade(roof, 0.7))
	DrawKit.face_rect(cv, wc, sc, 0.18, 0.0, 0.40, 0.58, h, Color("5a3d28"))
	DrawKit.face_rect(cv, wc, sc, 0.58, 0.40, 0.82, 0.72, h, Color("ffe08a"))
	DrawKit.face_rect(cv, sc, ec, 0.15, 0.40, 0.40, 0.72, h, Color("f2cf6e"))
	DrawKit.face_rect(cv, sc, ec, 0.58, 0.40, 0.83, 0.72, h, Color("f2cf6e"))


static func _factory(cv: CanvasItem, d: Dictionary, b: Dictionary, gx: float, gy: float, sw: float, sh: float) -> void:
	var h: float = float(d["height"])
	var col: Color = d["color"]
	var i: float = 0.1
	var x: float = gx + i
	var y: float = gy + i
	var w: float = sw - 2.0 * i
	var l: float = sh - 2.0 * i
	DrawKit.box(cv, x, y, w, l, h, col)
	var wc: Vector2 = DrawKit.corner_w(x, y, w, l)
	var sc: Vector2 = DrawKit.corner_s(x, y, w, l)
	var ec: Vector2 = DrawKit.corner_e(x, y, w, l)
	DrawKit.face_rect(cv, wc, sc, 0.15, 0.0, 0.5, 0.62, h, Color("3b4048"))
	for k in range(3):
		var u0: float = 0.10 + 0.29 * k
		DrawKit.face_rect(cv, sc, ec, u0, 0.50, u0 + 0.19, 0.80, h, Color("9fd0e8"))
	for c in chimneys(b["type"], gx, gy, sw):
		DrawKit.box(cv, float(c[0]), float(c[1]), float(c[2]), float(c[2]), float(c[3]), DrawKit.shade(col, 0.7), h)


static func _shop(cv: CanvasItem, d: Dictionary, gx: float, gy: float) -> void:
	var h: float = float(d["height"])
	var col: Color = d["color"]
	var i: float = 0.12
	var w: float = 1.0 - 2.0 * i
	var x: float = gx + i
	var y: float = gy + i
	DrawKit.box(cv, x, y, w, w, h, col)
	var wc: Vector2 = DrawKit.corner_w(x, y, w, w)
	var sc: Vector2 = DrawKit.corner_s(x, y, w, w)
	var ec: Vector2 = DrawKit.corner_e(x, y, w, w)
	DrawKit.face_rect(cv, wc, sc, 0.12, 0.06, 0.88, 0.46, h, Color("bfe3f2"))
	DrawKit.face_rect(cv, sc, ec, 0.12, 0.06, 0.88, 0.46, h, Color("9cc4d4"))
	for k in range(6):
		var stripe: Color = Color("d9433b") if k % 2 == 0 else Color("f4f0e6")
		var u0: float = float(k) / 6.0
		var u1: float = float(k + 1) / 6.0
		DrawKit.face_rect(cv, wc, sc, u0, 0.50, u1, 0.72, h, stripe)
		DrawKit.face_rect(cv, sc, ec, u0, 0.50, u1, 0.72, h, DrawKit.shade(stripe, 0.8))


static func _service(cv: CanvasItem, d: Dictionary, gx: float, gy: float, sw: float, sh: float) -> void:
	var h: float = float(d["height"])
	var col: Color = d["color"]
	var i: float = 0.1
	var x: float = gx + i
	var y: float = gy + i
	var w: float = sw - 2.0 * i
	var l: float = sh - 2.0 * i
	DrawKit.box(cv, x, y, w, l, h, col)
	DrawKit.box(cv, gx + 0.05, gy + 0.05, sw - 0.1, sh - 0.1, 6.0, Color("f2f2f2"), h)
	var wc: Vector2 = DrawKit.corner_w(x, y, w, l)
	var sc: Vector2 = DrawKit.corner_s(x, y, w, l)
	var ec: Vector2 = DrawKit.corner_e(x, y, w, l)
	DrawKit.face_rect(cv, wc, sc, 0.38, 0.0, 0.62, 0.50, h, Color("2d3340"))
	for k in range(3):
		var u0: float = 0.10 + 0.29 * k
		DrawKit.face_rect(cv, sc, ec, u0, 0.45, u0 + 0.19, 0.78, h, Color("dff2ff"))
	var letter: String = "+"
	var sname: String = String(d.get("service", ""))
	if sname == "policia":
		letter = "P"
	elif sname == "bomberos":
		letter = "B"
	elif d["kind"] == "transit":
		letter = "M"
	elif d["kind"] == "special":
		letter = "★"
	var sign_pos: Vector2 = GameData.iso(gx + sw * 0.5, gy + sh * 0.5) + Vector2(0.0, -(h + 38.0))
	var sign_col: Color = GameData.SERVICE_COLORS.get(sname, d["color"])
	DrawKit.bubble(cv, sign_pos, sign_col, letter, 20.0)


static func _utility(cv: CanvasItem, b: Dictionary, d: Dictionary, gx: float, gy: float, sw: float, sh: float) -> void:
	var h: float = float(d["height"])
	var col: Color = d["color"]
	match b["type"]:
		"planta_electrica":
			var i: float = 0.1
			DrawKit.box(cv, gx + i, gy + i, sw - 2.0 * i, sh - 2.0 * i, h, col)
			for c in chimneys(b["type"], gx, gy, sw):
				DrawKit.box(cv, float(c[0]), float(c[1]), float(c[2]), float(c[2]), float(c[3]), DrawKit.shade(col, 0.65), h)
			var sc: Vector2 = DrawKit.corner_s(gx + i, gy + i, sw - 2.0 * i, sh - 2.0 * i)
			var ec: Vector2 = DrawKit.corner_e(gx + i, gy + i, sw - 2.0 * i, sh - 2.0 * i)
			var bolt: PackedVector2Array = PackedVector2Array()
			for uv in [Vector2(0.50, 0.86), Vector2(0.30, 0.46), Vector2(0.47, 0.46), Vector2(0.36, 0.12), Vector2(0.66, 0.56), Vector2(0.49, 0.56), Vector2(0.62, 0.86)]:
				bolt.append(DrawKit.face_pt(sc, ec, uv.x, uv.y, h))
			cv.draw_colored_polygon(bolt, Color("ffd633"))
		"planta_solar":
			DrawKit.box(cv, gx + 0.05, gy + 0.05, sw - 0.1, sh - 0.1, 8.0, Color("55595f"))
			for ix in range(2):
				for iy in range(2):
					var px: float = gx + 0.12 + ix * 0.9
					var py: float = gy + 0.12 + iy * 0.9
					DrawKit.fill_diamond(cv, px, py, 0.82, 0.82, col, 8.0)
					DrawKit.outline_diamond(cv, px, py, 0.82, 0.82, Color("8fb4e8"), 2.0)
		"torre_agua":
			var base: Vector2 = GameData.iso(gx + 0.5, gy + 0.5)
			for corner in [Vector2(0.25, 0.25), Vector2(0.75, 0.25), Vector2(0.25, 0.75), Vector2(0.75, 0.75)]:
				var foot: Vector2 = GameData.iso(gx + corner.x, gy + corner.y)
				cv.draw_line(foot, base + Vector2(0.0, -h * 0.55) + (foot - base) * 0.6, Color("4a4f57"), 4.0)
			_cylinder(cv, base + Vector2(0.0, -h * 0.55), 34.0, 14.0, 30.0, col)
			cv.draw_colored_polygon(PackedVector2Array([base + Vector2(-34.0, -h * 0.55 - 30.0), base + Vector2(34.0, -h * 0.55 - 30.0), base + Vector2(0.0, -h * 0.55 - 58.0)]), DrawKit.shade(col, 0.6))
		"depuradora", "planta_residual":
			DrawKit.box(cv, gx + 0.08, gy + 0.08, sw - 0.16, sh - 0.16, h * 0.5, col)
			_cylinder(cv, GameData.iso(gx + 0.7, gy + 0.7) + Vector2(0.0, -h * 0.5), 30.0, 15.0, h * 0.7, Color("7fb6c9"))
			_cylinder(cv, GameData.iso(gx + 1.35, gy + 1.35) + Vector2(0.0, -h * 0.5), 30.0, 15.0, h * 0.7, Color("7fb6c9"))
		_:
			DrawKit.box(cv, gx + 0.1, gy + 0.1, sw - 0.2, sh - 0.2, h, col)


static func _cylinder(cv: CanvasItem, base: Vector2, rx: float, ry: float, height: float, color: Color) -> void:
	DrawKit.ellipse(cv, base, rx, ry, DrawKit.shade(color, 0.7))
	cv.draw_rect(Rect2(base.x - rx, base.y - height, rx * 2.0, height), DrawKit.shade(color, 0.88))
	DrawKit.ellipse(cv, base + Vector2(0.0, -height), rx, ry, color)


static func _park(cv: CanvasItem, b: Dictionary, gx: float, gy: float, sw: float, sh: float) -> void:
	if b["type"] == "plaza":
		DrawKit.fill_diamond(cv, gx, gy, sw, sh, Color("b7b19c"))
		DrawKit.fill_diamond(cv, gx + 0.12, gy + 0.12, sw - 0.24, sh - 0.24, Color("d2ccb6"))
		var c: Vector2 = GameData.iso(gx + 1.0, gy + 1.0)
		DrawKit.ellipse(cv, c + Vector2(0.0, 4.0), 40.0, 20.0, Color("8c8a80"))
		DrawKit.ellipse(cv, c, 34.0, 16.0, Color("5fb3dc"))
		cv.draw_line(c, c + Vector2(0.0, -30.0), Color("e8f6ff"), 4.0)
		DrawKit.ellipse(cv, c + Vector2(0.0, -30.0), 7.0, 4.0, Color("e8f6ff"))
		DrawKit.tree(cv, GameData.iso(gx + 0.35, gy + 0.35), 56.0, Color("4fae55"))
		DrawKit.tree(cv, GameData.iso(gx + 1.65, gy + 0.35), 56.0, Color("5bb85f"))
		DrawKit.tree(cv, GameData.iso(gx + 0.35, gy + 1.65), 56.0, Color("5bb85f"))
		DrawKit.tree(cv, GameData.iso(gx + 1.65, gy + 1.65), 56.0, Color("4fae55"))
	else:
		DrawKit.fill_diamond(cv, gx, gy, 1.0, 1.0, Color("79c767"))
		DrawKit.fill_diamond(cv, gx + 0.3, gy + 0.3, 0.4, 0.4, Color("d8c79a"))
		DrawKit.tree(cv, GameData.iso(gx + 0.5, gy + 0.35), 62.0, Color("4fae55"))
		cv.draw_circle(GameData.iso(gx + 0.2, gy + 0.6), 5.0, Color("f06a8a"))
		cv.draw_circle(GameData.iso(gx + 0.8, gy + 0.55), 5.0, Color("f2d34a"))
		cv.draw_circle(GameData.iso(gx + 0.6, gy + 0.85), 5.0, Color("ffffff"))


static func _hall(cv: CanvasItem, d: Dictionary, gx: float, gy: float, sw: float, sh: float) -> void:
	var h: float = float(d["height"])
	var col: Color = d["color"]
	var base_h: float = h * 0.55
	DrawKit.box(cv, gx + 0.08, gy + 0.08, sw - 0.16, sh - 0.16, base_h, col)
	var wc: Vector2 = DrawKit.corner_w(gx + 0.08, gy + 0.08, sw - 0.16, sh - 0.16)
	var sc: Vector2 = DrawKit.corner_s(gx + 0.08, gy + 0.08, sw - 0.16, sh - 0.16)
	var ec: Vector2 = DrawKit.corner_e(gx + 0.08, gy + 0.08, sw - 0.16, sh - 0.16)
	for k in range(4):
		var u0: float = 0.10 + 0.22 * k
		DrawKit.face_rect(cv, wc, sc, u0, 0.0, u0 + 0.06, 0.9, base_h, Color("f6f2e6"))
	DrawKit.face_rect(cv, sc, ec, 0.12, 0.35, 0.34, 0.75, base_h, Color("9cc4d4"))
	DrawKit.face_rect(cv, sc, ec, 0.66, 0.35, 0.88, 0.75, base_h, Color("9cc4d4"))
	# Torre central con tejado y bandera.
	DrawKit.box(cv, gx + 0.55, gy + 0.55, 0.9, 0.9, h - base_h, DrawKit.shade(col, 1.08), base_h)
	var top: Vector2 = GameData.iso(gx + 1.0, gy + 1.0) + Vector2(0.0, -h)
	var tsc: Vector2 = DrawKit.corner_s(gx + 0.55, gy + 0.55, 0.9, 0.9) + Vector2(0.0, -h)
	var twc: Vector2 = DrawKit.corner_w(gx + 0.55, gy + 0.55, 0.9, 0.9) + Vector2(0.0, -h)
	var tec: Vector2 = DrawKit.corner_e(gx + 0.55, gy + 0.55, 0.9, 0.9) + Vector2(0.0, -h)
	var apex: Vector2 = top + Vector2(0.0, -26.0)
	cv.draw_colored_polygon(PackedVector2Array([twc, tsc, apex]), Color("3f7f8f"))
	cv.draw_colored_polygon(PackedVector2Array([tsc, tec, apex]), Color("2f6574"))
	cv.draw_line(apex, apex + Vector2(0.0, -34.0), Color("4a4f57"), 3.0)
	cv.draw_colored_polygon(PackedVector2Array([apex + Vector2(0.0, -34.0), apex + Vector2(24.0, -27.0), apex + Vector2(0.0, -20.0)]), Color("d9433b"))
