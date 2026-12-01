extends "res://scripts/gs_production.gd"
## Capa 4 del estado: Mercado Global y Deposito Comercial (estilo SimCity BuildIt),
## politicas e impuestos, hitos de poblacion (Cities: Skylines) e incidentes.

const NPC_CITIES := [
	"Ciudad de Daniel", "Villa Sol", "Puerto Azul", "Monte Verde",
	"Bahía Dorada", "Valle Norte", "Costa Serena", "Río Claro",
]

var market_offers: Array = []        # [{city, item, special, qty, price, sold}]
var market_refresh_at: float = 0.0
var depot: Array = []                # [{good, qty, price, sell_at, sold, buyer}]
var next_incident_at: float = 0.0


# --- Politicas e impuestos (Cities: Skylines) --------------------------------------
func set_tax_level(lv: int) -> void:
	tax_level = clampi(lv, 0, GameData.TAX_LEVELS.size() - 1)
	recompute_stats()
	state_changed.emit()
	city_changed.emit()


func toggle_policy(id: String) -> bool:
	if not GameData.POLICIES.has(id):
		return false
	var req_lv: int = int(GameData.POLICIES[id]["level"])
	if level < req_lv:
		notify("Requiere nivel %d" % req_lv)
		return false
	if has_policy(id):
		policies.erase(id)
		notify("Política desactivada: %s" % GameData.POLICIES[id]["name"])
	else:
		policies[id] = true
		notify("Política activada: %s" % GameData.POLICIES[id]["name"])
	recompute_stats()
	state_changed.emit()
	city_changed.emit()
	return true


# --- Hitos de poblacion (Cities: Skylines) -----------------------------------------
func city_title() -> String:
	if milestone <= 0:
		return GameData.MILESTONE_START
	var idx: int = clampi(milestone - 1, 0, GameData.MILESTONES.size() - 1)
	return String(GameData.MILESTONES[idx]["name"])


func next_milestone() -> Dictionary:
	if milestone < 0 or milestone >= GameData.MILESTONES.size():
		return {}
	return GameData.MILESTONES[milestone]


func _grant_specials_summary(count: int) -> String:
	if count <= 0:
		return ""
	var spec_keys: Array = GameData.SPECIALS.keys()
	var counts: Dictionary = {}
	var order: Array = []
	for _i in range(count):
		var sid: String = String(spec_keys[randi() % spec_keys.size()])
		specials[sid] = special_count(sid) + 1
		if not counts.has(sid):
			counts[sid] = 0
			order.append(sid)
		counts[sid] = int(counts[sid]) + 1
	var labels: Array = []
	for sid in order:
		labels.append("+%d %s" % [int(counts[sid]), GameData.special_name(String(sid))])
	return ", ".join(labels)


func check_milestones() -> void:
	var pop: int = int(stats.get("pop", 0))
	while milestone < GameData.MILESTONES.size():
		var m: Dictionary = GameData.MILESTONES[milestone]
		if pop < int(m["pop"]):
			break
		milestone += 1
		var c: int = int(m["coins"])
		var sc: int = int(m["simcash"])
		var it: int = int(m["items"])
		coins += c
		simcash += sc
		var mat_summary: String = _grant_specials_summary(it)
		var mname: String = String(m["name"])
		milestone_reached.emit(mname)
		var mat_txt: String = (", mat. expansión (%s)" % mat_summary) if mat_summary != "" else ""
		notify("¡Hito alcanzado: %s! +%s monedas, +%d Diamantes%s" % [mname, str(c), sc, mat_txt])
		state_changed.emit()


# --- Incidentes: incendios y delitos -----------------------------------------------
func active_incidents() -> int:
	var n: int = 0
	for b in buildings.values():
		if kind_of(b) == "house" and has_incident(b):
			n += 1
	return n


## Tocar una casa con un incendio o delito lo resuelve al instante.
func resolve_incident(uid: int) -> bool:
	if not buildings.has(uid):
		return false
	var b: Dictionary = buildings[uid]
	var inc: String = String(b.get("inc", ""))
	if inc == "":
		return false
	b["inc"] = ""
	b["inc_auto"] = 0.0
	recompute_stats()
	add_coins(40)
	add_xp(12)
	add_pass_points(int(GameData.PASS_POINTS["incident"]))
	var label: String = "¡Incendio apagado!" if inc == "fuego" else "¡Delito detenido!"
	notify("%s +40 monedas, +12 XP" % label)
	roll_special(GameData.DROP_INCIDENT, "Incidente resuelto")
	city_changed.emit()
	return true


