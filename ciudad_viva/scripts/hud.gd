extends CanvasLayer
## Interfaz principal: barra superior unificada (perfil, poblacion, suministros, economia, ajustes),
## pildora de capa activa, botones inferiores (con Mercado Global y Gobierno Municipal),
## barra de colocacion, avisos y modales.

const BuildMenuScript = preload("res://scripts/ui/build_menu.gd")
const BuildingPanelScript = preload("res://scripts/ui/building_panel.gd")
const OrdersPanelScript = preload("res://scripts/ui/orders_panel.gd")
const WarehousePanelScript = preload("res://scripts/ui/warehouse_panel.gd")
const MarketPanelScript = preload("res://scripts/ui/market_panel.gd")
const PoliciesPanelScript = preload("res://scripts/ui/policies_panel.gd")
const ShopPanelScript = preload("res://scripts/ui/shop_panel.gd")
const MenuPanelScript = preload("res://scripts/ui/menu_panel.gd")
const ProfilePanelScript = preload("res://scripts/ui/profile_panel.gd")
const AdPopupScript = preload("res://scripts/ui/ad_popup.gd")
const ZonePanelScript = preload("res://scripts/ui/zone_panel.gd")
const TutorialScript = preload("res://scripts/ui/tutorial.gd")
const TutorialsPanelScript = preload("res://scripts/ui/tutorials_panel.gd")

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
var _col: VBoxContainer
var _modal: Control = null

# Barra superior
var _top_bar: Control
var _profile_btn: Button
var _coin_label: Label
var _simcash_label: Label
var _plus_btn: Button
var _gear_btn: Button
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

# Pildora de capa activa
var _lens_panel: PanelContainer
var _active_lens_bar: PanelContainer
var _active_lens_lbl: Label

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
var _mode_scroll: ScrollContainer
var _mode_info: Label
var _btn_toggle: Button
var _btn_draw: Button
var _btn_rail: Button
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
	map.hud_ref = self
	layer = 10
	_build_ui()
	map.building_tapped.connect(_on_building_tapped)
	map.zone_tapped.connect(_on_zone_tapped)
	map.mode_changed.connect(_update_mode_bar)
	map.ghost_changed.connect(_update_mode_bar)
	GameState.state_changed.connect(_update_all)
	GameState.ticked.connect(_update_bottom)
	GameState.toast.connect(_show_toast)
	GameState.leveled_up.connect(_on_leveled_up)
	Monetization.demo_ad_requested.connect(_show_demo_ad)
	_update_all()
	_col.call_deferred("queue_sort")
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

	_col = VBoxContainer.new()
	_col.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_col.offset_left = 16.0
	_col.offset_right = -16.0
	_col.offset_top = 12.0
	_col.offset_bottom = -14.0
	_col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(_col)

	_top_bar = _make_top_bar()
	_col.add_child(_top_bar)
	_lens_panel = _make_lens_panel()
	_col.add_child(_lens_panel)
	_col.add_child(UiKit.spacer())

	var bottom: VBoxContainer = UiKit.vbox(10)
	bottom.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_bottom_bar = _make_bottom_bar()
	bottom.add_child(_bottom_bar)
	_mode_panel = _make_mode_panel()
	bottom.add_child(_mode_panel)
	_col.add_child(bottom)

	_toast_panel = UiKit.panel(Color(0.05, 0.08, 0.12, 0.92), 18, 14.0)
	_toast_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toast_panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_toast_panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_toast_panel.offset_top = 128.0
	_toast_label = UiKit.label("", 34, UiKit.TEXT, HORIZONTAL_ALIGNMENT_CENTER)
	_toast_panel.add_child(_toast_label)
	_toast_panel.visible = false
	root.add_child(_toast_panel)


func _stat_chip(parent: Control, kind: String, icon_size: float = 42.0, font_size: int = 31) -> Label:
	var h: HBoxContainer = UiKit.hbox(8)
	h.add_child(IconBadge.new(kind, icon_size))
	var l: Label = UiKit.label("", font_size)
	h.add_child(l)
	parent.add_child(h)
	return l


