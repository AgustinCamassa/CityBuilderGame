extends "res://scripts/gs_economy.gd"
## Autoload "GameState": estado completo del juego (ultima capa de la herencia).
## Aqui viven la ciudad inicial, el ciclo de ticks y el guardado/carga.

signal ticked                      # cada medio segundo (para refrescar temporizadores)

const SAVE_PATH := "user://ciudad_viva_save.json"
const SAVE_VERSION := 4
const TICK_SECONDS := 0.5
const AUTOSAVE_SECONDS := 15.0

var started: bool = false
var offline_seconds: float = 0.0   # tiempo transcurrido desde el ultimo guardado
var _tick_acc: float = 0.0
var _save_acc: float = 0.0


func start() -> void:
	if not load_game():
		new_game()
	started = true


func _process(delta: float) -> void:
	if not started:
		return
	_tick_acc += delta
	if _tick_acc >= TICK_SECONDS:
		_tick_acc = 0.0
		var t: float = now()
		tick_production()
		tick_incidents(t)
		if ensure_market():
			state_changed.emit()
		check_milestones()
		ticked.emit()
	_save_acc += delta
	if _save_acc >= AUTOSAVE_SECONDS:
		_save_acc = 0.0
		save_game()


# --- Partida nueva ------------------------------------------------------------
func new_game() -> void:
	coins = GameData.START_COINS
	simcash = GameData.START_SIMCASH
	xp = 0
	level = 1
	warehouse = {"metal": 4, "madera": 4}
	warehouse_cap = GameData.WAREHOUSE_START
	warehouse_upgrades = 0
	specials = {"excavadora": 1, "apisonadora": 1, "hormigonera": 1, "camara": 1, "candado": 1, "viga": 1}
	buildings.clear()
	roads.clear()
	rails.clear()
	occupancy.clear()
	next_uid = 1
	variant_bags.clear()
	orders.clear()
	next_order_id = 1
	offline_seconds = 0.0
	zones.clear()
	zones[GameData.START_ZONE] = true
	roads[GameData.ENTRY] = 4
	rails[GameData.RAIL_ENTRY] = true
	tutorial_step = 0
	seen_guides.clear()
	city_name = ""
	tax_level = GameData.TAX_DEFAULT
	policies.clear()
	milestone = 0
	depot.clear()
	market_offers.clear()
	market_refresh_at = 0.0
	next_incident_at = 0.0
	pass_points = 0
	pass_premium_until = 0.0
	pass_free_claimed.clear()
	pass_prem_claimed.clear()
	daily_streak = 0
	daily_last_date = ""
	daily_total_claimed = 0
	weekly_chest_at = 0.0
	last_chest_loot.clear()
	ad_date = today_key()
	ads_watched_today = 0
	ad_boost_until = 0.0
	ad_slots_until = 0.0
	ensure_orders()
	ensure_market()
	recompute_stats()
	state_changed.emit()
	city_changed.emit()


func reset_game() -> void:
	new_game()
	save_game()
	notify("Nueva partida iniciada")


# --- Guardado y carga -------------------------------------------------------------
func to_dict() -> Dictionary:
	var road_list: Array = []
	for c in roads:
		road_list.append([c.x, c.y, int(roads[c])])
	var rail_list: Array = []
	for rc in rails:
		rail_list.append([rc.x, rc.y])
	var zone_list: Array = []
	for z in zones:
		zone_list.append([z.x, z.y])
	return {
		"version": SAVE_VERSION, "saved_at": now(),
		"coins": coins, "simcash": simcash, "xp": xp, "level": level,
		"warehouse": warehouse, "warehouse_cap": warehouse_cap,
		"warehouse_upgrades": warehouse_upgrades, "specials": specials,
		"buildings": buildings.values(), "roads": road_list, "rails": rail_list, "next_uid": next_uid,
		"variant_bags": variant_bags,
		"orders": orders, "next_order_id": next_order_id,
		"zones": zone_list, "tutorial_step": tutorial_step, "seen_guides": seen_guides.keys(), "anim_on": anim_on,
		"music_vol": music_vol, "sfx_vol": sfx_vol, "ambient_vol": ambient_vol,
		"city_name": city_name, "tax_level": tax_level, "policies": policies.keys(), "milestone": milestone,
		"depot": depot, "market_offers": market_offers, "market_refresh_at": market_refresh_at,
		"pass_points": pass_points, "pass_premium_until": pass_premium_until,
		"pass_free_claimed": pass_free_claimed, "pass_prem_claimed": pass_prem_claimed,
		"daily_streak": daily_streak, "daily_last_date": daily_last_date, "daily_total_claimed": daily_total_claimed,
		"weekly_chest_at": weekly_chest_at, "ad_date": ad_date, "ads_watched_today": ads_watched_today,
		"ad_boost_until": ad_boost_until, "ad_slots_until": ad_slots_until,
	}


