extends Node2D
## Suelo de la ciudad: campo de cesped infinito, zonas (desbloqueadas / bloqueadas), limite jugable,
## autopista exterior y carreteras (con nivel y color de congestion).
## Se dibuja debajo de los coches y de los edificios. Solo se redibuja al mover la camara o cambiar la ciudad.

const GRASS_A := Color(0.36, 0.64, 0.33)
const ROAD := Color(0.29, 0.31, 0.35)
const CURB := Color(0.62, 0.64, 0.68)
const GRASS_TILE := 512.0            # px de mundo por repeticion de grass.png

const TINT_OPEN := Color(0.80, 1.0, 0.45, 0.20)     # zona construible: verde mas claro y amarillento
const TINT_LOCKED := Color(0.05, 0.16, 0.08, 0.30)  # zona bloqueada: mas oscura
const BORDER_OPEN := Color(1.0, 0.97, 0.75, 0.85)
const BORDER_LOCK := Color(0.05, 0.14, 0.07, 0.55)

var map                      # city_map.gd


func setup(p_map) -> void:
	map = p_map
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	GameState.city_changed.connect(queue_redraw)
	queue_redraw()


func _draw() -> void:
	if map == null:
		return
	var view: Rect2 = map.view_rect()
	_draw_grass(view)
	_draw_zones(view)
	_draw_highway(view)
	_draw_roads(view)


# --- Cesped continuo ------------------------------------------------------------------------
func _draw_grass(view: Rect2) -> void:
	var grass: Texture2D = Art.tex(Art.P_WORLD % "grass")
	var p0: Vector2 = Vector2(floorf(view.position.x / GRASS_TILE) * GRASS_TILE, floorf(view.position.y / GRASS_TILE) * GRASS_TILE)
	var p1: Vector2 = Vector2(ceilf(view.end.x / GRASS_TILE) * GRASS_TILE, ceilf(view.end.y / GRASS_TILE) * GRASS_TILE)
	var quad: PackedVector2Array = PackedVector2Array([p0, Vector2(p1.x, p0.y), p1, Vector2(p0.x, p1.y)])
	if grass == null:
		draw_colored_polygon(quad, GRASS_A)
		return
	var uvs: PackedVector2Array = PackedVector2Array()
	for p in quad:
		uvs.append(p / GRASS_TILE)
	draw_colored_polygon(quad, Color(1.0, 1.0, 1.0), uvs, grass)


# --- Zonas y limite jugable ------------------------------------------------------------------
func _zone_poly(z: Vector2i) -> PackedVector2Array:
	var r: Rect2i = GameData.zone_rect(z)
	return PackedVector2Array([
		GameData.iso(r.position.x, r.position.y), GameData.iso(r.end.x, r.position.y),
		GameData.iso(r.end.x, r.end.y), GameData.iso(r.position.x, r.end.y),
	])


func _draw_zones(view: Rect2) -> void:
	var grid: bool = map.mode != GameData.Mode.NORMAL
	for zx in range(GameData.ZONES):
		for zy in range(GameData.ZONES):
			var z: Vector2i = Vector2i(zx, zy)
			var poly: PackedVector2Array = _zone_poly(z)
			var center: Vector2 = GameData.iso((zx + 0.5) * GameData.ZONE_SIZE, (zy + 0.5) * GameData.ZONE_SIZE)
			if not view.grow(GameData.ZONE_SIZE * 40.0).has_point(center):
				continue
			var open: bool = GameState.zones.has(z)
			draw_colored_polygon(poly, TINT_OPEN if open else TINT_LOCKED)
			var edge: Color = BORDER_OPEN if open else BORDER_LOCK
			var w: float = 5.0 if open else 3.0
			for i in range(4):
				var a: Vector2 = poly[i]
				var b: Vector2 = poly[(i + 1) % 4]
				# En el borde exterior del mapa la linea del limite es mas gruesa.
				var outer: bool = _is_outer_edge(z, i)
				draw_line(a, b, BORDER_OPEN if outer else edge, 8.0 if outer else w)
			if open and grid:
				_draw_grid(z)


