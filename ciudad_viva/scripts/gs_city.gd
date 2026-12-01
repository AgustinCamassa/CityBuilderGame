extends "res://scripts/gs_core.gd"
## Capa 2 del estado: zonas, colocacion, carreteras (con nivel), conexion a la autopista,
## trafico (con transporte publico), servicios por capacidad de habitantes (como la luz),
## contaminacion, ocio local (1x1 por radio) y ocio global acumulativo (2x2 por capacidad).

const TRAFFIC_REACH := 18                      # casillas de ruta hacia la autopista que carga cada edificio

var access: Dictionary = {}      # uid -> casilla de calle conectada por la que accede (cache)
var _dist: Dictionary = {}       # Vector2i -> pasos hasta la autopista (cache)
var boost_sources: Array = []    # [{c, r, b, cat, happy}] fuentes de bonus por radio (1x1 y educacion)
var transit_stops: Array = []    # [{c, r, red, type}] paradas activas con su central operativa


# --- Huellas y ocupacion ------------------------------------------------------
func building_size(b: Dictionary) -> Vector2i:
	return GameData.size_of(String(b["type"]), int(b.get("level", 1)))


func footprint(type: String, cell: Vector2i, b_level: int = 1) -> Array:
	var s: Vector2i = GameData.size_of(type, b_level)
	var out: Array = []
	for dx in range(s.x):
		for dy in range(s.y):
			out.append(Vector2i(cell.x + dx, cell.y + dy))
	return out


func rebuild_occupancy() -> void:
	occupancy.clear()
	for uid in buildings:
		var b: Dictionary = buildings[uid]
		for c in footprint(String(b["type"]), Vector2i(int(b["x"]), int(b["y"])), int(b.get("level", 1))):
			occupancy[c] = uid


func building_at(cell: Vector2i) -> int:
	return int(occupancy.get(cell, -1))


# --- Zonas --------------------------------------------------------------------
func is_biome_unlocked(b_id: String) -> bool:
	if b_id == "centro":
		return true
	for z in zones:
		if GameData.zone_biome(z) == b_id:
			return true
	return false


func unlocked_outer_biomes() -> Array:
	var out: Array = []
	for z in zones:
		var b: String = GameData.zone_biome(z)
		if b != "" and b != "centro" and not out.has(b):
			out.append(b)
	return out


func unlocked_special_biomes_count() -> int:
	var count: int = 0
	for b in unlocked_outer_biomes():
		if GameData.is_special_biome(String(b)):
			count += 1
	return count


func next_outer_island_pop_req() -> int:
	return int(GameData.OUTER_ISLAND_POP_REQS[mini(unlocked_outer_biomes().size(), GameData.OUTER_ISLAND_POP_REQS.size() - 1)])


func special_island_gem_cost() -> int:
	return int(GameData.SPECIAL_ISLAND_GEM_COSTS[mini(unlocked_special_biomes_count(), GameData.SPECIAL_ISLAND_GEM_COSTS.size() - 1)])


func is_first_zone_of_outer_island(z: Vector2i) -> bool:
	var b: String = GameData.zone_biome(z)
	return b != "" and b != "centro" and not is_biome_unlocked(b)


func is_unlocked(cell: Vector2i) -> bool:
	var z: Vector2i = GameData.zone_of(cell)
	return GameData.in_bounds(cell) and GameData.is_valid_zone(z) and zones.has(z)


func zone_adjacent(z: Vector2i) -> bool:
	if not GameData.is_valid_zone(z):
		return false
	for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
		var nz: Vector2i = z + d
		if GameData.is_valid_zone(nz) and zones.has(nz):
			return true
	for bz in GameData.cross_gap_neighbors(z):
		if zones.has(bz):
			return true
	return false


## Motivo por el que no se puede abrir la zona ("" si se puede). Con ignore_items no
## se comprueban los materiales de expansion (se pueden pagar con Simcash).
func zone_block_reason(z: Vector2i, ignore_items: bool = false) -> String:
	if z.x < 0 or z.y < 0 or z.x >= GameData.ZONES or z.y >= GameData.ZONES:
		return "Fuera del mapa"
	if not GameData.is_valid_zone(z):
		return "Margen natural no construible"
	if zones.has(z):
		return "Ya desbloqueada"
	if not zone_adjacent(z):
		return "Desbloquea antes una zona vecina"
	if is_first_zone_of_outer_island(z):
		var outer_pop: int = next_outer_island_pop_req()
		if int(stats.get("pop", 0)) < outer_pop:
			return "Requiere %d hab. para nueva isla" % outer_pop
		var b_id: String = GameData.zone_biome(z)
		if GameData.is_special_biome(b_id):
			var reqs: Array = GameData.special_biome_reqs(b_id)
			if reqs.size() >= 2:
				var r0: String = String(reqs[0])
				var r1: String = String(reqs[1])
				if not is_biome_unlocked(r0) or not is_biome_unlocked(r1):
					return "Requiere desbloquear %s y %s" % [GameData.BIOMES[r0]["name"], GameData.BIOMES[r1]["name"]]
			var gem_cost: int = special_island_gem_cost()
			if simcash < gem_cost:
				return "Requiere %d Diamantes" % gem_cost
			return ""
		if coins < GameData.zone_cost(z):
			return "Faltan monedas"
		if not ignore_items and specials_missing(GameData.zone_items(z)) > 0:
			return "Faltan materiales"
		return ""
	if level < GameData.zone_level_req(z):
		return "Requiere nivel %d" % GameData.zone_level_req(z)
	var req_pop: int = GameData.zone_pop_req(z)
	if int(stats.get("pop", 0)) < req_pop:
		return "Requiere %d hab." % req_pop
	if coins < GameData.zone_cost(z):
		return "Faltan monedas"
	if not ignore_items and specials_missing(GameData.zone_items(z)) > 0:
		return "Faltan materiales"
	return ""


func sync_bridge_roads() -> void:
	for link in GameData.BRIDGE_LINKS:
		if zones.has(link["za"]) and zones.has(link["zb"]):
			var blv: int = int(link.get("lv", 2))
			for bc in GameData.bridge_cells_of(link):
				if not roads.has(bc):
					roads[bc] = blv
	for rlink in GameData.RAIL_BRIDGE_LINKS:
		if zones.has(rlink["za"]) and zones.has(rlink["zb"]):
			for rc in GameData.rail_bridge_cells_of(rlink):
				if not rails.has(rc):
					rails[rc] = true


func _seed_zone_corridor(z: Vector2i) -> void:
	if z != Vector2i(5, 9) and z != Vector2i(5, 10):
		return
	var zr: Rect2i = GameData.zone_rect(z)
	for hy in range(zr.position.y, zr.position.y + zr.size.y):
		var hc := Vector2i(GameData.ENTRY.x, hy)
		if not roads.has(hc) and building_at(hc) == -1 and not rails.has(hc):
			roads[hc] = 4
		var rc := Vector2i(GameData.RAIL_ENTRY.x, hy)
		if not rails.has(rc) and building_at(rc) == -1 and not roads.has(rc):
			rails[rc] = true


