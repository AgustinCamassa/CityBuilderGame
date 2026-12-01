extends ModalBase
## Panel del edificio seleccionado: estado, mejoras, produccion (en paralelo para
## fabricas, en cola para tiendas), incidentes y acciones.

signal move_requested(uid: int)
signal policies_requested

var uid: int = -1

var _confirm_demolish: bool = false
var _status_label: Label       # cuenta atras de obra o de impuestos
var _main_bar: ProgressBar
var _speed_btn: Button
var _slot_bars: Array = []     # [{"bar": ProgressBar, "label": Label, "qi": int}]


func _init() -> void:
	bottom_sheet = true
	panel_width = 1550.0


func _lbl(text: String, size: int = 26, color: Color = UiKit.MUTED, wrap: bool = false) -> Label:
	var l: Label = UiKit.label(text, size, color)
	if wrap:
		l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		l.custom_minimum_size = Vector2(1000.0, 0.0)
	return l


func _warn(text: String) -> Control:
	var p: PanelContainer = UiKit.panel(Color(0.42, 0.17, 0.17), 16, 14.0)
	p.add_child(_lbl(text, 24, UiKit.TEXT, true))
	return p


func refresh() -> void:
	UiKit.clear(body)
	_status_label = null
	_main_bar = null
	_speed_btn = null
	_slot_bars.clear()
	if not GameState.buildings.has(uid):
		close()
		return
	var b: Dictionary = GameState.buildings[uid]
	var d: Dictionary = GameData.BUILDINGS[b["type"]]
	var kind: String = d["kind"]
	title_label.text = d["name"]
	if kind == "house":
		var lv: int = int(b["level"])
		title_label.text = "%s · Nivel %d" % [d["name"], lv]
	elif kind == "office":
		var lvo: int = int(b["level"])
		var fl: int = int(GameData.office_data(lvo)["floors"])
		title_label.text = "%s · Nivel %d (%d plantas)" % [d["name"], lvo, fl]
	elif kind == "factory" or kind == "shop":
		title_label.text = "%s · Nivel %d" % [d["name"], int(b.get("level", 1))]

	if not GameState.is_built(b):
		_build_construction(b, d)
	else:
		if not bool(b.get("road_ok", false)):
			body.add_child(_warn("No está conectado a una carretera. Construye una junto al edificio para que funcione."))
		match kind:
			"house":
				_build_house(b)
			"office":
				_build_office(b)
			"factory", "shop":
				_build_production(b)
			"service":
				_build_service(b, d)
			"utility":
				_build_utility(d)
			"park", "special":
				_build_special(d)
			"transit":
				_build_transit(b, d)
			"transit_hub":
				_build_transit_hub(d)
			"hall":
				_build_hall(b)
			"tourism_agency":
				_build_tourism_agency(b)
	body.add_child(_actions(d))


# --- Obra en curso ---------------------------------------------------------------------
func _build_construction(b: Dictionary, d: Dictionary) -> void:
	_status_label = _lbl("", 34, UiKit.GOLD)
	body.add_child(_status_label)
	_main_bar = UiKit.progress(UiKit.GOLD, 26.0)
	body.add_child(_main_bar)
	var row: HBoxContainer = UiKit.hbox(14)
	_speed_btn = UiKit.button("", UiKit.GREEN, Vector2(0.0, 76.0), 28)
	_speed_btn.pressed.connect(_speedup)
	row.add_child(_speed_btn)
	var ad: Button = UiKit.button("Ver anuncio (-%s)" % UiKit.fmt_time(Monetization.AD_SKIP_SECONDS), UiKit.BLUE, Vector2(0.0, 76.0), 27)
	ad.pressed.connect(_watch_ad)
	row.add_child(ad)
	body.add_child(row)
	body.add_child(_lbl(String(d.get("desc", "")), 24))


func _speedup() -> void:
	GameState.finish_with_simcash(uid)


func _watch_ad() -> void:
	Monetization.show_rewarded_ad(GameState.skip_time.bind(uid, Monetization.AD_SKIP_SECONDS))


func _ad_prod_boost() -> void:
	Monetization.show_rewarded_ad(GameState.activate_ad_prod_boost)


func _ad_temp_slots() -> void:
	Monetization.show_rewarded_ad(GameState.activate_ad_temp_slots)