func _make_top_bar() -> Control:
	var p: PanelContainer = UiKit.panel(Color(0.08, 0.11, 0.15, 0.92), 22, 10.0)
	p.mouse_filter = Control.MOUSE_FILTER_STOP
	p.gui_input.connect(_consume_ui_input.bind(p))
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.clip_contents = true

	var h: HBoxContainer = UiKit.hbox(14)
	h.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.add_child(h)

	# Izquierda: boton de perfil unificado (nivel + nombre de ciudad + XP)
	_profile_btn = UiKit.button("", Color(0.16, 0.23, 0.32), Vector2(280.0, 74.0), 24)
	_profile_btn.mouse_filter = Control.MOUSE_FILTER_STOP
	_profile_btn.pressed.connect(_open_profile)
	h.add_child(_profile_btn)

	var prof_margin: MarginContainer = MarginContainer.new()
	prof_margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	prof_margin.add_theme_constant_override("margin_left", 8)
	prof_margin.add_theme_constant_override("margin_top", 4)
	prof_margin.add_theme_constant_override("margin_right", 10)
	prof_margin.add_theme_constant_override("margin_bottom", 4)
	prof_margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_profile_btn.add_child(prof_margin)

	var prof_row: HBoxContainer = UiKit.hbox(10)
	prof_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	prof_margin.add_child(prof_row)

	_level_badge = IconBadge.new("level", 56.0)
	_level_badge.mouse_filter = Control.MOUSE_FILTER_IGNORE
	prof_row.add_child(_level_badge)

	var xp_col: VBoxContainer = UiKit.vbox(4)
	xp_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	xp_col.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	xp_col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_level_label = UiKit.label("", 23, UiKit.TEXT)
	_level_label.clip_text = true
	_level_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_level_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_xp_bar = UiKit.progress(UiKit.BLUE, 12.0)
	_xp_bar.custom_minimum_size = Vector2(180.0, 12.0)
	_xp_bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	xp_col.add_child(_level_label)
	xp_col.add_child(_xp_bar)
	prof_row.add_child(xp_col)

	# Centro: estadisticas en la misma fila
	_pop_label = _stat_chip(h, "pop", 34.0, 26)
	_admin_label = _stat_chip(h, "admin", 34.0, 26)
	_power_label = _stat_chip(h, "power", 34.0, 26)
	_water_label = _stat_chip(h, "water", 34.0, 26)

	_sewage_box = UiKit.hbox(8)
	_sewage_box.add_child(IconBadge.new("sewage", 34.0))
	_sewage_label = UiKit.label("", 26)
	_sewage_box.add_child(_sewage_label)
	h.add_child(_sewage_box)

	_waste_box = UiKit.hbox(8)
	_waste_box.add_child(IconBadge.new("waste", 34.0))
	_waste_label = UiKit.label("", 26)
	_waste_box.add_child(_waste_label)
	h.add_child(_waste_box)

	_happy_label = _stat_chip(h, "smile", 34.0, 26)
	_traffic_label = UiKit.label("", 25)
	h.add_child(_traffic_label)

	h.add_child(UiKit.spacer())

	# Derecha: economia y botones '+' y engranaje de igual tamano
	_coin_label = _stat_chip(h, "coin", 38.0, 30)
	_coin_label.add_theme_color_override("font_color", UiKit.GOLD)
	_simcash_label = _stat_chip(h, "simcash", 38.0, 30)
	_simcash_label.add_theme_color_override("font_color", Color(0.45, 0.88, 1.0))

	_plus_btn = UiKit.button("+", UiKit.GREEN, Vector2(68.0, 68.0), 36)
	_plus_btn.mouse_filter = Control.MOUSE_FILTER_STOP
	_plus_btn.pressed.connect(_open_shop)
	h.add_child(_plus_btn)

	_gear_btn = UiKit.button("", UiKit.GRAY, Vector2(68.0, 68.0), 34)
	_gear_btn.mouse_filter = Control.MOUSE_FILTER_STOP
	var gear_ico: Texture2D = Art.icon("gear")
	if gear_ico != null:
		_gear_btn.icon = gear_ico
		_gear_btn.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
		_gear_btn.expand_icon = true
	else:
		_gear_btn.text = "⚙"
	_gear_btn.pressed.connect(_open_menu)
	h.add_child(_gear_btn)
	return p