func unlock_zone(z: Vector2i, use_simcash: bool = false) -> bool:
	var first_outer: bool = is_first_zone_of_outer_island(z)
	var b_id: String = GameData.zone_biome(z)
	var why: String = zone_block_reason(z, true)
	if why != "":
		notify(why)
		return false
	if first_outer and GameData.is_special_biome(b_id):
		var gem_cost: int = special_island_gem_cost()
		if not spend(0, gem_cost):
			notify("Requiere %d Diamantes" % gem_cost)
			return false
		zones[z] = true
		_seed_zone_corridor(z)
		sync_bridge_roads()
		add_xp(150)
		recompute_stats()
		city_changed.emit()
		state_changed.emit()
		notify("¡Isla especial %s desbloqueada!" % String(GameData.BIOMES[b_id]["name"]))
		return true
	if not pay_specials(GameData.zone_items(z), use_simcash):
		return false
	spend(GameData.zone_cost(z))
	zones[z] = true
	_seed_zone_corridor(z)
	sync_bridge_roads()
	add_xp(25 * GameData.zone_dist(z))
	recompute_stats()
	city_changed.emit()
	state_changed.emit()
	if first_outer:
		notify("¡Nueva isla %s desbloqueada!" % String(GameData.BIOMES[b_id]["name"]))
	else:
		notify("¡Nueva zona desbloqueada!")
	return true


func is_cell_free(cell: Vector2i, ignore_uid: int = -1) -> bool:
	if not is_unlocked(cell):
		return false
	if GameData.is_protected_road(cell) or GameData.is_protected_rail(cell):
		return false
	if roads.has(cell) or rails.has(cell):
		return false
	var u: int = building_at(cell)
	return u == -1 or u == ignore_uid


func can_place_reason(type: String, cell: Vector2i, ignore_uid: int = -1, b_level: int = 1) -> String:
	var d: Dictionary = GameData.BUILDINGS[type]
	var sz: Vector2i = GameData.size_of(type, b_level)
	var req_biome: String = String(d.get("biome", ""))
	if bool(d.get("coastal_east", false)) and cell.x + sz.x != GameData.MAP_W:
		return "El puerto debe colocarse pegado al océano en la costa este de la Playa."
	for c in footprint(type, cell, b_level):
		if not is_cell_free(c, ignore_uid):
			return "Espacio ocupado o bloqueado"
		if req_biome != "" and GameData.zone_biome(GameData.zone_of(c)) != req_biome:
			return "Solo se puede construir en %s" % String(GameData.BIOMES[req_biome]["name"])
	return ""


func can_place(type: String, cell: Vector2i, ignore_uid: int = -1, b_level: int = 1) -> bool:
	return can_place_reason(type, cell, ignore_uid, b_level) == ""


func can_grow_building(uid: int, new_level: int) -> bool:
	if not buildings.has(uid):
		return false
	var b: Dictionary = buildings[uid]
	return can_place(String(b["type"]), Vector2i(int(b["x"]), int(b["y"])), uid, new_level)


func buildings_of_type(type: String) -> Array:
	var out: Array = []
	for b in buildings.values():
		if String(b["type"]) == type:
			out.append(b)
	return out


func has_transit_hub(ttype: String, require_active: bool = false) -> bool:
	for b in buildings.values():
		var d: Dictionary = GameData.BUILDINGS[b["type"]]
		if String(d["kind"]) == "transit_hub" and String(d.get("transit_type", "")) == ttype:
			if not require_active or is_active(b):
				return true
	return false


## Motivo por el que no se puede construir otro edificio de 'type' ("" si se puede).
## Para industrias y comercios: permite 1 edificio al nivel requerido; el 2.o requiere
## tener desbloqueada la mitad del mapa (>= 13 zonas) y el primero en Nivel 3.
## Para edificios unicos (Ayuntamiento / Agencia de Turismo): maximo 1.
## Para paradas de bus o metro: requiere haber colocado su central correspondiente.
func build_block_reason(type: String) -> String:
	var d: Dictionary = GameData.BUILDINGS[type]
	if level < int(d["level"]):
		return "Requiere nivel %d" % int(d["level"])
	if d.has("biome") and not is_biome_unlocked(String(d["biome"])):
		return "Desbloquea %s" % String(GameData.BIOMES[String(d["biome"])]["name"])
	if bool(d.get("unique", false)) and buildings_of_type(type).size() >= 1:
		return "Máximo 1 en la ciudad"
	var kind: String = String(d["kind"])
	if kind == "house":
		var uwhy: String = house_utility_block_reason(type)
		if uwhy != "":
			return uwhy
	if kind == "transit":
		var ttype: String = String(d.get("transit_type", ""))
		if ttype == "bus" and not has_transit_hub("bus"):
			return "Requiere Central de autobuses"
		if ttype == "metro" and not has_transit_hub("metro"):
			return "Requiere Estación central de metro"
		if ttype == "tren" and not has_transit_hub("tren"):
			return "Requiere Estación central de tren"
	if kind == "factory" or kind == "shop":
		var list: Array = buildings_of_type(type)
		if list.size() >= 2:
			return "Máximo 2 edificios de este tipo"
		if list.size() == 1:
			if zones.size() < GameData.HALF_MAP_ZONES:
				return "2.º edificio: desbloquea %d/%d zonas del mapa" % [zones.size(), GameData.HALF_MAP_ZONES]
			if int(list[0].get("level", 1)) < 3:
				return "2.º edificio: mejora el primero al nivel 3"
	return ""


# --- Estado de construccion ---------------------------------------------------
func is_built(b: Dictionary) -> bool:
	return now() >= float(b["built_at"])


func build_time_left(b: Dictionary) -> float:
	return maxf(0.0, float(b["built_at"]) - now())


func kind_of(b: Dictionary) -> String:
	return GameData.BUILDINGS[b["type"]]["kind"]


## Un edificio funciona si esta terminado y conectado a la autopista por carretera.
func is_active(b: Dictionary) -> bool:
	return is_built(b) and bool(b.get("road_ok", false))


func tax_interval() -> float:
	return 15.0 if tutorial_step != -1 else GameData.TAX_INTERVAL


# --- Crear, mover y demoler ---------------------------------------------------
func draw_next_variant(type: String, lv: int) -> Vector2i:
	var k: String = "%s_%d" % [type, lv]
	var all_v: Array = GameData.all_variants_for(type, lv)
	if all_v.is_empty():
		return Vector2i(1, 1)
	if not variant_bags.has(k) or (variant_bags[k] as Array).is_empty():
		var first_time: bool = not variant_bags.has(k)
		var used: Dictionary = {}
		if first_time:
			for b in buildings.values():
				if String(b.get("type", "")) == type and int(b.get("level", 1)) == lv:
					used[Vector2i(int(b.get("design", 0)), int(b.get("color", 0)))] = true
		var pool: Array = []
		for v in all_v:
			if not first_time or not used.has(v):
				pool.append([v.x, v.y])
		if pool.is_empty():
			for v in all_v:
				pool.append([v.x, v.y])
		variant_bags[k] = pool
	var bag: Array = variant_bags[k]
	var idx: int = randi() % bag.size()
	var pair: Array = bag[idx]
	bag.remove_at(idx)
	return Vector2i(int(pair[0]), int(pair[1]))


