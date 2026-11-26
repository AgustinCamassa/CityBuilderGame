extends Control
## Tutorial guiado: el jugador empieza desde cero y aprende a abrir calle desde la autopista,
## colocar casas, cobrar impuestos (tocando UNA casa se cobran todas), servicios y ampliaciones.
## El paso actual vive en GameState.tutorial_step (0..8, -1 = terminado), asi que se guarda con la partida.

const STEPS := [
	{"title": "¡Bienvenido, alcalde!", "text": "Empiezas desde cero. Por la autopista de abajo llega todo a tu ciudad: solo se puede construir en calles conectadas a ella. Vamos paso a paso.", "btn": "Empezar", "pulse": ""},
	{"title": "1. Abre una calle", "text": "Pulsa «Carreteras» y arrastra el dedo desde la entrada (casilla amarilla) hacia arriba: dibuja al menos 5 casillas.", "btn": "", "pulse": "roads"},
	{"title": "2. Coloca una casa", "text": "Pulsa «Construir», elige «Casa» y colócala pegada a la calle. Las casillas amarillas son buenas posiciones. Confirma con «Colocar».", "btn": "", "pulse": "build"},
	{"title": "3. Más casas", "text": "Construye hasta 3 casas junto a la calle. Cada vivienda aporta habitantes e impuestos (durante el tutorial las obras tardan 3 segundos).", "btn": "", "pulse": "build"},
	{"title": "4. Cobra impuestos", "text": "Cuando una casa muestre la moneda «$», tócala: con un solo toque cobras los impuestos de TODAS las viviendas del mapa.", "btn": "", "pulse": ""},
	{"title": "5. Energía y agua", "text": "Las casas necesitan electricidad y agua. Construye una Planta eléctrica y una Torre de agua junto a la calle (menú Construir → Utilidades). ¡Te regalamos monedas para ello!", "btn": "", "pulse": "build"},
	{"title": "6. Servicios por capacidad", "text": "Policía, bomberos y salud funcionan como la luz: cada edificio cubre a un máximo de habitantes (tienes versión pequeña 1x1 y grande 2x2). Construye un Puesto de policía junto a tu calle (Servicios).", "btn": "", "pulse": "build"},
	{"title": "7. Casas que crecen y ocio", "text": "Para subir una casa de nivel necesitas los bienes de tu nivel actual. Los edificios de ocio de 1x1 dan bonus a su alrededor y los de 2x2 (como la Cancha de fútbol) suman ocio acumulativo por habitantes.", "btn": "Siguiente", "pulse": ""},
	{"title": "8. Mercado, Gobierno y Capas", "text": "En «Mercado» compras y vendes con otras ciudades; en «Gobierno» ajustas impuestos y políticas (Cities: Skylines); y en «Capas» ves el tráfico, servicios y contaminación. ¡A jugar!", "btn": "¡A jugar!", "pulse": ""},
]

var hud
var map
var _title: Label
var _text: Label
var _step_label: Label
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
	_panel = UiKit.panel(Color(0.07, 0.12, 0.10, 0.94), 22, 16.0)
	_panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_panel.offset_top = 112.0
	_panel.custom_minimum_size = Vector2(1180.0, 0.0)
	var col: VBoxContainer = UiKit.vbox(6)
	_panel.add_child(col)
	var head: HBoxContainer = UiKit.hbox(12)
	_title = UiKit.label("", 32, UiKit.GOLD)
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_step_label = UiKit.label("", 22, UiKit.MUTED)
	head.add_child(_title)
	head.add_child(_step_label)
	col.add_child(head)
	_text = UiKit.label("", 26)
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.custom_minimum_size = Vector2(1100.0, 0.0)
	col.add_child(_text)
	var row: HBoxContainer = UiKit.hbox(14)
	var skip: Button = UiKit.button("Saltar tutorial", UiKit.GRAY, Vector2(280.0, 60.0), 24)
	skip.pressed.connect(_finish.bind(false))
	row.add_child(skip)
	row.add_child(UiKit.spacer())
	_next = UiKit.button("Siguiente", UiKit.GREEN, Vector2(260.0, 60.0), 26)
	_next.pressed.connect(_on_next)
	row.add_child(_next)
	col.add_child(row)
	add_child(_panel)
	GameState.tax_collected.connect(_on_tax)
	GameState.state_changed.connect(_check)
	GameState.ticked.connect(_check)
	map.mode_changed.connect(_refresh_hints)
	_refresh()


func _on_tax(_n: int) -> void:
	_tax_done = true
	_check()


func _on_next() -> void:
	var st: int = GameState.tutorial_step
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
	# Recompensas del tutorial (para llegar a las fases siguientes con fondos y nivel).
	if st == 4:
		GameState.add_coins(1400)
		GameState.add_xp(100)
	elif st == 5:
		GameState.add_coins(1000)
		GameState.add_xp(30)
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
			return _houses(1)
		3:
			return _houses(3)
		4:
			return _tax_done
		5:
			return int(GameState.stats.get("power_supply", 0)) > 0 and int(GameState.stats.get("water_supply", 0)) > 0
		6:
			for b in GameState.buildings.values():
				if GameState.kind_of(b) == "house" and (b.get("cov", []) as Array).has("policia"):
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
	if st >= 1 and st <= 6 and _step_done(st):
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
	elif st == 2 or st == 3 or st == 5 or st == 6:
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
