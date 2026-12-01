extends Node2D
## Suelo de la ciudad: campo de cesped infinito, zonas (desbloqueadas / bloqueadas), limite jugable,
## autopista exterior y carreteras (con nivel y color de congestion).
## Se dibuja debajo de los coches y de los edificios. Solo se redibuja al mover la camara o cambiar la ciudad.

const GRASS_A := Color(0.36, 0.64, 0.33)
const OCEAN_C := Color(0.12, 0.38, 0.66)
const ROAD := Color(0.29, 0.31, 0.35)
const CURB := Color(0.62, 0.64, 0.68)
const WATER_TILE := 256.0
const WORLD_MIN := -28.0
const WORLD_MAX := 168.0

const TINT_OPEN := Color(1.0, 1.0, 1.0, 0.06)       # sutil brillo para dejar lucir el bioma del suelo
const TINT_LOCKED := Color(0.04, 0.07, 0.11, 0.15)  # zona bloqueada: sombreado ligero para mostrar el terreno remasterizado
const BORDER_OPEN := Color(1.0, 0.97, 0.78, 0.85)
const BORDER_LOCK := Color(0.12, 0.18, 0.22, 0.50)

var map                      # city_map.gd
var _terrain: Polygon2D


func setup(p_map) -> void:
	map = p_map
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	_setup_terrain_layer()
	GameState.city_changed.connect(queue_redraw)
	queue_redraw()


func _setup_terrain_layer() -> void:
	# Oceano exterior debajo del mapa de biomas (para bordes lejanos y costa este)
	var water: Texture2D = Art.world_tex("water")
	var bg := Polygon2D.new()
	bg.z_index = -2
	bg.polygon = PackedVector2Array([
		Vector2(-48000.0, -48000.0), Vector2(48000.0, -48000.0),
		Vector2(48000.0, 48000.0), Vector2(-48000.0, 48000.0),
	])
	if water != null:
		bg.texture = water
		bg.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		bg.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
		var uv_s: float = float(water.get_width()) / WATER_TILE
		var e: float = 48000.0 * uv_s
		bg.uv = PackedVector2Array([Vector2(-e, -e), Vector2(e, -e), Vector2(e, e), Vector2(-e, e)])
		bg.color = Color(0.68, 0.82, 0.94)
	else:
		bg.color = OCEAN_C
	add_child(bg)

	var base_tex: Texture2D = Art.world_tex("world_base")
	if base_tex == null:
		return
	var sz: Vector2 = base_tex.get_size()
	_terrain = Polygon2D.new()
	_terrain.z_index = -1
	_terrain.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_terrain.texture_repeat = CanvasItem.TEXTURE_REPEAT_DISABLED
	_terrain.polygon = PackedVector2Array([
		GameData.iso(WORLD_MIN, WORLD_MIN),
		GameData.iso(WORLD_MAX, WORLD_MIN),
		GameData.iso(WORLD_MAX, WORLD_MAX),
		GameData.iso(WORLD_MIN, WORLD_MAX),
	])
	# Polygon2D.uv en Godot espera coordenadas en pixeles de la textura base
	_terrain.uv = PackedVector2Array([
		Vector2(0.0, 0.0), Vector2(sz.x, 0.0), sz, Vector2(0.0, sz.y),
	])
	_terrain.texture = base_tex
	var sh_res: Shader = load("res://shaders/terrain_world.gdshader") as Shader
	if sh_res != null:
		var mat := ShaderMaterial.new()
		mat.shader = sh_res
		var det: Texture2D = Art.world_tex("biome_detail")
		var wmask: Texture2D = Art.world_tex("water_mask")
		var wtex: Texture2D = Art.world_tex("water")
		if det != null:
			mat.set_shader_parameter("detail_tex", det)
		if wmask != null:
			mat.set_shader_parameter("water_mask_tex", wmask)
		if wtex != null:
			mat.set_shader_parameter("water_tex", wtex)
		_terrain.material = mat
	add_child(_terrain)


func _draw() -> void:
	if map == null:
		return
	var view: Rect2 = map.view_rect()
	_draw_zones(view)
	_draw_bridges(view)
	_draw_highway(view)
	_draw_rail_spine(view)
	_draw_roads(view)
	_draw_rails(view)