func new_building_dict(type: String, cell: Vector2i, built_at: float) -> Dictionary:
	var uid: int = next_uid
	next_uid += 1
	var b: Dictionary = {
		"uid": uid, "type": type, "x": cell.x, "y": cell.y, "level": 1,
		"built_at": built_at, "road_ok": false, "mult": 1.0,
	}
	var kind: String = GameData.BUILDINGS[type]["kind"]
	if kind == "house":
		var v: Vector2i = draw_next_variant(type, 1)
		b["design"] = v.x
		b["color"] = v.y
		b["tax_at"] = built_at + tax_interval()
		b["tax_ready"] = false
		b["inc"] = ""
		b["inc_auto"] = 0.0
	elif kind == "office":
		var vo: Vector2i = draw_next_variant(type, 1)
		b["design"] = vo.x
		b["color"] = vo.y
		b["tax_at"] = built_at + tax_interval()
		b["tax_ready"] = false
	elif kind == "factory" or kind == "shop":
		b["queue"] = []
		b["queue_start"] = 0.0
		b["ends"] = []
		b["ready"] = []
		b["extra_slots"] = 0
	elif kind == "hall" or kind == "tourism_agency":
		b["reward_at"] = built_at + GameData.DAILY_REWARD_INTERVAL
		b["reward_ready"] = false
	return b


func _play_audio(method_name: String, arg = null) -> void:
	if not is_inside_tree():
		return
	var am: Node = get_node_or_null("/root/AudioManager")
	if am != null and am.has_method(method_name):
		if arg == null:
			am.call(method_name)
		else:
			am.call(method_name, arg)


## Coloca un edificio. gratis=true lo coloca sin coste y terminado.
func place_building(type: String, cell: Vector2i, gratis: bool = false) -> int:
	var d: Dictionary = GameData.BUILDINGS[type]
	var place_why: String = can_place_reason(type, cell)
	if place_why != "":
		if not gratis:
			notify(place_why)
		return -1
	var cost: int = int(d["cost"])
	var built_at: float = now()
	if not gratis:
		var why: String = build_block_reason(type)
		if why != "":
			notify(why)
			return -1
		if not spend(cost):
			notify("No tienes suficientes monedas")
			return -1
		if tutorial_step != -1:
			built_at += GameData.TUTORIAL_BUILD_TIME
		else:
			built_at += float(d["time"])
	var b: Dictionary = new_building_dict(type, cell, built_at)
	var uid: int = int(b["uid"])
	buildings[uid] = b
	for c in footprint(type, cell, 1):
		occupancy[c] = uid
	recompute_stats()
	if not gratis:
		add_xp(maxi(5, int(cost / 20.0)))
	city_changed.emit()
	state_changed.emit()
	_play_audio("play_build")
	return uid


func can_move(uid: int) -> bool:
	return buildings.has(uid)


func move_building(uid: int, cell: Vector2i) -> bool:
	if not buildings.has(uid):
		return false
	var b: Dictionary = buildings[uid]
	if not can_place(String(b["type"]), cell, uid, int(b.get("level", 1))):
		return false
	b["x"] = cell.x
	b["y"] = cell.y
	rebuild_occupancy()
	recompute_stats()
	city_changed.emit()
	return true


func can_demolish(uid: int) -> bool:
	return buildings.has(uid) and GameData.BUILDINGS[buildings[uid]["type"]]["kind"] != "hall"


func demolish_building(uid: int) -> void:
	if not can_demolish(uid):
		return
	var b: Dictionary = buildings[uid]
	var refund: int = int(float(GameData.BUILDINGS[b["type"]]["cost"]) * GameData.DEMOLISH_REFUND)
	buildings.erase(uid)
	rebuild_occupancy()
	recompute_stats()
	add_coins(refund)
	city_changed.emit()
	notify("Edificio demolido (+%d)" % refund)
	_play_audio("play_demolish", false)


# --- Carreteras y vias ferreas ------------------------------------------------
func is_road(cell: Vector2i) -> bool:
	return roads.has(cell) or (GameData.is_highway(cell) and not is_unlocked(cell))


func road_level_at(cell: Vector2i) -> int:
	if GameData.is_highway(cell) and not is_unlocked(cell):
		return 3
	return int(roads.get(cell, 0))


func road_cap(cell: Vector2i) -> float:
	if GameData.is_protected_road(cell) or (GameData.is_highway(cell) and not is_unlocked(cell)):
		return float(GameData.HIGHWAY_CAP)
	return float(GameData.road_level_data(road_level_at(cell))["cap"])


func _can_lay_network_on(cell: Vector2i) -> bool:
	if not is_unlocked(cell):
		return false
	if GameData.is_bridge_cell(cell) or GameData.is_rail_bridge_cell(cell):
		return false
	if GameData.is_protected_road(cell) or GameData.is_protected_rail(cell):
		return false
	return building_at(cell) == -1


func is_rail_crossing(cell: Vector2i) -> bool:
	return is_road(cell) and has_rail_at(cell)


func place_road(cell: Vector2i) -> bool:
	if roads.has(cell) or not _can_lay_network_on(cell):
		return false
	if not spend(GameData.ROAD_COST):
		notify("No tienes suficientes monedas")
		return false
	roads[cell] = 1
	recompute_stats()
	city_changed.emit()
	_play_audio("play_road_build")
	return true


func remove_road(cell: Vector2i) -> bool:
	if not roads.has(cell) or GameData.is_protected_road(cell):
		return false
	var refund: int = int(GameData.ROAD_COST * GameData.DEMOLISH_REFUND)
	roads.erase(cell)
	recompute_stats()
	add_coins(refund)
	city_changed.emit()
	_play_audio("play_demolish", true)
	return true


## Mejora una calle al siguiente nivel (mas carriles). Devuelve "" si salio bien o el motivo.
func upgrade_road(cell: Vector2i, quiet: bool = false) -> String:
	if not roads.has(cell) or GameData.is_protected_road(cell):
		return "x"
	var lv: int = int(roads[cell])
	if lv >= GameData.ROAD_LEVELS.size():
		return "Ya es de nivel máximo"
	var nxt: Dictionary = GameData.road_level_data(lv + 1)
	if level < int(nxt["level"]):
		return "%s: requiere nivel %d" % [nxt["name"], int(nxt["level"])]
	var cost: int = int(nxt["cost"]) - int(GameData.road_level_data(lv)["cost"])
	if not spend(cost):
		return "No tienes suficientes monedas"
	roads[cell] = lv + 1
	recompute_stats()
	city_changed.emit()
	if not quiet:
		notify("%s construida" % nxt["name"])
	_play_audio("play_road_build")
	return ""


func can_place_rail(cell: Vector2i) -> bool:
	if rails.has(cell):
		return false
	return _can_lay_network_on(cell)


func place_rail(cell: Vector2i) -> bool:
	if not can_place_rail(cell):
		return false
	if not spend(GameData.RAIL_COST):
		notify("No tienes suficientes monedas")
		return false
	rails[cell] = true
	recompute_stats()
	city_changed.emit()
	_play_audio("play_road_build")
	return true


func remove_rail(cell: Vector2i) -> bool:
	if not rails.has(cell) or GameData.is_protected_rail(cell):
		return false
	var refund: int = int(GameData.RAIL_COST * GameData.DEMOLISH_REFUND)
	rails.erase(cell)
	recompute_stats()
	add_coins(refund)
	city_changed.emit()
	_play_audio("play_demolish", true)
	return true


