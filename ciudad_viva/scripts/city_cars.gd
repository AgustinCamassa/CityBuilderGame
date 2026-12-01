extends Node2D
## Trafico organico decorativo optimizado para moviles:
## - Coches proporcionales que escalan con el numero de casas (tope MAX_CARS).
## - Autobuses urbanos que escalan con las paradas de bus activas (tope MAX_BUSES).
## - Tranvia central que va y viene por las calles de Nivel 5 (tope MAX_TRAMS).
## - Trenes de pasajeros que circulan por la red ferroviaria (tope MAX_TRAINS).
## - Curvas de Bezier en intersecciones para no atravesar esquinas y reduccion de velocidad en atascos.

const MAX_CARS := 36
const MAX_BUSES := 12
const MAX_TRAMS := 6
const MAX_TRAINS := 6
const FPS_STEP := 1.0 / 15.0

const DIRS4 := [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]

const LANES_BY_LV := {
	1: [0.049],
	2: [0.049, 0.147],
	3: [0.101, 0.199],
	4: [0.049, 0.147, 0.245],
	5: [0.113, 0.211, 0.309],
}

var map
var _cars: Array = []          # {"kind": 0=car|1=bus|2=tram|3=train, "prev": Vector2i, "cur": Vector2i, "nxt": Vector2i, "t": float, "spd": float, "col": int, "lane": int, "leave": bool}
var _acc: float = 0.0
var _rng: RandomNumberGenerator = RandomNumberGenerator.new()

# Caches ligeras recalculadas solo cuando cambia la ciudad
var _bus_targets: Array = []   # Vector2i (calles de acceso de paradas de bus activas)
var _tram_tiles: Dictionary = {}  # Vector2i -> true (calles nivel 5)
var _tram_list: Array = []        # Array[Vector2i]
var _rail_tiles: Dictionary = {}  # Vector2i -> true (vias de tren)
var _rail_list: Array = []        # Array[Vector2i]
var _has_train_station: bool = false


func setup(p_map) -> void:
	map = p_map
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_rng.randomize()
	GameState.city_changed.connect(_rebuild_caches)
	_rebuild_caches()


func _rebuild_caches() -> void:
	_bus_targets.clear()
	_tram_tiles.clear()
	_tram_list.clear()
	_rail_tiles.clear()
	_rail_list.clear()
	_has_train_station = false
	if GameState.has_transit_hub("bus", true):
		for uid in GameState.buildings:
			var b: Dictionary = GameState.buildings[uid]
			if String(b["type"]) == "parada_bus" and GameState.is_active(b) and GameState.access.has(int(uid)):
				_bus_targets.append(GameState.access[int(uid)])
	for c in GameState.roads:
		if int(GameState.roads[c]) == 5:
			_tram_tiles[c] = true
			_tram_list.append(c)
	for c in GameState.rails.keys():
		_rail_tiles[c] = true
		_rail_list.append(c)
	for uid in GameState.buildings:
		var b2: Dictionary = GameState.buildings[uid]
		var bt: String = String(b2["type"])
		if (bt == "estacion_central_tren" or bt.begins_with("estacion_tren")) and GameState.is_active(b2):
			_has_train_station = true
			break


func _lanes_for(lv: int) -> Array:
	return LANES_BY_LV.get(clampi(lv, 1, 5), LANES_BY_LV[1])


func _count_by_kind() -> Vector4i:
	var c := 0
	var b := 0
	var tr := 0
	var tn := 0
	for v in _cars:
		match int(v["kind"]):
			0: c += 1
			1: b += 1
			2: tr += 1
			3: tn += 1
	return Vector4i(c, b, tr, tn)


func _target_cars() -> int:
	if not GameState.anim_on:
		return 0
	var n: int = GameState.conn.size()
	if n < 3:
		return 2
	var houses: int = int(GameState.stats.get("houses", 0))
	return clampi(2 + houses * 2, 2, mini(MAX_CARS, maxi(4, n)))


func _target_buses() -> int:
	if not GameState.anim_on or _bus_targets.is_empty():
		return 0
	return mini(MAX_BUSES, _bus_targets.size() * 2)


func _target_trams() -> int:
	if not GameState.anim_on or _tram_list.is_empty():
		return 0
	return mini(MAX_TRAMS, maxi(1, floori(float(_tram_list.size()) / 5.0)))


