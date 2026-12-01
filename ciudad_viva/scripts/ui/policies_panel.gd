extends ModalBase
## Panel de gobierno municipal:
## - Hito de poblacion actual y progreso hacia el siguiente hito con recompensas.
## - Tipo impositivo (6%..14%): equilibrio entre recaudacion y felicidad.
## - Politicas de la ciudad: ordenanzas con efecto global y coste de mantenimiento.


func _init() -> void:
	title = "Gobierno Municipal: Hitos, Impuestos y Políticas"
	panel_width = 1600.0


func refresh() -> void:
	UiKit.clear(body)
	_build_milestone_box()
	_build_taxes_box()
	_build_policies_box()


func _build_milestone_box() -> void:
	var s: Dictionary = GameState.stats
	var pop: int = int(s.get("pop", 0))
	var p: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 18, 14.0)
	var v: VBoxContainer = UiKit.vbox(8)
	p.add_child(v)
	var head: HBoxContainer = UiKit.hbox(16)
	head.add_child(UiKit.label("Rango de la ciudad: %s" % GameState.city_title(), 30, UiKit.GOLD))
	head.add_child(UiKit.spacer())
	head.add_child(UiKit.label("Población: %d  ·  Felicidad: %d%%" % [pop, int(s.get("happiness", 0))], 28, UiKit.TEXT))
	v.add_child(head)

	var nxt: Dictionary = GameState.next_milestone()
	if nxt.is_empty():
		v.add_child(UiKit.label("¡Has alcanzado el rango máximo de Megalópolis!", 25, UiKit.GREEN))
	else:
		var target: int = int(nxt["pop"])
		var bar: ProgressBar = UiKit.progress(UiKit.GOLD, 20.0)
		bar.value = clampf(float(pop) / float(maxi(1, target)), 0.0, 1.0)
		v.add_child(bar)
		v.add_child(UiKit.label("Próximo hito: %s (%d / %d habitantes)  →  Recompensa: +%s monedas, +%d Diamantes y +%d materiales" % [
			nxt["name"], pop, target, UiKit.fmt_num(int(nxt["coins"])), int(nxt["simcash"]), int(nxt["items"]),
		], 24, UiKit.MUTED))
	body.add_child(p)


func _build_taxes_box() -> void:
	var p: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 18, 14.0)
	var v: VBoxContainer = UiKit.vbox(10)
	p.add_child(v)
	var td: Dictionary = GameState.tax_data()
	var happy_delta: int = roundi((float(td["happy"]) - 1.0) * 100.0)
	v.add_child(UiKit.label("Nivel de impuestos: %s (%d%%)  ·  Recaudación x%.2f  ·  Felicidad %+d%%" % [
		td["name"], int(td["pct"]), float(td["tax"]), happy_delta,
	], 27, UiKit.TEXT))
	var row: HBoxContainer = UiKit.hbox(12)
	for i in range(GameData.TAX_LEVELS.size()):
		var d: Dictionary = GameData.TAX_LEVELS[i]
		var active: bool = i == GameState.tax_level
		var hd: int = roundi((float(d["happy"]) - 1.0) * 100.0)
		var btn: Button = UiKit.button("%s (%d%%)\nFelicidad %+d%%" % [d["name"], int(d["pct"]), hd],
				UiKit.BLUE if active else UiKit.GRAY, Vector2(0.0, 82.0), 22)
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.pressed.connect(_set_tax.bind(i))
		row.add_child(btn)
	v.add_child(row)
	body.add_child(p)


func _build_policies_box() -> void:
	var upkeep: int = roundi(GameState.policy_cost() * 100.0)
	body.add_child(UiKit.label("Políticas municipales (mantenimiento actual: -%d%% de los impuestos cobrados):" % upkeep, 26, UiKit.TEXT))
	var sc: ScrollContainer = UiKit.scroll(false, Vector2(0.0, 320.0))
	sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.size_flags_vertical = Control.SIZE_EXPAND_FILL
	var grid: GridContainer = UiKit.grid(2, 12)
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(grid)
	for id in GameData.POLICIES:
		grid.add_child(_policy_card(id))
	body.add_child(sc)


func _policy_card(id: String) -> Control:
	var d: Dictionary = GameData.POLICIES[id]
	var active: bool = GameState.has_policy(id)
	var locked: bool = GameState.level < int(d["level"])
	var bg: Color = Color(0.18, 0.32, 0.24) if active else UiKit.PANEL_LIGHT
	var card: PanelContainer = UiKit.panel(bg, 16, 12.0)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var h: HBoxContainer = UiKit.hbox(12)
	card.add_child(h)
	var v: VBoxContainer = UiKit.vbox(4)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_child(UiKit.label("%s  (Coste: %d%%)" % [d["name"], roundi(float(d["cost"]) * 100.0)], 25, UiKit.TEXT))
	var desc: Label = UiKit.label(String(d["desc"]), 21, UiKit.MUTED)
	desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	v.add_child(desc)
	h.add_child(v)

	var btn: Button
	if locked:
		btn = UiKit.button("Nivel %d" % int(d["level"]), UiKit.GRAY, Vector2(180.0, 64.0), 23)
		btn.disabled = true
	else:
		btn = UiKit.button("Activa" if active else "Activar", UiKit.GREEN if active else UiKit.GRAY, Vector2(180.0, 64.0), 24)
		btn.pressed.connect(_toggle_policy.bind(id))
	h.add_child(btn)
	return card


func _set_tax(i: int) -> void:
	GameState.set_tax_level(i)


func _toggle_policy(id: String) -> void:
	GameState.toggle_policy(id)
