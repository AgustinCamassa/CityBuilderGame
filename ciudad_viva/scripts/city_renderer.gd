extends Node2D
## Dibuja los adornos (arboles fuera del limite y en zonas bloqueadas) y los edificios,
## mezclados por profundidad. El suelo y las carreteras los pinta city_ground.gd.
## Solo se redibuja cuando cambia la camara o la ciudad (ver city_map.gd).

const DECOR_OUTSIDE := 24            # margen de casillas con arboles alrededor del mapa
const DENSITY_OUTSIDE := 130         # por mil
const DENSITY_LOCKED := 170          # por mil (zonas bloqueadas dentro del mapa)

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


func _build_decor() -> void:
	_decor.clear()
	var keys: Array = Art.deco_keys()
	if keys.is_empty():
		return
	var m: int = DECOR_OUTSIDE
	for gx in range(-m, GameData.MAP_W + m):
		for gy in range(-m, GameData.MAP_H + m):
			var inside: bool = GameData.in_bounds(Vector2i(gx, gy))
			if not inside and gy >= GameData.MAP_H and absi(gx - GameData.ENTRY.x) <= 2:
				continue          # la autopista queda despejada
			var h: int = absi((gx * 73856093) ^ (gy * 19349663)) % 1000
			if h < (DENSITY_LOCKED if inside else DENSITY_OUTSIDE):
				_decor.append({"key": keys[(gx * 31 + gy * 57 + h) % keys.size()], "x": gx, "y": gy, "sort": gx + gy + 2, "in": inside})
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
	if not view.has_point(origin + Vector2(0.0, GameData.TILE_H * 0.5)):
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
