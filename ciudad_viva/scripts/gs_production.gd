extends "res://scripts/gs_city.gd"
## Capa 3 del estado: produccion en fabricas (en paralelo, estilo SimCity BuildIt)
## y en tiendas (en cola secuencial), pedidos y aceleraciones.


# --- Ranuras y cola de produccion ----------------------------------------------
func slots_of(b: Dictionary) -> int:
	var lv_idx: int = clampi(int(b.get("level", 1)), 1, GameData.PROD_BASE_SLOTS.size()) - 1
	var base: int = int(GameData.PROD_BASE_SLOTS[lv_idx])
	var extra: int = mini(int(b.get("extra_slots", 0)), max_extra_slots_of(b))
	var bonus: int = (GameData.AD_TEMP_SLOTS if has_temp_slots_boost() else 0) + (GameData.PASS_SUB_EXTRA_SLOTS if has_premium_pass() else 0)
	return base + extra + bonus


func max_extra_slots_of(b: Dictionary) -> int:
	var lv_idx: int = clampi(int(b.get("level", 1)), 1, GameData.PROD_MAX_EXTRA_SLOTS.size()) - 1
	return int(GameData.PROD_MAX_EXTRA_SLOTS[lv_idx])


func slots_used(b: Dictionary) -> int:
	return (b["queue"] as Array).size() + (b["ready"] as Array).size()


func production_goods(b: Dictionary) -> Array:
	return GameData.BUILDINGS[b["type"]].get("goods", [])


## En SimCity BuildIt las fabricas producen todas sus ranuras a la vez, mientras
## que las tiendas fabrican los productos de uno en uno.
func is_parallel(b: Dictionary) -> bool:
	return kind_of(b) == "factory"


func prod_duration(b: Dictionary, good_id: String) -> float:
	var base: float = float(GameData.GOODS[good_id]["time"])
	var lv_idx: int = clampi(int(b.get("level", 1)), 1, GameData.PROD_SPEED_MULT.size()) - 1
	base *= float(GameData.PROD_SPEED_MULT[lv_idx])
	if kind_of(b) == "factory" and has_policy("fomento_industrial"):
		base *= 0.75
	if has_prod_speed_boost():
		base *= GameData.AD_PROD_SPEED_MULT
	if has_premium_pass():
		base *= GameData.PASS_SUB_SPEED_MULT
	return base


## Todos los edificios activos de este mismo tipo, ordenados del mayor nivel (mas rapido) al menor.
func same_type_buildings(type: String) -> Array:
	var out: Array = []
	for b in buildings.values():
		if String(b["type"]) == type and is_active(b):
			out.append(b)
	out.sort_custom(func(a: Dictionary, c: Dictionary) -> bool:
		var la: int = int(a.get("level", 1))
		var lc: int = int(c.get("level", 1))
		if la != lc:
			return la > lc
		return int(a["uid"]) < int(c["uid"])
	)
	return out


func combined_slots_of(type: String) -> int:
	var total: int = 0
	for b in same_type_buildings(type):
		total += slots_of(b)
	return total


func combined_slots_used(type: String) -> int:
	var total: int = 0
	for b in same_type_buildings(type):
		total += slots_used(b)
	return total


func combined_ready_count(type: String) -> int:
	var total: int = 0
	for b in same_type_buildings(type):
		total += (b["ready"] as Array).size()
	return total


## Encola un producto en el edificio de mayor nivel (mas rapido) de este tipo que tenga ranura libre.
func queue_good_group(type: String, good_id: String) -> bool:
	var list: Array = same_type_buildings(type)
	if list.is_empty():
		return false
	for b in list:
		if slots_used(b) < slots_of(b):
			return queue_good(int(b["uid"]), good_id)
	notify("No quedan ranuras libres")
	return false


func collect_ready_group(type: String) -> int:
	var moved: int = 0
	for b in same_type_buildings(type):
		moved += collect_ready(int(b["uid"]), true)
	return moved


