extends Node
## Capa 1 del estado: monedas, experiencia, nivel, almacen y materiales de expansion.
## El estado completo se reparte en una cadena de herencia para mantener los
## archivos cortos:  gs_core -> gs_city -> gs_production -> gs_economy -> game_state (autoload).

signal state_changed             # cambio que afecta a la interfaz (monedas, almacen...)
signal city_changed              # cambio en el mapa (edificios/carreteras): hay que redibujar
signal toast(message: String)    # mensaje corto para el jugador
signal leveled_up(new_level: int)
signal tax_collected(count: int)      # se cobraron impuestos de varias viviendas
signal house_upgraded(new_level: int)
signal milestone_reached(name: String)

const CITY_NAME_MAX_LEN := 16

var coins: int = 0
var simcash: int = 0
var xp: int = 0
var level: int = 1

var warehouse: Dictionary = {}   # id de bien -> cantidad
var warehouse_cap: int = GameData.WAREHOUSE_START
var warehouse_upgrades: int = 0
var specials: Dictionary = {}    # materiales de expansion (no ocupan almacen)

var buildings: Dictionary = {}   # uid (int) -> Dictionary con los datos del edificio
var roads: Dictionary = {}       # Vector2i -> nivel de la calle (1 calle, 2 avenida, 3 bulevar)
var rails: Dictionary = {}       # Vector2i -> true si hay via ferrea
var zones: Dictionary = {}       # Vector2i (zona) -> true si esta desbloqueada
var conn: Dictionary = {}        # Vector2i -> casilla siguiente hacia la autopista (calles conectadas)
var rail_conn: Dictionary = {}   # Vector2i -> true si la via esta conectada a la red del Desierto
var traffic: Dictionary = {}     # Vector2i -> carga de trafico acumulada
var pollution: Dictionary = {}   # Vector2i -> contaminacion de la casilla (cache)
var svc_cover: Dictionary = {}   # id de servicio -> {casilla de calle: true} (cache)
var transit_cover: Dictionary = {}  # casilla de calle -> reduccion de trafico (cache)
var tutorial_step: int = 0       # 0 = no empezado; -1 = terminado u omitido
var seen_guides: Dictionary = {} # id de guia -> true si ya fue vista
var anim_on: bool = true
var music_vol: float = 1.0       # volumen de musica de fondo (0.0..1.0)
var sfx_vol: float = 1.0         # volumen de efectos y clics del HUD (0.0..1.0)
var ambient_vol: float = 1.0     # volumen de ambiente residual (internamente <= 85% de musica)
var occupancy: Dictionary = {}   # Vector2i -> uid (cache, se reconstruye)
var next_uid: int = 1
var variant_bags: Dictionary = {} # "%s_%d" % [type, lv] -> Array de [design, color] restantes

var orders: Array = []           # ranuras de pedidos (ver gs_production.gd)
var next_order_id: int = 1
var stats: Dictionary = {}       # estadisticas calculadas (poblacion, energia...)

# Gestion de la ciudad (estilo Cities: Skylines)
var city_name: String = ""
var tax_level: int = GameData.TAX_DEFAULT
var policies: Dictionary = {}    # id de politica -> true
var milestone: int = 0           # hitos de poblacion ya alcanzados

# Monetizacion: Pase de Alcalde, continuidad diaria, cofre semanal y videos (max 5/dia)
var pass_points: int = 0
var pass_premium_until: float = 0.0
var pass_free_claimed: Dictionary = {}   # int/String tier_idx -> true
var pass_prem_claimed: Dictionary = {}   # int/String tier_idx -> true
var daily_streak: int = 0
var daily_last_date: String = ""
var daily_total_claimed: int = 0
var weekly_chest_at: float = 0.0
var last_chest_loot: Dictionary = {}
var ad_date: String = ""
var ads_watched_today: int = 0           # contador diario solo de videos con recompensa de gemas/diamantes
var ad_boost_until: float = 0.0
var ad_slots_until: float = 0.0


func now() -> float:
	return Time.get_unix_time_from_system()


func today_key() -> String:
	var dt: Dictionary = Time.get_date_dict_from_system()
	return "%04d-%02d-%02d" % [int(dt["year"]), int(dt["month"]), int(dt["day"])]


func _date_to_days(date_str: String) -> int:
	if date_str == "":
		return -1
	var unix_s: int = int(Time.get_unix_time_from_datetime_string(date_str + "T00:00:00"))
	@warning_ignore("integer_division")
	return unix_s / 86400


func has_premium_pass() -> bool:
	return now() < pass_premium_until


func has_prod_speed_boost() -> bool:
	return now() < ad_boost_until


func has_temp_slots_boost() -> bool:
	return now() < ad_slots_until


func _sync_ad_day() -> void:
	var td: String = today_key()
	if ad_date != td:
		ad_date = td
		ads_watched_today = 0


func gem_ads_remaining_today() -> int:
	_sync_ad_day()
	return maxi(0, GameData.AD_DAILY_LIMIT - ads_watched_today)


func can_watch_gem_ad() -> bool:
	return gem_ads_remaining_today() > 0


func consume_daily_gem_ad() -> bool:
	_sync_ad_day()
	if ads_watched_today >= GameData.AD_DAILY_LIMIT:
		return false
	ads_watched_today += 1
	state_changed.emit()
	return true


func add_pass_points(pts: int) -> void:
	if pts <= 0:
		return
	pass_points += pts
	state_changed.emit()


func notify(message: String) -> void:
	toast.emit(message)