# --- Casas --------------------------------------------------------------------------------
func _build_house(b: Dictionary) -> void:
	var t_name: String = String(b["type"])
	var data: Dictionary = GameData.house_type_data(t_name, int(b["level"]))
	var pop: int = GameState.house_pop(b)
	var boost_pct: int = roundi(float(b.get("boost", 0.0)) * 100.0)
	var local_pct: int = roundi(float(b.get("local_boost", 0.0)) * 100.0)
	var global_pct: int = roundi(float(b.get("global_boost", 0.0)) * 100.0)
	var info: HBoxContainer = UiKit.hbox(24)
	info.add_child(_lbl("Habitantes: %d" % pop, 26, UiKit.TEXT))
	info.add_child(_lbl("Impuestos: %d" % GameState.tax_amount(b), 26, UiKit.GOLD))
	info.add_child(_lbl("Felicidad: x%.2f" % float(b.get("mult", 1.0)), 26, UiKit.TEXT))
	if boost_pct > 0:
		info.add_child(_lbl("Ocio/Educ.: +%d%% (%d%% local, %d%% global)" % [boost_pct, local_pct, global_pct], 22, UiKit.GREEN))
	body.add_child(info)

	var traits: Array = []
	var u_mult: float = float(data.get("util_mult", 1.0))
	var t_mult: float = float(data.get("tax_mult", 1.0))
	var h_tour: int = int(data.get("tourism", 0))
	if absf(u_mult - 1.0) > 0.05:
		traits.append("Utilidades: x%.1f" % u_mult if u_mult >= 1.0 else "Utilidades: -%d%%" % roundi((1.0 - u_mult) * 100.0))
	if absf(t_mult - 1.0) > 0.05:
		traits.append("Impuestos: x%.1f" % t_mult if t_mult >= 1.0 else "Impuestos: -%d%%" % roundi((1.0 - t_mult) * 100.0))
	if h_tour > 0:
		traits.append("Turismo extra: +%d pts" % h_tour)
	if not traits.is_empty():
		body.add_child(_lbl("Rasgos especiales: " + "  ·  ".join(traits), 23, Color("47d1eb")))

	var inc: String = String(b.get("inc", ""))
	if inc != "":
		var inc_msg: String = "¡INCENDIO ACTIVO! Apágalo o espera a los bomberos." if inc == "fuego" else "¡DELITO EN CURSO! Detenlo o espera a la policía."
		var btn_msg: String = "Apagar incendio ahora (+40 monedas)" if inc == "fuego" else "Enviar patrulla ahora (+40 monedas)"
		body.add_child(_warn(inc_msg))
		var fix: Button = UiKit.button(btn_msg, UiKit.RED, Vector2(0.0, 72.0), 28)
		fix.pressed.connect(_resolve_incident)
		body.add_child(fix)

	var cov: HBoxContainer = UiKit.hbox(24)
	var scaps: Dictionary = GameState.stats.get("svc_cap", {})
	var city_pop: int = int(GameState.stats.get("pop", 0))
	for svc in ["policia", "bomberos", "salud"]:
		var cap_s: int = int(scaps.get(svc, 0))
		var has: bool = cap_s > 0 and cap_s >= city_pop
		var col: Color = GameData.SERVICE_COLORS[svc] if has else UiKit.RED
		cov.add_child(_lbl("%s: %d/%d" % [GameData.SERVICE_NAMES[svc], cap_s, city_pop], 24, col))
	var uid_i: int = int(b["uid"])
	if GameState.access.has(uid_i):
		var tr: int = roundi(float(GameState.transit_cover.get(GameState.access[uid_i], 0.0)) * 100.0)
		if tr > 0:
			cov.add_child(_lbl("Transporte: -%d%% tráfico" % tr, 24, UiKit.BLUE))
	body.add_child(cov)

	var poll: float = float(b.get("poll", 0.0))
	if poll > GameData.POLLUTION_SAFE:
		body.add_child(_lbl("Aire contaminado cerca: aléjala de fábricas/vertederos o pon parques.", 24, UiKit.RED))
	var cong: float = float(b.get("cong", 0.0))
	if cong > 1.0:
		body.add_child(_lbl("Tráfico saturado en su ruta (%d%%): amplía las calles o pon transporte público." % int(cong * 100.0), 24, UiKit.RED))
	elif cong > 0.85:
		body.add_child(_lbl("Tráfico casi al límite en su ruta (%d%%)." % int(cong * 100.0), 24, Color("f2a33a")))

	if bool(b.get("tax_ready", false)) and inc == "":
		var collect: Button = UiKit.button("Cobrar impuestos de toda la ciudad", UiKit.GOLD, Vector2(0.0, 72.0), 28)
		collect.pressed.connect(_collect_tax)
		body.add_child(collect)
	else:
		_status_label = _lbl("", 24)
		body.add_child(_status_label)

	if not GameState.can_upgrade_house(b):
		body.add_child(_lbl("Nivel máximo alcanzado", 28, UiKit.GREEN))
		return
	var need: Dictionary = GameState.house_upgrade_need(b)
	body.add_child(_lbl("Mejorar al nivel %d (más habitantes y más tráfico):" % (int(b["level"]) + 1), 26, UiKit.TEXT))
	var all_ok: bool = true
	for r in GameState.house_requirements(b):
		var ok_r: bool = bool(r["ok"])
		all_ok = all_ok and ok_r
		body.add_child(_lbl(("✔ " if ok_r else "✘ ") + String(r["text"]), 23, UiKit.GREEN if ok_r else UiKit.RED))
	var chips: HBoxContainer = UiKit.hbox(12)
	var makers: Array = []
	for g in need:
		chips.add_child(UiKit.good_chip(g, int(need[g]), GameState.good_count(g)))
		var producer: String = GameData.producer_of(g)
		var pname: String = GameData.BUILDINGS[producer]["name"]
		if not makers.has(pname):
			makers.append(pname)
	var up: Button = UiKit.button("Mejorar", UiKit.GREEN, Vector2(240.0, 68.0), 28)
	up.disabled = not (GameState.has_goods(need) and all_ok)
	up.pressed.connect(_upgrade)
	chips.add_child(UiKit.spacer())
	chips.add_child(up)
	body.add_child(chips)
	body.add_child(_lbl("Se fabrican en: " + ", ".join(makers), 22))


func _resolve_incident() -> void:
	GameState.resolve_incident(uid)


func _collect_tax() -> void:
	GameState.collect_all_taxes()


func _upgrade() -> void:
	GameState.upgrade_house(uid)