func can_upgrade_prod(b: Dictionary) -> bool:
	return not GameData.prod_upgrade_data(String(b["type"]), int(b.get("level", 1))).is_empty()


## Mejora una fabrica o comercio al siguiente nivel (crece 2x2 -> 3x3 -> 4x4, mas velocidad y ranuras).
## Exige nivel, Capacidad Administrativa, espacio libre alrededor, monedas y bienes.
func upgrade_prod_building(uid: int) -> bool:
	if not buildings.has(uid):
		return false
	var b: Dictionary = buildings[uid]
	if not is_active(b) or not can_upgrade_prod(b):
		return false
	var next_lv: int = int(b.get("level", 1)) + 1
	var up: Dictionary = GameData.prod_upgrade_data(String(b["type"]), int(b.get("level", 1)))
	var req_plv: int = int(up.get("level", 1))
	if level < req_plv:
		notify("Requiere nivel de jugador %d" % req_plv)
		return false
	var req_admin: int = int(up["admin"])
	var have_admin: int = int(stats.get("admin", 0))
	if have_admin < req_admin:
		notify("Necesitas %d pts de Capacidad Administrativa (tienes %d). Construye o mejora Oficinas." % [req_admin, have_admin])
		return false
	if not can_grow_building(uid, next_lv):
		var ns: Vector2i = GameData.size_of(String(b["type"]), next_lv)
		notify("No hay espacio libre para ampliar a %dx%d: despeja alrededor o mueve el edificio." % [ns.x, ns.y])
		return false
	var cost: int = int(up["coins"])
	if coins < cost:
		notify("No tienes suficientes monedas")
		return false
	var need: Dictionary = up["goods"]
	if not has_goods(need):
		notify("Faltan bienes en el almacén para mejorar el edificio")
		return false
	spend(cost)
	consume_goods(need)
	b["level"] = next_lv
	rebuild_occupancy()
	recompute_stats()
	add_xp(50 * next_lv)
	add_pass_points(int(GameData.PASS_POINTS["prod_upgrade"]))
	city_changed.emit()
	state_changed.emit()
	var bname: String = String(GameData.BUILDINGS[b["type"]]["name"])
	var ns2: Vector2i = GameData.size_of(String(b["type"]), next_lv)
	notify("¡%s mejorada al nivel %d (%dx%d)!" % [bname, next_lv, ns2.x, ns2.y])
	return true


func _ensure_ends(b: Dictionary) -> Array:
	if not b.has("ends") or typeof(b["ends"]) != TYPE_ARRAY:
		b["ends"] = []
	var q: Array = b["queue"]
	var ends: Array = b["ends"]
	var t: float = now()
	while ends.size() < q.size():
		var g: String = q[ends.size()]
		ends.append(t + prod_duration(b, g))
	while ends.size() > q.size():
		ends.pop_back()
	return ends


## Segundos que faltan para terminar la ranura 'qi' de la cola (0 = primera).
func slot_time_left(b: Dictionary, qi: int) -> float:
	var q: Array = b["queue"]
	if qi < 0 or qi >= q.size():
		return 0.0
	if is_parallel(b):
		var ends: Array = _ensure_ends(b)
		return maxf(0.0, float(ends[qi]) - now())
	if qi == 0:
		var dur: float = prod_duration(b, q[0])
		return maxf(0.0, dur - (now() - float(b["queue_start"])))
	return prod_duration(b, q[qi])


func slot_progress(b: Dictionary, qi: int) -> float:
	var q: Array = b["queue"]
	if qi < 0 or qi >= q.size():
		return 0.0
	var dur: float = maxf(1.0, prod_duration(b, q[qi]))
	return clampf(1.0 - slot_time_left(b, qi) / dur, 0.0, 1.0)


