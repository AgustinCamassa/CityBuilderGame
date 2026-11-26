extends Node2D
## Capa animada sobre la ciudad: capas de informacion (estilo Cities: Skylines),
## avisos, incidentes (incendios y delitos), barras de progreso, humo,
## seleccion y "fantasma" del edificio que se esta colocando.
## Se redibuja ~20 veces por segundo (es poco contenido).

var map                      # city_map.gd
var _acc: float = 0.0


func setup(p_map) -> void:
	map = p_map
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS


func _process(delta: float) -> void:
	_acc += delta
	if _acc >= 0.05:
		_acc = 0.0
		queue_redraw()


@warning_ignore("integer_division")
func _fmt(seconds: float) -> String:
	var s: int = ceili(seconds)
	if s >= 3600:
		return "%dh %02dm" % [s / 3600, (s % 3600) / 60]
	return "%d:%02d" % [s / 60, s % 60]


func _draw() -> void:
	if map == null:
		return
	var view: Rect2 = map.view_rect()
	var t: float = float(Time.get_ticks_msec()) / 1000.0
	if map.lens != "":
		_draw_lens(map.lens, view)
	_draw_zone_labels(view, t)
	_draw_entry_label(view, t)
	_draw_hints(t)
	var order: Array = GameState.buildings.values()
	order.sort_custom(_depth_less)
	for b in order:
		_draw_indicators(b, view, t)
	if map.selected_uid != -1 and GameState.buildings.has(map.selected_uid):
		_draw_selection(GameState.buildings[map.selected_uid])
	if map.mode == GameData.Mode.PLACE:
		_draw_ghost()


# --- Capas de informacion (Cities: Skylines / SimCity BuildIt) ---------------------
func _draw_lens(lens: String, view: Rect2) -> void:
	match lens:
		"trafico":
			for c in GameState.roads:
				if c == GameData.ENTRY:
					continue
				var ctr: Vector2 = GameData.iso(c.x + 0.5, c.y + 0.5)
				if not view.has_point(ctr):
					continue
				var r: float = GameState.traffic_ratio(c)
				var col: Color = Color(0.25, 0.82, 0.42, 0.55)
				if r > 1.0:
					col = Color(0.95, 0.25, 0.22, 0.72)
				elif r > 0.65:
					col = Color(0.95, 0.72, 0.20, 0.65)
				DrawKit.fill_diamond(self, float(c.x), float(c.y), 1.0, 1.0, col)
				if r >= 0.25:
					DrawKit.text(self, ctr, "%d%%" % roundi(r * 100.0), 20, Color.WHITE)
		"policia", "bomberos", "salud":
			var sc: Color = GameData.SERVICE_COLORS[lens]
			var cov: Dictionary = GameState.svc_cover.get(lens, {})
			for c in cov:
				DrawKit.fill_diamond(self, float(c.x), float(c.y), 1.0, 1.0, DrawKit.with_alpha(sc, 0.50))
			for b in GameState.buildings.values():
				if GameState.kind_of(b) != "house" or not GameState.is_active(b):
					continue
				var has: bool = (b.get("cov", []) as Array).has(lens)
				var hcol: Color = Color(0.25, 0.88, 0.42, 0.55) if has else Color(0.95, 0.26, 0.23, 0.60)
				DrawKit.fill_diamond(self, float(b["x"]), float(b["y"]), 1.0, 1.0, hcol)
		"contaminacion":
			for c in GameState.pollution:
				var p: float = float(GameState.pollution[c])
				var a: float = clampf(p * 0.65, 0.15, 0.72)
				DrawKit.fill_diamond(self, float(c.x), float(c.y), 1.0, 1.0, Color(0.58, 0.34, 0.16, a))
			for b in GameState.buildings.values():
				if not GameState.is_active(b):
					continue
				var d: Dictionary = GameData.BUILDINGS[b["type"]]
				if d.has("pollution"):
					DrawKit.radius_outline(self, GameState.center_of(b), float(d["pollution"]["r"]), Color("d4652f"))
				elif d.has("green"):
					DrawKit.radius_outline(self, GameState.center_of(b), float(d["radius"]), Color("4cd964"))
		"ocio":
			for bs in GameState.boost_sources:
				DrawKit.radius_outline(self, bs["c"], float(bs["r"]), Color("4cd964"))
			for b in GameState.buildings.values():
				if GameState.kind_of(b) != "house" or not GameState.is_active(b):
					continue
				var boost: int = roundi(float(b.get("boost", 0.0)) * 100.0)
				var hcol2: Color = Color(0.25, 0.88, 0.42, 0.50) if boost > 0 else Color(0.6, 0.6, 0.6, 0.30)
				DrawKit.fill_diamond(self, float(b["x"]), float(b["y"]), 1.0, 1.0, hcol2)
		"transporte":
			for c in GameState.transit_cover:
				var red_c: float = float(GameState.transit_cover[c])
				var tcol: Color = Color(0.18, 0.84, 0.96, 0.60) if red_c >= 0.45 else Color(0.24, 0.62, 0.96, 0.45)
				DrawKit.fill_diamond(self, float(c.x), float(c.y), 1.0, 1.0, tcol)
			for b in GameState.buildings.values():
				if GameState.kind_of(b) == "transit" and GameState.is_active(b):
					var d2: Dictionary = GameData.BUILDINGS[b["type"]]
					var ttype: String = String(d2.get("transit_type", ""))
					if GameState.has_transit_hub(ttype, true):
						var ring_col: Color = Color("3df2ff") if ttype == "metro" else Color("3db2ff")
						DrawKit.radius_outline(self, GameState.center_of(b), float(d2.get("radius", 6.0)), ring_col)