func _is_outer_edge(z: Vector2i, i: int) -> bool:
	match i:
		0: return z.y == 0
		1: return z.x == GameData.ZONES - 1
		2: return z.y == GameData.ZONES - 1
		_: return z.x == 0
	return false


func _draw_grid(z: Vector2i) -> void:
	var r: Rect2i = GameData.zone_rect(z)
	var line_col: Color = Color(1, 1, 1, 0.20)
	for gx in range(r.position.x, r.end.x + 1):
		draw_line(GameData.iso(gx, r.position.y), GameData.iso(gx, r.end.y), line_col, 2.0)
	for gy in range(r.position.y, r.end.y + 1):
		draw_line(GameData.iso(r.position.x, gy), GameData.iso(r.end.x, gy), line_col, 2.0)


# --- Autopista exterior ---------------------------------------------------------------------------
func _tile_rect(c: Vector2i) -> Rect2:
	var tl: Vector2 = GameData.iso(float(c.x), float(c.y)) + Vector2(-GameData.TILE_W * 0.5, 0.0)
	return Rect2(tl - Vector2(0.5, 0.5), Vector2(GameData.TILE_W + 1.0, GameData.TILE_H + 1.0))


func _draw_highway(view: Rect2) -> void:
	var hw: Texture2D = Art.highway_tex()
	for i in range(GameData.HIGHWAY_LEN):
		var c: Vector2i = Vector2i(GameData.ENTRY.x, GameData.MAP_H + i)
		if not view.has_point(GameData.iso(c.x + 0.5, c.y + 0.5)):
			continue
		if hw != null:
			draw_texture_rect(hw, _tile_rect(c), false)
		else:
			draw_colored_polygon(DrawKit.diamond(float(c.x), float(c.y)), ROAD)


# --- Carreteras -----------------------------------------------------------------------------------
func _draw_roads(view: Rect2) -> void:
	var roads: Dictionary = GameState.roads
	for cell in roads:
		var c: Vector2i = cell
		var ctr: Vector2 = GameData.iso(c.x + 0.5, c.y + 0.5)
		if not view.has_point(ctr):
			continue
		var has_n: bool = GameState.is_road(Vector2i(c.x, c.y - 1))
		var has_e: bool = GameState.is_road(Vector2i(c.x + 1, c.y))
		var has_s: bool = GameState.is_road(Vector2i(c.x, c.y + 1))
		var has_w: bool = GameState.is_road(Vector2i(c.x - 1, c.y))
		var mask: int = (1 if has_n else 0) | (2 if has_e else 0) | (4 if has_s else 0) | (8 if has_w else 0)
		var lv: int = int(roads[c])
		var tx: Texture2D = Art.road_tex(mask, lv)
		if c == GameData.ENTRY and not has_e and not has_w and Art.highway_tex() != null:
			tx = Art.highway_tex()
		if tx != null:
			var mod: Color = Color.WHITE
			var ratio: float = GameState.traffic_ratio(c)
			if c != GameData.ENTRY:
				if ratio > 1.0:
					mod = Color(1.0, 0.38, 0.32)
				elif ratio > 0.80:
					mod = Color(1.0, 0.68, 0.34)
				elif ratio > 0.60:
					mod = Color(1.0, 0.88, 0.52)
			draw_texture_rect(tx, _tile_rect(c), false, mod)
			continue
		var pts: PackedVector2Array = DrawKit.diamond(float(c.x), float(c.y))
		draw_colored_polygon(pts, ROAD)
		if not has_n:
			draw_line(pts[0], pts[1], CURB, 4.0)
		if not has_e:
			draw_line(pts[1], pts[2], CURB, 4.0)
		if not has_s:
			draw_line(pts[2], pts[3], CURB, 4.0)
		if not has_w:
			draw_line(pts[3], pts[0], CURB, 4.0)