func _target_trains() -> int:
	if not GameState.anim_on or _rail_list.size() < 6:
		return 0
	var count: int = maxi(1, floori(float(_rail_list.size()) / 28.0))
	if _has_train_station:
		count += 1
	return mini(MAX_TRAINS, count)


func _process(delta: float) -> void:
	if not GameState.anim_on:
		if not _cars.is_empty():
			_cars.clear()
			queue_redraw()
		return
	var tc: int = _target_cars()
	var tb: int = _target_buses()
	var tt: int = _target_trams()
	var ttn: int = _target_trains()
	var cur_cnt: Vector4i = _count_by_kind()
	while cur_cnt.x < tc:
		_spawn_car()
		cur_cnt.x += 1
	while cur_cnt.y < tb:
		_spawn_bus()
		cur_cnt.y += 1
	while cur_cnt.z < tt:
		_spawn_tram()
		cur_cnt.z += 1
	while cur_cnt.w < ttn:
		_spawn_train()
		cur_cnt.w += 1
	if cur_cnt.x > tc or cur_cnt.y > tb or cur_cnt.z > tt or cur_cnt.w > ttn:
		_trim_excess(tc, tb, tt, ttn)

	# Calculo rapido de congestion por casilla solo entre vehiculos activos (max <= 60)
	for i in range(_cars.size()):
		_advance(_cars[i], delta, i)
	_acc += delta
	if _acc >= FPS_STEP:
		_acc = 0.0
		queue_redraw()


func _trim_excess(tc: int, tb: int, tt: int, ttn: int) -> void:
	var c := 0
	var b := 0
	var tr := 0
	var tn := 0
	var kept: Array = []
	for v in _cars:
		match int(v["kind"]):
			0:
				if c < tc:
					kept.append(v)
					c += 1
			1:
				if b < tb:
					kept.append(v)
					b += 1
			2:
				if tr < tt:
					kept.append(v)
					tr += 1
			3:
				if tn < ttn:
					kept.append(v)
					tn += 1
	_cars = kept


func _spawn_car() -> void:
	var start: Vector2i = Vector2i(GameData.ENTRY.x, GameData.MAP_H + GameData.HIGHWAY_LEN - 1)
	var a: Vector2i = Vector2i(start.x, start.y - int(_rng.randf() * 10.0))
	var cur: Vector2i = Vector2i(a.x, a.y - 1)
	var nxt: Vector2i = Vector2i(cur.x, cur.y - 1)
	_cars.append({
		"kind": 0, "prev": a, "cur": cur, "nxt": nxt,
		"t": _rng.randf(), "spd": _rng.randf_range(1.5, 2.3),
		"col": _rng.randi() % Art.CAR_COLORS, "lane": _rng.randi() % 3, "leave": false,
	})


func _spawn_bus() -> void:
	if _bus_targets.is_empty():
		return
	var cur: Vector2i = _bus_targets[_rng.randi() % _bus_targets.size()]
	var adj: Array = _valid_road_neighbors(cur, Vector2i(-999, -999), true)
	var prev: Vector2i = adj[0] if not adj.is_empty() else Vector2i(cur.x, cur.y + 1)
	var nxt: Vector2i = _next_cell_road(cur, prev, true, false)
	_cars.append({
		"kind": 1, "prev": prev, "cur": cur, "nxt": nxt,
		"t": _rng.randf(), "spd": _rng.randf_range(1.2, 1.6),
		"col": _rng.randi() % Art.BUS_COLORS, "lane": 99, "leave": false,
	})


func _spawn_tram() -> void:
	if _tram_list.is_empty():
		return
	var cur: Vector2i = _tram_list[_rng.randi() % _tram_list.size()]
	var adj: Array = _valid_track_neighbors(cur, Vector2i(-999, -999), _tram_tiles)
	var prev: Vector2i = adj[0] if not adj.is_empty() else Vector2i(cur.x - 1, cur.y)
	var nxt: Vector2i = _next_track_cell(cur, prev, _tram_tiles)
	_cars.append({
		"kind": 2, "prev": prev, "cur": cur, "nxt": nxt,
		"t": _rng.randf(), "spd": 1.35, "col": 0, "lane": 0, "leave": false,
	})


func _spawn_train() -> void:
	if _rail_list.is_empty():
		return
	var cur: Vector2i = _rail_list[_rng.randi() % _rail_list.size()]
	var adj: Array = _valid_track_neighbors(cur, Vector2i(-999, -999), _rail_tiles)
	var prev: Vector2i = adj[0] if not adj.is_empty() else Vector2i(cur.x, cur.y + 1)
	var nxt: Vector2i = _next_track_cell(cur, prev, _rail_tiles)
	_cars.append({
		"kind": 3, "prev": prev, "cur": cur, "nxt": nxt,
		"t": _rng.randf(), "spd": 1.65, "col": 0, "lane": 0, "leave": false,
	})


