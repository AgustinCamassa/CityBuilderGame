extends Control
## Tutorial guiado: el jugador empieza desde cero y aprende a trazar calles, cubrir luz y agua,
## construir viviendas, cobrar impuestos, producir bienes, colocar oficinas y servicios, y usar pedidos y pase.
## El paso actual vive en GameState.tutorial_step (0..9, -1 = terminado), asi que se guarda con la partida.

const STEPS := [
	{"title": "¡Bienvenido, alcalde! Nombra tu ciudad", "text": "Empiezas desde cero. Ponle nombre a tu ciudad (máx. 16 caracteres) para empezar. Podrás cambiarlo y consultar todas tus estadísticas en cualquier momento tocando tu perfil arriba a la izquierda.", "btn": "Confirmar y empezar", "pulse": ""},
	{"title": "1. Traza tu primera calle", "text": "Pulsa «Carreteras» y arrastra desde la entrada hacia arriba para dibujar al menos 5 casillas de calle.", "btn": "", "pulse": "roads"},
	{"title": "2. Energía y agua primero", "text": "Antes de construir viviendas necesitas cubrir sus necesidades básicas de luz y agua. Abre «Construir → Utilidades» y coloca una Planta eléctrica y una Torre de agua junto a tu calle.", "btn": "", "pulse": "build"},
	{"title": "3. Construye 3 viviendas", "text": "¡Ya tienes luz y agua! Abre «Construir → Viviendas» y coloca 3 Casas pegadas a tu calle. Cada vivienda suma habitantes e impuestos (las obras del tutorial tardan solo 3 segundos).", "btn": "", "pulse": "build"},
	{"title": "4. Cobra tus primeros impuestos", "text": "Cuando aparezca el icono de moneda «$» sobre una casa, tócalo: con un solo toque cobras los impuestos de todas tus viviendas.", "btn": "", "pulse": ""},
	{"title": "5. Industria y comercio", "text": "Para mejorar casas y cumplir pedidos necesitas producir bienes. Construye 1 Fábrica básica (Industria) y 1 Ferretería (Comercio) junto a tu calle. Recuerda: al terminar un producto puedes tocarlo directamente dentro del panel para recogerlo sin cerrar la ventana.", "btn": "", "pulse": "build"},
	{"title": "6. Oficinas para tus servicios", "text": "Antes de poner policía, bomberos o salud, necesitas respaldo administrativo: las Oficinas Administrativas generan los puntos que permiten que tus servicios funcionen al 100%. Construye 1 Oficina Administrativa (Viviendas/Oficinas) junto a tu calle.", "btn": "", "pulse": "build"},
	{"title": "7. Protege tu ciudad", "text": "¡Genial! Ahora que tu Oficina Administrativa respalda los servicios, abre «Construir → Servicios» y coloca un Puesto de policía junto a tu calle para cubrir a tus vecinos.", "btn": "", "pulse": "build"},
	{"title": "8. Pedidos, Diario y Pase", "text": "En «Pedidos» envías productos para ganar monedas, XP y materiales de expansión (al desbloquear Tren, Puerto y Aeropuerto abrirás envíos más lucrativos, y el Aeropuerto otorga Diamantes). En «Pase» tienes el Pase de Alcalde (gana puntos jugando para desbloquear premios) y las Recompensas Diarias + Cofre Semanal.", "btn": "Siguiente", "pulse": ""},
	{"title": "9. ¡Tu ciudad está lista!", "text": "Mejora viviendas con bienes para crecer, añade parques y turismo para ganar Diamantes y consulta «Ajustes (⚙) → Guía y tutoriales» siempre que tengas dudas. ¡Mucho éxito, alcalde!", "btn": "¡A jugar!", "pulse": ""},
]

var hud
var map
var _title: Label
var _text: Label
var _step_label: Label
var _name_box: HBoxContainer
var _name_input: LineEdit
var _name_count: Label
var _next: Button
var _panel: PanelContainer
var _shown: int = -99
var _tax_done: bool = false
var _advancing: bool = false
var _pulsing: Button = null
var _pulse_tween: Tween = null