# --- Oficinas (Admin. industria/comercio, Telecomunicaciones y Admin. servicios) --------
func _build_office(b: Dictionary) -> void:
	var t_name: String = String(b["type"])
	var lv: int = int(b["level"])
	var max_lv: int = GameData.office_max_level(t_name)
	var data: Dictionary = GameData.office_type_data(t_name, lv)
	var info: HBoxContainer = UiKit.hbox(28)
	if data.has("tech"):
		var tpts: int = int(data["tech"])
		var ts: int = int(GameState.stats.get("tech_supply", 0))
		var td: int = int(GameState.stats.get("tech_demand", 0))
		info.add_child(_lbl("Telecomunicaciones: +%d pts (Ciudad: %d / %d req.)" % [tpts, ts, td], 26, Color("48c8ea")))
	elif data.has("svc_admin"):
		var spts: int = int(data["svc_admin"])
		var ss: int = int(GameState.stats.get("svc_admin_supply", 0))
		var sd: int = int(GameState.stats.get("svc_admin_demand", 0))
		info.add_child(_lbl("Admin. Servicios: +%d pts (Ciudad: %d / %d req.)" % [spts, ss, sd], 26, Color("d8c088")))
	else:
		var pts: int = int(data["admin"])
		var total_admin: int = int(GameState.stats.get("admin", 0))
		info.add_child(_lbl("Capacidad administrativa: +%d pts (Total ciudad: %d pts)" % [pts, total_admin], 26, Color(0.58, 0.84, 1.0)))
	info.add_child(_lbl("Impuestos: %d" % GameState.tax_amount(b), 26, UiKit.GOLD))
	body.add_child(info)

	if float(b.get("poll", 0.0)) > GameData.POLLUTION_SAFE:
		body.add_child(_lbl("Aire contaminado cerca: aléjala de fábricas/vertederos o pon parques.", 23, UiKit.RED))

	if bool(b.get("tax_ready", false)):
		var collect: Button = UiKit.button("Cobrar impuestos de toda la ciudad", UiKit.GOLD, Vector2(0.0, 68.0), 28)
		collect.pressed.connect(_collect_tax)
		body.add_child(collect)
	else:
		_status_label = _lbl("", 24)
		body.add_child(_status_label)

	if not GameState.can_upgrade_office(b):
		var max_stat: String = "%d pts adm." % int(data.get("admin", 0))
		if data.has("tech"):
			max_stat = "%d pts telecom." % int(data["tech"])
		elif data.has("svc_admin"):
			max_stat = "%d pts admin. serv." % int(data["svc_admin"])
		body.add_child(_lbl("Nivel máximo de oficina alcanzado (Nv.%d · %d plantas · %s)" % [max_lv, int(data["floors"]), max_stat], 25, UiKit.GREEN))
		return
	var nxt_data: Dictionary = GameData.office_type_data(t_name, lv + 1)
	var need: Dictionary = GameState.office_upgrade_need(b)
	var nxt_stat: String = "%d pts adm." % int(nxt_data.get("admin", 0))
	if nxt_data.has("tech"):
		nxt_stat = "%d pts telecom." % int(nxt_data["tech"])
	elif nxt_data.has("svc_admin"):
		nxt_stat = "%d pts admin. serv." % int(nxt_data["svc_admin"])
	body.add_child(_lbl("Mejorar al nivel %d (%d plantas · %s):" % [lv + 1, int(nxt_data["floors"]), nxt_stat], 26, UiKit.TEXT))
	var all_ok: bool = true
	for r in GameState.office_requirements(b):
		var ok_r: bool = bool(r["ok"])
		all_ok = all_ok and ok_r
		body.add_child(_lbl(("✔ " if ok_r else "✘ ") + String(r["text"]), 23, UiKit.GREEN if ok_r else UiKit.RED))
	var chips: HBoxContainer = UiKit.hbox(12)
	for g in need:
		chips.add_child(UiKit.good_chip(g, int(need[g]), GameState.good_count(g)))
	var up: Button = UiKit.button("Mejorar oficina", UiKit.GREEN, Vector2(260.0, 68.0), 26)
	up.disabled = not (GameState.has_goods(need) and all_ok)
	up.pressed.connect(_upgrade_office)
	chips.add_child(UiKit.spacer())
	chips.add_child(up)
	body.add_child(chips)


func _upgrade_office() -> void:
	GameState.upgrade_office(uid)