func save_game() -> void:
	if not started:
		return
	var text: String = JSON.stringify(to_dict())
	var tmp_path: String = SAVE_PATH + ".tmp"
	var f: FileAccess = FileAccess.open(tmp_path, FileAccess.WRITE)
	if f == null:
		push_warning("No se pudo guardar la partida")
		return
	f.store_string(text)
	f.close()
	if DirAccess.rename_absolute(tmp_path, SAVE_PATH) != OK:
		# Plan B: escribir directamente sobre el archivo final.
		var f2: FileAccess = FileAccess.open(SAVE_PATH, FileAccess.WRITE)
		if f2 != null:
			f2.store_string(text)
			f2.close()


func load_game() -> bool:
	if not FileAccess.file_exists(SAVE_PATH):
		return false
	var f: FileAccess = FileAccess.open(SAVE_PATH, FileAccess.READ)
	if f == null:
		return false
	var parsed = JSON.parse_string(f.get_as_text())
	f.close()
	if typeof(parsed) != TYPE_DICTIONARY:
		return false
	return from_dict(parsed)


func from_dict(d: Dictionary) -> bool:
	var ver: int = int(d.get("version", 0))
	if ver != 2 and ver != 3 and ver != SAVE_VERSION:
		return false
	var tile_shift: int = 36 if ver < 4 else 0
	var zone_shift: int = 3 if ver < 4 else 0
	coins = int(d.get("coins", 0))
	simcash = int(d.get("simcash", 0))
	xp = int(d.get("xp", 0))
	level = maxi(1, int(d.get("level", 1)))
	warehouse_cap = int(d.get("warehouse_cap", GameData.WAREHOUSE_START))
	warehouse_upgrades = int(d.get("warehouse_upgrades", 0))
	next_uid = int(d.get("next_uid", 1))
	next_order_id = int(d.get("next_order_id", 1))
	offline_seconds = maxf(0.0, now() - float(d.get("saved_at", now())))

	warehouse = {}
	var w: Dictionary = d.get("warehouse", {})
	for g in w:
		if GameData.GOODS.has(g) and int(w[g]) > 0:
			warehouse[g] = int(w[g])

	specials = {}
	var sp: Dictionary = d.get("specials", {})
	for s in sp:
		if GameData.SPECIALS.has(s) and int(sp[s]) > 0:
			specials[s] = int(sp[s])

	buildings.clear()
	for raw in d.get("buildings", []):
		var b: Dictionary = raw
		if not GameData.BUILDINGS.has(b.get("type", "")):
			continue
		_normalize_building(b)
		if tile_shift > 0:
			b["x"] = int(b["x"]) + tile_shift
			b["y"] = int(b["y"]) + tile_shift
		buildings[int(b["uid"])] = b
	rebuild_occupancy()

	variant_bags.clear()
	var raw_bags: Dictionary = d.get("variant_bags", {})
	for bk in raw_bags:
		var arr: Array = []
		if typeof(raw_bags[bk]) == TYPE_ARRAY:
			for item in raw_bags[bk]:
				if typeof(item) == TYPE_ARRAY and (item as Array).size() >= 2:
					arr.append([int(item[0]), int(item[1])])
		variant_bags[String(bk)] = arr

	roads.clear()
	for r in d.get("roads", []):
		roads[Vector2i(int(r[0]) + tile_shift, int(r[1]) + tile_shift)] = clampi(int(r[2]) if r.size() > 2 else 1, 1, GameData.ROAD_LEVELS.size())
	zones.clear()
	for zr in d.get("zones", []):
		var zz := Vector2i(int(zr[0]) + zone_shift, int(zr[1]) + zone_shift)
		if GameData.is_valid_zone(zz):
			zones[zz] = true
	if zones.is_empty():
		zones[GameData.START_ZONE] = true
	rails.clear()
	if d.has("rails"):
		for rr in d.get("rails", []):
			rails[Vector2i(int(rr[0]) + tile_shift, int(rr[1]) + tile_shift)] = true
	else:
		if not occupancy.has(GameData.RAIL_ENTRY) and not roads.has(GameData.RAIL_ENTRY):
			rails[GameData.RAIL_ENTRY] = true
		for dz in [Vector2i(5, 9), Vector2i(5, 10)]:
			if zones.has(dz):
				var zr_d: Rect2i = GameData.zone_rect(dz)
				for hy in range(zr_d.position.y, zr_d.position.y + zr_d.size.y):
					var rc := Vector2i(GameData.RAIL_ENTRY.x, hy)
					if not occupancy.has(rc) and not roads.has(rc):
						rails[rc] = true
	sync_bridge_roads()
	tutorial_step = int(d.get("tutorial_step", -1))
	seen_guides.clear()
	for gid in d.get("seen_guides", []):
		var g_str: String = String(gid)
		if g_str != "":
			seen_guides[g_str] = true
	anim_on = bool(d.get("anim_on", true))
	music_vol = clampf(float(d.get("music_vol", 1.0)), 0.0, 1.0)
	sfx_vol = clampf(float(d.get("sfx_vol", 1.0)), 0.0, 1.0)
	ambient_vol = clampf(float(d.get("ambient_vol", 1.0)), 0.0, 1.0)
	city_name = String(d.get("city_name", "")).strip_edges().substr(0, CITY_NAME_MAX_LEN)
	tax_level = clampi(int(d.get("tax_level", GameData.TAX_DEFAULT)), 0, GameData.TAX_LEVELS.size() - 1)
	policies = {}
	for pid in d.get("policies", []):
		if GameData.POLICIES.has(String(pid)):
			policies[String(pid)] = true
	milestone = clampi(int(d.get("milestone", 0)), 0, GameData.MILESTONES.size())

	orders.clear()
	for raw_o in d.get("orders", []):
		var o: Dictionary = raw_o
		var items: Dictionary = {}
		for g in o.get("items", {}):
			items[g] = int(o["items"][g])
		var slot_tier: int = clampi(int(o.get("tier", order_tier_of_slot(orders.size()))), 0, GameData.ORDER_TIERS.size() - 1)
		orders.append({
			"id": int(o.get("id", -1)), "tier": slot_tier, "items": items, "coins": int(o.get("coins", 0)),
			"xp": int(o.get("xp", 0)), "diamonds": int(o.get("diamonds", 0)), "wait_until": float(o.get("wait_until", 0.0)),
		})

	depot.clear()
	for raw_s in d.get("depot", []):
		var s2: Dictionary = raw_s
		depot.append({
			"good": String(s2.get("good", "")), "qty": int(s2.get("qty", 0)),
			"price": int(s2.get("price", 0)), "sell_at": float(s2.get("sell_at", 0.0)),
			"sold": bool(s2.get("sold", false)), "buyer": String(s2.get("buyer", "")),
		})
	market_offers.clear()
	for raw_m in d.get("market_offers", []):
		var m2: Dictionary = raw_m
		market_offers.append({
			"city": String(m2.get("city", "")), "item": String(m2.get("item", "")),
			"special": bool(m2.get("special", false)), "qty": int(m2.get("qty", 1)),
			"price": int(m2.get("price", 10)), "sold": bool(m2.get("sold", false)),
		})
	market_refresh_at = float(d.get("market_refresh_at", 0.0))
	pass_points = int(d.get("pass_points", 0))
	pass_premium_until = float(d.get("pass_premium_until", 0.0))
	pass_free_claimed = {}
	for k in (d.get("pass_free_claimed", {}) as Dictionary):
		pass_free_claimed[String(k)] = bool(d["pass_free_claimed"][k])
	pass_prem_claimed = {}
	for k in (d.get("pass_prem_claimed", {}) as Dictionary):
		pass_prem_claimed[String(k)] = bool(d["pass_prem_claimed"][k])
	daily_streak = int(d.get("daily_streak", 0))
	daily_last_date = String(d.get("daily_last_date", ""))
	daily_total_claimed = int(d.get("daily_total_claimed", 0))
	weekly_chest_at = float(d.get("weekly_chest_at", 0.0))
	ad_date = String(d.get("ad_date", ""))
	ads_watched_today = int(d.get("ads_watched_today", 0))
	_sync_ad_day()
	ad_boost_until = float(d.get("ad_boost_until", 0.0))
	ad_slots_until = float(d.get("ad_slots_until", 0.0))

	rebuild_occupancy()
	ensure_orders()
	ensure_market()
	recompute_stats()
	state_changed.emit()
	city_changed.emit()
	return true


