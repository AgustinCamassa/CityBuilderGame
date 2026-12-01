extends ModalBase
## Centro de Tienda y Monetizacion:
## - Tienda (lotes reales de Gemas/Diamantes y Monedas + Suscripcion Premium)
## - Pase de Alcalde (Freemium + Premium por suscripcion, 20 niveles)
## - Continuidad Diaria (30 dias con bonus semanal, quincenal y mensual) + Cofre Semanal
## - Videos Recompensados (max 5/dia: Boost x2, +2 espacios temporales, Diamantes, Monedas)

var _tab: int = 0
var _tabs_row: HBoxContainer
var _content: VBoxContainer


func _init(p_tab: int = 0) -> void:
	_tab = clampi(p_tab, 0, 3)
	title = "Tienda, Pase y Recompensas"
	panel_width = 1620.0


func _build() -> void:
	_tabs_row = UiKit.hbox(10)
	body.add_child(_tabs_row)
	_content = UiKit.vbox(12)
	_content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	body.add_child(_content)


func refresh() -> void:
	if _tabs_row == null or _content == null:
		return
	UiKit.clear(_tabs_row)
	UiKit.clear(_content)
	var pass_u: int = GameState.unclaimed_pass_count()
	var d_u: int = (1 if GameState.can_claim_daily() else 0) + (1 if GameState.can_open_weekly_chest() else 0)
	var ads_left: int = GameState.gem_ads_remaining_today()
	var tab_defs: Array = [
		{"id": 0, "lbl": "Tienda (Lotes)"},
		{"id": 1, "lbl": "Pase de Alcalde (%d)" % pass_u if pass_u > 0 else "Pase de Alcalde"},
		{"id": 2, "lbl": "Diario y Cofre (%d)" % d_u if d_u > 0 else "Diario y Cofre"},
		{"id": 3, "lbl": "Vídeos (%d/%d gemas)" % [ads_left, GameData.AD_DAILY_LIMIT]},
	]
	for td in tab_defs:
		var idx: int = int(td["id"])
		var btn: Button = UiKit.button(String(td["lbl"]), UiKit.BLUE if _tab == idx else UiKit.GRAY, Vector2(0.0, 62.0), 23)
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.pressed.connect(_set_tab.bind(idx))
		_tabs_row.add_child(btn)

	match _tab:
		0:
			_build_store_tab()
		1:
			_build_pass_tab()
		2:
			_build_daily_chest_tab()
		3:
			_build_videos_tab()


func _set_tab(t: int) -> void:
	_tab = t
	refresh()


func update_dynamic() -> void:
	pass


# --- TAB 0: Tienda de Lotes (Diamantes/Gemas, Monedas y Suscripcion) -----------------
func _build_store_tab() -> void:
	if Monetization.demo_mode:
		var note: PanelContainer = UiKit.panel(Color(0.36, 0.30, 0.10), 14, 10.0)
		note.add_child(UiKit.label("MODO DEMO: las compras y suscripciones se simulan al instante sin cobro real.", 22, UiKit.TEXT))
		_content.add_child(note)

	var sc: ScrollContainer = UiKit.scroll(false, Vector2(0.0, 500.0))
	sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var v: VBoxContainer = UiKit.vbox(14)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(v)
	_content.add_child(sc)

	# Banner Suscripcion Pase Premium
	var sub_p: PanelContainer = UiKit.panel(Color(0.28, 0.22, 0.08), 18, 14.0)
	var sub_row: HBoxContainer = UiKit.hbox(16)
	sub_p.add_child(sub_row)
	var sub_txt: VBoxContainer = UiKit.vbox(4)
	sub_txt.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var spk: Dictionary = Monetization.PASS_SUB_PACK
	sub_txt.add_child(UiKit.label(String(spk["name"]), 28, UiKit.GOLD))
	var sub_desc: Label = UiKit.label(String(spk["desc"]), 22, UiKit.TEXT)
	sub_desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	sub_txt.add_child(sub_desc)
	sub_row.add_child(sub_txt)
	if GameState.has_premium_pass():
		var days_left: int = maxi(1, ceili((GameState.pass_premium_until - GameState.now()) / 86400.0))
		var b_act: Button = UiKit.button("Suscripción activa (%d días)" % days_left, UiKit.GREEN, Vector2(360.0, 74.0), 23)
		b_act.pressed.connect(_set_tab.bind(1))
		sub_row.add_child(b_act)
	else:
		var b_sub: Button = UiKit.button("Suscribirse  %s" % String(spk["price"]), UiKit.GOLD, Vector2(360.0, 74.0), 25)
		b_sub.pressed.connect(_buy.bind(String(spk["id"])))
		sub_row.add_child(b_sub)
	v.add_child(sub_p)

	# Lotes de Gemas / Diamantes
	v.add_child(UiKit.label("Lotes de Diamantes (Gemas)", 27, Color(0.45, 0.88, 1.0)))
	var packs: HBoxContainer = UiKit.hbox(12)
	for p in Monetization.PACKS:
		packs.add_child(_pack_card(p, true))
	v.add_child(packs)

	# Lotes de Monedas con dinero real
	v.add_child(UiKit.label("Lotes de Monedas", 27, UiKit.GOLD))
	var cpacks: HBoxContainer = UiKit.hbox(12)
	for cp in Monetization.COIN_PACKS:
		cpacks.add_child(_pack_card(cp, false))
	v.add_child(cpacks)

	# Canjes rapidos con Diamantes
	v.add_child(UiKit.label("Canjes rápidos con Diamantes", 25, UiKit.MUTED))
	var row: HBoxContainer = UiKit.hbox(14)
	var ex1: Button = UiKit.button("5 Diamantes -> 1.000 monedas", UiKit.GRAY, Vector2(0.0, 68.0), 23)
	ex1.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ex1.disabled = GameState.simcash < 5
	ex1.pressed.connect(_exchange.bind(5, 1000))
	row.add_child(ex1)
	var ex2: Button = UiKit.button("20 Diamantes -> 5.000 monedas", UiKit.GRAY, Vector2(0.0, 68.0), 23)
	ex2.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ex2.disabled = GameState.simcash < 20
	ex2.pressed.connect(_exchange.bind(20, 5000))
	row.add_child(ex2)
	v.add_child(row)