func tick_incidents(t: float) -> bool:
	var changed: bool = false
	for b in buildings.values():
		if kind_of(b) != "house":
			continue
		var inc: String = String(b.get("inc", ""))
		if inc == "":
			continue
		if not is_active(b):
			b["inc"] = ""
			b["inc_auto"] = 0.0
			changed = true
			continue
		var svc: String = "bomberos" if inc == "fuego" else "policia"
		var covered: bool = (b.get("cov", []) as Array).has(svc)
		if covered and float(b.get("inc_auto", 0.0)) <= 0.0:
			b["inc_auto"] = t + GameData.INCIDENT_AUTO
		if float(b.get("inc_auto", 0.0)) > 0.0 and t >= float(b["inc_auto"]):
			b["inc"] = ""
			b["inc_auto"] = 0.0
			add_xp(8)
			notify("Los %s han resuelto una emergencia" % ("bomberos" if inc == "fuego" else "policías"))
			changed = true

	if tutorial_step == -1 and level >= 3 and int(stats.get("houses", 0)) >= GameData.INCIDENT_MIN_HOUSES:
		if next_incident_at <= 0.0:
			next_incident_at = t + randf_range(GameData.INCIDENT_MIN, GameData.INCIDENT_MAX)
		elif t >= next_incident_at:
			next_incident_at = t + randf_range(GameData.INCIDENT_MIN, GameData.INCIDENT_MAX)
			if _try_spawn_incident(t):
				changed = true

	if changed:
		recompute_stats()
		city_changed.emit()
		state_changed.emit()
	return changed


func _try_spawn_incident(t: float) -> bool:
	if active_incidents() >= GameData.INCIDENT_MAX_ACTIVE:
		return false
	var candidates: Array = []
	for b in buildings.values():
		if kind_of(b) == "house" and is_active(b) and not has_incident(b):
			candidates.append(b)
	if candidates.is_empty():
		return false
	var target: Dictionary = candidates[randi() % candidates.size()]
	var kind: String = "fuego" if randf() < 0.5 else "crimen"
	var svc: String = "bomberos" if kind == "fuego" else "policia"
	var covered: bool = (target.get("cov", []) as Array).has(svc)
	var chance: float = 0.18 if covered else 0.55
	if kind == "fuego" and has_policy("detectores"):
		chance *= 0.4
	elif kind == "crimen" and has_policy("vigilancia"):
		chance *= 0.5
	if randf() >= chance:
		return false
	target["inc"] = kind
	target["inc_auto"] = (t + GameData.INCIDENT_AUTO) if covered else 0.0
	if kind == "fuego":
		notify("¡Incendio en una vivienda! Tócala o cúbrela con bomberos.")
	else:
		notify("¡Delito en una vivienda! Tócala o cúbrela con policía.")
	return true


# --- Mercado Global y Deposito Comercial (SimCity BuildIt) -------------------------
func _empty_depot_slot() -> Dictionary:
	return {"good": "", "qty": 0, "price": 0, "sell_at": 0.0, "sold": false, "buyer": ""}


func ensure_market() -> bool:
	var changed: bool = false
	while depot.size() < GameData.MARKET_SLOTS:
		depot.append(_empty_depot_slot())
		changed = true
	var t: float = now()
	if market_offers.is_empty() or t >= market_refresh_at:
		refresh_market_offers()
		changed = true
	for slot in depot:
		if String(slot["good"]) != "" and not bool(slot["sold"]) and t >= float(slot["sell_at"]):
			slot["sold"] = true
			if String(slot.get("buyer", "")) == "":
				slot["buyer"] = NPC_CITIES[randi() % NPC_CITIES.size()]
			notify("%s compró tus productos en el depósito (+%d)" % [String(slot["buyer"]), int(slot["price"])])
			changed = true
	return changed


func refresh_market_offers() -> void:
	market_offers.clear()
	var avail: Array = GameData.goods_available(maxi(1, level))
	var spec_keys: Array = GameData.SPECIALS.keys()
	for i in range(GameData.MARKET_OFFERS):
		var city: String = NPC_CITIES[(i + randi()) % NPC_CITIES.size()]
		# 15% de probabilidad de encontrar un material de expansion en el Comercio Global.
		if i == 0 and randf() < 0.22:
			var sid: String = spec_keys[randi() % spec_keys.size()]
			market_offers.append({
				"city": city, "item": sid, "special": true, "qty": 1,
				"price": 350 + level * 45, "sold": false,
			})
			continue
		var g: String = avail[randi() % avail.size()]
		var is_raw: bool = (GameData.GOODS[g]["need"] as Dictionary).is_empty()
		var qty: int = 1 + randi() % (5 if is_raw else 3)
		var mult: float = randf_range(0.85, 1.30)
		var price: int = maxi(1, roundi(float(GameData.GOODS[g]["price"]) * float(qty) * mult))
		market_offers.append({
			"city": city, "item": g, "special": false, "qty": qty,
			"price": price, "sold": false,
		})
	market_refresh_at = now() + GameData.MARKET_REFRESH
	state_changed.emit()