func setup(p_hud, p_map) -> void:
	hud = p_hud
	map = p_map
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel = UiKit.panel(Color(0.07, 0.12, 0.10, 0.94), 22, 18.0)
	_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	_panel.gui_input.connect(_on_panel_input)
	_panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_panel.offset_top = 114.0
	_panel.custom_minimum_size = Vector2(1380.0, 0.0)
	var col: VBoxContainer = UiKit.vbox(8)
	_panel.add_child(col)
	var head: HBoxContainer = UiKit.hbox(12)
	_title = UiKit.label("", 38, UiKit.GOLD)
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_step_label = UiKit.label("", 26, UiKit.MUTED)
	head.add_child(_title)
	head.add_child(_step_label)
	col.add_child(head)
	_text = UiKit.label("", 31)
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.custom_minimum_size = Vector2(1300.0, 0.0)
	col.add_child(_text)

	_name_box = UiKit.hbox(12)
	_name_input = LineEdit.new()
	_name_input.max_length = 16
	_name_input.placeholder_text = "Ej: Ciudad Viva (máx. 16)"
	_name_input.custom_minimum_size = Vector2(640.0, 66.0)
	_name_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_name_input.add_theme_font_size_override("font_size", 29)
	_name_input.add_theme_color_override("font_color", UiKit.TEXT)
	_name_input.add_theme_color_override("font_placeholder_color", UiKit.MUTED)
	var input_sb: StyleBoxFlat = UiKit.style(Color(0.08, 0.12, 0.16), 14, 12.0)
	_name_input.add_theme_stylebox_override("normal", input_sb)
	_name_input.add_theme_stylebox_override("focus", input_sb)
	_name_input.text_changed.connect(_on_name_changed)
	_name_input.text_submitted.connect(_on_name_submitted)
	_name_box.add_child(_name_input)
	_name_count = UiKit.label("0/16", 24, UiKit.MUTED)
	_name_box.add_child(_name_count)
	col.add_child(_name_box)

	var row: HBoxContainer = UiKit.hbox(14)
	var skip: Button = UiKit.button("Saltar tutorial", UiKit.GRAY, Vector2(310.0, 74.0), 29)
	skip.mouse_filter = Control.MOUSE_FILTER_STOP
	skip.pressed.connect(_finish.bind(false))
	row.add_child(skip)
	row.add_child(UiKit.spacer())
	_next = UiKit.button("Siguiente", UiKit.GREEN, Vector2(280.0, 74.0), 29)
	_next.mouse_filter = Control.MOUSE_FILTER_STOP
	_next.pressed.connect(_on_next)
	row.add_child(_next)
	col.add_child(row)
	add_child(_panel)
	GameState.tax_collected.connect(_on_tax)
	GameState.state_changed.connect(_check)
	GameState.ticked.connect(_check)
	map.mode_changed.connect(_refresh_hints)
	_refresh()


func _on_panel_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton or ev is InputEventScreenTouch or ev is InputEventScreenDrag:
		_panel.accept_event()


func _on_tax(_n: int) -> void:
	_tax_done = true
	_check()


func _on_name_changed(new_text: String) -> void:
	_name_count.text = "%d/16" % new_text.length()


func _on_name_submitted(_submitted_text: String) -> void:
	_on_next()


func _on_next() -> void:
	var st: int = GameState.tutorial_step
	if st == 0:
		var chosen: String = _name_input.text.strip_edges()
		GameState.set_city_name(chosen if chosen != "" else "Mi Ciudad")
	if st == STEPS.size() - 1:
		_finish(true)
	else:
		_advance()


func _advance() -> void:
	if _advancing:
		return
	_advancing = true
	var st: int = GameState.tutorial_step
	GameState.tutorial_step = st + 1
	_tax_done = false
	# Recompensas del tutorial (para desbloquear Nivel 2 y financiar industria/servicios).
	if st == 4:
		GameState.add_coins(1600)
		GameState.add_xp(160)
	elif st == 5:
		GameState.add_coins(1000)
	_advancing = false
	GameState.state_changed.emit()
	_refresh()


func _finish(completed: bool) -> void:
	GameState.tutorial_step = -1
	if completed:
		GameState.add_coins(500)
		GameState.add_simcash(2)
		GameState.notify("¡Tutorial completado! +500 monedas, +2 Diamantes")
	_pulse(null)
	map.hint_cells = []
	GameState.save_game()
	GameState.state_changed.emit()
	_refresh()