func _pack_card(p: Dictionary, is_gems: bool) -> Control:
	var card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 18, 14.0)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var v: VBoxContainer = UiKit.vbox(8)
	card.add_child(v)
	var badge: String = String(p.get("badge", ""))
	var hdr: String = String(p["name"]) if badge == "" else "%s (%s)" % [String(p["name"]), badge]
	v.add_child(UiKit.label(hdr, 22, UiKit.GOLD if badge != "" else UiKit.TEXT, HORIZONTAL_ALIGNMENT_CENTER))
	var amount: HBoxContainer = UiKit.hbox(8)
	amount.alignment = BoxContainer.ALIGNMENT_CENTER
	amount.add_child(IconBadge.new("simcash" if is_gems else "coin", 40.0))
	var val_str: String = str(int(p["simcash"])) if is_gems else UiKit.fmt_num(int(p["coins"]))
	var val_col: Color = Color(0.45, 0.88, 1.0) if is_gems else UiKit.GOLD
	amount.add_child(UiKit.label(val_str, 40, val_col))
	v.add_child(amount)
	var buy: Button = UiKit.button("Comprar  " + String(p["price"]), UiKit.GREEN, Vector2(0.0, 66.0), 24)
	buy.pressed.connect(_buy.bind(String(p["id"])))
	v.add_child(buy)
	return card


# --- TAB 1: Pase de Alcalde (Freemium y Premium por suscripcion) --------------------
func _build_pass_tab() -> void:
	var lv: int = GameState.pass_level()
	var total_lv: int = GameData.PASS_TIERS.size()
	var prem: bool = GameState.has_premium_pass()

	var head: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 16, 12.0)
	var hv: VBoxContainer = UiKit.vbox(6)
	head.add_child(hv)
	var top_r: HBoxContainer = UiKit.hbox(14)
	top_r.add_child(UiKit.label("Nivel del Pase: %d / %d  ·  Puntos: %d" % [lv, total_lv, GameState.pass_points], 27, UiKit.GOLD))
	top_r.add_child(UiKit.spacer())
	if prem:
		var dleft: int = maxi(1, ceili((GameState.pass_premium_until - GameState.now()) / 86400.0))
		top_r.add_child(UiKit.label("SUSCRIPCIÓN PREMIUM ACTIVA (%d días)" % dleft, 23, UiKit.GREEN))
	else:
		var b_p: Button = UiKit.button("Activar Premium (4,99 €/mes)", UiKit.GOLD, Vector2(360.0, 56.0), 22)
		b_p.pressed.connect(_buy.bind(String(Monetization.PASS_SUB_PACK["id"])))
		top_r.add_child(b_p)
	hv.add_child(top_r)

	var next_pts: int = int(GameData.PASS_TIERS[mini(lv, total_lv - 1)]["pts"])
	var bar: ProgressBar = UiKit.progress(UiKit.GOLD, 16.0)
	bar.value = 1.0 if lv >= total_lv else clampf(float(GameState.pass_points) / float(maxi(1, next_pts)), 0.0, 1.0)
	hv.add_child(bar)
	hv.add_child(UiKit.label("Gana puntos: Recoger bienes (+2), Resolver incidentes (+10), Pedidos (+15), Mejorar casas/oficinas (+20/+25), Mejorar fábricas/tiendas (+40).", 20, UiKit.MUTED))
	_content.add_child(head)

	var sc: ScrollContainer = UiKit.scroll(false, Vector2(0.0, 500.0))
	sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var rows: VBoxContainer = UiKit.vbox(8)
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(rows)
	_content.add_child(sc)

	for i in range(total_lv):
		rows.add_child(_pass_tier_row(i, prem))