func _draw_zone_labels(view: Rect2, _t: float) -> void:
	for zx in range(GameData.ZONES):
		for zy in range(GameData.ZONES):
			var z: Vector2i = Vector2i(zx, zy)
			if GameState.zones.has(z):
				continue
			var ctr: Vector2 = GameData.iso((zx + 0.5) * GameData.ZONE_SIZE, (zy + 0.5) * GameData.ZONE_SIZE)
			if not view.has_point(ctr):
				continue
			var adj: bool = GameState.zone_adjacent(z)
			var need: int = GameData.zone_level_req(z)
			var need_pop: int = GameData.zone_pop_req(z)
			var ready: bool = adj and GameState.level >= need and int(GameState.stats.get("pop", 0)) >= need_pop
			var col: Color = Color(0.10, 0.14, 0.12, 0.82)
			draw_rect(Rect2(ctr + Vector2(-175.0, -46.0), Vector2(350.0, 92.0)), col, true)
			draw_rect(Rect2(ctr + Vector2(-175.0, -46.0), Vector2(350.0, 92.0)), Color(1, 1, 1, 0.5), false, 3.0)
			DrawKit.text(self, ctr + Vector2(0.0, -20.0), "Zona bloqueada" if not ready else "¡Toca para ampliar!", 26, Color("ffe066") if ready else Color(1, 1, 1, 0.9))
			DrawKit.text(self, ctr + Vector2(0.0, 18.0), "Nv.%d · %d hab. · %s" % [need, need_pop, UiKit.fmt_num(GameData.zone_cost(z))], 22, Color("9be3a6") if ready else Color(1, 1, 1, 0.65))


func _draw_entry_label(view: Rect2, _t: float) -> void:
	var p: Vector2 = GameData.iso(GameData.ENTRY.x + 0.5, GameData.MAP_H + 4.0)
	if not view.has_point(p):
		return
	draw_rect(Rect2(p + Vector2(-190.0, -34.0), Vector2(380.0, 68.0)), Color(0.10, 0.30, 0.16, 0.9), true)
	draw_rect(Rect2(p + Vector2(-190.0, -34.0), Vector2(380.0, 68.0)), Color(1, 1, 1, 0.9), false, 3.0)
	DrawKit.text(self, p, "AUTOPISTA  ·  Entrada", 30, Color.WHITE)


## Casillas resaltadas por el tutorial (map.hint_cells), con un pulso.
func _draw_hints(t: float) -> void:
	var cells: Array = map.hint_cells
	if cells.is_empty():
		return
	var a: float = 0.35 + 0.30 * (0.5 + 0.5 * sin(t * 5.0))
	for c in cells:
		DrawKit.fill_diamond(self, float(c.x), float(c.y), 1.0, 1.0, Color(1.0, 0.9, 0.2, a))
		DrawKit.outline_diamond(self, float(c.x), float(c.y), 1.0, 1.0, Color(1.0, 0.95, 0.4, 0.95), 4.0)


func _depth_less(a: Dictionary, b: Dictionary) -> bool:
	return int(a["x"]) + int(a["y"]) < int(b["x"]) + int(b["y"])