# --- Fabricas y tiendas (produccion combinada si hay 2 iguales + mejora 2x2->3x3->4x4) ---
func _build_production(b: Dictionary) -> void:
	var btype: String = String(b["type"])
	var group: Array = GameState.same_type_buildings(btype)
	var has_pair: bool = group.size() >= 2
	var slots: int = GameState.slots_of(b)
	var queue: Array = b["queue"]
	var ready: Array = b["ready"]
	var parallel: bool = GameState.is_parallel(b)
	var mode_txt: String = "Producción en paralelo" if parallel else "Cola de producción secuencial"
	var total_slots: int = GameState.combined_slots_of(btype) if has_pair else slots
	var total_used: int = GameState.combined_slots_used(btype) if has_pair else GameState.slots_used(b)
	if has_pair:
		var parts: Array = []
		for gb in group:
			parts.append("Nv.%d (%d)" % [int(gb.get("level", 1)), GameState.slots_of(gb)])
		body.add_child(_lbl("%s · 2 edificios combinados: %d/%d ranuras [%s]" % [mode_txt, total_used, total_slots, " + ".join(parts)], 25, UiKit.TEXT))
	else:
		body.add_child(_lbl("%s (%d/%d ranuras · Tamaño %dx%d)" % [mode_txt, total_used, total_slots, GameState.building_size(b).x, GameState.building_size(b).y], 26, UiKit.TEXT))

	if has_pair:
		for gb in group:
			var g_lbl: Label = _lbl("Edificio Nv.%d (%d/%d ranuras, velocidad %d%%):" % [
				int(gb.get("level", 1)), GameState.slots_used(gb), GameState.slots_of(gb),
				roundi(float(GameData.PROD_SPEED_MULT[clampi(int(gb.get("level", 1)), 1, 3) - 1]) * 100.0),
			], 21, UiKit.GOLD if int(gb["uid"]) == uid else UiKit.MUTED)
			body.add_child(g_lbl)
			body.add_child(_make_slots_row(gb, parallel))
	else:
		body.add_child(_make_slots_row(b, parallel))

	var actions: HBoxContainer = UiKit.hbox(12)
	var ready_total: int = GameState.combined_ready_count(btype) if has_pair else ready.size()
	if ready_total > 0:
		var take: Button = UiKit.button("Recoger (%d)" % ready_total, UiKit.GOLD, Vector2(260.0, 68.0), 27)
		take.pressed.connect(_collect_ready)
		actions.add_child(take)
	if not queue.is_empty():
		_speed_btn = UiKit.button("", UiKit.GREEN, Vector2(300.0, 68.0), 25)
		_speed_btn.pressed.connect(_speedup)
		actions.add_child(_speed_btn)
		var ad: Button = UiKit.button("Anuncio (-%s)" % UiKit.fmt_time(Monetization.AD_SKIP_SECONDS), UiKit.BLUE, Vector2(300.0, 68.0), 24)
		ad.pressed.connect(_watch_ad)
		actions.add_child(ad)
	if int(b.get("extra_slots", 0)) < GameState.max_extra_slots_of(b):
		var more: Button = UiKit.button("+1 ranura (%d Diam.)" % GameState.extra_slot_cost(b), UiKit.GRAY, Vector2(280.0, 68.0), 23)
		more.pressed.connect(_buy_slot)
		actions.add_child(more)
	if not GameState.has_prod_speed_boost():
		var bv: Button = UiKit.button("Vídeo: x2 Vel (15m)", Color(0.18, 0.56, 0.72), Vector2(260.0, 68.0), 21)
		bv.pressed.connect(_ad_prod_boost)
		actions.add_child(bv)
	if not GameState.has_temp_slots_boost():
		var sv: Button = UiKit.button("Vídeo: +%d esp (15m)" % GameData.AD_TEMP_SLOTS, Color(0.24, 0.50, 0.68), Vector2(270.0, 68.0), 21)
		sv.pressed.connect(_ad_temp_slots)
		actions.add_child(sv)
	body.add_child(actions)
	if GameState.has_prod_speed_boost() or GameState.has_temp_slots_boost() or GameState.has_premium_pass():
		var perks: Array = []
		if GameState.has_premium_pass():
			perks.append("Pase Premium (+15% vel, +1 esp)")
		if GameState.has_prod_speed_boost():
			perks.append("Vídeo x2 vel (%s)" % UiKit.fmt_time(GameState.ad_boost_until - GameState.now()))
		if GameState.has_temp_slots_boost():
			perks.append("Vídeo +%d espacios (%s)" % [GameData.AD_TEMP_SLOTS, UiKit.fmt_time(GameState.ad_slots_until - GameState.now())])
		body.add_child(_lbl("Ventajas activas: " + "  ·  ".join(perks), 21, Color(0.45, 0.88, 1.0)))

	body.add_child(_lbl("Producir:" + (" (se asigna primero al edificio de mayor nivel)" if has_pair else ""), 26, UiKit.TEXT))
	var ref_b: Dictionary = group[0] if has_pair else b
	var goods: HBoxContainer = UiKit.hbox(14)
	for g in GameState.production_goods(b):
		goods.add_child(_good_card(ref_b, g, total_used >= total_slots))
	body.add_child(goods)

	if GameState.can_upgrade_prod(b):
		var cur_lv: int = int(b.get("level", 1))
		var next_lv: int = cur_lv + 1
		var up: Dictionary = GameData.prod_upgrade_data(btype, cur_lv)
		var req_plv: int = int(up.get("level", 1))
		var req_admin: int = int(up["admin"])
		var have_admin: int = int(GameState.stats.get("admin", 0))
		var cost_c: int = int(up["coins"])
		var need_g: Dictionary = up["goods"]
		var next_sz: Vector2i = GameData.size_of(btype, next_lv)
		var space_ok: bool = GameState.can_grow_building(uid, next_lv)
		var plv_ok: bool = GameState.level >= req_plv
		var admin_ok: bool = have_admin >= req_admin
		var coins_ok: bool = GameState.coins >= cost_c
		var goods_ok: bool = GameState.has_goods(need_g)
		var spd_pct: int = 20 if next_lv == 2 else 50
		var bonus_s: int = 2 if next_lv == 2 else 3
		var box_up: PanelContainer = UiKit.panel(Color(0.14, 0.20, 0.27), 16, 12.0)
		var v_up: VBoxContainer = UiKit.vbox(8)
		box_up.add_child(v_up)
		v_up.add_child(_lbl("Mejorar al nivel %d (crece a %dx%d · -%d%% tiempo · +%d ranuras gratis y +%d Diamantes):" % [
			next_lv, next_sz.x, next_sz.y, spd_pct, bonus_s, bonus_s,
		], 24, UiKit.GOLD))
		var req_row: HFlowContainer = HFlowContainer.new()
		req_row.add_theme_constant_override("h_separation", 22)
		req_row.add_theme_constant_override("v_separation", 6)
		req_row.add_child(_lbl("%s Nivel %d" % ["✔" if plv_ok else "✘", req_plv], 22, UiKit.GREEN if plv_ok else UiKit.RED))
		req_row.add_child(_lbl("%s Cap. admin: %d / %d" % ["✔" if admin_ok else "✘", have_admin, req_admin], 22, UiKit.GREEN if admin_ok else UiKit.RED))
		req_row.add_child(_lbl("%s Monedas: %s" % ["✔" if coins_ok else "✘", UiKit.fmt_num(cost_c)], 22, UiKit.GREEN if coins_ok else UiKit.RED))
		var sp_txt: String = "✔ Espacio libre (%dx%d)" % [next_sz.x, next_sz.y] if space_ok else "✘ Falta espacio libre (%dx%d): despeja o mueve" % [next_sz.x, next_sz.y]
		req_row.add_child(_lbl(sp_txt, 22, UiKit.GREEN if space_ok else UiKit.RED))
		v_up.add_child(req_row)
		var g_row: HBoxContainer = UiKit.hbox(10)
		for g in need_g:
			g_row.add_child(UiKit.good_chip(g, int(need_g[g]), GameState.good_count(g)))
		g_row.add_child(UiKit.spacer())
		var up_btn: Button = UiKit.button("Mejorar (%dx%d)" % [next_sz.x, next_sz.y], UiKit.GREEN, Vector2(260.0, 64.0), 25)
		up_btn.disabled = not (plv_ok and admin_ok and space_ok and coins_ok and goods_ok)
		up_btn.pressed.connect(_upgrade_prod)
		g_row.add_child(up_btn)
		v_up.add_child(g_row)
		body.add_child(box_up)
	else:
		body.add_child(_lbl("Nivel máximo alcanzado (4x4 · -50% tiempo de producción)", 24, UiKit.GREEN))