func _valid_road_neighbors(cur: Vector2i, exclude: Vector2i, stay_in_city: bool) -> Array:
	var out: Array = []
	for d in DIRS4:
		var n: Vector2i = cur + d
		if n == exclude:
			continue
		if GameState.conn.has(n):
			out.append(n)
		elif not stay_in_city and cur == GameData.ENTRY and n.y > cur.y:
			out.append(n)
	return out


func _valid_track_neighbors(cur: Vector2i, exclude: Vector2i, tiles: Dictionary) -> Array:
	var out: Array = []
	for d in DIRS4:
		var n: Vector2i = cur + d
		if n != exclude and tiles.has(n):
			out.append(n)
	return out


func _next_track_cell(cur: Vector2i, prev: Vector2i, tiles: Dictionary) -> Vector2i:
	var opts: Array = _valid_track_neighbors(cur, prev, tiles)
	if opts.is_empty():
		# Extremo de linea: invierte marcha en la misma via
		if tiles.has(prev):
			return prev
		var any_adj: Array = _valid_track_neighbors(cur, Vector2i(-999, -999), tiles)
		return any_adj[0] if not any_adj.is_empty() else cur
	return opts[_rng.randi() % opts.size()]


func _next_cell_road(cur: Vector2i, prev: Vector2i, is_bus: bool, allow_leave: bool) -> Vector2i:
	if GameData.is_highway(cur) and not GameState.conn.has(cur):
		return cur
	var opts: Array = _valid_road_neighbors(cur, prev, not allow_leave)
	if opts.is_empty():
		return prev
	# Los coches tienden a entrar en tramos con mayor densidad y los buses hacia zonas de paradas
	if not is_bus and opts.size() > 1:
		var busy: Array = []
		for n in opts:
			if GameState.traffic_ratio(n) > 0.45:
				busy.append(n)
		if not busy.is_empty() and _rng.randf() < 0.72:
			return busy[_rng.randi() % busy.size()]
	elif is_bus and opts.size() > 1 and not _bus_targets.is_empty():
		var stop_adj: Array = []
		for n in opts:
			if _bus_targets.has(n):
				stop_adj.append(n)
		if not stop_adj.is_empty() and _rng.randf() < 0.75:
			return stop_adj[_rng.randi() % stop_adj.size()]
	return opts[_rng.randi() % opts.size()]


func _advance(v: Dictionary, delta: float, idx: int) -> void:
	var kind: int = int(v["kind"])
	var cur: Vector2i = v["cur"]
	var nxt: Vector2i = v["nxt"]
	var spd_mult: float = 1.0
	if kind != 2 and kind != 3 and GameState.roads.has(cur):
		var ratio: float = GameState.traffic_ratio(cur)
		spd_mult = clampf(1.18 - ratio * 0.55, 0.32, 1.0)
	# Espaciado organico para no pisarse en el mismo carril y casilla
	var v_t: float = float(v["t"])
	var v_lane: int = int(v["lane"])
	for j in range(idx):
		var o: Dictionary = _cars[j]
		if int(o["kind"]) == kind and o["cur"] == cur and o["nxt"] == nxt and int(o["lane"]) == v_lane:
			var dt_t: float = float(o["t"]) - v_t
			if dt_t > 0.0 and dt_t < 0.34:
				spd_mult *= 0.25
				break

	v["t"] = v_t + delta * float(v["spd"]) * spd_mult
	while float(v["t"]) >= 1.0:
		v["t"] = float(v["t"]) - 1.0
		var new_prev: Vector2i = v["cur"]
		var new_cur: Vector2i = v["nxt"]
		v["prev"] = new_prev
		v["cur"] = new_cur
		if kind == 2 or kind == 3:
			var tiles: Dictionary = _tram_tiles if kind == 2 else _rail_tiles
			var list: Array = _tram_list if kind == 2 else _rail_list
			if not tiles.has(new_cur):
				var alt: Vector2i = list[0] if not list.is_empty() else new_cur
				v["prev"] = alt
				v["cur"] = alt
				v["nxt"] = _next_track_cell(alt, alt, tiles)
			else:
				v["nxt"] = _next_track_cell(new_cur, new_prev, tiles)
			continue

		if new_cur.y >= GameData.MAP_H or (GameData.is_highway(new_cur) and not GameState.conn.has(new_cur)) or (bool(v["leave"]) and GameData.is_highway(new_cur)):
			if bool(v["leave"]):
				if new_cur.y >= GameData.MAP_H + GameData.HIGHWAY_LEN - 1:
					_respawn_car(v)
				else:
					v["nxt"] = Vector2i(new_cur.x, new_cur.y + 1)
			else:
				v["nxt"] = Vector2i(new_cur.x, new_cur.y - 1)
		else:
			if not GameState.conn.has(new_cur):
				if kind == 1:
					_respawn_bus(v)
				else:
					_respawn_car(v)
				continue
			if kind == 0 and new_cur == GameData.ENTRY and new_prev.y <= GameData.ENTRY.y and _rng.randf() < 0.40:
				v["leave"] = true
				v["nxt"] = Vector2i(new_cur.x, new_cur.y + 1)
			else:
				v["nxt"] = _next_cell_road(new_cur, new_prev, kind == 1, false)