func _fmt_bundle(b: Dictionary) -> String:
	var p: Array = []
	if int(b.get("coins", 0)) > 0:
		p.append("%s monedas" % UiKit.fmt_num(int(b["coins"])))
	if int(b.get("simcash", 0)) > 0:
		p.append("%d Diam." % int(b["simcash"]))
	if int(b.get("items", 0)) > 0:
		p.append("%d mat. exp." % int(b["items"]))
	return " + ".join(p)


func _pass_tier_row(idx: int, prem_active: bool) -> Control:
	var t: Dictionary = GameData.PASS_TIERS[idx]
	var req_pts: int = int(t["pts"])
	var unlocked: bool = GameState.pass_points >= req_pts
	var bg: Color = Color(0.18, 0.28, 0.22) if unlocked else UiKit.PANEL_LIGHT
	var p: PanelContainer = UiKit.panel(bg, 14, 10.0)
	var h: HBoxContainer = UiKit.hbox(14)
	p.add_child(h)

	var lv_lbl: Label = UiKit.label("Niv. %d\n(%d pts)" % [idx + 1, req_pts], 21, UiKit.GOLD if unlocked else UiKit.MUTED, HORIZONTAL_ALIGNMENT_CENTER)
	lv_lbl.custom_minimum_size = Vector2(130.0, 0.0)
	h.add_child(lv_lbl)

	# Pista Freemium
	var f_box: HBoxContainer = UiKit.hbox(10)
	f_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	f_box.add_child(UiKit.label("Gratis: " + _fmt_bundle(t["free"]), 22, UiKit.TEXT))
	f_box.add_child(UiKit.spacer())
	var f_claimed: bool = bool(GameState.pass_free_claimed.get(str(idx), false))
	var bf: Button
	if f_claimed:
		bf = UiKit.button("✔", UiKit.GRAY, Vector2(130.0, 52.0), 20)
		bf.disabled = true
	elif unlocked:
		bf = UiKit.button("Reclamar", UiKit.GREEN, Vector2(150.0, 52.0), 21)
		bf.pressed.connect(_claim_pass.bind(idx, false))
	else:
		bf = UiKit.button("Bloq.", UiKit.GRAY, Vector2(130.0, 52.0), 20)
		bf.disabled = true
	f_box.add_child(bf)
	h.add_child(f_box)

	# Pista Premium (Suscripcion)
	var p_box: HBoxContainer = UiKit.hbox(10)
	p_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p_box.add_child(UiKit.label("Premium: " + _fmt_bundle(t["prem"]), 22, UiKit.GOLD))
	p_box.add_child(UiKit.spacer())
	var p_claimed: bool = bool(GameState.pass_prem_claimed.get(str(idx), false))
	var bp: Button
	if p_claimed:
		bp = UiKit.button("✔", UiKit.GRAY, Vector2(150.0, 52.0), 20)
		bp.disabled = true
	elif unlocked and prem_active:
		bp = UiKit.button("Reclamar", UiKit.GOLD, Vector2(160.0, 52.0), 21)
		bp.pressed.connect(_claim_pass.bind(idx, true))
	elif unlocked:
		bp = UiKit.button("Solo Premium", Color(0.52, 0.40, 0.14), Vector2(170.0, 52.0), 19)
		bp.pressed.connect(_claim_pass.bind(idx, true))
	else:
		bp = UiKit.button("Bloq.", UiKit.GRAY, Vector2(150.0, 52.0), 20)
		bp.disabled = true
	p_box.add_child(bp)
	h.add_child(p_box)
	return p