func _make_slots_row(b: Dictionary, parallel: bool) -> Control:
	var sc: ScrollContainer = UiKit.scroll(true, Vector2(0.0, 108.0))
	var row: HBoxContainer = UiKit.hbox(10)
	sc.add_child(row)
	var slots: int = GameState.slots_of(b)
	var ready: Array = b["ready"]
	var queue: Array = b["queue"]
	for i in range(slots):
		row.add_child(_slot_card(int(b["uid"]), i, ready, queue, parallel))
	return sc


func _upgrade_prod() -> void:
	GameState.upgrade_prod_building(uid)


func _slot_card(b_uid: int, i: int, ready: Array, queue: Array, parallel: bool) -> Control:
	if i < ready.size():
		var g_id: String = String(ready[i])
		var take_btn: Button = UiKit.button("%s\nTocar: recoger" % GameData.GOODS[g_id]["name"], UiKit.GREEN, Vector2(200.0, 96.0), 24)
		var ic: Texture2D = Art.good_icon(g_id)
		if ic != null:
			take_btn.icon = ic
			take_btn.expand_icon = true
		take_btn.pressed.connect(_collect_slot.bind(b_uid, i))
		return take_btn
	var card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 14, 10.0)
	card.custom_minimum_size = Vector2(180.0, 96.0)
	var v: VBoxContainer = UiKit.vbox(6)
	card.add_child(v)
	if i - ready.size() < queue.size():
		var qi: int = i - ready.size()
		v.add_child(_lbl(GameData.GOODS[queue[qi]]["name"], 24, UiKit.TEXT))
		if parallel or qi == 0:
			var bar: ProgressBar = UiKit.progress(UiKit.GOLD, 14.0)
			var lbl: Label = _lbl("", 20)
			v.add_child(bar)
			v.add_child(lbl)
			_slot_bars.append({"uid": b_uid, "bar": bar, "label": lbl, "qi": qi})
		else:
			v.add_child(_lbl("En cola", 20))
	else:
		v.add_child(_lbl("Libre", 24, UiKit.MUTED))
	return card


func _good_card(b: Dictionary, g: String, group_full: bool = false) -> Control:
	var data: Dictionary = GameData.GOODS[g]
	var card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 16, 14.0)
	card.custom_minimum_size = Vector2(300.0, 0.0)
	var v: VBoxContainer = UiKit.vbox(8)
	card.add_child(v)
	var head: HBoxContainer = UiKit.hbox(10)
	head.add_child(_lbl(data["name"], 28, UiKit.TEXT))
	head.add_child(UiKit.spacer())
	head.add_child(_lbl(UiKit.fmt_time(GameState.prod_duration(b, g)), 24))
	v.add_child(head)
	var need: Dictionary = data["need"]
	if need.is_empty():
		v.add_child(_lbl("Materia prima (sin ingredientes)", 22))
	else:
		var chips: HFlowContainer = HFlowContainer.new()
		chips.add_theme_constant_override("h_separation", 8)
		chips.add_theme_constant_override("v_separation", 8)
		for n in need:
			chips.add_child(UiKit.good_chip(n, int(need[n]), GameState.good_count(n)))
		v.add_child(chips)
	var go: Button = UiKit.button("Producir", UiKit.GREEN, Vector2(0.0, 64.0), 26)
	go.disabled = group_full
	go.pressed.connect(_queue.bind(g))
	v.add_child(go)
	return card


func _queue(g: String) -> void:
	if not GameState.buildings.has(uid):
		return
	var btype: String = String(GameState.buildings[uid]["type"])
	GameState.queue_good_group(btype, g)


func _collect_ready() -> void:
	if not GameState.buildings.has(uid):
		return
	var btype: String = String(GameState.buildings[uid]["type"])
	GameState.collect_ready_group(btype)


