extends CanvasLayer
## Interfaz principal: barra superior (monedas, nivel, poblacion, suministros...),
## selector de capas de informacion (estilo Cities: Skylines), botones inferiores
## (con Mercado Global y Gobierno Municipal), barra de colocacion, avisos y modales.

const BuildMenuScript = preload("res://scripts/ui/build_menu.gd")
const BuildingPanelScript = preload("res://scripts/ui/building_panel.gd")
const OrdersPanelScript = preload("res://scripts/ui/orders_panel.gd")
const WarehousePanelScript = preload("res://scripts/ui/warehouse_panel.gd")
const MarketPanelScript = preload("res://scripts/ui/market_panel.gd")
const PoliciesPanelScript = preload("res://scripts/ui/policies_panel.gd")
const ShopPanelScript = preload("res://scripts/ui/shop_panel.gd")
const MenuPanelScript = preload("res://scripts/ui/menu_panel.gd")
const AdPopupScript = preload("res://scripts/ui/ad_popup.gd")
const ZonePanelScript = preload("res://scripts/ui/zone_panel.gd")
const TutorialScript = preload("res://scripts/ui/tutorial.gd")

const LENSES := [
	{"id": "", "name": "Normal"},
	{"id": "trafico", "name": "Tráfico"},
	{"id": "policia", "name": "Policía"},
	{"id": "bomberos", "name": "Bomberos"},
	{"id": "salud", "name": "Salud"},
	{"id": "contaminacion", "name": "Contaminación"},
	{"id": "ocio", "name": "Ocio / Educ."},
	{"id": "transporte", "name": "Transporte"},
]

var map                        # city_map.gd
var root: Control
var _modal: Control = null

# Barra superior
var _coin_label: Label
var _simcash_label: Label
var _level_badge: IconBadge
var _level_label: Label
var _xp_bar: ProgressBar
var _pop_label: Label
var _admin_label: Label
var _power_label: Label
var _water_label: Label
var _sewage_box: HBoxContainer
var _sewage_label: Label
var _waste_box: HBoxContainer
var _waste_label: Label
var _happy_label: Label
var _traffic_label: Label
var _lens_btn: Button

# Barra de capas de informacion
var _lens_open: bool = false
var _lens_panel: PanelContainer
var _lens_row: HBoxContainer

# Barra inferior
var _bottom_bar: HBoxContainer
var btn_build: Button
var btn_roads: Button
var btn_collect: Button
var _orders_btn: Button
var _market_btn: Button
var _warehouse_btn: Button
var _policies_btn: Button
var _pass_btn: Button

# Barra de modo (colocar / carreteras)
var _mode_panel: PanelContainer
var _mode_title: Label
var _mode_info: Label
var _btn_toggle: Button
var _btn_draw: Button
var _btn_upgrade: Button
var tutorial
var _btn_cancel: Button
var _btn_confirm: Button

# Avisos
var _toast_panel: PanelContainer
var _toast_label: Label
var _toast_tween: Tween


func setup(p_map) -> void:
	map = p_map
	layer = 10
	_build_ui()
	map.building_tapped.connect(_on_building_tapped)
	map.zone_tapped.connect(_on_zone_tapped)
	map.mode_changed.connect(_update_mode_bar)
	map.ghost_changed.connect(_update_mode_bar)
	GameState.state_changed.connect(_update_all)
	GameState.ticked.connect(_update_bottom)
	GameState.toast.connect(_show_toast)
	Monetization.demo_ad_requested.connect(_show_demo_ad)
	_update_all()
	if GameState.offline_seconds > 90.0:
		_show_toast("¡Bienvenido de nuevo! Estuviste fuera %s" % UiKit.fmt_time(GameState.offline_seconds))
	tutorial = TutorialScript.new()
	root.add_child(tutorial)
	tutorial.setup(self, map)