func buy_market_offer(index: int) -> bool:
	if index < 0 or index >= market_offers.size():
		return false
	var o: Dictionary = market_offers[index]
	if bool(o["sold"]):
		return false
	var price: int = int(o["price"])
	if coins < price:
		notify("No tienes suficientes monedas")
		return false
	var is_spec: bool = bool(o.get("special", false))
	var qty: int = int(o["qty"])
	var item: String = String(o["item"])
	if not is_spec and goods_free() < qty:
		notify("No cabe en el almacén")
		return false
	spend(price)
	if is_spec:
		add_special(item, qty)
		notify("Comprado: %s" % GameData.special_name(item))
	else:
		add_good(item, qty)
		notify("Comprado: %dx %s" % [qty, GameData.GOODS[item]["name"]])
	o["sold"] = true
	state_changed.emit()
	return true


## Pone un lote a la venta en el Deposito Comercial. Un alcalde simulado (o Daniel)
## lo comprara tras 20-75 s segun el precio pedido.
func list_in_depot(slot_idx: int, good_id: String, qty: int, price: int) -> bool:
	if slot_idx < 0 or slot_idx >= depot.size():
		return false
	var s: Dictionary = depot[slot_idx]
	if String(s["good"]) != "":
		return false
	if not GameData.GOODS.has(good_id) or qty <= 0 or good_count(good_id) < qty:
		return false
	var base: float = float(GameData.GOODS[good_id]["price"]) * float(qty)
	var ratio: float = clampf(float(price) / maxf(1.0, base), GameData.MARKET_MIN_RATIO, GameData.MARKET_MAX_RATIO)
	var wait: float = 18.0 + (ratio - GameData.MARKET_MIN_RATIO) * 45.0
	consume_goods({good_id: qty})
	depot[slot_idx] = {
		"good": good_id, "qty": qty, "price": price,
		"sell_at": now() + wait, "sold": false,
		"buyer": NPC_CITIES[randi() % NPC_CITIES.size()],
	}
	notify("Puesto a la venta: %dx %s por %d monedas" % [qty, GameData.GOODS[good_id]["name"], price])
	state_changed.emit()
	return true


func collect_depot_sale(slot_idx: int) -> bool:
	if slot_idx < 0 or slot_idx >= depot.size():
		return false
	var s: Dictionary = depot[slot_idx]
	if String(s["good"]) == "" or not bool(s["sold"]):
		return false
	var earned: int = int(s["price"])
	depot[slot_idx] = _empty_depot_slot()
	add_coins(earned)
	notify("Venta cobrada: +%d monedas" % earned)
	return true


func depot_ready_count() -> int:
	var n: int = 0
	for s in depot:
		if String(s.get("good", "")) != "" and bool(s.get("sold", false)):
			n += 1
	return n


# --- Monetizacion: Pase de Alcalde, Continuidad Diaria, Cofre Semanal y Boosts --
func _grant_bundle(b: Dictionary) -> String:
	var parts: Array = []
	var c: int = int(b.get("coins", 0))
	var sc: int = int(b.get("simcash", 0))
	var it: int = int(b.get("items", 0))
	if c > 0:
		coins += c
		parts.append("+%d monedas" % c)
	if sc > 0:
		simcash += sc
		parts.append("+%d Diamantes" % sc)
	if it > 0:
		parts.append("mat. expansión (%s)" % _grant_specials_summary(it))
	state_changed.emit()
	return ", ".join(parts)


func activate_premium_pass() -> void:
	var base_t: float = maxf(now(), pass_premium_until)
	pass_premium_until = base_t + GameData.PASS_PREMIUM_DURATION
	state_changed.emit()
	city_changed.emit()
	notify("¡Suscripción Pase Premium activa (+1 ranura y +15% velocidad durante 30 días)!")


func pass_level() -> int:
	var lv: int = 0
	for t in GameData.PASS_TIERS:
		if pass_points >= int(t["pts"]):
			lv += 1
	return lv