## Segundos que faltan para el proximo producto que termine en el edificio.
func head_time_left(b: Dictionary) -> float:
	var q: Array = b["queue"]
	if q.is_empty():
		return 0.0
	if is_parallel(b):
		var best: float = slot_time_left(b, 0)
		for i in range(1, q.size()):
			best = minf(best, slot_time_left(b, i))
		return best
	return slot_time_left(b, 0)


func head_progress(b: Dictionary) -> float:
	var q: Array = b["queue"]
	if q.is_empty():
		return 0.0
	if is_parallel(b):
		var best: float = 0.0
		for i in range(q.size()):
			best = maxf(best, slot_progress(b, i))
		return best
	return slot_progress(b, 0)


func queue_good(uid: int, good_id: String) -> bool:
	if not buildings.has(uid):
		return false
	var b: Dictionary = buildings[uid]
	if not is_built(b):
		return false
	if not bool(b.get("road_ok", false)):
		notify("Conecta el edificio a una carretera")
		return false
	if not production_goods(b).has(good_id):
		return false
	if slots_used(b) >= slots_of(b):
		notify("No quedan ranuras libres")
		return false
	var need: Dictionary = GameData.GOODS[good_id]["need"]
	if not has_goods(need):
		notify("Faltan ingredientes en el almacén")
		return false
	consume_goods(need)
	var q: Array = b["queue"]
	var t: float = now()
	if is_parallel(b):
		var ends: Array = _ensure_ends(b)
		q.append(good_id)
		ends.append(t + prod_duration(b, good_id))
	else:
		if q.is_empty():
			b["queue_start"] = t
		q.append(good_id)
	city_changed.emit()
	return true


## Avanza la produccion de un edificio hasta el instante 't' (tambien sirve para
## el progreso offline). Devuelve true si termino algun producto.
func advance_queue(b: Dictionary, t: float) -> bool:
	var q: Array = b["queue"]
	if q.is_empty():
		return false
	var done_any: bool = false
	if is_parallel(b):
		var ends: Array = _ensure_ends(b)
		var i: int = 0
		while i < q.size():
			if t >= float(ends[i]):
				b["ready"].append(q[i])
				q.remove_at(i)
				ends.remove_at(i)
				done_any = true
			else:
				i += 1
		return done_any
	while not q.is_empty():
		var dur: float = prod_duration(b, q[0])
		var start: float = float(b["queue_start"])
		if t - start < dur:
			break
		b["queue_start"] = start + dur
		b["ready"].append(q[0])
		q.remove_at(0)
		done_any = true
	return done_any


func collect_ready(uid: int, announce: bool = true) -> int:
	if not buildings.has(uid):
		return 0
	var b: Dictionary = buildings[uid]
	if not is_active(b):
		return 0
	var ready: Array = b["ready"]
	var moved: int = 0
	while not ready.is_empty():
		var g: String = ready[0]
		if not add_good(g, 1):
			if announce:
				notify("Almacén lleno: amplíalo o vende bienes")
			break
		ready.remove_at(0)
		add_xp(int(GameData.GOODS[g]["xp"]))
		roll_special(GameData.DROP_GOOD, "Recoger producción")
		moved += 1
	if moved > 0:
		add_pass_points(moved * int(GameData.PASS_POINTS["good"]))
		city_changed.emit()
	return moved


func collect_one_ready(uid: int, ready_index: int) -> bool:
	if not buildings.has(uid):
		return false
	var b: Dictionary = buildings[uid]
	if not is_active(b) or not b.has("ready"):
		return false
	var ready: Array = b["ready"]
	if ready_index < 0 or ready_index >= ready.size():
		return false
	if goods_free() < 1:
		notify("Almacén lleno: vende, entrega pedidos o amplía el almacén")
		return false
	var g: String = String(ready[ready_index])
	if not add_good(g, 1):
		notify("Almacén lleno: vende, entrega pedidos o amplía el almacén")
		return false
	ready.remove_at(ready_index)
	add_xp(int(GameData.GOODS[g]["xp"]))
	add_pass_points(int(GameData.PASS_POINTS["collect"]))
	state_changed.emit()
	city_changed.emit()
	notify("Recogido: %s" % GameData.GOODS[g]["name"])
	roll_special(GameData.DROP_COLLECT, "Recoger producción")
	return true