func _step_done(st: int) -> bool:
	match st:
		1:
			return GameState.conn.size() >= 6
		2:
			return int(GameState.stats.get("power_supply", 0)) > 0 and int(GameState.stats.get("water_supply", 0)) > 0
		3:
			return _houses(3)
		4:
			return _tax_done
		5:
			var has_factory: bool = false
			var has_shop: bool = false
			for b in GameState.buildings.values():
				if not GameState.is_active(b):
					continue
				var k: String = GameState.kind_of(b)
				if k == "factory":
					has_factory = true
				elif k == "shop":
					has_shop = true
			return has_factory and has_shop
		6:
			for b in GameState.buildings.values():
				if String(b.get("type", "")) == "oficina_admin" and bool(b.get("road_ok", false)):
					return true
			return false
		7:
			for b in GameState.buildings.values():
				if GameState.kind_of(b) == "house" and (b.get("cov", []) as Array).has("policia"):
					return true
				if String(b.get("type", "")) == "puesto_policia" and bool(b.get("road_ok", false)):
					return true
			return false
	return false


func _houses(n: int) -> bool:
	var c: int = 0
	for b in GameState.buildings.values():
		if GameState.kind_of(b) == "house" and bool(b.get("road_ok", false)):
			c += 1
	return c >= n


func _check() -> void:
	if _advancing:
		return
	var st: int = GameState.tutorial_step
	if st >= 1 and st <= 7 and _step_done(st):
		_advance()
		return
	if st != _shown:
		_refresh()


func _refresh() -> void:
	var st: int = GameState.tutorial_step
	_shown = st
	visible = st >= 0
	if st < 0 or st >= STEPS.size():
		_pulse(null)
		map.hint_cells = []
		return
	var d: Dictionary = STEPS[st]
	_title.text = String(d["title"])
	_text.text = String(d["text"])
	_step_label.text = "Tutorial %d/%d" % [st + 1, STEPS.size()]
	_name_box.visible = (st == 0)
	if st == 0 and not _name_input.has_focus():
		if _name_input.text == "" or _name_input.text != GameState.city_name:
			_name_input.text = GameState.city_name
		_on_name_changed(_name_input.text)
	_next.visible = String(d["btn"]) != ""
	_next.text = String(d["btn"])
	match String(d["pulse"]):
		"roads":
			_pulse(hud.btn_roads)
		"build":
			_pulse(hud.btn_build)
		_:
			_pulse(null)
	_refresh_hints()


func _refresh_hints() -> void:
	var st: int = GameState.tutorial_step
	var cells: Array = []
	if st == 0:
		cells = [GameData.ENTRY]
	elif st == 1:
		for i in range(1, 6):
			cells.append(Vector2i(GameData.ENTRY.x, GameData.ENTRY.y - i))
	elif st in [2, 3, 5, 6, 7]:
		cells = _free_next_to_roads(4)
	map.hint_cells = cells


## Casillas libres pegadas a una calle conectada (para sugerir donde colocar edificios).
func _free_next_to_roads(n: int) -> Array:
	var out: Array = []
	var keys: Array = GameState.conn.keys()
	keys.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.y > b.y or (a.y == b.y and a.x < b.x))
	for c in keys:
		for d in [Vector2i(-1, 0), Vector2i(1, 0)]:
			var cell: Vector2i = c + d
			if GameState.is_cell_free(cell) and not out.has(cell):
				out.append(cell)
				if out.size() >= n:
					return out
	return out


func _pulse(btn: Button) -> void:
	if _pulsing == btn:
		return
	if _pulse_tween != null:
		_pulse_tween.kill()
	if _pulsing != null and is_instance_valid(_pulsing):
		_pulsing.modulate = Color.WHITE
	_pulsing = btn
	if btn == null:
		return
	_pulse_tween = create_tween().set_loops()
	_pulse_tween.tween_property(btn, "modulate", Color(1.5, 1.4, 0.7), 0.5)
	_pulse_tween.tween_property(btn, "modulate", Color.WHITE, 0.5)