func _make_lens_panel() -> PanelContainer:
	var p: PanelContainer = UiKit.panel(Color(0.08, 0.11, 0.15, 0.92), 18, 10.0)
	p.mouse_filter = Control.MOUSE_FILTER_STOP
	p.gui_input.connect(_consume_ui_input.bind(p))
	p.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var row: HBoxContainer = UiKit.hbox(12)
	_active_lens_lbl = UiKit.label("", 25, Color(0.58, 0.84, 1.0))
	row.add_child(_active_lens_lbl)
	var clear_btn: Button = UiKit.button("Quitar", UiKit.GRAY, Vector2(120.0, 52.0), 23)
	clear_btn.mouse_filter = Control.MOUSE_FILTER_STOP
	clear_btn.pressed.connect(_select_lens.bind(""))
	row.add_child(clear_btn)
	p.add_child(row)
	p.visible = false
	_active_lens_bar = p
	return p


func _make_bottom_bar() -> HBoxContainer:
	var h: HBoxContainer = UiKit.hbox(10)
	h.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_theme_constant_override("separation", 10)
	h.alignment = BoxContainer.ALIGNMENT_CENTER
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var btn_size: Vector2 = Vector2(0.0, 122.0)
	btn_build = UiKit.button("Construir", UiKit.GREEN, btn_size, 27)
	btn_build.pressed.connect(_open_build_menu)
	h.add_child(btn_build)
	btn_roads = UiKit.button("Carreteras", UiKit.BLUE, btn_size, 27)
	btn_roads.pressed.connect(_start_roads)
	h.add_child(btn_roads)
	_orders_btn = UiKit.button("Pedidos", UiKit.GOLD, btn_size, 27)
	_orders_btn.pressed.connect(_open_orders)
	h.add_child(_orders_btn)
	_market_btn = UiKit.button("Mercado", Color(0.20, 0.60, 0.65), btn_size, 27)
	_market_btn.pressed.connect(_open_market)
	h.add_child(_market_btn)
	_warehouse_btn = UiKit.button("Almacén", UiKit.GRAY, btn_size, 27)
	_warehouse_btn.pressed.connect(_open_warehouse)
	h.add_child(_warehouse_btn)
	_policies_btn = UiKit.button("Gobierno", Color(0.48, 0.38, 0.68), btn_size, 27)
	_policies_btn.pressed.connect(_open_policies)
	h.add_child(_policies_btn)
	_pass_btn = UiKit.button("Pase", Color(0.76, 0.34, 0.56), btn_size, 27)
	_pass_btn.pressed.connect(_open_pass_hub)
	h.add_child(_pass_btn)
	btn_collect = UiKit.button("Recolectar", Color(0.78, 0.50, 0.12), btn_size, 27)
	btn_collect.pressed.connect(GameState.collect_all)
	h.add_child(btn_collect)
	for child in h.get_children():
		var b: Button = child as Button
		if b != null:
			b.mouse_filter = Control.MOUSE_FILTER_STOP
			b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
			b.clip_text = true
	return h