func display_city_name() -> String:
	if city_name != "":
		return city_name
	if has_method("city_title"):
		return String(call("city_title"))
	return GameData.MILESTONE_START


func set_city_name(raw: String) -> String:
	var clean: String = raw.strip_edges().substr(0, CITY_NAME_MAX_LEN)
	city_name = clean
	state_changed.emit()
	return city_name


func has_rail_at(c: Vector2i) -> bool:
	if rails.has(c):
		return true
	if GameData.is_rail_highway(c):
		var z: Vector2i = GameData.zone_of(c)
		return not GameData.in_bounds(c) or not GameData.is_valid_zone(z) or not zones.has(z)
	return false


# --- Monedas y experiencia --------------------------------------------------
func can_afford(c: int, s: int = 0) -> bool:
	return coins >= c and simcash >= s


func spend(c: int, s: int = 0) -> bool:
	if not can_afford(c, s):
		return false
	coins -= c
	simcash -= s
	state_changed.emit()
	return true


func add_coins(n: int) -> void:
	coins += n
	state_changed.emit()


func add_simcash(n: int) -> void:
	simcash += n
	state_changed.emit()


func add_xp(n: int) -> void:
	xp += n
	while xp >= GameData.xp_needed(level):
		xp -= GameData.xp_needed(level)
		level += 1
		simcash += GameData.LEVEL_UP_SIMCASH
		leveled_up.emit(level)
		notify("¡Subes al nivel %d! +%d Diamantes" % [level, GameData.LEVEL_UP_SIMCASH])
	state_changed.emit()


# --- Politicas e impuestos ---------------------------------------------------------
func has_policy(id: String) -> bool:
	return bool(policies.get(id, false))


## Fraccion de los impuestos que se lleva el mantenimiento de las politicas activas.
func policy_cost() -> float:
	var total: float = 0.0
	for id in policies:
		if bool(policies[id]) and GameData.POLICIES.has(id):
			total += float(GameData.POLICIES[id]["cost"])
	return total


func tax_data() -> Dictionary:
	return GameData.tax_level_data(tax_level)


# --- Almacen ------------------------------------------------------------------
func goods_total() -> int:
	var total: int = 0
	for g in warehouse:
		total += int(warehouse[g])
	return total


func goods_free() -> int:
	return maxi(0, warehouse_cap - goods_total())


func good_count(id: String) -> int:
	return int(warehouse.get(id, 0))


func add_good(id: String, n: int = 1) -> bool:
	if goods_free() < n:
		return false
	warehouse[id] = good_count(id) + n
	state_changed.emit()
	return true


func has_goods(req: Dictionary) -> bool:
	for g in req:
		if good_count(g) < int(req[g]):
			return false
	return true


func consume_goods(req: Dictionary) -> void:
	for g in req:
		var left: int = good_count(g) - int(req[g])
		if left <= 0:
			warehouse.erase(g)
		else:
			warehouse[g] = left
	state_changed.emit()


func sell_good(id: String, n: int) -> int:
	var amount: int = mini(n, good_count(id))
	if amount <= 0:
		return 0
	var earned: int = amount * int(GameData.GOODS[id]["price"])
	consume_goods({id: amount})
	add_coins(earned)
	return earned


# --- Materiales de expansion (SimCity BuildIt) -------------------------------------
func special_count(id: String) -> int:
	return int(specials.get(id, 0))


func add_special(id: String, n: int = 1) -> void:
	specials[id] = special_count(id) + n
	state_changed.emit()


## Cuantos materiales faltan para cubrir 'req'.
func specials_missing(req: Dictionary) -> int:
	var miss: int = 0
	for id in req:
		miss += maxi(0, int(req[id]) - special_count(id))
	return miss


## Gasta los materiales de 'req'. Con use_simcash, los que falten se pagan con Simcash.
func pay_specials(req: Dictionary, use_simcash: bool) -> bool:
	var miss: int = specials_missing(req)
	if miss > 0:
		if not use_simcash:
			notify("Faltan materiales de expansión")
			return false
		if not spend(0, miss * GameData.SPECIAL_SIMCASH):
			notify("No tienes suficientes Diamantes")
			return false
	for id in req:
		var left: int = special_count(id) - int(req[id])
		if left <= 0:
			specials.erase(id)
		else:
			specials[id] = left
	state_changed.emit()
	return true


## Con probabilidad 'chance' entrega un material de expansion al azar. Devuelve su id o "".
func roll_special(chance: float, source: String = "") -> String:
	if randf() >= chance:
		return ""
	var ids: Array = GameData.SPECIALS.keys()
	var id: String = String(ids[randi() % ids.size()])
	add_special(id, 1)
	var use_lbl: String = "expansión de mapa" if String(GameData.SPECIALS[id].get("use", "")) == "zona" else "ampliación de almacén"
	var src_lbl: String = (" (%s)" % source) if source != "" else ""
	notify("¡Material de %s obtenido! +1 %s%s" % [use_lbl, GameData.special_name(id), src_lbl])
	return id


func warehouse_upgrade_items() -> Dictionary:
	@warning_ignore("integer_division")
	var n: int = 1 + warehouse_upgrades / 2
	var out: Dictionary = {}
	for id in GameData.specials_for("almacen"):
		out[id] = n
	return out


func upgrade_warehouse(use_simcash: bool = false) -> bool:
	if not pay_specials(warehouse_upgrade_items(), use_simcash):
		return false
	warehouse_upgrades += 1
	warehouse_cap += GameData.WAREHOUSE_STEP
	state_changed.emit()
	notify("Almacén ampliado: capacidad %d" % warehouse_cap)
	return true