# --- Construccion de la interfaz ---------------------------------------------------------
func _build_ui() -> void:
	root = Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)

	var col: VBoxContainer = VBoxContainer.new()
	col.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	col.offset_left = 16.0
	col.offset_right = -16.0
	col.offset_top = 12.0
	col.offset_bottom = -14.0
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(col)

	col.add_child(_make_top_bar())
	_lens_panel = _make_lens_panel()
	col.add_child(_lens_panel)
	col.add_child(UiKit.spacer())

	var bottom: VBoxContainer = UiKit.vbox(10)
	bottom.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bottom_bar = _make_bottom_bar()
	bottom.add_child(_bottom_bar)
	_mode_panel = _make_mode_panel()
	bottom.add_child(_mode_panel)
	col.add_child(bottom)

	_toast_panel = UiKit.panel(Color(0.05, 0.08, 0.12, 0.92), 18, 14.0)
	_toast_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toast_panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_toast_panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_toast_panel.offset_top = 340.0
	_toast_label = UiKit.label("", 30, UiKit.TEXT, HORIZONTAL_ALIGNMENT_CENTER)
	_toast_panel.add_child(_toast_label)
	_toast_panel.visible = false
	root.add_child(_toast_panel)


func _stat_chip(parent: Control, kind: String) -> Label:
	var h: HBoxContainer = UiKit.hbox(6)
	h.add_child(IconBadge.new(kind, 36.0))
	var l: Label = UiKit.label("", 26)
	h.add_child(l)
	parent.add_child(h)
	return l


func _make_top_bar() -> Control:
	var p: PanelContainer = UiKit.panel(Color(0.08, 0.11, 0.15, 0.92), 22, 12.0)
	var h: HBoxContainer = UiKit.hbox(18)
	p.add_child(h)

	_level_badge = IconBadge.new("level", 60.0)
	h.add_child(_level_badge)
	var xp_col: VBoxContainer = UiKit.vbox(4)
	xp_col.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_level_label = UiKit.label("", 22, UiKit.MUTED)
	_xp_bar = UiKit.progress(UiKit.BLUE, 14.0)
	_xp_bar.custom_minimum_size = Vector2(200.0, 14.0)
	xp_col.add_child(_level_label)
	xp_col.add_child(_xp_bar)
	h.add_child(xp_col)

	_pop_label = _stat_chip(h, "pop")
	_admin_label = _stat_chip(h, "admin")
	_power_label = _stat_chip(h, "power")
	_water_label = _stat_chip(h, "water")

	_sewage_box = UiKit.hbox(6)
	_sewage_box.add_child(IconBadge.new("sewage", 36.0))
	_sewage_label = UiKit.label("", 26)
	_sewage_box.add_child(_sewage_label)
	h.add_child(_sewage_box)

	_waste_box = UiKit.hbox(6)
	_waste_box.add_child(IconBadge.new("waste", 36.0))
	_waste_label = UiKit.label("", 26)
	_waste_box.add_child(_waste_label)
	h.add_child(_waste_box)

	_happy_label = _stat_chip(h, "smile")
	_traffic_label = UiKit.label("", 25)
	h.add_child(_traffic_label)
	h.add_child(UiKit.spacer())

	_coin_label = _stat_chip(h, "coin")
	_coin_label.add_theme_color_override("font_color", UiKit.GOLD)
	_simcash_label = _stat_chip(h, "simcash")
	_simcash_label.add_theme_color_override("font_color", Color(0.45, 0.88, 1.0))
	var plus: Button = UiKit.button("+", UiKit.GREEN, Vector2(60.0, 60.0), 34)
	plus.pressed.connect(_open_shop)
	h.add_child(plus)
	_lens_btn = UiKit.button("Capas", UiKit.BLUE, Vector2(130.0, 60.0), 24)
	_lens_btn.pressed.connect(_toggle_lens_bar)
	h.add_child(_lens_btn)
	var menu: Button = UiKit.button("Menú", UiKit.GRAY, Vector2(125.0, 60.0), 24)
	menu.pressed.connect(_open_menu)
	h.add_child(menu)
	return p


func _make_lens_panel() -> PanelContainer:
	var p: PanelContainer = UiKit.panel(Color(0.08, 0.11, 0.15, 0.92), 18, 10.0)
	p.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_lens_row = UiKit.hbox(10)
	p.add_child(_lens_row)
	p.visible = false
	return p


