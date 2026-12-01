extends Node2D
## Dibuja los adornos (arboles fuera del limite y en zonas bloqueadas) y los edificios,
## mezclados por profundidad. El suelo y las carreteras los pinta city_ground.gd.
## Solo se redibuja cuando cambia la camara o la ciudad (ver city_map.gd).

const DECOR_OUTSIDE := 16            # margen de casillas con adornos alrededor del mapa
const DENSITY_OUTSIDE := 55          # por mil
const DENSITY_LOCKED := 115          # por mil (zonas bloqueadas y margenes naturales)

const BIOME_DECOS := {
	"centro": ["deco_tree_a", "deco_tree_b", "deco_tree_c", "deco_bushes", "deco_rock"],
	"nieve": ["deco_snow_pine", "deco_snow_pine", "deco_ice_crystal", "deco_pine_a"],
	"montana": ["deco_pine_a", "deco_pine_b", "deco_mtn_rock", "deco_rock"],
	"desierto": ["deco_cactus", "deco_cactus", "deco_red_rock"],
	"playa": ["deco_palm", "deco_palm", "deco_coral_rock"],
	"fantasma": ["deco_dead_tree", "deco_dead_tree", "deco_spirit_wisp"],
	"cyberpunk": ["deco_cyber_pylon"],
	"indigena": ["deco_acacia", "deco_acacia", "deco_totem", "deco_bushes"],
	"griego": ["deco_cypress", "deco_cypress", "deco_marble_pillar"],
}

const BIOME_RELIEF := {
	"centro": {"key": "deco_hill_green", "sz": 2},
	"nieve": {"key": "deco_peak_snow", "sz": 3},
	"montana": {"key": "deco_peak_alpine", "sz": 3},
	"desierto": {"key": "deco_mesa_red", "sz": 3},
	"playa": {"key": "deco_dune_rock", "sz": 2},
	"fantasma": {"key": "deco_crag_ghost", "sz": 2},
	"cyberpunk": {"key": "deco_terrace_cyber", "sz": 2},
	"indigena": {"key": "deco_mesa_tribal", "sz": 2},
	"griego": {"key": "deco_cliff_marble", "sz": 2},
}

const BIOME_CENTERS := [
	{"id": "centro", "x0": 36.0, "y0": 36.0, "x1": 96.0, "y1": 96.0},
	{"id": "nieve", "x0": 36.0, "y0": 0.0, "x1": 96.0, "y1": 24.0},
	{"id": "montana", "x0": 0.0, "y0": 36.0, "x1": 24.0, "y1": 96.0},
	{"id": "desierto", "x0": 36.0, "y0": 108.0, "x1": 96.0, "y1": 132.0},
	{"id": "playa", "x0": 108.0, "y0": 36.0, "x1": 132.0, "y1": 96.0},
	{"id": "indigena", "x0": 0.0, "y0": 0.0, "x1": 24.0, "y1": 24.0},
	{"id": "griego", "x0": 108.0, "y0": 0.0, "x1": 132.0, "y1": 24.0},
	{"id": "fantasma", "x0": 0.0, "y0": 108.0, "x1": 24.0, "y1": 132.0},
	{"id": "cyberpunk", "x0": 108.0, "y0": 108.0, "x1": 132.0, "y1": 132.0},
]

var map                      # city_map.gd (sin tipo para evitar dependencias circulares)
var _sorted: Array = []
var _keys: PackedInt32Array = PackedInt32Array()
var _decor: Array = []
var _dirty: bool = true


func setup(p_map) -> void:
	map = p_map
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	_build_decor()
	GameState.city_changed.connect(_on_city_changed)
	GameState.ticked.connect(_on_tick)
	queue_redraw()


func _on_city_changed() -> void:
	_dirty = true
	queue_redraw()


func _on_tick() -> void:
	# Con sprites, la obra es una imagen fija: solo el dibujo procedural cambia con el tiempo.
	if Art.building_tex("obra_1") != null:
		return
	for b in GameState.buildings.values():
		if not GameState.is_built(b):
			queue_redraw()
			return