# --- Zonas y limites de las 9 islas ----------------------------------------------------------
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
			if not GameData.is_valid_zone(z):
				continue
			var center: Vector2 = GameData.iso((zx + 0.5) * GameData.ZONE_SIZE, (zy + 0.5) * GameData.ZONE_SIZE)
			if not view.grow(GameData.ZONE_SIZE * 56.0).has_point(center):
				continue
			var poly: PackedVector2Array = _zone_poly(z)
			var open: bool = GameState.zones.has(z)
			draw_colored_polygon(poly, TINT_OPEN if open else TINT_LOCKED)
			var b_id: String = GameData.zone_biome(z)
			var b_col: Color = Color(GameData.BIOMES[b_id]["color"]) if GameData.BIOMES.has(b_id) else BORDER_LOCK
			var edge: Color = BORDER_OPEN if open else b_col.darkened(0.15)
			edge.a = 0.85 if open else 0.55
			var w: float = 4.5 if open else 3.0
			for i in range(4):
				var nz: Vector2i = z + _edge_dir(i)
				if open and GameState.zones.has(nz):
					continue
				var a: Vector2 = poly[i]
				var b: Vector2 = poly[(i + 1) % 4]
				var outer: bool = not GameData.is_valid_zone(nz)
				draw_line(a, b, b_col if outer else edge, 6.5 if outer else w)
			if open and grid:
				_draw_grid(z)


func _edge_dir(i: int) -> Vector2i:
	match i:
		0: return Vector2i(0, -1)
		1: return Vector2i(1, 0)
		2: return Vector2i(0, 1)
		_: return Vector2i(-1, 0)


func _draw_grid(z: Vector2i) -> void:
	var r: Rect2i = GameData.zone_rect(z)
	var line_col: Color = Color(1, 1, 1, 0.22)
	for gx in range(r.position.x, r.end.x + 1):
		draw_line(GameData.iso(gx, r.position.y), GameData.iso(gx, r.end.y), line_col, 2.0)
	for gy in range(r.position.y, r.end.y + 1):
		draw_line(GameData.iso(r.position.x, gy), GameData.iso(r.end.x, gy), line_col, 2.0)


# --- Puentes de conexion entre islas ---------------------------------------------------------
func _draw_bridges(view: Rect2) -> void:
	for link in GameData.BRIDGE_LINKS:
		_draw_bridge_span(view, link, false)
	for link in GameData.RAIL_BRIDGE_LINKS:
		_draw_bridge_span(view, link, true)


func _draw_bridge_span(view: Rect2, link: Dictionary, is_rail: bool) -> void:
	var active: bool = GameState.zones.has(link["za"]) and GameState.zones.has(link["zb"])
	var deck_col: Color
	var rail_col: Color
	var parapet_w: float
	if is_rail:
		deck_col = Color(0.48, 0.39, 0.31, 0.94) if not active else Color(0.38, 0.39, 0.42, 0.96)
		rail_col = Color(0.76, 0.64, 0.46, 0.90) if not active else Color(0.74, 0.72, 0.68, 0.88)
		parapet_w = 3.2
	else:
		deck_col = Color(0.56, 0.45, 0.34, 0.94) if not active else Color(0.42, 0.44, 0.48, 0.96)
		rail_col = Color(0.86, 0.74, 0.54, 0.92) if not active else Color(0.88, 0.88, 0.92, 0.88)
		parapet_w = 4.5
	var sh_col: Color = Color(0.04, 0.06, 0.10, 0.34)
	var is_x: bool = String(link["axis"]) == "x"
	for c in GameData.bridge_cells_of(link):
		var ctr: Vector2 = GameData.iso(c.x + 0.5, c.y + 0.5)
		if not view.has_point(ctr):
			continue
		var pts: PackedVector2Array = DrawKit.diamond(float(c.x), float(c.y))
		var sh_pts: PackedVector2Array = PackedVector2Array()
		for p in pts:
			sh_pts.append(p + Vector2(10.0, 14.0))
		draw_colored_polygon(sh_pts, sh_col)
		draw_colored_polygon(pts, deck_col)
		if is_x:
			draw_line(pts[0], pts[1], rail_col, parapet_w)
			draw_line(pts[2], pts[3], rail_col, parapet_w)
		else:
			draw_line(pts[1], pts[2], rail_col, parapet_w)
			draw_line(pts[3], pts[0], rail_col, parapet_w)


# --- Autopista y linea ferrea exterior -------------------------------------------------------------
func _tile_rect(c: Vector2i) -> Rect2:
	var tl: Vector2 = GameData.iso(float(c.x), float(c.y)) + Vector2(-GameData.TILE_W * 0.5, 0.0)
	return Rect2(tl - Vector2(0.5, 0.5), Vector2(GameData.TILE_W + 1.0, GameData.TILE_H + 1.0))


func _draw_highway(view: Rect2) -> void:
	var hw: Texture2D = Art.highway_tex()
	var z59: bool = GameState.zones.has(Vector2i(5, 9))
	var z510: bool = GameState.zones.has(Vector2i(5, 10))
	for y in range(GameData.ENTRY.y + 1, GameData.MAP_H + GameData.HIGHWAY_LEN):
		if y < 120 and z59:
			continue
		if y >= 120 and y < GameData.MAP_H and z510:
			continue
		var c: Vector2i = Vector2i(GameData.ENTRY.x, y)
		if GameState.roads.has(c):
			continue
		if not view.has_point(GameData.iso(c.x + 0.5, c.y + 0.5)):
			continue
		if hw != null:
			draw_texture_rect(hw, _tile_rect(c), false)
		else:
			draw_colored_polygon(DrawKit.diamond(float(c.x), float(c.y)), ROAD)