func _make_mode_panel() -> PanelContainer:
	var p: PanelContainer = UiKit.panel(Color(0.08, 0.11, 0.15, 0.95), 22, 16.0)
	p.mouse_filter = Control.MOUSE_FILTER_STOP
	p.gui_input.connect(_consume_ui_input.bind(p))
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.custom_minimum_size = Vector2(0.0, 134.0)
	var h: HBoxContainer = UiKit.hbox(16)
	h.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.add_child(h)
	var info: VBoxContainer = UiKit.vbox(4)
	info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_mode_title = UiKit.label("", 38)
	_mode_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_mode_title.clip_text = true
	_mode_scroll = UiKit.scroll(false, Vector2(0.0, 68.0))
	_mode_scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_mode_info = UiKit.label("", 30, UiKit.MUTED)
	_mode_info.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_mode_info.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_mode_info.custom_minimum_size = Vector2(0.0, 0.0)
	_mode_scroll.add_child(_mode_info)
	info.add_child(_mode_title)
	info.add_child(_mode_scroll)
	h.add_child(info)
	_btn_draw = UiKit.button("Dibujar", UiKit.BLUE, Vector2(175.0, 102.0), 29)
	_btn_draw.mouse_filter = Control.MOUSE_FILTER_STOP
	_btn_draw.pressed.connect(map.start_road_mode.bind(false))
	h.add_child(_btn_draw)
	_btn_upgrade = UiKit.button("Mejorar", UiKit.GOLD, Vector2(175.0, 102.0), 29)
	_btn_upgrade.mouse_filter = Control.MOUSE_FILTER_STOP
	_btn_upgrade.pressed.connect(map.start_upgrade_mode)
	h.add_child(_btn_upgrade)
	_btn_toggle = UiKit.button("Borrar", UiKit.GRAY, Vector2(175.0, 102.0), 29)
	_btn_toggle.mouse_filter = Control.MOUSE_FILTER_STOP
	_btn_toggle.pressed.connect(map.start_road_mode.bind(true))
	h.add_child(_btn_toggle)
	_btn_rail = UiKit.button("Vías tren", Color(0.42, 0.52, 0.64), Vector2(185.0, 102.0), 29)
	_btn_rail.mouse_filter = Control.MOUSE_FILTER_STOP
	var rail_ico: Texture2D = Art.icon("rail")
	if rail_ico == null:
		rail_ico = Art.icon("road")
	if rail_ico != null:
		_btn_rail.icon = rail_ico
		_btn_rail.expand_icon = true
	_btn_rail.pressed.connect(map.start_rail_mode)
	h.add_child(_btn_rail)
	_btn_cancel = UiKit.button("Cancelar", UiKit.RED, Vector2(220.0, 102.0), 29)
	_btn_cancel.mouse_filter = Control.MOUSE_FILTER_STOP
	_btn_cancel.pressed.connect(_on_cancel)
	h.add_child(_btn_cancel)
	_btn_confirm = UiKit.button("Colocar", UiKit.GREEN, Vector2(230.0, 102.0), 29)
	_btn_confirm.mouse_filter = Control.MOUSE_FILTER_STOP
	_btn_confirm.pressed.connect(_on_confirm)
	h.add_child(_btn_confirm)
	p.visible = false
	return p


func _consume_ui_input(ev: InputEvent, ctrl: Control) -> void:
	if ev is InputEventMouseButton or ev is InputEventScreenTouch or ev is InputEventScreenDrag:
		ctrl.accept_event()


func is_ui_blocking(screen_pos: Vector2) -> bool:
	if _modal != null and is_instance_valid(_modal):
		return true
	if _top_bar != null and _top_bar.visible and _top_bar.get_global_rect().has_point(screen_pos):
		return true
	if _lens_panel != null and _lens_panel.visible and _lens_panel.get_global_rect().has_point(screen_pos):
		return true
	if _bottom_bar != null and _bottom_bar.visible and _bottom_bar.get_global_rect().has_point(screen_pos):
		return true
	if _mode_panel != null and _mode_panel.visible and _mode_panel.get_global_rect().has_point(screen_pos):
		return true
	if tutorial != null and is_instance_valid(tutorial) and tutorial.visible and tutorial._panel != null and tutorial._panel.get_global_rect().has_point(screen_pos):
		return true
	return false


# --- Capas de informacion --------------------------------------------------------------------
func _select_lens(id: String) -> void:
	if id == "":
		map.lens = ""
		map._redraw_all()
		map.overlay.queue_redraw()
	else:
		map.set_lens(id)
	_update_lens_bar()