func _make_bottom_bar() -> HBoxContainer:
	var h: HBoxContainer = UiKit.hbox(10)
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var btn_size: Vector2 = Vector2(195.0, 92.0)
	btn_build = UiKit.button("Construir", UiKit.GREEN, btn_size, 26)
	btn_build.pressed.connect(_open_build_menu)
	h.add_child(btn_build)
	btn_roads = UiKit.button("Carreteras", UiKit.BLUE, btn_size, 26)
	btn_roads.pressed.connect(_start_roads)
	h.add_child(btn_roads)
	_orders_btn = UiKit.button("Pedidos", UiKit.GOLD, btn_size, 26)
	_orders_btn.pressed.connect(_open_orders)
	h.add_child(_orders_btn)
	_market_btn = UiKit.button("Mercado", Color(0.20, 0.60, 0.65), btn_size, 26)
	_market_btn.pressed.connect(_open_market)
	h.add_child(_market_btn)
	_warehouse_btn = UiKit.button("Almacén", UiKit.GRAY, btn_size, 26)
	_warehouse_btn.pressed.connect(_open_warehouse)
	h.add_child(_warehouse_btn)
	_policies_btn = UiKit.button("Gobierno", Color(0.48, 0.38, 0.68), btn_size, 26)
	_policies_btn.pressed.connect(_open_policies)
	h.add_child(_policies_btn)
	_pass_btn = UiKit.button("Pase", Color(0.76, 0.34, 0.56), btn_size, 26)
	_pass_btn.pressed.connect(_open_pass_hub)
	h.add_child(_pass_btn)
	btn_collect = UiKit.button("Recolectar", Color(0.78, 0.50, 0.12), btn_size, 26)
	btn_collect.pressed.connect(GameState.collect_all)
	h.add_child(btn_collect)
	return h


func _make_mode_panel() -> PanelContainer:
	var p: PanelContainer = UiKit.panel(Color(0.08, 0.11, 0.15, 0.95), 22, 16.0)
	p.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	p.custom_minimum_size = Vector2(1300.0, 0.0)
	var h: HBoxContainer = UiKit.hbox(16)
	p.add_child(h)
	var info: VBoxContainer = UiKit.vbox(4)
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_mode_title = UiKit.label("", 34)
	_mode_info = UiKit.label("", 26, UiKit.MUTED)
	info.add_child(_mode_title)
	info.add_child(_mode_info)
	h.add_child(info)
	_btn_draw = UiKit.button("Dibujar", UiKit.BLUE, Vector2(190.0, 84.0), 26)
	_btn_draw.pressed.connect(map.start_road_mode.bind(false))
	h.add_child(_btn_draw)
	_btn_upgrade = UiKit.button("Mejorar", UiKit.GOLD, Vector2(190.0, 84.0), 26)
	_btn_upgrade.pressed.connect(map.start_upgrade_mode)
	h.add_child(_btn_upgrade)
	_btn_toggle = UiKit.button("Borrar", UiKit.GRAY, Vector2(190.0, 84.0), 26)
	_btn_toggle.pressed.connect(map.start_road_mode.bind(true))
	h.add_child(_btn_toggle)
	_btn_cancel = UiKit.button("Cancelar", UiKit.RED, Vector2(220.0, 84.0), 30)
	_btn_cancel.pressed.connect(_on_cancel)
	h.add_child(_btn_cancel)
	_btn_confirm = UiKit.button("Colocar", UiKit.GREEN, Vector2(240.0, 84.0), 32)
	_btn_confirm.pressed.connect(_on_confirm)
	h.add_child(_btn_confirm)
	p.visible = false
	return p


# --- Capas de informacion --------------------------------------------------------------------
func _toggle_lens_bar() -> void:
	_lens_open = not _lens_open
	if not _lens_open and map.lens != "":
		map.set_lens("")
	_update_lens_bar()


func _select_lens(id: String) -> void:
	if id == "":
		map.lens = ""
		map._redraw_all()
		map.overlay.queue_redraw()
	else:
		map.set_lens(id)
	_update_lens_bar()