func _respawn_car(v: Dictionary) -> void:
	var start: Vector2i = Vector2i(GameData.ENTRY.x, GameData.MAP_H + GameData.HIGHWAY_LEN - 1)
	v["prev"] = start
	v["cur"] = Vector2i(start.x, start.y - 1)
	v["nxt"] = Vector2i(start.x, start.y - 2)
	v["t"] = 0.0
	v["leave"] = false
	v["col"] = _rng.randi() % Art.CAR_COLORS
	v["lane"] = _rng.randi() % 3


func _respawn_bus(v: Dictionary) -> void:
	if _bus_targets.is_empty():
		return
	var cur: Vector2i = _bus_targets[_rng.randi() % _bus_targets.size()]
	var adj: Array = _valid_road_neighbors(cur, Vector2i(-999, -999), true)
	var prev: Vector2i = adj[0] if not adj.is_empty() else Vector2i(cur.x, cur.y + 1)
	v["prev"] = prev
	v["cur"] = cur
	v["nxt"] = _next_cell_road(cur, prev, true, false)
	v["t"] = 0.0


func _bezier_pose(v: Dictionary) -> Dictionary:
	var prev: Vector2i = v["prev"]
	var cur: Vector2i = v["cur"]
	var nxt: Vector2i = v["nxt"]
	var d_in: Vector2 = Vector2(cur - prev)
	var d_out: Vector2 = Vector2(nxt - cur)
	if d_in.length_squared() < 0.1:
		d_in = Vector2(0, -1)
	if d_out.length_squared() < 0.1:
		d_out = d_in
	var n_in: Vector2 = Vector2(-d_in.y, d_in.x)
	var n_out: Vector2 = Vector2(-d_out.y, d_out.x)
	var off: float = 0.0
	if int(v["kind"]) != 2 and int(v["kind"]) != 3:
		var lv: int = GameState.road_level_at(cur)
		var lanes: Array = _lanes_for(lv)
		var lidx: int = mini(int(v["lane"]), lanes.size() - 1)
		off = float(lanes[lidx])

	var ctr: Vector2 = Vector2(cur) + Vector2(0.5, 0.5)
	var p0: Vector2 = ctr - d_in * 0.5 + n_in * off
	var p2: Vector2 = ctr + d_out * 0.5 + n_out * off
	var p1: Vector2
	var dot: float = d_in.dot(d_out)
	if dot > 0.5:
		p1 = (p0 + p2) * 0.5
	elif dot < -0.5:
		# Cambio de sentido suave en callejon sin salida o fin de via de tranvia
		p1 = ctr - d_in * 0.12
	else:
		# Curva tangente en esquina: evita por completo atravesar aceras o carriles contrarios
		p1 = ctr + n_in * off + n_out * off

	var t: float = clampf(float(v["t"]), 0.0, 1.0)
	var omt: float = 1.0 - t
	var pos: Vector2 = p0 * (omt * omt) + p1 * (2.0 * omt * t) + p2 * (t * t)
	var tan_v: Vector2 = (p1 - p0) * (2.0 * omt) + (p2 - p1) * (2.0 * t)
	var dir_i: Vector2i
	if absf(tan_v.x) >= absf(tan_v.y):
		dir_i = Vector2i(1 if tan_v.x >= 0.0 else -1, 0)
	else:
		dir_i = Vector2i(0, 1 if tan_v.y >= 0.0 else -1)
	return {"p": pos, "dir": Art.dir_tag(dir_i)}