func buy_extra_slot(uid: int) -> bool:
	if not buildings.has(uid):
		return false
	var b: Dictionary = buildings[uid]
	var extra: int = int(b.get("extra_slots", 0))
	if extra >= max_extra_slots_of(b):
		return false
	if not spend(0, extra_slot_cost(b)):
		notify("No tienes suficientes Diamantes")
		return false
	b["extra_slots"] = extra + 1
	state_changed.emit()
	return true


func extra_slot_cost(b: Dictionary) -> int:
	return GameData.SLOT_COST_SIMCASH * (int(b.get("extra_slots", 0)) + 1)


# --- Aceleraciones (Simcash o anuncio recompensado) ------------------------------
func speedup_cost(seconds_left: float) -> int:
	return maxi(1, ceili(seconds_left / 60.0))


## Reduce el tiempo restante de construccion o de produccion en 'seconds'.
func skip_time(uid: int, seconds: float) -> void:
	if not buildings.has(uid):
		return
	var b: Dictionary = buildings[uid]
	if not is_built(b):
		b["built_at"] = float(b["built_at"]) - seconds
	elif b.has("queue") and not (b["queue"] as Array).is_empty():
		if is_parallel(b):
			var ends: Array = _ensure_ends(b)
			for i in range(ends.size()):
				ends[i] = float(ends[i]) - seconds
		else:
			b["queue_start"] = float(b["queue_start"]) - seconds
		advance_queue(b, now())
	elif kind_of(b) == "hall" or kind_of(b) == "tourism_agency":
		b["reward_at"] = float(b.get("reward_at", 0.0)) - seconds
		if now() >= float(b["reward_at"]) and bool(b.get("road_ok", false)):
			b["reward_ready"] = true
	tick_production()
	state_changed.emit()
	city_changed.emit()


func finish_with_simcash(uid: int) -> bool:
	if not buildings.has(uid):
		return false
	var b: Dictionary = buildings[uid]
	var left: float = build_time_left(b)
	if left <= 0.0 and b.has("queue"):
		if is_parallel(b):
			var q: Array = b["queue"]
			for i in range(q.size()):
				left = maxf(left, slot_time_left(b, i))
		else:
			left = head_time_left(b)
	if left <= 0.0:
		return false
	if not spend(0, speedup_cost(left)):
		notify("No tienes suficientes Diamantes")
		return false
	skip_time(uid, left + 1.0)
	return true


# --- Pedidos ----------------------------------------------------------------------
func has_built_building(btype: String) -> bool:
	if btype == "":
		return true
	for b in buildings.values():
		if String(b.get("type", "")) == btype and is_built(b):
			return true
	return false


func is_order_tier_unlocked(tier: int) -> bool:
	if tier < 0 or tier >= GameData.ORDER_TIERS.size():
		return false
	return has_built_building(String(GameData.ORDER_TIERS[tier]["building"]))


func order_tier_of_slot(index: int) -> int:
	@warning_ignore("integer_division")
	return clampi(index / GameData.ORDER_SLOTS, 0, GameData.ORDER_TIERS.size() - 1)


func _empty_order_slot(wait: float, tier: int = 0) -> Dictionary:
	return {"id": -1, "tier": tier, "items": {}, "coins": 0, "xp": 0, "diamonds": 0, "wait_until": now() + wait}