# --- TAB 2: Recompensas Diarias por Continuidad (30 dias) y Cofre Semanal --------
func _build_daily_chest_tab() -> void:
	var sc: ScrollContainer = UiKit.scroll(false, Vector2(0.0, 500.0))
	sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var v: VBoxContainer = UiKit.vbox(12)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(v)
	_content.add_child(sc)

	# Cofre semanal
	var chest_p: PanelContainer = UiKit.panel(Color(0.18, 0.24, 0.34), 16, 14.0)
	var ch_row: HBoxContainer = UiKit.hbox(16)
	chest_p.add_child(ch_row)
	var ch_v: VBoxContainer = UiKit.vbox(4)
	ch_v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ch_v.add_child(UiKit.label("Cofre Semanal del Alcalde", 28, UiKit.GOLD))
	ch_v.add_child(UiKit.label("100% Monedas + 60% Materiales de expansión + 15% probabilidad baja de ganar +5 o +20 Diamantes (Gemas).", 21, UiKit.TEXT))
	if not GameState.last_chest_loot.is_empty():
		var ll: Dictionary = GameState.last_chest_loot
		ch_v.add_child(UiKit.label("Último cofre (%s): %s" % [String(ll.get("rarity", "")), _fmt_bundle(ll)], 21, Color(0.45, 0.88, 1.0)))
	ch_row.add_child(ch_v)
	if GameState.can_open_weekly_chest():
		var b_open: Button = UiKit.button("¡Abrir Cofre Semanal!", UiKit.GOLD, Vector2(330.0, 74.0), 24)
		b_open.pressed.connect(_open_chest)
		ch_row.add_child(b_open)
	else:
		var b_wait: Button = UiKit.button("En %s" % UiKit.fmt_time(GameState.weekly_chest_left()), UiKit.GRAY, Vector2(280.0, 74.0), 23)
		b_wait.disabled = true
		ch_row.add_child(b_wait)
	v.add_child(chest_p)

	# Calendario de continuidad diaria (30 dias: bonus semanal, quincenal y mensual)
	var can_d: bool = GameState.can_claim_daily()
	var next_d: int = GameState.next_daily_day()
	var d_hdr: HBoxContainer = UiKit.hbox(14)
	d_hdr.add_child(UiKit.label("Recompensas Diarias por Continuidad · Racha actual: %d/30 días (Total: %d)" % [
		GameState.daily_streak, GameState.daily_total_claimed,
	], 25, UiKit.TEXT))
	d_hdr.add_child(UiKit.spacer())
	if can_d:
		var b_day: Button = UiKit.button("Reclamar Día %d" % next_d, UiKit.GREEN, Vector2(280.0, 62.0), 24)
		b_day.pressed.connect(_claim_daily)
		d_hdr.add_child(b_day)
	else:
		var b_done: Button = UiKit.button("Día de hoy reclamado ✔", UiKit.GRAY, Vector2(320.0, 62.0), 22)
		b_done.disabled = true
		d_hdr.add_child(b_done)
	v.add_child(d_hdr)

	var grid: GridContainer = UiKit.grid(6, 8)
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for d in range(1, 31):
		var rew: Dictionary = GameData.daily_reward_for(d)
		var tag: String = String(rew.get("tag", ""))
		var done: bool = d <= GameState.daily_streak and (not can_d or next_d > 1)
		var is_today: bool = can_d and d == next_d
		var bg: Color = Color(0.18, 0.36, 0.24) if is_today else (Color(0.16, 0.20, 0.26) if done else (Color(0.30, 0.24, 0.10) if tag != "" else UiKit.PANEL_LIGHT))
		var cell: PanelContainer = UiKit.panel(bg, 12, 8.0)
		cell.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var cv: VBoxContainer = UiKit.vbox(2)
		cell.add_child(cv)
		var top_t: String = "Día %d" % d if tag == "" else "Día %d · %s" % [d, tag]
		if done:
			top_t += " ✔"
		cv.add_child(UiKit.label(top_t, 18, UiKit.GOLD if tag != "" else (UiKit.GREEN if is_today else UiKit.MUTED)))
		cv.add_child(UiKit.label(_fmt_bundle(rew), 17, UiKit.TEXT))
		grid.add_child(cell)
	v.add_child(grid)