# --- Conexion y trafico ---------------------------------------------------------
func _neighbors(c: Vector2i) -> Array:
	return [Vector2i(c.x, c.y - 1), Vector2i(c.x + 1, c.y), Vector2i(c.x, c.y + 1), Vector2i(c.x - 1, c.y)]


func _building_perimeter(b: Dictionary) -> Array[Vector2i]:
	var s: Vector2i = building_size(b)
	var x0: int = int(b["x"])
	var y0: int = int(b["y"])
	var out: Array[Vector2i] = []
	for dx in range(-1, s.x + 1):
		for dy in range(-1, s.y + 1):
			var inside_x: bool = dx >= 0 and dx < s.x
			var inside_y: bool = dy >= 0 and dy < s.y
			if inside_x == inside_y:
				continue
			out.append(Vector2i(x0 + dx, y0 + dy))
	return out


func _recompute_connectivity() -> void:
	conn.clear()
	_dist.clear()
	rail_conn.clear()
	sync_bridge_roads()

	# 1. Red ferroviaria conectada a la entrada del Desierto.
	var rail_seed: Vector2i = GameData.RAIL_ENTRY
	if zones.has(Vector2i(5, 10)):
		rail_seed = Vector2i(GameData.RAIL_ENTRY.x, 131)
	elif zones.has(Vector2i(5, 9)):
		rail_seed = Vector2i(GameData.RAIL_ENTRY.x, 119)
	var r_queue: Array = []
	if rails.has(rail_seed):
		rail_conn[rail_seed] = true
		r_queue.append(rail_seed)
	var r_head: int = 0
	while r_head < r_queue.size():
		var rc: Vector2i = r_queue[r_head]
		r_head += 1
		for n in _neighbors(rc):
			if rails.has(n) and not rail_conn.has(n):
				rail_conn[n] = true
				r_queue.append(n)

	# 2. Carreteras conectadas al Desierto (autopista o estaciones de tren conectadas a rail_conn).
	var road_seed: Vector2i = GameData.ENTRY
	if zones.has(Vector2i(5, 10)):
		road_seed = Vector2i(GameData.ENTRY.x, 131)
	elif zones.has(Vector2i(5, 9)):
		road_seed = Vector2i(GameData.ENTRY.x, 119)
	var queue: Array = []
	if roads.has(road_seed):
		conn[road_seed] = road_seed
		_dist[road_seed] = 0
		queue.append(road_seed)

	for b in buildings.values():
		if not is_built(b):
			continue
		var d: Dictionary = GameData.BUILDINGS[b["type"]]
		var k: String = String(d["kind"])
		if (k == "transit_hub" or k == "transit") and String(d.get("transit_type", "")) == "tren":
			var perim: Array[Vector2i] = _building_perimeter(b)
			var rail_ok: bool = false
			for pc in perim:
				if rail_conn.has(pc):
					rail_ok = true
					break
			if rail_ok:
				for pc in perim:
					if roads.has(pc) and not conn.has(pc):
						conn[pc] = pc
						_dist[pc] = 0
						queue.append(pc)

	var head: int = 0
	while head < queue.size():
		var c: Vector2i = queue[head]
		head += 1
		for n in _neighbors(c):
			if roads.has(n) and not conn.has(n):
				conn[n] = c
				_dist[n] = int(_dist[c]) + 1
				queue.append(n)


func _access_cell(b: Dictionary) -> Vector2i:
	var best: Vector2i = Vector2i(-1, -1)
	var best_d: int = 1 << 30
	for c in _building_perimeter(b):
		if _dist.has(c) and int(_dist[c]) < best_d:
			best_d = int(_dist[c])
			best = c
	return best


func traffic_load_of(b: Dictionary) -> float:
	var kind: String = kind_of(b)
	var base: float = 0.0
	if kind == "house":
		base = float(GameData.house_type_data(String(b["type"]), int(b["level"]))["load"])
	elif kind == "office":
		base = float(GameData.office_type_data(String(b["type"]), int(b["level"]))["load"])
	else:
		base = float(GameData.KIND_LOAD.get(kind, 0))
	if kind == "house":
		base *= 1.0 - float(b.get("transit_red", 0.0))
	return base


func traffic_ratio(cell: Vector2i) -> float:
	var cap: float = road_cap(cell)
	return float(traffic.get(cell, 0.0)) / cap if cap > 0.0 else 0.0


func _compute_traffic() -> void:
	traffic.clear()
	for uid in buildings:
		var b: Dictionary = buildings[uid]
		if not is_active(b):
			continue
		var load_n: float = traffic_load_of(b)
		if load_n <= 0.0:
			continue
		var c: Vector2i = access[uid]
		var steps: int = 0
		while steps < TRAFFIC_REACH and conn.has(c):
			traffic[c] = float(traffic.get(c, 0.0)) + load_n
			if conn[c] == c:
				break
			c = conn[c]
			steps += 1
	for uid in buildings:
		var b2: Dictionary = buildings[uid]
		var worst: float = 0.0
		if is_active(b2):
			var c2: Vector2i = access[uid]
			var st: int = 0
			while st < TRAFFIC_REACH and conn.has(c2):
				worst = maxf(worst, traffic_ratio(c2))
				if conn[c2] == c2:
					break
				c2 = conn[c2]
				st += 1
		b2["cong"] = worst


## Casillas alcanzables por carretera desde la casilla 'start' en como mucho 'steps' pasos.
func _road_reach(start: Vector2i, steps: int) -> Dictionary:
	var seen: Dictionary = {start: 0}
	var queue: Array = [start]
	var head: int = 0
	while head < queue.size():
		var c: Vector2i = queue[head]
		head += 1
		var d: int = int(seen[c])
		if d >= steps:
			continue
		for n in _neighbors(c):
			if conn.has(n) and not seen.has(n):
				seen[n] = d + 1
				queue.append(n)
	return seen


# --- Contaminacion -----------------------------------------------------------------
func _compute_pollution(sources: Array, greens: Array) -> void:
	pollution.clear()
	var pf: float = 0.7 if has_policy("barrios_verdes") else 1.0
	for s in sources:
		var c: Vector2 = s["c"]
		var r: float = float(s["r"])
		for x in range(floori(c.x - r), ceili(c.x + r)):
			for y in range(floori(c.y - r), ceili(c.y + r)):
				var cell: Vector2i = Vector2i(x, y)
				if not GameData.in_bounds(cell):
					continue
				var d: float = Vector2(x + 0.5, y + 0.5).distance_to(c)
				if d >= r:
					continue
				pollution[cell] = float(pollution.get(cell, 0.0)) + float(s["s"]) * (1.0 - d / r) * pf
	var gf: float = 1.25 if has_policy("barrios_verdes") else 1.0
	for g in greens:
		var gc: Vector2 = g["c"]
		var gr: float = float(g["r"])
		for x in range(floori(gc.x - gr), ceili(gc.x + gr)):
			for y in range(floori(gc.y - gr), ceili(gc.y + gr)):
				var cell2: Vector2i = Vector2i(x, y)
				if not pollution.has(cell2):
					continue
				var d2: float = Vector2(x + 0.5, y + 0.5).distance_to(gc)
				if d2 >= gr:
					continue
				pollution[cell2] = float(pollution[cell2]) - float(g["g"]) * gf * (1.0 - 0.5 * d2 / gr)
	for cell3 in pollution.keys():
		if float(pollution[cell3]) < 0.02:
			pollution.erase(cell3)