func _order_good_pool(tier: int) -> Array:
	var avail: Array = GameData.goods_available(level)
	if avail.is_empty():
		return ["metal"]
	if tier <= 0:
		avail.shuffle()
		return avail
	avail.sort_custom(func(a: String, b: String) -> bool:
		var ga: Dictionary = GameData.GOODS[a]
		var gb: Dictionary = GameData.GOODS[b]
		var sa: int = int(ga["price"])
		var sb: int = int(gb["price"])
		if not (ga["need"] as Dictionary).is_empty():
			sa += 40 * tier
		if not (gb["need"] as Dictionary).is_empty():
			sb += 40 * tier
		var pa: String = GameData.producer_of(a)
		var pb: String = GameData.producer_of(b)
		if pa != "" and GameData.BUILDINGS[pa].has("biome"):
			sa += 35 * tier
		if pb != "" and GameData.BUILDINGS[pb].has("biome"):
			sb += 35 * tier
		if bool(ga.get("rare", false)):
			sa += 80 * tier
		if bool(gb.get("rare", false)):
			sb += 80 * tier
		return sa > sb
	)
	var keep_frac: float = 0.75 if tier == 1 else (0.60 if tier == 2 else 0.50)
	var keep: int = mini(avail.size(), maxi(mini(6, avail.size()), roundi(float(avail.size()) * keep_frac)))
	var pool: Array = avail.slice(0, keep)
	pool.shuffle()
	return pool


func generate_order(tier: int = 0) -> Dictionary:
	var t_idx: int = clampi(tier, 0, GameData.ORDER_TIERS.size() - 1)
	var tinfo: Dictionary = GameData.ORDER_TIERS[t_idx]
	var pool: Array = _order_good_pool(t_idx)
	var min_k: int = mini(int(tinfo["min_kinds"]), pool.size())
	var max_k: int = mini(int(tinfo["max_kinds"]), pool.size())
	var kinds: int = min_k if max_k <= min_k else min_k + randi() % (max_k - min_k + 1)
	var qty_mult: int = maxi(1, int(tinfo["qty_mult"]))
	var items: Dictionary = {}
	var value: float = 0.0
	var xp_total: int = 0
	for i in range(kinds):
		var g: String = String(pool[i])
		var is_raw: bool = (GameData.GOODS[g]["need"] as Dictionary).is_empty()
		var base_qty: int = 1 + randi() % (3 if is_raw else 2)
		var qty: int = base_qty * qty_mult
		items[g] = qty
		value += float(GameData.GOODS[g]["price"]) * qty
		xp_total += int(GameData.GOODS[g]["xp"]) * qty
	var coins_reward: int = roundi(value * float(tinfo["coin_mult"])) + randi() % (15 * (t_idx + 1))
	var diamonds: int = 0
	if int(tinfo["diamonds_base"]) > 0:
		@warning_ignore("integer_division")
		diamonds = int(tinfo["diamonds_base"]) + mini(3, maxi(0, (level - int(tinfo["req_level"])) / 3))
	var order: Dictionary = {
		"id": next_order_id, "tier": t_idx, "items": items,
		"coins": coins_reward, "xp": xp_total + int(tinfo["xp_bonus"]),
		"diamonds": diamonds, "wait_until": 0.0,
	}
	next_order_id += 1
	return order


func ensure_orders() -> bool:
	var changed: bool = false
	var total_slots: int = GameData.ORDER_TIERS.size() * GameData.ORDER_SLOTS
	while orders.size() < total_slots:
		orders.append(_empty_order_slot(0.0, order_tier_of_slot(orders.size())))
		changed = true
	if orders.size() > total_slots:
		orders.resize(total_slots)
		changed = true
	var t: float = now()
	for i in range(orders.size()):
		var tier: int = order_tier_of_slot(i)
		var o: Dictionary = orders[i]
		if int(o.get("tier", -1)) != tier:
			o["tier"] = tier
			if int(o.get("id", -1)) != -1 and not is_order_tier_unlocked(tier):
				orders[i] = _empty_order_slot(0.0, tier)
				o = orders[i]
			changed = true
		if not is_order_tier_unlocked(tier):
			continue
		if int(o["id"]) == -1 and t >= float(o["wait_until"]):
			orders[i] = generate_order(tier)
			changed = true
	return changed