func _collect_slot(b_uid: int, idx: int) -> void:
	if not GameState.buildings.has(b_uid):
		return
	if GameState.has_method("collect_one_ready"):
		GameState.call("collect_one_ready", b_uid, idx)
	else:
		GameState.collect_ready(b_uid, true)
	refresh()


func _buy_slot() -> void:
	GameState.buy_extra_slot(uid)


# --- Servicios, utilidades, especializaciones, transporte y ayuntamiento ---------------
func _build_service(_b: Dictionary, d: Dictionary) -> void:
	var sid: String = d["service"]
	var cap: int = int((GameState.stats.get("svc_cap", {}) as Dictionary).get(sid, 0))
	var dem: int = int(GameState.stats.get("pop", 0))
	var good: bool = cap >= dem
	body.add_child(_lbl("Servicio de %s (funciona por capacidad de habitantes, como la electricidad)." % GameData.SERVICE_NAMES[sid], 26))
	body.add_child(_lbl("Capacidad base de esta instalación: %d habitantes (req. %d pts Admin. Serv.)" % [int(d["capacity"]), int(d.get("svc_admin_req", 0))], 26, UiKit.TEXT))
	body.add_child(_lbl("Ciudad: %d cubiertos / %d habitantes" % [cap, dem], 30, UiKit.GREEN if good else UiKit.RED))
	var sa_ok: bool = bool(GameState.stats.get("svc_admin_ok", true))
	if not sa_ok:
		var sas: int = int(GameState.stats.get("svc_admin_supply", 0))
		var sad: int = int(GameState.stats.get("svc_admin_demand", 0))
		var sf: int = roundi(float(GameState.stats.get("svc_admin_factor", 1.0)) * 100.0)
		body.add_child(_warn("Faltan Oficinas Administrativas (%d / %d pts): servicios operando al %d%%." % [sas, sad, sf]))
	if not good:
		body.add_child(_lbl("Capacidad insuficiente: construye otro edificio de %s para cubrir a toda la población." % GameData.SERVICE_NAMES[sid], 24, UiKit.RED))


func _build_utility(d: Dictionary) -> void:
	var u: String = String(d["utility"])
	var uinfo: Dictionary = (GameState.stats.get("util", {}) as Dictionary).get(u, {})
	var supply: int = int(uinfo.get("supply", 0))
	var demand: int = int(uinfo.get("demand", 0))
	var ok: bool = supply >= demand
	body.add_child(_lbl("%s · Capacidad de esta instalación: %d habitantes" % [GameData.UTILITIES[u]["name"], int(d["capacity"])], 26))
	body.add_child(_lbl("Ciudad: %d suministrados / %d necesarios" % [supply, demand], 30, UiKit.GREEN if ok else UiKit.RED))
	if d.has("pollution"):
		body.add_child(_lbl("Contamina en un radio de %.1f casillas: aléjala de las viviendas." % float(d["pollution"]["r"]), 24, Color("f2a33a")))
	if not ok:
		body.add_child(_lbl("Falta suministro: la felicidad y los impuestos bajan.", 24, UiKit.RED))


func _build_special(d: Dictionary) -> void:
	var pct: int = roundi(float(d.get("boost", 0.0)) * 100.0)
	if d.has("capacity"):
		var lcap: int = int(GameState.stats.get("leisure_cap", 0))
		var ldem: int = int(GameState.stats.get("leisure_demand", 0))
		var lraw: int = roundi(float(GameState.stats.get("leisure_raw", 0.0)) * 100.0)
		var leff: int = roundi(float(GameState.stats.get("leisure_boost", 0.0)) * 100.0)
		var ok: bool = lcap >= ldem
		body.add_child(_lbl("Ocio global acumulativo (%dx%d): aporta +%d%% felicidad/impuestos y cubre hasta %d hab." % [
			int(d["size"].x), int(d["size"].y), pct, int(d["capacity"]),
		], 26, UiKit.GREEN))
		body.add_child(_lbl("Cobertura de ocio global: %d / %d hab.  ·  Bonus activo: +%d%% (instalado: +%d%%)" % [lcap, ldem, leff, lraw], 24, UiKit.GREEN if ok else UiKit.GOLD))
		if not ok:
			body.add_child(_lbl("Construye más instalaciones de ocio grandes para cubrir al 100% de tus habitantes.", 23, UiKit.MUTED))
	else:
		var cat: String = String(d.get("cat", ""))
		if cat == "educacion":
			var hp: int = roundi(float(d.get("happy_bonus", 0.0)) * 100.0)
			body.add_child(_lbl("Educación por radio (%d casillas): aumenta la felicidad (+%d%%) y +%d%% los impuestos." % [
				int(d["radius"]), hp, pct,
			], 26, UiKit.GREEN))
		else:
			body.add_child(_lbl("Efecto local por radio: aumenta un +%d%% la felicidad e impuestos de las casas a %d casillas." % [pct, int(d["radius"])], 26, UiKit.GREEN))
	if not bool(GameState.stats.get("tech_ok", true)) and d.has("tech_req"):
		var ts: int = int(GameState.stats.get("tech_supply", 0))
		var td: int = int(GameState.stats.get("tech_demand", 0))
		var tf: int = roundi(float(GameState.stats.get("tech_factor", 1.0)) * 100.0)
		body.add_child(_warn("Falta red de telecomunicaciones (%d / %d pts · Oficinas Futuristas): funcionando al %d%%." % [ts, td, tf]))
	if d.has("tourism"):
		var tpts: int = int(d["tourism"])
		var city_t: int = int(GameState.stats.get("tourism", 0))
		body.add_child(_lbl("Turismo: este edificio aporta +%d pts (Total ciudad: %d pts · Nivel turístico %d)." % [
			tpts, city_t, int(GameState.stats.get("tourism_level", 0)),
		], 24, Color("47d1eb")))
	if d.has("green"):
		body.add_child(_lbl("Además limpia la contaminación del aire cercano.", 24, UiKit.TEXT))
	if d.has("pollution"):
		body.add_child(_lbl("Contamina en un radio de %.1f casillas: aléjalo de las viviendas." % float(d["pollution"]["r"]), 24, Color("f2a33a")))