func pollution_at(cell: Vector2i) -> float:
	return float(pollution.get(cell, 0.0))


func building_pollution(b: Dictionary) -> float:
	var worst: float = 0.0
	for c in footprint(String(b["type"]), Vector2i(int(b["x"]), int(b["y"])), int(b.get("level", 1))):
		worst = maxf(worst, pollution_at(c))
	return worst


# --- Estadisticas de la ciudad ------------------------------------------------
func center_of(b: Dictionary) -> Vector2:
	var s: Vector2i = building_size(b)
	return Vector2(float(b["x"]) + s.x * 0.5, float(b["y"]) + s.y * 0.5)


## Habitantes de una vivienda segun su tipo y nivel (unicamente viviendas construidas).
func house_pop(b: Dictionary) -> int:
	var d: Dictionary = GameData.house_type_data(String(b["type"]), int(b["level"]))
	return int(d["pop"])


## Consumo equivalente de utilidades de un tipo de vivienda en el nivel 'lv'.
func house_util_pop_for_type(type: String, lv: int = 1) -> int:
	var d: Dictionary = GameData.house_type_data(type, lv)
	return maxi(1, roundi(float(d["pop"]) * float(d.get("util_mult", 1.0))))


## Consumo equivalente de utilidades de una vivienda (turismo x2, green x0.5, normal/clasica x1).
func house_util_pop(b: Dictionary) -> int:
	return house_util_pop_for_type(String(b["type"]), int(b["level"]))


func utility_demand(u: String, pop: int) -> int:
	var f: float = 1.0
	if u == "agua" and has_policy("ahorro_agua"):
		f = 0.75
	elif u == "residuos" and has_policy("reciclaje"):
		f = 0.7
	return roundi(float(pop) * f)


func utility_active(u: String) -> bool:
	return level >= GameData.utility_unlock_level(u)


func utility_ok(u: String) -> bool:
	var info: Dictionary = (stats.get("util", {}) as Dictionary).get(u, {})
	return bool(info.get("ok", true))


## Devuelve "" si las utilidades basicas cubren el margen de una nueva vivienda Nv.1.
func house_utility_block_reason(type: String) -> String:
	var base_u: int = house_util_pop_for_type(type, 1)
	var util_map: Dictionary = stats.get("util", {})
	for u in ["energia", "agua", "alcantarillado", "residuos"]:
		if u != "energia" and u != "agua" and not utility_active(u):
			continue
		var info: Dictionary = util_map.get(u, {})
		var supply: int = int(info.get("supply", 0))
		var demand: int = int(info.get("demand", 0))
		if info.is_empty():
			if u == "energia":
				supply = int(stats.get("power_supply", 0))
				demand = int(stats.get("power_demand", 0))
			elif u == "agua":
				supply = int(stats.get("water_supply", 0))
				demand = int(stats.get("water_demand", 0))
		var extra: int = utility_demand(u, base_u)
		if supply < demand + extra:
			var uname: String = String(GameData.UTILITIES.get(u, {}).get("name", u))
			return "Necesitas más %s (+%d de margen para esta vivienda)" % [uname, extra]
	return ""


## true si la capacidad total instalada del servicio 'sid' cubre a la poblacion actual.
func service_ok(sid: String) -> bool:
	var cap: int = int((stats.get("svc_cap", {}) as Dictionary).get(sid, 0))
	var pop: int = int(stats.get("pop", 0))
	return cap > 0 and cap >= pop