func can_fulfill_order(index: int) -> bool:
	if index < 0 or index >= orders.size():
		return false
	if not is_order_tier_unlocked(order_tier_of_slot(index)):
		return false
	var o: Dictionary = orders[index]
	return int(o["id"]) != -1 and has_goods(o["items"])


func complete_order(index: int) -> bool:
	if index < 0 or index >= orders.size() or not can_fulfill_order(index):
		return false
	var o: Dictionary = orders[index]
	var tier: int = order_tier_of_slot(index)
	var tinfo: Dictionary = GameData.ORDER_TIERS[tier]
	var diamonds: int = int(o.get("diamonds", 0))
	consume_goods(o["items"])
	add_coins(int(o["coins"]))
	add_xp(int(o["xp"]))
	if diamonds > 0:
		add_simcash(diamonds)
	add_pass_points(int(GameData.PASS_POINTS["order"]))
	orders[index] = _empty_order_slot(GameData.ORDER_COOLDOWN, tier)
	if diamonds > 0:
		notify("Pedido entregado: +%d monedas y +%d Diamantes" % [int(o["coins"]), diamonds])
	else:
		notify("Pedido entregado: +%d monedas" % int(o["coins"]))
	roll_special(float(tinfo["drop_chance"]), "Pedido entregado")
	return true


## Convierte todas las ranuras en espera en pedidos nuevos (recompensa de anuncio).
func instant_new_orders() -> void:
	for i in range(orders.size()):
		if int(orders[i]["id"]) == -1 and is_order_tier_unlocked(order_tier_of_slot(i)):
			orders[i]["wait_until"] = 0.0
	ensure_orders()
	state_changed.emit()


func discard_order(index: int) -> void:
	if index < 0 or index >= orders.size():
		return
	orders[index] = _empty_order_slot(GameData.ORDER_COOLDOWN, order_tier_of_slot(index))
	state_changed.emit()


# --- Tick periodico de produccion ---------------------------------------------------
func tick_production() -> bool:
	var changed: bool = false
	var finished: int = 0
	var t: float = now()
	for uid in buildings:
		var b: Dictionary = buildings[uid]
		var built: bool = t >= float(b["built_at"])
		if built and not bool(b.get("done", false)):
			b["done"] = true
			finished += 1
			changed = true
		if not built:
			continue
		var kind: String = kind_of(b)
		if kind == "house" or kind == "office":
			if not bool(b["tax_ready"]) and t >= float(b["tax_at"]) and bool(b.get("road_ok", false)) and not has_incident(b):
				b["tax_ready"] = true
				changed = true
		elif kind == "factory" or kind == "shop":
			if advance_queue(b, t):
				changed = true
		elif kind == "hall" or kind == "tourism_agency":
			if not bool(b.get("reward_ready", false)) and t >= float(b.get("reward_at", 0.0)) and bool(b.get("road_ok", false)):
				b["reward_ready"] = true
				changed = true
	if finished > 0:
		recompute_stats()
		notify("Construcción terminada" if finished == 1 else "%d construcciones terminadas" % finished)
		state_changed.emit()
	if ensure_orders():
		state_changed.emit()
	if changed:
		city_changed.emit()
	return changed


## Recoge todos los impuestos y productos listos (boton "Recolectar todo").
func collect_all() -> void:
	var taxes: int = collect_all_taxes()
	var goods: int = 0
	var specials_done: int = 0
	for uid in buildings.keys():
		var b: Dictionary = buildings[uid]
		if not is_active(b):
			continue
		var kind: String = kind_of(b)
		if kind == "factory" or kind == "shop":
			goods += collect_ready(uid, false)
		elif (kind == "hall" or kind == "tourism_agency") and bool(b.get("reward_ready", false)):
			if collect_special_reward(int(uid)):
				specials_done += 1
	if taxes == 0 and goods == 0 and specials_done == 0:
		notify("No hay nada que recolectar")
	else:
		if goods > 0:
			notify("Recolectados %d bienes" % goods)