func _nearest_biome(gx: float, gy: float, h: int) -> String:
	var best_id: String = "centro"
	var best_d2: float = 1e12
	var jx: float = gx + float((h % 7) - 3) * 0.9
	var jy: float = gy + float(((h / 7) % 7) - 3) * 0.9
	for bc in BIOME_CENTERS:
		var dx: float = maxf(0.0, maxf(float(bc["x0"]) - jx, jx - float(bc["x1"])))
		var dy: float = maxf(0.0, maxf(float(bc["y0"]) - jy, jy - float(bc["y1"])))
		var d2: float = dx * dx + dy * dy
		if d2 < best_d2:
			best_d2 = d2
			best_id = String(bc["id"])
	return best_id


func _pick_biome_deco(gx: int, gy: int, h: int) -> String:
	var best_id: String = _nearest_biome(float(gx), float(gy), h)
	var list: Array = BIOME_DECOS.get(best_id, [])
	if list.is_empty():
		return "deco_tree_a"
	return String(list[absi(gx * 31 + gy * 57 + h) % list.size()])


func _relief_footprint_ok(gx: int, gy: int, sz: int) -> bool:
	# Solo en margenes no construibles y perimetro exterior, lejos de islas, puentes, autopista y costa
	if gx < -16 or gy < -16 or gx + sz > 130 or gy + sz > 148:
		return false
	if gx + sz > 122 and ((gy >= 25 and gy <= 35) or (gy >= 97 and gy <= 107)):
		return false  # despeja las ensenadas costeras orientales
	for x in range(gx - 1, gx + sz + 1):
		for y in range(gy - 1, gy + sz + 1):
			var c := Vector2i(x, y)
			if GameData.in_bounds(c) and GameData.is_valid_zone(GameData.zone_of(c)):
				return false
			if y > GameData.ENTRY.y - 1 and absi(x - GameData.ENTRY.x) <= 3:
				return false
			if GameData.is_bridge_cell(c) or GameData.is_bridge_cell(c + Vector2i(2, 0)) or GameData.is_bridge_cell(c + Vector2i(-2, 0)) or GameData.is_bridge_cell(c + Vector2i(0, 2)) or GameData.is_bridge_cell(c + Vector2i(0, -2)):
				return false
	return true


func _build_decor() -> void:
	_decor.clear()
	if Art.deco_keys().is_empty():
		return
	var occupied: Dictionary = {}

	# 1) Relieves 2.5D (montanas, mesetas, colinas, riscos) exclusivamente en zonas no construibles
	var step: int = 5
	for bx in range(-15, GameData.MAP_W, step):
		for by in range(-15, GameData.MAP_H + 16, step):
			var h: int = absi((bx * 19349663) ^ (by * 83492791)) % 1000
			if h > 540:
				continue
			var gx: int = bx + (h % 3) - 1
			var gy: int = by + ((h / 3) % 3) - 1
			var bid: String = _nearest_biome(float(gx) + 1.0, float(gy) + 1.0, h)
			var rinfo: Dictionary = BIOME_RELIEF.get(bid, {})
			if rinfo.is_empty():
				continue
			var rkey: String = String(rinfo["key"])
			var sz: int = int(rinfo["sz"])
			if Art.deco_tex(rkey) == null:
				continue
			if not _relief_footprint_ok(gx, gy, sz):
				continue
			var overlap: bool = false
			for ox in range(gx, gx + sz):
				for oy in range(gy, gy + sz):
					if occupied.has(Vector2i(ox, oy)):
						overlap = true
						break
				if overlap:
					break
			if overlap:
				continue
			for ox in range(gx, gx + sz):
				for oy in range(gy, gy + sz):
					occupied[Vector2i(ox, oy)] = true
			_decor.append({"key": rkey, "x": gx, "y": gy, "sort": gx + gy + sz * 2, "in": false, "big": true})

	# 2) Vegetacion, rocas y detalles 1x1 en zonas bloqueadas y margenes
	var m: int = DECOR_OUTSIDE
	for gx in range(-m, GameData.MAP_W + m):
		if gx >= 131:
			continue              # despeja el oceano oriental y la orilla
		for gy in range(-m, GameData.MAP_H + m):
			var c := Vector2i(gx, gy)
			if occupied.has(c):
				continue
			var inside: bool = GameData.in_bounds(c)
			if gy > GameData.ENTRY.y and absi(gx - GameData.ENTRY.x) <= 2:
				continue          # pasillo de la autopista sur despejado
			if GameData.is_bridge_cell(c) or GameData.is_bridge_cell(c + Vector2i(1, 0)) or GameData.is_bridge_cell(c + Vector2i(0, 1)) or GameData.is_bridge_cell(c - Vector2i(1, 0)) or GameData.is_bridge_cell(c - Vector2i(0, 1)):
				continue          # puentes entre islas despejados
			var h: int = absi((gx * 73856093) ^ (gy * 19349663)) % 1000
			if h < (DENSITY_LOCKED if inside else DENSITY_OUTSIDE):
				var key: String = _pick_biome_deco(gx, gy, h)
				if Art.deco_tex(key) != null:
					_decor.append({"key": key, "x": gx, "y": gy, "sort": gx + gy + 2, "in": inside})
	_decor.sort_custom(_decor_less)