# --- TAB 3: Videos Recompensados (produccion ilimitados · max 5 al dia para gemas) --
func _build_videos_tab() -> void:
	var sc: ScrollContainer = UiKit.scroll(false, Vector2(0.0, 500.0))
	sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var v: VBoxContainer = UiKit.vbox(12)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(v)
	_content.add_child(sc)

	var rem: int = GameState.gem_ads_remaining_today()
	var hdr: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 16, 12.0)
	var hv: VBoxContainer = UiKit.vbox(6)
	hdr.add_child(hv)
	hv.add_child(UiKit.label("Vídeos de Gemas hoy: %d / %d  ·  Vídeos de producción y aceleración: Ilimitados" % [
		rem, GameData.AD_DAILY_LIMIT,
	], 26, UiKit.GOLD if rem > 0 else Color("f2a33a")))
	var boost_txt: String = "Inactivo"
	if GameState.has_prod_speed_boost():
		boost_txt = "ACTIVO (%s)" % UiKit.fmt_time(GameState.ad_boost_until - GameState.now())
	var slots_txt: String = "Inactivo"
	if GameState.has_temp_slots_boost():
		slots_txt = "ACTIVO (%s)" % UiKit.fmt_time(GameState.ad_slots_until - GameState.now())
	hv.add_child(UiKit.label("Estado actual:  Velocidad x2 = %s   |   +%d Espacios temporales = %s" % [
		boost_txt, GameData.AD_TEMP_SLOTS, slots_txt,
	], 22, Color(0.45, 0.88, 1.0)))
	v.add_child(hdr)

	var grid: GridContainer = UiKit.grid(2, 16)
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_child(_video_card(
		"Boost de Producción x2 (15 min)",
		"Reduce a la mitad el tiempo de fabricación en todas tus fábricas y comercios. (Ilimitado)",
		"Ver vídeo (Boost x2)", false, _ad_prod_boost))
	grid.add_child(_video_card(
		"+2 Espacios Temporales (15 min)",
		"Añade +2 ranuras extra temporales en todas las industrias y comercios. (Ilimitado)",
		"Ver vídeo (+2 espacios)", false, _ad_temp_slots))
	grid.add_child(_video_card(
		"Gemas / Diamantes Gratis (%d/%d hoy)" % [rem, GameData.AD_DAILY_LIMIT],
		"Recibe +3 Diamantes al instante. Máximo %d vídeos de gemas al día." % GameData.AD_DAILY_LIMIT,
		"Ver vídeo (+3 Diamantes)", rem <= 0, _ad_gems))
	grid.add_child(_video_card(
		"Bonus de Monedas Extra",
		"Recibe +750 monedas extra para seguir expandiendo tu ciudad. (Ilimitado)",
		"Ver vídeo (+750 monedas)", false, _ad_coins))
	v.add_child(grid)


func _video_card(t: String, desc: String, btn_lbl: String, disabled: bool, cb: Callable) -> Control:
	var card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 18, 16.0)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var v: VBoxContainer = UiKit.vbox(10)
	card.add_child(v)
	v.add_child(UiKit.label(t, 26, UiKit.TEXT))
	var dl: Label = UiKit.label(desc, 22, UiKit.MUTED)
	dl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(dl)
	var b: Button = UiKit.button(btn_lbl, UiKit.BLUE, Vector2(0.0, 68.0), 24)
	b.disabled = disabled
	b.pressed.connect(cb)
	v.add_child(b)
	return card


# --- Acciones -----------------------------------------------------------------------
func _buy(pack_id: String) -> void:
	Monetization.purchase(pack_id)


func _exchange(simcash_cost: int, coins: int) -> void:
	if GameState.spend(0, simcash_cost):
		GameState.add_coins(coins)
		GameState.notify("+%s monedas" % UiKit.fmt_num(coins))


func _claim_pass(idx: int, premium: bool) -> void:
	GameState.claim_pass_tier(idx, premium)


func _claim_daily() -> void:
	GameState.claim_daily_reward()


func _open_chest() -> void:
	GameState.open_weekly_chest()


func _ad_prod_boost() -> void:
	Monetization.show_rewarded_ad(GameState.activate_ad_prod_boost)


func _ad_temp_slots() -> void:
	Monetization.show_rewarded_ad(GameState.activate_ad_temp_slots)


func _ad_gems() -> void:
	Monetization.show_gem_rewarded_ad(func() -> void:
		GameState.add_simcash(3)
		GameState.notify("+3 Diamantes por vídeo (%d/%d hoy)" % [
			GameData.AD_DAILY_LIMIT - GameState.gem_ads_remaining_today(), GameData.AD_DAILY_LIMIT,
		])
	)


func _ad_coins() -> void:
	Monetization.show_rewarded_ad(func() -> void:
		GameState.add_coins(750)
		GameState.notify("+750 monedas por vídeo")
	)