func _update_lens_bar() -> void:
	_lens_panel.visible = _lens_open or map.lens != ""
	_lens_btn.text = "Capas ●" if map.lens != "" else "Capas"
	if not _lens_panel.visible:
		return
	UiKit.clear(_lens_row)
	_lens_row.add_child(UiKit.label("Vista:", 24, UiKit.MUTED))
	for l in LENSES:
		var active: bool = map.lens == l["id"]
		var b: Button = UiKit.button(l["name"], UiKit.BLUE if active else UiKit.GRAY, Vector2(0.0, 54.0), 22)
		b.pressed.connect(_select_lens.bind(l["id"]))
		_lens_row.add_child(b)


# --- Actualizacion ---------------------------------------------------------------------------
func _update_all() -> void:
	_update_top()
	_update_bottom()
	_update_mode_bar()
	_update_lens_bar()


func _update_top() -> void:
	_coin_label.text = UiKit.fmt_num(GameState.coins)
	_simcash_label.text = str(GameState.simcash)
	_level_badge.set_label(str(GameState.level))
	var need: int = GameData.xp_needed(GameState.level)
	_level_label.text = "%s · XP %d/%d" % [GameState.city_title(), GameState.xp, need]
	_xp_bar.value = float(GameState.xp) / float(need)
	var s: Dictionary = GameState.stats
	_pop_label.text = str(int(s.get("pop", 0)))
	var adm: int = int(s.get("admin", 0))
	var ts: int = int(s.get("tech_supply", 0))
	var td: int = int(s.get("tech_demand", 0))
	var sa_s: int = int(s.get("svc_admin_supply", 0))
	var sa_d: int = int(s.get("svc_admin_demand", 0))
	var adm_txt: String = "Adm %d" % adm
	if td > 0 or ts > 0:
		adm_txt += " · Tel %d/%d" % [ts, td]
	if sa_d > 0 or sa_s > 0:
		adm_txt += " · Srv %d/%d" % [sa_s, sa_d]
	_admin_label.text = adm_txt
	var adm_ok: bool = bool(s.get("tech_ok", true)) and bool(s.get("svc_admin_ok", true))
	_admin_label.add_theme_color_override("font_color", Color(0.58, 0.84, 1.0) if adm_ok else UiKit.RED)
	_power_label.text = "%d/%d" % [int(s.get("power_supply", 0)), int(s.get("power_demand", 0))]
	_water_label.text = "%d/%d" % [int(s.get("water_supply", 0)), int(s.get("water_demand", 0))]
	_power_label.add_theme_color_override("font_color", UiKit.TEXT if bool(s.get("power_ok", true)) else UiKit.RED)
	_water_label.add_theme_color_override("font_color", UiKit.TEXT if bool(s.get("water_ok", true)) else UiKit.RED)

	var util: Dictionary = s.get("util", {})
	var sew: Dictionary = util.get("alcantarillado", {})
	var wst: Dictionary = util.get("residuos", {})
	_sewage_box.visible = bool(sew.get("active", false)) or int(sew.get("supply", 0)) > 0
	_sewage_label.text = "%d/%d" % [int(sew.get("supply", 0)), int(sew.get("demand", 0))]
	_sewage_label.add_theme_color_override("font_color", UiKit.TEXT if bool(sew.get("ok", true)) else UiKit.RED)

	_waste_box.visible = bool(wst.get("active", false)) or int(wst.get("supply", 0)) > 0
	_waste_label.text = "%d/%d" % [int(wst.get("supply", 0)), int(wst.get("demand", 0))]
	_waste_label.add_theme_color_override("font_color", UiKit.TEXT if bool(wst.get("ok", true)) else UiKit.RED)

	_happy_label.text = "%d%%" % int(s.get("happiness", 0))
	var wt: float = float(s.get("worst_traffic", 0.0))
	_traffic_label.text = "Tráfico %d%%" % int(wt * 100.0)
	_traffic_label.add_theme_color_override("font_color", UiKit.TEXT if wt <= 0.85 else (Color("f2a33a") if wt <= 1.0 else UiKit.RED))


func _update_bottom() -> void:
	var ready: int = 0
	for i in range(GameState.orders.size()):
		if GameState.can_fulfill_order(i):
			ready += 1
	_orders_btn.text = "Pedidos (%d)" % ready if ready > 0 else "Pedidos"
	var sold_n: int = GameState.depot_ready_count()
	_market_btn.text = "Mercado ($%d)" % sold_n if sold_n > 0 else "Mercado"
	_warehouse_btn.text = "Almacén %d/%d" % [GameState.goods_total(), GameState.warehouse_cap]
	_policies_btn.text = "Gobierno (%d%%)" % int(GameState.tax_data()["pct"])
	if _pass_btn != null:
		var mb: int = GameState.monetization_badge_count()
		_pass_btn.text = "Premios (%d)" % mb if mb > 0 else "Pase"