func _external_rail_y_start() -> int:
	if not GameState.zones.has(Vector2i(5, 9)):
		return GameData.RAIL_ENTRY.y + 1
	if not GameState.zones.has(Vector2i(5, 10)):
		return 120
	return GameData.MAP_H


func _draw_rail_spine(view: Rect2) -> void:
	var y_start: int = _external_rail_y_start()
	for y in range(y_start, 150):
		var c: Vector2i = Vector2i(GameData.RAIL_ENTRY.x, y)
		if GameState.rails.has(c):
			continue
		if not view.has_point(GameData.iso(c.x + 0.5, c.y + 0.5)):
			continue
		_draw_rail_tile(c, 5)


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
			if c != GameData.ENTRY and not GameData.is_bridge_cell(c) and not GameData.is_highway(c):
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


# --- Vias ferreas ---------------------------------------------------------------------------------
func _has_rail_conn(n: Vector2i) -> bool:
	if GameState.rails.has(n):
		return true
	return n.x == GameData.RAIL_ENTRY.x and n.y >= _external_rail_y_start() and n.y < 150


func _draw_rails(view: Rect2) -> void:
	for cell in GameState.rails:
		var c: Vector2i = cell
		var ctr: Vector2 = GameData.iso(c.x + 0.5, c.y + 0.5)
		if not view.has_point(ctr):
			continue
		var has_n: bool = _has_rail_conn(Vector2i(c.x, c.y - 1))
		var has_e: bool = _has_rail_conn(Vector2i(c.x + 1, c.y))
		var has_s: bool = _has_rail_conn(Vector2i(c.x, c.y + 1))
		var has_w: bool = _has_rail_conn(Vector2i(c.x - 1, c.y))
		var mask: int = (1 if has_n else 0) | (2 if has_e else 0) | (4 if has_s else 0) | (8 if has_w else 0)
		if GameState.is_road(c):
			var variant: int = 2
			if (mask & 5) != 0 and (mask & 10) == 0:
				variant = 0
			elif (mask & 10) != 0 and (mask & 5) == 0:
				variant = 1
			_draw_rail_crossing_tile(c, variant)
		else:
			_draw_rail_tile(c, mask)


func _draw_rail_crossing_tile(c: Vector2i, variant: int) -> void:
	var tx: Texture2D = Art.rail_crossing_tex(variant)
	if tx != null:
		draw_texture_rect(tx, _tile_rect(c), false)
		return
	var pts: PackedVector2Array = DrawKit.diamond(float(c.x), float(c.y))
	draw_colored_polygon(pts, Color(0.49, 0.50, 0.53))
	if variant == 0 or variant == 2:
		for off in [-0.056, 0.056]:
			var p0: Vector2 = GameData.iso(c.x + 0.5 + off, c.y)
			var p1: Vector2 = GameData.iso(c.x + 0.5 + off, c.y + 1.0)
			draw_line(p0, p1, Color(0.23, 0.24, 0.27), 5.0)
			draw_line(p0, p1, Color(0.80, 0.83, 0.87), 2.2)
	if variant == 1 or variant == 2:
		for off in [-0.056, 0.056]:
			var p0: Vector2 = GameData.iso(c.x, c.y + 0.5 + off)
			var p1: Vector2 = GameData.iso(c.x + 1.0, c.y + 0.5 + off)
			draw_line(p0, p1, Color(0.23, 0.24, 0.27), 5.0)
			draw_line(p0, p1, Color(0.80, 0.83, 0.87), 2.2)


func _draw_rail_tile(c: Vector2i, mask: int) -> void:
	var tx: Texture2D = Art.rail_tex(mask)
	if tx != null:
		draw_texture_rect(tx, _tile_rect(c), false)
		return
	var ctr: Vector2 = GameData.iso(c.x + 0.5, c.y + 0.5)
	var eff: int = 5 if mask == 0 else mask
	var arms: Array = []
	if (eff & 1) != 0:
		arms.append(GameData.iso(c.x + 0.5, c.y))
	if (eff & 2) != 0:
		arms.append(GameData.iso(c.x + 1.0, c.y + 0.5))
	if (eff & 4) != 0:
		arms.append(GameData.iso(c.x + 0.5, c.y + 1.0))
	if (eff & 8) != 0:
		arms.append(GameData.iso(c.x, c.y + 0.5))
	for ep in arms:
		draw_line(ctr, ep, Color(0.38, 0.29, 0.21, 0.90), 12.0)
		draw_line(ctr, ep, Color(0.76, 0.80, 0.85, 0.95), 4.0)