func _update_lens_bar() -> void:
	var active_id: String = String(map.lens)
	_lens_panel.visible = active_id != ""
	if not _lens_panel.visible:
		return
	var lens_name: String = active_id
	for l in LENSES:
		if String(l["id"]) == active_id:
			lens_name = String(l["name"])
			break
	_active_lens_lbl.text = "Capa: %s" % lens_name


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
	_level_label.text = GameState.display_city_name()
	_xp_bar.value = float(GameState.xp) / float(need)
	var s: Dictionary = GameState.stats
	_pop_label.text = str(int(s.get("pop", 0)))
	var adm: int = int(s.get("admin", 0))
	_admin_label.text = str(adm)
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
	_traffic_label.text = "Tráf. %d%%" % int(wt * 100.0)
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
			if map.ghost_type == "puerto":
				_mode_info.text = "No se puede colocar aquí. Colócalo junto al borde costero (Costa Dorada) y sin edificios encima."
			else:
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
			if map.ghost_type == "puerto":
				hint += "  ·  Junto a la costa"
			var conn_hint: String = "  ·  Conéctalo a una carretera"
			if String(d.get("transit_type", "")) == "rail" or map.ghost_type == "estacion_central_tren" or map.ghost_type.begins_with("estacion_tren"):
				conn_hint = "  ·  Conéctalo a carretera y vías de tren"
			_mode_info.text = hint + conn_hint
			_mode_info.add_theme_color_override("font_color", UiKit.MUTED)
		_btn_confirm.text = "Colocar"
		_btn_confirm.disabled = not map.ghost_ok or not affordable
		_btn_cancel.visible = true
		_btn_toggle.visible = false
		_btn_draw.visible = false
		_btn_rail.visible = false
		_btn_upgrade.visible = false
	else:
		var erasing: bool = mode == GameData.Mode.ERASE
		var upgrading: bool = mode == GameData.Mode.UPGRADE
		var railing: bool = mode == GameData.Mode.RAIL
		if erasing:
			_mode_title.text = "Borrar carreteras y vías"
			_mode_info.text = "Arrastra el dedo por las calles o vías que quieras quitar. Dos dedos: mover y zoom."
		elif upgrading:
			var l2: Dictionary = GameData.road_level_data(2)
			var l3: Dictionary = GameData.road_level_data(3)
			var l4: Dictionary = GameData.road_level_data(4)
			var l5: Dictionary = GameData.road_level_data(5)
			_mode_title.text = "Mejorar carreteras (5 niveles)"
			_mode_info.text = "Arrastra sobre calles · Nv2 Doble (%d) · Nv3 Bulevar verde (%d) · Nv4 3+3 aceras (%d) · Nv5 Tranvía (%d)." % [
				int(l2["cost"]), int(l3["cost"]), int(l4["cost"]), int(l5["cost"]),
			]
		elif railing:
			_mode_title.text = "Vías de tren"
			_mode_info.text = "Vías de tren ($%d/casilla): arrastra para trazar desde la línea férrea exterior o estaciones." % GameData.RAIL_COST
		else:
			_mode_title.text = "Carreteras"
			_mode_info.text = "Arrastra el dedo desde la autopista para dibujar calles (%d monedas por casilla). Solo en zonas desbloqueadas." % GameData.ROAD_COST
		_mode_info.add_theme_color_override("font_color", UiKit.MUTED)
		_btn_draw.visible = true
		_btn_rail.visible = true
		_btn_upgrade.visible = true
		_btn_toggle.visible = true
		_btn_draw.disabled = mode == GameData.Mode.ROAD
		_btn_rail.disabled = railing
		_btn_upgrade.disabled = upgrading
		_btn_toggle.disabled = erasing
		_btn_cancel.visible = false
		_btn_confirm.text = "Listo"
		_btn_confirm.disabled = false
	if _mode_scroll != null:
		_mode_scroll.scroll_vertical = 0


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


func _open_profile() -> void:
	_open_modal(ProfilePanelScript.new())


func _open_menu() -> void:
	var m = MenuPanelScript.new()
	m.active_lens = map.lens
	m.open_tutorials_requested.connect(_open_tutorials)
	m.open_profile_requested.connect(_open_profile)
	m.lens_selected.connect(_select_lens)
	_open_modal(m)


func _open_tutorials(focus_id: String = "") -> void:
	var m = TutorialsPanelScript.new()
	m.unlock_mode = false
	m.focus_guide_id = focus_id
	_open_modal(m)


func _open_level_guide_popup(focus_id: String) -> void:
	var m = TutorialsPanelScript.new()
	m.unlock_mode = true
	m.focus_guide_id = focus_id
	_open_modal(m)


func _on_leveled_up(new_lv: int) -> void:
	if not GameState.started:
		return
	if not GameData.has_method("guides_for_level"):
		return
	var guides: Array = GameData.call("guides_for_level", new_lv)
	if guides.is_empty():
		return
	var seen: Variant = GameState.get("seen_guides")
	var first_unseen_id: String = ""
	for g in guides:
		if not (g is Dictionary):
			continue
		var gid: String = String(g.get("id", ""))
		if gid == "":
			continue
		if seen is Dictionary:
			if not seen.has(gid):
				seen[gid] = true
				if first_unseen_id == "":
					first_unseen_id = gid
		elif first_unseen_id == "":
			first_unseen_id = gid
	if first_unseen_id != "":
		call_deferred("_open_level_guide_popup", first_unseen_id)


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