func _update_mode_bar() -> void:
	var mode: int = map.mode
	_mode_panel.visible = mode != GameData.Mode.NORMAL
	_bottom_bar.visible = mode == GameData.Mode.NORMAL
	if mode == GameData.Mode.PLACE and map.ghost_type != "":
		var d: Dictionary = GameData.BUILDINGS[map.ghost_type]
		var moving: bool = map.moving_uid != -1
		var cost: int = 0 if moving else int(d["cost"])
		var affordable: bool = GameState.coins >= cost
		_mode_title.text = ("Mover: " if moving else "Construir: ") + String(d["name"])
		if not map.ghost_ok:
			_mode_info.text = "No se puede colocar aquí. Arrastra el edificio o toca otra casilla."
			_mode_info.add_theme_color_override("font_color", UiKit.RED)
		elif not affordable:
			_mode_info.text = "Monedas insuficientes (%s)" % UiKit.fmt_num(cost)
			_mode_info.add_theme_color_override("font_color", UiKit.RED)
		else:
			var hint: String = "Gratis" if moving else "Coste: %s  ·  Obra: %s" % [UiKit.fmt_num(cost), UiKit.fmt_time(float(d["time"]))]
			if d.has("pollution"):
				hint += "  ·  Contamina (círculo naranja)"
			elif d.has("boost"):
				hint += "  ·  +%d%% población (círculo verde)" % roundi(float(d["boost"]) * 100.0)
			elif String(d.get("kind", "")) == "transit":
				hint += "  ·  -%d%% tráfico (radio %d)" % [roundi(float(d["transit"]) * 100.0), int(d.get("radius", 6))]
			_mode_info.text = hint + "  ·  Conéctalo a una carretera"
			_mode_info.add_theme_color_override("font_color", UiKit.MUTED)
		_btn_confirm.text = "Colocar"
		_btn_confirm.disabled = not map.ghost_ok or not affordable
		_btn_cancel.visible = true
		_btn_toggle.visible = false
		_btn_draw.visible = false
		_btn_upgrade.visible = false
	else:
		var erasing: bool = mode == GameData.Mode.ERASE
		var upgrading: bool = mode == GameData.Mode.UPGRADE
		if erasing:
			_mode_title.text = "Borrar carreteras"
			_mode_info.text = "Arrastra el dedo por las calles que quieras quitar. Dos dedos: mover y zoom."
		elif upgrading:
			var l2: Dictionary = GameData.road_level_data(2)
			var l3: Dictionary = GameData.road_level_data(3)
			var l4: Dictionary = GameData.road_level_data(4)
			var l5: Dictionary = GameData.road_level_data(5)
			_mode_title.text = "Mejorar carreteras (5 niveles)"
			_mode_info.text = "Arrastra sobre calles · Nv2 Doble (%d) · Nv3 Bulevar verde (%d) · Nv4 3+3 aceras (%d) · Nv5 Tranvía (%d)." % [
				int(l2["cost"]), int(l3["cost"]), int(l4["cost"]), int(l5["cost"]),
			]
		else:
			_mode_title.text = "Carreteras"
			_mode_info.text = "Arrastra el dedo desde la autopista para dibujar calles (%d monedas por casilla). Solo en zonas desbloqueadas." % GameData.ROAD_COST
		_mode_info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_mode_info.add_theme_color_override("font_color", UiKit.MUTED)
		_btn_draw.visible = true
		_btn_upgrade.visible = true
		_btn_toggle.visible = true
		_btn_draw.disabled = mode == GameData.Mode.ROAD
		_btn_upgrade.disabled = upgrading
		_btn_toggle.disabled = erasing
		_btn_cancel.visible = false
		_btn_confirm.text = "Listo"
		_btn_confirm.disabled = false


func _on_confirm() -> void:
	if map.mode == GameData.Mode.PLACE:
		map.confirm_placement()
	else:
		map.cancel_mode()