## JSON devuelve todos los numeros como float: se convierten a los tipos correctos.
func _normalize_building(b: Dictionary) -> void:
	for key in ["uid", "x", "y", "level", "extra_slots", "design", "color"]:
		if b.has(key):
			b[key] = int(b[key])
	var norm_type: String = String(b.get("type", ""))
	var norm_kind: String = String(GameData.BUILDINGS.get(norm_type, {}).get("kind", ""))
	if norm_kind == "house" and (not b.has("design") or not b.has("color")):
		var v: Vector2i = GameData.random_house_variant_for(norm_type, int(b.get("level", 1)))
		b["design"] = v.x
		b["color"] = v.y
	elif norm_kind == "office" and (not b.has("design") or not b.has("color")):
		var vo: Vector2i = GameData.random_office_variant_for(norm_type, int(b.get("level", 1)))
		b["design"] = vo.x
		b["color"] = vo.y
	for key in ["built_at", "tax_at", "queue_start", "mult", "inc_auto", "reward_at"]:
		if b.has(key):
			b[key] = float(b[key])
	var k_norm: String = String(GameData.BUILDINGS[b["type"]]["kind"])
	if (k_norm == "hall" or k_norm == "tourism_agency") and not b.has("reward_at"):
		b["reward_at"] = float(b.get("built_at", 0.0)) + GameData.DAILY_REWARD_INTERVAL
		b["reward_ready"] = bool(b.get("reward_ready", false))
	for key in ["queue", "ready"]:
		if b.has(key):
			var clean: Array = []
			for g in b[key]:
				if GameData.GOODS.has(g):
					clean.append(String(g))
			b[key] = clean
	if b.has("ends"):
		var clean_ends: Array = []
		for e in b["ends"]:
			clean_ends.append(float(e))
		b["ends"] = clean_ends
	elif b.has("queue"):
		b["ends"] = []
	b["inc"] = String(b.get("inc", ""))