func _build_transit(_b: Dictionary, d: Dictionary) -> void:
	var ttype: String = String(d.get("transit_type", "bus"))
	var pct: int = roundi(float(d["transit"]) * 100.0)
	var hub_ok: bool = GameState.has_transit_hub(ttype, true)
	var req_name: String = "Central de autobuses"
	if ttype == "metro":
		req_name = "Estación central de metro"
	elif ttype == "tren":
		req_name = "Estación central de tren"
	body.add_child(_lbl("Cobertura en radio de %d casillas: reduce un %d%% el tráfico de las casas dentro del área (no acumulable; metro -50%% > tren -45%% > bus -20%%)." % [
		int(d.get("radius", 6)), pct,
	], 26, UiKit.BLUE, true))
	if d.has("tourism"):
		var tpts: int = int(d["tourism"])
		var city_t: int = int(GameState.stats.get("tourism", 0))
		body.add_child(_lbl("Turismo: este edificio aporta +%d pts (Total ciudad: %d pts · Nivel turístico %d)." % [
			tpts, city_t, int(GameState.stats.get("tourism_level", 0)),
		], 24, Color("47d1eb")))
	if ttype == "tren":
		body.add_child(_lbl("Conectada a una vía férrea del Desierto, permite la llegada de ciudadanos hacia las carreteras cercanas.", 23, UiKit.TEXT, true))
	if not bool(GameState.stats.get("tech_ok", true)) and d.has("tech_req"):
		var ts: int = int(GameState.stats.get("tech_supply", 0))
		var td: int = int(GameState.stats.get("tech_demand", 0))
		var tf: int = roundi(float(GameState.stats.get("tech_factor", 1.0)) * 100.0)
		body.add_child(_warn("Telecomunicaciones insuficientes (%d / %d pts): transporte al %d%%." % [ts, td, tf]))
	if hub_ok:
		body.add_child(_lbl("✔ %s operativa: parada activa." % req_name, 25, UiKit.GREEN))
	else:
		body.add_child(_warn("Inactiva: necesita una %s construida y conectada a una carretera para funcionar." % req_name))


func _build_transit_hub(d: Dictionary) -> void:
	var ttype: String = String(d.get("transit_type", "bus"))
	var stop_txt: String = "paradas de autobús (-20% tráfico)"
	if ttype == "metro":
		stop_txt = "paradas de metro (-50% tráfico)"
	elif ttype == "tren":
		stop_txt = "estaciones de tren (-45% tráfico y turismo)"
	body.add_child(_lbl("Central de transporte: no reduce tráfico por sí misma, pero habilita construir %s en todo el mapa." % stop_txt, 26, UiKit.BLUE, true))
	if d.has("boost") and d.has("capacity"):
		var pct: int = roundi(float(d.get("boost", 0.0)) * 100.0)
		body.add_child(_lbl("Atractivo global (%dx%d): aporta +%d%% felicidad/impuestos y cubre hasta %d hab." % [
			int(d["size"].x), int(d["size"].y), pct, int(d["capacity"]),
		], 25, UiKit.GREEN))
	if d.has("tourism"):
		var tpts: int = int(d["tourism"])
		var city_t: int = int(GameState.stats.get("tourism", 0))
		body.add_child(_lbl("Turismo: este edificio aporta +%d pts (Total ciudad: %d pts · Nivel turístico %d)." % [
			tpts, city_t, int(GameState.stats.get("tourism_level", 0)),
		], 24, Color("47d1eb")))
	if ttype == "tren":
		body.add_child(_lbl("Conectada a una vía férrea del Desierto, conecta la vía férrea con las carreteras adyacentes.", 23, UiKit.TEXT, true))
	if not bool(GameState.stats.get("tech_ok", true)) and d.has("tech_req"):
		var ts: int = int(GameState.stats.get("tech_supply", 0))
		var td: int = int(GameState.stats.get("tech_demand", 0))
		body.add_child(_warn("Construye Oficinas Futuristas para cubrir los %d/%d pts de Telecomunicaciones." % [ts, td]))


func _build_hall(b: Dictionary) -> void:
	var s: Dictionary = GameState.stats
	var pop: int = int(s.get("pop", 0))
	var hap: int = int(s.get("happiness", 0))
	body.add_child(_lbl("%s  ·  Población: %d  ·  Felicidad: %d%%  ·  Impuestos: %d%%" % [
		GameState.city_title(), pop, hap, int(GameState.tax_data()["pct"]),
	], 29, UiKit.TEXT))
	var reward: int = GameState.special_reward_amount(b)
	body.add_child(_lbl("Colecta especial cada 24 h (según felicidad 0-100%%): %s monedas." % UiKit.fmt_num(reward), 26, UiKit.GOLD))
	if bool(b.get("reward_ready", false)):
		var col_btn: Button = UiKit.button("Recolectar recompensa (%s monedas)" % UiKit.fmt_num(reward), UiKit.GOLD, Vector2(0.0, 72.0), 27)
		col_btn.disabled = reward <= 0
		col_btn.pressed.connect(_collect_special)
		body.add_child(col_btn)
	else:
		_status_label = _lbl("", 24, UiKit.MUTED)
		body.add_child(_status_label)
	var nxt: Dictionary = GameState.next_milestone()
	if not nxt.is_empty():
		body.add_child(_lbl("Próximo hito: %s (%d / %d habitantes)" % [nxt["name"], pop, int(nxt["pop"])], 25, UiKit.TEXT))
	var btn: Button = UiKit.button("Abrir Políticas, Impuestos e Hitos", UiKit.BLUE, Vector2(0.0, 72.0), 26)
	btn.pressed.connect(_open_policies)
	body.add_child(btn)