func _draw_indicators(b: Dictionary, view: Rect2, t: float) -> void:
	if int(b["uid"]) == map.moving_uid:
		return
	var d: Dictionary = GameData.BUILDINGS[b["type"]]
	var s: Vector2i = GameState.building_size(b)
	var center: Vector2 = GameData.iso(float(b["x"]) + s.x * 0.5, float(b["y"]) + s.y * 0.5)
	if not view.has_point(center):
		return
	var kind: String = d["kind"]
	var h: float = float(d["height"])
	if kind == "house":
		var b_type: String = String(b["type"])
		var h_lv: int = int(b["level"])
		if b_type == "casa_turismo":
			h = float([42, 62, 84][clampi(h_lv, 1, 3) - 1])
		elif b_type == "casa_green":
			h = float([36, 52, 70][clampi(h_lv, 1, 3) - 1])
		elif b_type == "casa_clasica":
			h = float([40, 58, 76][clampi(h_lv, 1, 3) - 1])
		else:
			h = float([34, 50, 66, 104, 150][clampi(h_lv, 1, 5) - 1])
	elif kind == "office":
		var o_type: String = String(b["type"])
		var o_lv: int = int(b["level"])
		if o_type == "oficina_futurista":
			h = float([160, 265][clampi(o_lv, 1, 2) - 1])
		elif o_type == "oficina_admin":
			h = float([42, 74][clampi(o_lv, 1, 2) - 1])
		else:
			h = float([58, 110, 212][clampi(o_lv, 1, 3) - 1])
	var top: Vector2 = center + Vector2(0.0, -(h + 36.0))
	var bob: Vector2 = Vector2(0.0, sin(t * 3.0 + float(b["uid"])) * 4.0)

	if not GameState.is_built(b):
		var total: float = maxf(1.0, float(d["time"]))
		var left: float = GameState.build_time_left(b)
		DrawKit.progress_bar(self, top + Vector2(0.0, 8.0), 70.0, 1.0 - left / total, Color("f2a33a"))
		DrawKit.text(self, top + Vector2(0.0, -8.0), _fmt(left), 22, Color.WHITE)
		return
	if not bool(b.get("road_ok", false)):
		DrawKit.bubble(self, top + bob, Color("d9433b"), "!")
		return

	match kind:
		"house":
			var inc: String = String(b.get("inc", ""))
			if inc == "fuego":
				_draw_fire(center + Vector2(0.0, -h * 0.65), t)
				DrawKit.bubble(self, top + bob, Color("e84a27"), "FUEGO", 26.0)
			elif inc == "crimen":
				var siren: Color = Color("d93838") if int(t * 4.0) % 2 == 0 else Color("2b68e0")
				DrawKit.bubble(self, top + bob, siren, "ROBO", 26.0)
			elif bool(b["tax_ready"]):
				DrawKit.bubble(self, top + bob, Color("e9b824"), "$")
			if map.lens == "ocio":
				var boost: int = roundi(float(b.get("boost", 0.0)) * 100.0)
				if boost > 0:
					DrawKit.text(self, top + Vector2(0.0, -28.0), "+%d%%" % boost, 22, Color("7dff9b"))
		"office":
			if bool(b.get("tax_ready", false)):
				DrawKit.bubble(self, top + bob, Color("4fa3e3"), "$")
		"hall":
			if bool(b.get("reward_ready", false)):
				DrawKit.bubble(self, top + bob, Color("f0b828"), "$")
		"tourism_agency":
			if bool(b.get("reward_ready", false)):
				DrawKit.bubble(self, top + bob, Color("38d6f5"), "♦")
		"factory", "shop":
			var ready: Array = b["ready"]
			var queue: Array = b["queue"]
			if not ready.is_empty():
				var gcol: Color = GameData.GOODS[ready[0]]["color"]
				DrawKit.bubble(self, top + bob, gcol, str(ready.size()))
			elif not queue.is_empty():
				var gcol2: Color = GameData.GOODS[queue[0]]["color"]
				DrawKit.progress_bar(self, top + Vector2(0.0, 8.0), 64.0, GameState.head_progress(b), gcol2)
				_draw_smoke(b, t, kind == "factory")
			else:
				DrawKit.bubble(self, top + bob, Color(0.35, 0.42, 0.55, 0.85), "+", 17.0)
		"utility":
			if b["type"] == "planta_electrica":
				_draw_smoke(b, t, true)