func _decor_less(a: Dictionary, b: Dictionary) -> bool:
	return int(a["sort"]) < int(b["sort"])


func _draw() -> void:
	if map == null:
		return
	_draw_items(map.view_rect())


# --- Edificios y adornos (mezclados por profundidad) -----------------------------------------
func _depth_less(a: Dictionary, b: Dictionary) -> bool:
	var ka: int = _depth_key(a)
	var kb: int = _depth_key(b)
	if ka != kb:
		return ka < kb
	return int(a["uid"]) < int(b["uid"])


func _depth_key(b: Dictionary) -> int:
	var sz: Vector2i = GameState.building_size(b)
	return int(b["x"]) + int(b["y"]) + sz.x + sz.y


func _draw_items(view: Rect2) -> void:
	if _dirty:
		_sorted = GameState.buildings.values()
		_sorted.sort_custom(_depth_less)
		_keys = PackedInt32Array()
		for b in _sorted:
			_keys.append(_depth_key(b))
		_dirty = false
	var bi: int = 0
	var di: int = 0
	var nb: int = _sorted.size()
	var nd: int = _decor.size()
	while bi < nb or di < nd:
		var take_decor: bool = false
		if bi >= nb:
			take_decor = true
		elif di < nd and int(_decor[di]["sort"]) <= _keys[bi]:
			take_decor = true
		if take_decor:
			_draw_decor(_decor[di], view)
			di += 1
		else:
			_draw_building(_sorted[bi], view)
			bi += 1


func _draw_decor(dc: Dictionary, view: Rect2) -> void:
	var cell: Vector2i = Vector2i(int(dc["x"]), int(dc["y"]))
	var origin: Vector2 = GameData.iso(float(cell.x), float(cell.y))
	var pad: float = 380.0 if dc.get("big", false) else 0.0
	if not view.grow(pad).has_point(origin + Vector2(0.0, GameData.TILE_H * 0.5)):
		return
	if bool(dc["in"]) and (GameState.is_unlocked(cell) or GameState.zones.has(GameData.zone_of(cell))):
		return
	Art.draw_deco(self, String(dc["key"]), origin)


func _draw_building(b: Dictionary, view: Rect2) -> void:
	if int(b["uid"]) == map.moving_uid:
		return
	var d: Dictionary = GameData.BUILDINGS[b["type"]]
	var s: Vector2i = GameState.building_size(b)
	var center: Vector2 = GameData.iso(float(b["x"]) + s.x * 0.5, float(b["y"]) + s.y * 0.5)
	if not view.has_point(center):
		return
	var origin: Vector2 = GameData.iso(float(b["x"]), float(b["y"]))
	var built: bool = GameState.is_built(b)
	if not built:
		if Art.draw_building(self, Art.construction_key(b["type"]), origin):
			return
		var progress: float = 1.0 - GameState.build_time_left(b) / maxf(1.0, float(d["time"]))
		BuildingArt.draw(self, b, false, progress)
		return
	if Art.draw_building(self, Art.building_key(b), origin):
		return
	BuildingArt.draw(self, b, true, 1.0)