## Recalcula conexion, transporte, trafico, contaminacion, ocio local (1x1 por radio),
## ocio global acumulativo (2x2 por capacidad de habitantes), servicios por capacidad
## de habitantes (como la luz) y el multiplicador de impuestos de cada casa.
func recompute_stats() -> void:
	_recompute_connectivity()
	access.clear()
	for uid in buildings:
		var b: Dictionary = buildings[uid]
		var a: Vector2i = _access_cell(b)
		b["road_ok"] = a.x >= 0
		if a.x >= 0:
			access[uid] = a

	var supply: Dictionary = {}
	for u in GameData.UTILITIES:
		supply[u] = 0
	var svc_cap: Dictionary = {"policia": 0, "bomberos": 0, "salud": 0}
	var sources: Array = []
	var greens: Array = []
	boost_sources = []
	transit_stops = []
	transit_cover = {}
	var leisure_cap: int = 0
	var leisure_boost_raw: float = 0.0
	var tourism_leisure: int = 0
	var tourism_houses: int = 0
	var special_island_tourism: int = unlocked_special_biomes_count() * 8
	var admin_supply: int = 0
	var tech_supply: int = 0
	var tech_demand: int = 0
	var svc_admin_supply: int = 0
	var svc_admin_demand: int = 0
	var offices_count: int = 0
	var hub_bus: bool = has_transit_hub("bus", true)
	var hub_metro: bool = has_transit_hub("metro", true)
	var hub_tren: bool = has_transit_hub("tren", true)
	var transit_boost: float = 1.5 if has_policy("transporte_gratis") else 1.0
	var industry_poll: float = 1.5 if has_policy("fomento_industrial") else 1.0
	var park_f: float = 1.25 if has_policy("barrios_verdes") else 1.0
	var transit_raw: Array = []

	for uid in buildings:
		var b: Dictionary = buildings[uid]
		if not is_active(b):
			continue
		var t: String = String(b["type"])
		var d: Dictionary = GameData.BUILDINGS[t]
		var kind: String = d["kind"]
		var ctr: Vector2 = center_of(b)
		var b_biome: String = GameData.zone_biome(GameData.zone_of(Vector2i(int(b["x"]), int(b["y"]))))
		if kind != "house" and GameData.is_special_biome(b_biome):
			special_island_tourism += 5
		if d.has("tourism"):
			tourism_leisure += int(d["tourism"])
		if d.has("tech_req"):
			tech_demand += int(d["tech_req"])
		if d.has("svc_admin_req"):
			svc_admin_demand += int(d["svc_admin_req"])
		if kind == "house":
			var hd: Dictionary = GameData.house_type_data(t, int(b["level"]))
			tourism_houses += int(hd.get("tourism", 0))
		if kind == "office":
			var od: Dictionary = GameData.office_type_data(t, int(b["level"]))
			admin_supply += int(od.get("admin", 0))
			tech_supply += int(od.get("tech", 0))
			svc_admin_supply += int(od.get("svc_admin", 0))
			offices_count += 1
		if d.has("pollution"):
			var pd: Dictionary = d["pollution"]
			var strength: float = float(pd["s"]) * (industry_poll if kind == "factory" else 1.0)
			sources.append({"c": ctr, "r": float(pd["r"]), "s": strength})
		if d.has("green"):
			var gr_r: float = float(d.get("radius", 4)) + 0.5
			greens.append({"c": ctr, "r": gr_r, "g": float(d["green"])})
		if d.has("boost"):
			var bf: float = park_f if d["cat"] == "parques" else 1.0
			if GameData.is_global_leisure(t):
				# Ocio 2x2 / 3x3: acumulativo global con capacidad maxima de habitantes (como la luz).
				leisure_cap += int(d["capacity"])
				leisure_boost_raw += float(d["boost"]) * bf
			else:
				# Ocio 1x1 y educacion: efecto local en radio alrededor.
				boost_sources.append({
					"c": ctr, "r": float(d["radius"]), "b": float(d["boost"]) * bf,
					"cat": String(d["cat"]), "happy": float(d.get("happy_bonus", 0.0)),
				})
		match kind:
			"utility":
				supply[d["utility"]] = int(supply[d["utility"]]) + int(d["capacity"])
			"service":
				var sid: String = d["service"]
				svc_cap[sid] = int(svc_cap.get(sid, 0)) + int(d["capacity"])
			"transit":
				var ttype: String = String(d.get("transit_type", ""))
				var hub_ok: bool = (ttype == "bus" and hub_bus) or (ttype == "metro" and hub_metro) or (ttype == "tren" and hub_tren)
				if hub_ok:
					transit_raw.append({
						"c": ctr, "r": float(d.get("radius", 6.0)),
						"red": minf(0.8, float(d["transit"]) * transit_boost), "type": ttype,
					})

	# Eficiencia segun oficinas especializadas:
	# - Oficinas Administrativas gobiernan Salud, Bomberos y Policia.
	# - Oficinas Futuristas (Telecomunicaciones) gobiernan Ocio, Educacion, Transporte y Turismo.
	var svc_admin_factor: float = 1.0 if svc_admin_demand <= 0 else clampf(float(svc_admin_supply) / float(svc_admin_demand), 0.25, 1.0)
	var tech_factor: float = 1.0 if tech_demand <= 0 else clampf(float(tech_supply) / float(tech_demand), 0.25, 1.0)

	if svc_admin_factor < 1.0:
		for sid in svc_cap:
			if int(svc_cap[sid]) > 0:
				svc_cap[sid] = maxi(1, roundi(float(svc_cap[sid]) * svc_admin_factor))
	if tech_factor < 1.0:
		if leisure_cap > 0:
			leisure_cap = maxi(1, roundi(float(leisure_cap) * tech_factor))
		leisure_boost_raw *= tech_factor
		for bs in boost_sources:
			bs["b"] = float(bs["b"]) * tech_factor
			bs["happy"] = float(bs["happy"]) * tech_factor
	var tourism_pts: int = roundi(float(tourism_leisure) * tech_factor) + tourism_houses + special_island_tourism

	for tr in transit_raw:
		var red: float = float(tr["red"]) * tech_factor
		var tr_r: float = float(tr["r"])
		var ctr_t: Vector2 = tr["c"]
		transit_stops.append({"c": ctr_t, "r": tr_r, "red": red, "type": tr["type"]})
		for tx in range(floori(ctr_t.x - tr_r), ceili(ctr_t.x + tr_r)):
			for ty in range(floori(ctr_t.y - tr_r), ceili(ctr_t.y + tr_r)):
				var cell_t: Vector2i = Vector2i(tx, ty)
				if not GameData.in_bounds(cell_t):
					continue
				if Vector2(tx + 0.5, ty + 0.5).distance_to(ctr_t) <= tr_r:
					transit_cover[cell_t] = maxf(float(transit_cover.get(cell_t, 0.0)), red)

	# Cobertura de transporte sobre casas por radio (no acumulable: metro 50% prevalece sobre bus 20%).
	for uid in buildings:
		var bt: Dictionary = buildings[uid]
		if kind_of(bt) != "house" or not is_active(bt):
			bt["transit_red"] = 0.0
			continue
		var hc: Vector2 = center_of(bt)
		var best_red: float = 0.0
		for ts in transit_stops:
			if hc.distance_to(ts["c"]) <= float(ts["r"]):
				best_red = maxf(best_red, float(ts["red"]))
		bt["transit_red"] = best_red

	_compute_traffic()
	_compute_pollution(sources, greens)

	# Paso 1: poblacion pura de viviendas (unicamente acorde con sus tamanos) + bonus local de ocio/educacion.
	var pop: int = 0
	var util_pop: int = 0
	for uid in buildings:
		var b: Dictionary = buildings[uid]
		if kind_of(b) != "house":
			continue
		var c: Vector2 = center_of(b)
		var local_b: float = 0.0
		var edu_h: float = 0.0
		for bs in boost_sources:
			if c.distance_to(bs["c"]) <= float(bs["r"]):
				local_b += float(bs["b"])
				edu_h += float(bs.get("happy", 0.0))
		b["local_boost"] = local_b
		b["edu_happy"] = edu_h
		if is_active(b):
			pop += house_pop(b)
			util_pop += house_util_pop(b)

	# Ocio global (2x2/3x3): cubre hasta 'leisure_cap' habitantes y sube felicidad/impuestos.
	var leisure_ratio: float = 1.0
	if leisure_cap <= 0:
		leisure_ratio = 0.0
	elif pop > leisure_cap:
		leisure_ratio = float(leisure_cap) / float(pop)
	var global_boost: float = leisure_boost_raw * leisure_ratio

	# Paso 2: aplicar bonus de ocio/educacion (felicidad e impuestos) sin inflar poblacion.
	for uid in buildings:
		var b: Dictionary = buildings[uid]
		if kind_of(b) != "house":
			continue
		var total_boost: float = minf(GameData.BOOST_CAP, float(b.get("local_boost", 0.0)) + global_boost)
		b["boost"] = total_boost
		b["global_boost"] = global_boost
		b["poll"] = building_pollution(b)

	# Suministros: energia, agua, alcantarillado y residuos (turismo x2, green x0.5).
	var util: Dictionary = {}
	for u in GameData.UTILITIES:
		var dem: int = utility_demand(u, util_pop)
		var act: bool = utility_active(u)
		util[u] = {"supply": int(supply[u]), "demand": dem, "active": act, "ok": int(supply[u]) >= dem or not act}

	# Servicios (policia, bomberos, salud): funcionan como la luz (capacidad global frente a poblacion total).
	var demand: Dictionary = {}
	var quality: Dictionary = {}
	var covered_all: Array = []
	svc_cover.clear()
	for sid in GameData.SERVICE_NAMES:
		var cap_s: int = int(svc_cap.get(sid, 0))
		demand[sid] = pop
		if cap_s <= 0:
			quality[sid] = 0.0
		elif pop <= cap_s:
			quality[sid] = 1.0
			covered_all.append(sid)
		else:
			quality[sid] = float(cap_s) / float(pop)
		if cap_s > 0:
			svc_cover[sid] = conn.duplicate()

	var qsum_all: float = 0.0
	for sid in quality:
		qsum_all += float(quality[sid])

	var happy_f: float = float(tax_data()["happy"])
	var mult_sum: float = 0.0
	var houses: int = 0
	var congested: int = 0
	var polluted: int = 0
	for uid in buildings:
		var b: Dictionary = buildings[uid]
		var k: String = kind_of(b)
		if k != "house" and k != "office":
			continue
		if not is_active(b):
			b["mult"] = 0.0
			b["cov"] = []
			continue
		var boost_h: float = float(b.get("boost", 0.0))
		var edu_happy: float = minf(0.24, float(b.get("edu_happy", 0.0)))
		var m: float = 0.70 + 0.10 * qsum_all + 0.12 * minf(1.2, boost_h * 1.5) + edu_happy
		m *= happy_f
		for u in GameData.UTILITIES:
			if not bool(util[u]["ok"]):
				m *= float(GameData.UTILITIES[u]["penalty"])
		var poll: float = building_pollution(b) if k == "office" else float(b.get("poll", 0.0))
		b["poll"] = poll
		if poll > GameData.POLLUTION_SAFE:
			m *= 1.0 - minf(0.45, (poll - GameData.POLLUTION_SAFE) * 0.5)
			if k == "house":
				polluted += 1
		var cong: float = float(b.get("cong", 0.0))
		if cong > 1.0:
			m *= maxf(0.4, 1.0 / cong)
			if k == "house":
				congested += 1
		b["mult"] = m
		b["cov"] = covered_all.duplicate()
		if k == "house":
			mult_sum += m * (0.5 if String(b.get("inc", "")) != "" else 1.0)
			houses += 1

	var happiness: int = 100
	if houses > 0:
		happiness = clampi(roundi(mult_sum / float(houses) / 1.1 * 100.0), 0, 100)
	var worst_ratio: float = 0.0
	for tc in traffic:
		if tc != GameData.ENTRY:
			worst_ratio = maxf(worst_ratio, traffic_ratio(tc))
	stats = {
		"pop": pop, "util_pop": util_pop, "houses": houses, "util": util,
		"admin": admin_supply, "offices": offices_count,
		"tech_supply": tech_supply, "tech_demand": tech_demand,
		"tech_ok": tech_supply >= tech_demand, "tech_factor": tech_factor,
		"svc_admin_supply": svc_admin_supply, "svc_admin_demand": svc_admin_demand,
		"svc_admin_ok": svc_admin_supply >= svc_admin_demand, "svc_admin_factor": svc_admin_factor,
		"power_supply": int(supply["energia"]), "power_demand": int(util["energia"]["demand"]), "power_ok": bool(util["energia"]["ok"]),
		"water_supply": int(supply["agua"]), "water_demand": int(util["agua"]["demand"]), "water_ok": bool(util["agua"]["ok"]),
		"happiness": happiness, "svc_quality": quality, "svc_cap": svc_cap, "svc_demand": demand,
		"leisure_cap": leisure_cap, "leisure_demand": pop, "leisure_ok": leisure_cap >= pop,
		"leisure_boost": global_boost, "leisure_raw": leisure_boost_raw,
		"tourism": tourism_pts, "tourism_level": GameData.tourism_level(tourism_pts),
		"special_island_tourism": special_island_tourism,
		"hub_bus": hub_bus, "hub_metro": hub_metro, "hub_tren": hub_tren,
		"congested": congested, "worst_traffic": worst_ratio, "polluted": polluted,
	}