func _on_cancel() -> void:
	map.cancel_mode()


# --- Avisos ---------------------------------------------------------------------------------------
func _show_toast(msg: String) -> void:
	_toast_label.text = msg
	_toast_panel.visible = true
	_toast_panel.modulate.a = 1.0
	if _toast_tween != null:
		_toast_tween.kill()
	_toast_tween = create_tween()
	_toast_tween.tween_interval(2.4)
	_toast_tween.tween_property(_toast_panel, "modulate:a", 0.0, 0.5)
	_toast_tween.tween_callback(_toast_panel.hide)


# --- Ventanas -----------------------------------------------------------------------------------------
func _open_modal(m: Control) -> void:
	_close_modal()
	_modal = m
	m.tree_exited.connect(_on_modal_gone.bind(m))
	root.add_child(m)


func _close_modal() -> void:
	if _modal != null and is_instance_valid(_modal):
		_modal.queue_free()
	_modal = null


func _on_modal_gone(m: Control) -> void:
	if _modal == m:
		_modal = null


func _open_build_menu() -> void:
	var m = BuildMenuScript.new()
	m.building_chosen.connect(_on_building_chosen)
	_open_modal(m)


func _on_building_chosen(type: String) -> void:
	map.start_placing(type)


func _start_roads() -> void:
	map.start_road_mode(false)


func _open_orders() -> void:
	_open_modal(OrdersPanelScript.new())


func _open_market() -> void:
	if GameState.level < GameData.MARKET_LEVEL:
		GameState.notify("El Comercio Global se desbloquea en el nivel %d" % GameData.MARKET_LEVEL)
		return
	_open_modal(MarketPanelScript.new())


func _open_warehouse() -> void:
	_open_modal(WarehousePanelScript.new())


func _open_policies() -> void:
	_open_modal(PoliciesPanelScript.new())


func _open_shop() -> void:
	_open_modal(ShopPanelScript.new(0))


func _open_pass_hub() -> void:
	var tab: int = 2 if (GameState.can_claim_daily() or GameState.can_open_weekly_chest()) else 1
	_open_modal(ShopPanelScript.new(tab))


func _open_menu() -> void:
	_open_modal(MenuPanelScript.new())


func _on_building_tapped(uid: int) -> void:
	if not GameState.buildings.has(uid):
		return
	var b: Dictionary = GameState.buildings[uid]
	var kind: String = GameState.kind_of(b)
	# Toque rapido: resolver incidente, cobrar impuestos o recoger productos listos.
	if GameState.is_active(b):
		if kind == "house" and GameState.has_incident(b):
			GameState.resolve_incident(uid)
			map.select(-1)
			return
		if (kind == "house" or kind == "office") and bool(b.get("tax_ready", false)):
			GameState.collect_all_taxes()
			map.select(-1)
			return
		if (kind == "hall" or kind == "tourism_agency") and bool(b.get("reward_ready", false)):
			if GameState.collect_special_reward(uid):
				map.select(-1)
				return
		if (kind == "factory" or kind == "shop") and not (b["ready"] as Array).is_empty():
			GameState.collect_ready(uid)
			map.select(-1)
			return
	var m = BuildingPanelScript.new()
	m.uid = uid
	m.move_requested.connect(_on_move_requested)
	m.policies_requested.connect(_open_policies)
	m.closed.connect(map.select.bind(-1))
	_open_modal(m)


func _on_zone_tapped(z: Vector2i) -> void:
	var m = ZonePanelScript.new()
	m.zone = z
	_open_modal(m)


func _on_move_requested(uid: int) -> void:
	map.start_moving(uid)


func _show_demo_ad(on_reward: Callable) -> void:
	var ad = AdPopupScript.new()
	ad.on_reward = on_reward
	root.add_child(ad)


## Boton "atras" de Android.
func on_back_pressed() -> void:
	if _modal != null and is_instance_valid(_modal):
		if _modal.has_method("close"):
			_modal.close()
		else:
			_modal.queue_free()
		return
	if map.mode != GameData.Mode.NORMAL:
		map.cancel_mode()
		return
	GameState.save_game()
	get_tree().quit()