func _train_car_pose(v: Dictionary) -> Dictionary:
	var t_car: float = float(v["t"]) - 0.46
	if t_car >= 0.0:
		var v_car: Dictionary = v.duplicate()
		v_car["t"] = t_car
		return _bezier_pose(v_car)
	var prev: Vector2i = v["prev"]
	var cur: Vector2i = v["cur"]
	var d_in: Vector2 = Vector2(cur - prev)
	if d_in.length_squared() < 0.1:
		d_in = Vector2(0, -1)
	var ctr: Vector2 = Vector2(cur) + Vector2(0.5, 0.5)
	var pos: Vector2 = ctr - d_in * (0.5 - t_car)
	var dir_i: Vector2i = Vector2i(1 if d_in.x > 0.0 else (-1 if d_in.x < 0.0 else 0), 1 if d_in.y > 0.0 else (-1 if d_in.y < 0.0 else 0))
	return {"p": pos, "dir": Art.dir_tag(dir_i)}


func _draw() -> void:
	if map == null or _cars.is_empty():
		return
	var view: Rect2 = map.view_rect()
	var items: Array = []
	for v in _cars:
		var kind_v: int = int(v["kind"])
		var pose: Dictionary = _bezier_pose(v)
		var p: Vector2 = pose["p"]
		var w: Vector2 = GameData.iso(p.x, p.y)
		if view.has_point(w):
			items.append({
				"p": p, "dir": String(pose["dir"]),
				"kind": kind_v, "col": int(v["col"]), "tag": "loco",
			})
		if kind_v == 3:
			var c_pose: Dictionary = _train_car_pose(v)
			var cp: Vector2 = c_pose["p"]
			var cdir: String = String(c_pose["dir"])
			if view.has_point(GameData.iso(cp.x, cp.y)) and Art.building_tex(Art.train_key("car", cdir)) != null:
				items.append({
					"p": cp, "dir": cdir,
					"kind": 3, "col": int(v["col"]), "tag": "car",
				})
	items.sort_custom(_depth_less)
	_painter_fix(items)
	for it in items:
		var p2: Vector2 = it["p"]
		var k_id: int = int(it["kind"])
		var d_s: String = String(it["dir"])
		var key: String
		if k_id == 3:
			key = Art.train_key(String(it.get("tag", "loco")), d_s)
		elif k_id == 2:
			key = Art.tram_key(d_s)
		elif k_id == 1:
			key = Art.bus_key(int(it["col"]), d_s)
		else:
			key = Art.car_key(int(it["col"]), d_s)
		if Art.building_tex(key) != null:
			Art.draw_building(self, key, GameData.iso(p2.x - 0.5, p2.y - 0.5))


func _half_ext(kind: int, dir_s: String) -> Vector2:
	var hl: float = 0.220 if kind == 3 else (0.210 if kind == 2 else (0.170 if kind == 1 else 0.092))
	var hw: float = 0.045 if kind == 3 else (0.041 if kind == 2 else (0.042 if kind == 1 else 0.039))
	return Vector2(hl, hw) if (dir_s == "px" or dir_s == "nx") else Vector2(hw, hl)


## Ajusta pares cercanos segun su huella rectangular (evita que un tranvia largo tape un bus en carril delantero).
func _painter_fix(items: Array) -> void:
	var n: int = items.size()
	for _pass in range(2):
		for i in range(n - 1):
			var a: Dictionary = items[i]
			var pa: Vector2 = a["p"]
			var ea: Vector2 = _half_ext(int(a["kind"]), String(a["dir"]))
			for j in range(i + 1, mini(n, i + 9)):
				var b: Dictionary = items[j]
				var pb: Vector2 = b["p"]
				var eb: Vector2 = _half_ext(int(b["kind"]), String(b["dir"]))
				var b_behind_x: bool = (pb.x + eb.x) <= (pa.x - ea.x) and (pb.y - eb.y) < (pa.y + ea.y)
				var b_behind_y: bool = (pb.y + eb.y) <= (pa.y - ea.y) and (pb.x - eb.x) < (pa.x + ea.x)
				if b_behind_x or b_behind_y:
					items[i] = b
					items[j] = a
					a = b
					pa = pb
					ea = eb


func _depth_less(a: Dictionary, b: Dictionary) -> bool:
	var pa: Vector2 = a["p"]
	var pb: Vector2 = b["p"]
	return pa.x + pa.y < pb.x + pb.y