## Recompensa actual (monedas o diamantes) para Ayuntamiento o Agencia de Turismo.
func special_reward_amount(b: Dictionary) -> int:
	var k: String = kind_of(b)
	if k == "hall":
		return GameData.hall_happy_coins(int(stats.get("pop", 0)), int(stats.get("happiness", 0)))
	if k == "tourism_agency":
		return GameData.tourism_diamonds(int(stats.get("tourism", 0)))
	return 0


## Recolecta la recompensa diaria (cada 24h) de Ayuntamiento (monedas) o Agencia de Turismo (diamantes).
func collect_special_reward(uid: int) -> bool:
	if not buildings.has(uid):
		return false
	var b: Dictionary = buildings[uid]
	if not is_active(b) or not bool(b.get("reward_ready", false)):
		return false
	var k: String = kind_of(b)
	var amt: int = special_reward_amount(b)
	if amt <= 0:
		if k == "hall":
			notify("Necesitas habitantes y felicidad (>0%) para cobrar en el Ayuntamiento")
		else:
			notify("Construye edificios de ocio para generar puntos de turismo primero")
		return false
	b["reward_ready"] = false
	b["reward_at"] = now() + GameData.DAILY_REWARD_INTERVAL
	if k == "hall":
		add_coins(amt)
		notify("Colecta especial del Ayuntamiento (%d%% felicidad): +%d monedas" % [int(stats.get("happiness", 0)), amt])
	elif k == "tourism_agency":
		add_simcash(amt)
		notify("Agencia de Turismo (Nivel %d · %d pts): +%d Diamantes" % [
			int(stats.get("tourism_level", 0)), int(stats.get("tourism", 0)), amt,
		])
	city_changed.emit()
	return true


# --- Casas y oficinas: impuestos y mejoras -----------------------------------------
func tax_amount(b: Dictionary) -> int:
	var t_name: String = String(b["type"])
	var k: String = kind_of(b)
	var d: Dictionary = GameData.office_type_data(t_name, int(b["level"])) if k == "office" else GameData.house_type_data(t_name, int(b["level"]))
	var t: float = float(d["tax"]) * float(d.get("tax_mult", 1.0)) * float(b.get("mult", 1.0)) * (1.0 + float(b.get("boost", 0.0)))
	t *= float(tax_data()["tax"])
	return maxi(1, roundi(t))


func has_incident(b: Dictionary) -> bool:
	return String(b.get("inc", "")) != ""


## Recoge los impuestos de TODAS las viviendas y oficinas listas del mapa.
func collect_all_taxes() -> int:
	var total: int = 0
	var count: int = 0
	var t: float = now() + tax_interval()
	for uid in buildings:
		var b: Dictionary = buildings[uid]
		var k: String = kind_of(b)
		if (k != "house" and k != "office") or not is_active(b) or not bool(b.get("tax_ready", false)) or has_incident(b):
			continue
		total += tax_amount(b)
		b["tax_ready"] = false
		b["tax_at"] = t
		count += 1
	if count > 0:
		var upkeep: int = roundi(float(total) * policy_cost())
		var net: int = maxi(1, total - upkeep)
		add_coins(net)
		add_xp(maxi(1, int(total / 15.0)))
		city_changed.emit()
		if upkeep > 0:
			notify("Impuestos de %d viviendas: +%d (políticas: -%d)" % [count, net, upkeep])
		else:
			notify("Impuestos de %d viviendas: +%d monedas" % [count, net])
		tax_collected.emit(count)
		roll_special(GameData.DROP_TAX, "Cobro de impuestos")
	return count