func can_claim_pass_tier(idx: int, premium: bool) -> bool:
	if idx < 0 or idx >= GameData.PASS_TIERS.size():
		return false
	if pass_points < int(GameData.PASS_TIERS[idx]["pts"]):
		return false
	if premium:
		return has_premium_pass() and not bool(pass_prem_claimed.get(str(idx), false))
	return not bool(pass_free_claimed.get(str(idx), false))


func claim_pass_tier(idx: int, premium: bool) -> bool:
	if not can_claim_pass_tier(idx, premium):
		if premium and not has_premium_pass():
			notify("Activa la suscripción Premium para reclamar la pista dorada")
		return false
	var key: String = "prem" if premium else "free"
	var bundle: Dictionary = GameData.PASS_TIERS[idx][key]
	if premium:
		pass_prem_claimed[str(idx)] = true
	else:
		pass_free_claimed[str(idx)] = true
	var summary: String = _grant_bundle(bundle)
	notify("Pase Nv.%d (%s): %s" % [idx + 1, "Premium" if premium else "Gratis", summary])
	return true


func unclaimed_pass_count() -> int:
	var cnt: int = 0
	for i in range(GameData.PASS_TIERS.size()):
		if can_claim_pass_tier(i, false):
			cnt += 1
		if can_claim_pass_tier(i, true):
			cnt += 1
	return cnt


func next_daily_day() -> int:
	if daily_last_date == "":
		return 1
	var cur_d: int = _date_to_days(today_key())
	var last_d: int = _date_to_days(daily_last_date)
	if cur_d <= last_d:
		return (daily_streak % 30) + 1
	if cur_d == last_d + 1:
		return (daily_streak % 30) + 1
	return 1


func can_claim_daily() -> bool:
	if daily_last_date == "":
		return true
	return _date_to_days(today_key()) > _date_to_days(daily_last_date)


func claim_daily_reward() -> Dictionary:
	if not can_claim_daily():
		notify("Ya reclamaste tu recompensa diaria de hoy")
		return {}
	var day_n: int = next_daily_day()
	daily_streak = day_n
	daily_last_date = today_key()
	daily_total_claimed += 1
	var rew: Dictionary = GameData.daily_reward_for(day_n)
	var summary: String = _grant_bundle(rew)
	var tag: String = String(rew.get("tag", ""))
	if tag != "":
		notify("¡Bonus %s (Día %d)! %s" % [tag, day_n, summary])
	else:
		notify("Recompensa Día %d: %s" % [day_n, summary])
	return rew


func can_open_weekly_chest() -> bool:
	return now() >= weekly_chest_at


func weekly_chest_left() -> float:
	return maxf(0.0, weekly_chest_at - now())


func open_weekly_chest(force_roll: float = -1.0) -> Dictionary:
	if not can_open_weekly_chest():
		notify("Próximo cofre semanal en %s" % str(int(weekly_chest_left() / 3600.0)) + "h")
		return {}
	weekly_chest_at = now() + GameData.WEEKLY_CHEST_INTERVAL
	var base_coins: int = (1800 + level * 350) + (randi() % 700)
	var r: float = randf() if force_roll < 0.0 else force_roll
	var gems: int = 0
	var rarity: String = "Común"
	if r < 0.03:
		gems = 20
		rarity = "¡Legendario (Jackpot)!"
	elif r < 0.15:
		gems = 5
		rarity = "¡Raro con Diamantes!"
	var items_n: int = 2 if randf() < 0.60 else 1
	var loot: Dictionary = {"coins": base_coins, "simcash": gems, "items": items_n, "rarity": rarity}
	last_chest_loot = loot
	var summary: String = _grant_bundle(loot)
	notify("Cofre semanal (%s): %s" % [rarity, summary])
	return loot


func activate_ad_prod_boost() -> void:
	ad_boost_until = maxf(now(), ad_boost_until) + GameData.AD_BOOST_SECONDS
	state_changed.emit()
	city_changed.emit()
	notify("¡Boost x2 de producción activo durante 15 minutos!")


func activate_ad_temp_slots() -> void:
	ad_slots_until = maxf(now(), ad_slots_until) + GameData.AD_SLOTS_SECONDS
	state_changed.emit()
	city_changed.emit()
	notify("¡+%d espacios temporales en todas las fábricas y comercios (15 min)!" % GameData.AD_TEMP_SLOTS)


func monetization_badge_count() -> int:
	var n: int = unclaimed_pass_count()
	if can_claim_daily():
		n += 1
	if can_open_weekly_chest():
		n += 1
	return n