func _build_tourism_agency(b: Dictionary) -> void:
	var s: Dictionary = GameState.stats
	var tpts: int = int(s.get("tourism", 0))
	var tlv: int = int(s.get("tourism_level", 0))
	var diam: int = GameState.special_reward_amount(b)
	body.add_child(_lbl("Puntos de turismo totales: %d pts  ·  Nivel turístico: %d" % [tpts, tlv], 29, Color("47d1eb")))
	body.add_child(_lbl("Recompensa cada 24 h: %d Diamantes (construye locales de Ocio, viviendas de turismo y atracciones para subir de nivel)." % diam, 25, UiKit.TEXT, true))
	if not bool(s.get("tech_ok", true)):
		var ts: int = int(s.get("tech_supply", 0))
		var td: int = int(s.get("tech_demand", 0))
		var tf: int = roundi(float(s.get("tech_factor", 1.0)) * 100.0)
		body.add_child(_warn("Red de telecomunicaciones insuficiente (%d / %d pts): turismo de ocio al %d%%." % [ts, td, tf]))
	if bool(b.get("reward_ready", false)):
		var col_btn: Button = UiKit.button("Recolectar %d Diamantes" % diam, Color("1aa6c9"), Vector2(0.0, 72.0), 27)
		col_btn.disabled = diam <= 0
		col_btn.pressed.connect(_collect_special)
		body.add_child(col_btn)
	else:
		_status_label = _lbl("", 24, UiKit.MUTED)
		body.add_child(_status_label)


func _collect_special() -> void:
	if GameState.collect_special_reward(uid):
		refresh()


func _open_policies() -> void:
	policies_requested.emit()
	close()


# --- Acciones comunes --------------------------------------------------------------------------------
func _actions(d: Dictionary) -> Control:
	var row: HBoxContainer = UiKit.hbox(14)
	if GameState.buildings.has(uid):
		var move: Button = UiKit.button("Mover", UiKit.BLUE, Vector2(220.0, 70.0), 28)
		move.pressed.connect(_move)
		row.add_child(move)
	row.add_child(UiKit.spacer())
	if GameState.can_demolish(uid):
		var refund: int = int(float(d["cost"]) * GameData.DEMOLISH_REFUND)
		var label: String = "Confirmar demolición (+%d)" % refund if _confirm_demolish else "Demoler"
		var del: Button = UiKit.button(label, UiKit.RED, Vector2(300.0, 70.0), 26)
		del.pressed.connect(_demolish)
		row.add_child(del)
	return row


func _move() -> void:
	move_requested.emit(uid)
	close()


func _demolish() -> void:
	if not _confirm_demolish:
		_confirm_demolish = true
		refresh()
		return
	GameState.demolish_building(uid)
	close()


# --- Actualizacion por tick (solo textos y barras) -----------------------------------------------------
func update_dynamic() -> void:
	if not GameState.buildings.has(uid):
		return
	var b: Dictionary = GameState.buildings[uid]
	var d: Dictionary = GameData.BUILDINGS[b["type"]]
	if not GameState.is_built(b):
		var left: float = GameState.build_time_left(b)
		if _status_label != null:
			_status_label.text = "En construcción: " + UiKit.fmt_time(left)
		if _main_bar != null:
			_main_bar.value = 1.0 - left / maxf(1.0, float(d["time"]))
		if _speed_btn != null:
			_speed_btn.text = "Acelerar (%d Diam.)" % GameState.speedup_cost(left)
		return
	var kind: String = d["kind"]
	if (kind == "house" or kind == "office") and _status_label != null:
		var wait: float = maxf(0.0, float(b["tax_at"]) - GameState.now())
		_status_label.text = "Próximo cobro de impuestos en " + UiKit.fmt_time(wait)
	elif (kind == "hall" or kind == "tourism_agency") and _status_label != null:
		var wait_r: float = maxf(0.0, float(b.get("reward_at", 0.0)) - GameState.now())
		_status_label.text = "Próxima colecta (24h) disponible en " + UiKit.fmt_time(wait_r)
	elif kind == "factory" or kind == "shop":
		for entry in _slot_bars:
			var buid: int = int(entry.get("uid", uid))
			if not GameState.buildings.has(buid):
				continue
			var sb: Dictionary = GameState.buildings[buid]
			var qi: int = int(entry["qi"])
			var bar: ProgressBar = entry["bar"]
			var lbl: Label = entry["label"]
			if is_instance_valid(bar):
				bar.value = GameState.slot_progress(sb, qi)
			if is_instance_valid(lbl):
				lbl.text = UiKit.fmt_time(GameState.slot_time_left(sb, qi))
		if _speed_btn != null:
			var max_left: float = GameState.head_time_left(b)
			if GameState.is_parallel(b):
				var q: Array = b["queue"]
				for i in range(q.size()):
					max_left = maxf(max_left, GameState.slot_time_left(b, i))
			_speed_btn.text = "Acelerar (%d Diam.)" % GameState.speedup_cost(max_left)