## Requisitos para mejorar la vivienda: lista de {"text", "ok"}.
func house_requirements(b: Dictionary) -> Array:
	var out: Array = []
	var t_name: String = String(b["type"])
	var lv: int = int(b["level"])
	if lv >= GameData.house_max_level(t_name):
		return out
	var nxt: int = lv + 1
	var req: Dictionary = GameData.house_type_data(t_name, lv)["req"]
	var req_plv: int = GameData.house_player_level(t_name, nxt)
	out.append({"text": "Nivel de jugador %d" % req_plv, "ok": level >= req_plv})
	if bool(req.get("util", false)):
		out.append({"text": "Energía y agua suficientes", "ok": utility_ok("energia") and utility_ok("agua")})
	if bool(req.get("util2", false)):
		var util: Dictionary = stats.get("util", {})
		var s_ok: bool = int(util.get("alcantarillado", {}).get("supply", 0)) >= int(util.get("alcantarillado", {}).get("demand", 0))
		var w_ok: bool = int(util.get("residuos", {}).get("supply", 0)) >= int(util.get("residuos", {}).get("demand", 0))
		out.append({"text": "Alcantarillado y recogida de residuos", "ok": s_ok and w_ok})
	var pop: int = int(stats.get("pop", 0))
	var scaps: Dictionary = stats.get("svc_cap", {})
	for sid in req.get("svc", []):
		var cap_s: int = int(scaps.get(sid, 0))
		var ok_s: bool = cap_s > 0 and cap_s >= pop
		out.append({"text": "%s suficiente (%d / %d hab.)" % [GameData.SERVICE_NAMES[sid], cap_s, pop], "ok": ok_s})
	var rl: int = int(req.get("road", 1))
	if rl > 1:
		var cur: int = road_level_at(access[int(b["uid"])]) if access.has(int(b["uid"])) else 0
		out.append({"text": "Calle de acceso: %s" % GameData.road_level_data(rl)["name"], "ok": cur >= rl})
	if bool(req.get("clean", false)):
		out.append({"text": "Aire limpio (sin contaminación cerca)", "ok": float(b.get("poll", 0.0)) <= GameData.POLLUTION_SAFE})
	if req.has("boost"):
		var need_b: float = float(req["boost"])
		out.append({"text": "Ocio o educación (+%d%% felicidad)" % roundi(need_b * 100.0), "ok": float(b.get("boost", 0.0)) >= need_b - 0.001})
	if has_incident(b):
		out.append({"text": "Sin incidentes activos", "ok": false})
	return out


func house_upgrade_need(b: Dictionary) -> Dictionary:
	return GameData.house_type_data(String(b["type"]), int(b["level"])).get("upgrade", {})


func can_upgrade_house(b: Dictionary) -> bool:
	return int(b["level"]) < GameData.house_max_level(String(b["type"]))


func upgrade_house(uid: int) -> bool:
	if not buildings.has(uid):
		return false
	var b: Dictionary = buildings[uid]
	if kind_of(b) != "house" or not can_upgrade_house(b) or not is_active(b):
		return false
	for r in house_requirements(b):
		if not bool(r["ok"]):
			notify("Falta: %s" % r["text"])
			return false
	var need: Dictionary = house_upgrade_need(b)
	if not has_goods(need):
		notify("Faltan bienes para mejorar la vivienda")
		return false
	consume_goods(need)
	var next_lv: int = int(b["level"]) + 1
	var t_name: String = String(b["type"])
	var v: Vector2i = draw_next_variant(t_name, next_lv)
	b["level"] = next_lv
	b["design"] = v.x
	b["color"] = v.y
	recompute_stats()
	add_xp(20 * int(b["level"]))
	add_pass_points(int(GameData.PASS_POINTS["house"]))
	city_changed.emit()
	notify("¡%s mejorada al nivel %d!" % [GameData.BUILDINGS[t_name]["name"], int(b["level"])])
	house_upgraded.emit(int(b["level"]))
	_play_audio("play_build")
	return true


# --- Oficinas: capacidad administrativa / telecom / servicios y mejoras ----------------
func can_upgrade_office(b: Dictionary) -> bool:
	return int(b["level"]) < GameData.office_max_level(String(b["type"]))


func office_upgrade_need(b: Dictionary) -> Dictionary:
	return GameData.office_type_data(String(b["type"]), int(b["level"])).get("upgrade", {})


func office_requirements(b: Dictionary) -> Array:
	var out: Array = []
	var t_name: String = String(b["type"])
	var lv: int = int(b["level"])
	if lv >= GameData.office_max_level(t_name):
		return out
	var nxt: int = lv + 1
	var req: Dictionary = GameData.office_type_data(t_name, lv)["req"]
	var req_plv: int = GameData.office_player_level(t_name, nxt)
	out.append({"text": "Nivel de jugador %d" % req_plv, "ok": level >= req_plv})
	if bool(req.get("util", false)):
		out.append({"text": "Energía y agua suficientes", "ok": utility_ok("energia") and utility_ok("agua")})
	if bool(req.get("util2", false)):
		var util: Dictionary = stats.get("util", {})
		var s_ok: bool = int(util.get("alcantarillado", {}).get("supply", 0)) >= int(util.get("alcantarillado", {}).get("demand", 0))
		var w_ok: bool = int(util.get("residuos", {}).get("supply", 0)) >= int(util.get("residuos", {}).get("demand", 0))
		out.append({"text": "Alcantarillado y recogida de residuos", "ok": s_ok and w_ok})
	var pop: int = int(stats.get("pop", 0))
	var scaps: Dictionary = stats.get("svc_cap", {})
	for sid in req.get("svc", []):
		var cap_s: int = int(scaps.get(sid, 0))
		var ok_s: bool = cap_s > 0 and cap_s >= pop
		out.append({"text": "%s suficiente (%d / %d hab.)" % [GameData.SERVICE_NAMES[sid], cap_s, pop], "ok": ok_s})
	var rl: int = int(req.get("road", 1))
	if rl > 1:
		var cur: int = road_level_at(access[int(b["uid"])]) if access.has(int(b["uid"])) else 0
		out.append({"text": "Calle de acceso: %s" % GameData.road_level_data(rl)["name"], "ok": cur >= rl})
	if bool(req.get("clean", false)):
		out.append({"text": "Aire limpio (sin contaminación cerca)", "ok": float(b.get("poll", 0.0)) <= GameData.POLLUTION_SAFE})
	return out


func upgrade_office(uid: int) -> bool:
	if not buildings.has(uid):
		return false
	var b: Dictionary = buildings[uid]
	if kind_of(b) != "office" or not can_upgrade_office(b) or not is_active(b):
		return false
	for r in office_requirements(b):
		if not bool(r["ok"]):
			notify("Falta: %s" % r["text"])
			return false
	var need: Dictionary = office_upgrade_need(b)
	if not has_goods(need):
		notify("Faltan bienes para mejorar la oficina")
		return false
	consume_goods(need)
	var next_lv: int = int(b["level"]) + 1
	var t_name: String = String(b["type"])
	var vo: Vector2i = draw_next_variant(t_name, next_lv)
	b["level"] = next_lv
	b["design"] = vo.x
	b["color"] = vo.y
	recompute_stats()
	var od: Dictionary = GameData.office_type_data(t_name, int(b["level"]))
	var stat_msg: String = ""
	if od.has("tech"):
		stat_msg = "+%d pts Telecom." % int(od["tech"])
	elif od.has("svc_admin"):
		stat_msg = "+%d pts Admin. Serv." % int(od["svc_admin"])
	else:
		stat_msg = "+%d pts Admin." % int(od.get("admin", 0))
	add_xp(35 * int(b["level"]))
	add_pass_points(int(GameData.PASS_POINTS["office"]))
	city_changed.emit()
	notify("¡%s mejorada al nivel %d! (%s)" % [GameData.BUILDINGS[t_name]["name"], int(b["level"]), stat_msg])
	_play_audio("play_build")
	return true