func _draw_fire(origin: Vector2, t: float) -> void:
	for k in range(4):
		var phase: float = fposmod(t * 1.4 + float(k) * 0.25, 1.0)
		var pos: Vector2 = origin + Vector2(sin(t * 5.0 + float(k)) * 10.0, -38.0 * phase)
		var col: Color = Color(1.0, 0.35 + 0.45 * (1.0 - phase), 0.1, 0.75 * (1.0 - phase))
		draw_circle(pos, 8.0 + 8.0 * phase, col)


func _draw_smoke(b: Dictionary, t: float, active: bool) -> void:
	if not active or not GameState.anim_on:
		return
	var idx: int = 0
	var sources: Array = Art.smoke_points(b)
	if sources.is_empty():
		sources = BuildingArt.smoke_sources(b)
	for src in sources:
		for k in range(3):
			var phase: float = fposmod(t * 0.5 + float(k) / 3.0 + idx * 0.37, 1.0)
			var pos: Vector2 = src + Vector2(14.0 * phase, -46.0 * phase)
			var r: float = 7.0 + 11.0 * phase
			draw_circle(pos, r, Color(0.88, 0.88, 0.9, 0.55 * (1.0 - phase)))
		idx += 1


func _draw_radii(d: Dictionary, center_cell: Vector2) -> void:
	if d.has("radius") and not d.has("capacity"):
		var col: Color = Color("4cd964") if d.has("boost") else Color("ffe066")
		if d.has("service"):
			col = GameData.SERVICE_COLORS[d["service"]]
		elif String(d.get("kind", "")) == "transit":
			col = Color("3df2ff") if String(d.get("transit_type", "")) == "metro" else Color("3db2ff")
		DrawKit.radius_outline(self, center_cell, float(d["radius"]), col)
	if d.has("pollution"):
		DrawKit.radius_outline(self, center_cell, float(d["pollution"]["r"]), Color("d4652f"))


func _draw_selection(b: Dictionary) -> void:
	var d: Dictionary = GameData.BUILDINGS[b["type"]]
	var s: Vector2i = GameState.building_size(b)
	DrawKit.outline_diamond(self, float(b["x"]), float(b["y"]), float(s.x), float(s.y), Color("ffe066"), 5.0)
	_draw_radii(d, GameState.center_of(b))
	var uid: int = int(b["uid"])
	if d.has("range") and GameState.access.has(uid):
		var col: Color = GameData.SERVICE_COLORS.get(d.get("service", ""), Color("3db2ff"))
		var reach: Dictionary = GameState._road_reach(GameState.access[uid], int(d["range"]))
		for c in reach:
			DrawKit.fill_diamond(self, float(c.x), float(c.y), 1.0, 1.0, DrawKit.with_alpha(col, 0.40))


func _draw_ghost() -> void:
	var type: String = map.ghost_type
	if type == "":
		return
	var d: Dictionary = GameData.BUILDINGS[type]
	var lv: int = map.ghost_level
	var s: Vector2i = GameData.size_of(type, lv)
	var cell: Vector2i = map.ghost_cell
	var ok: bool = map.ghost_ok
	var tint: Color = Color(0.30, 0.90, 0.40, 0.55) if ok else Color(0.95, 0.30, 0.30, 0.55)
	for c in GameState.footprint(type, cell, lv):
		DrawKit.fill_diamond(self, float(c.x), float(c.y), 1.0, 1.0, tint)
	var kind: String = d["kind"]
	var ghost_key: String = Art.building_key({"type": type, "level": lv, "design": 1, "color": 1})
	var ghost_mod: Color = Color(0.85, 1.0, 0.85, 0.80) if ok else Color(1.0, 0.62, 0.62, 0.80)
	var drew: bool = Art.draw_building(self, ghost_key, GameData.iso(float(cell.x), float(cell.y)), ghost_mod)
	if not drew and kind != "park":
		var base: Color = d["color"]
		var h: float = float(d["height"])
		if kind == "house":
			base = GameData.HOUSE_STYLE[0]["wall"]
			h = 34.0
		DrawKit.box(self, float(cell.x) + 0.1, float(cell.y) + 0.1, float(s.x) - 0.2, float(s.y) - 0.2, h, DrawKit.with_alpha(base, 0.65))
	_draw_radii(d, Vector2(cell.x + s.x * 0.5, cell.y + s.y * 0.5))
