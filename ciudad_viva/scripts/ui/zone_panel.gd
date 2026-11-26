extends ModalBase
## Ventana para desbloquear una zona del mapa (nivel, monedas, materiales de
## expansion estilo SimCity BuildIt y zona vecina necesarios).

var zone: Vector2i = Vector2i.ZERO


func _init() -> void:
	title = "Ampliar ciudad"
	panel_width = 1120.0


func refresh() -> void:
	UiKit.clear(body)
	var need: int = GameData.zone_level_req(zone)
	var need_pop: int = GameData.zone_pop_req(zone)
	var cur_pop: int = int(GameState.stats.get("pop", 0))
	var cost: int = GameData.zone_cost(zone)
	var items: Dictionary = GameData.zone_items(zone)
	var miss: int = GameState.specials_missing(items)
	body.add_child(UiKit.label("Zona nueva de %dx%d casillas" % [GameData.ZONE_SIZE, GameData.ZONE_SIZE], 32))
	var lv_ok: bool = GameState.level >= need
	body.add_child(UiKit.label(("✔ " if lv_ok else "✘ ") + "Nivel %d  (tienes %d)" % [need, GameState.level], 28, UiKit.GREEN if lv_ok else UiKit.RED))
	var pop_ok: bool = cur_pop >= need_pop
	body.add_child(UiKit.label(("✔ " if pop_ok else "✘ ") + "%d habitantes  (tienes %d)" % [need_pop, cur_pop], 28, UiKit.GREEN if pop_ok else UiKit.RED))
	var coin_ok: bool = GameState.coins >= cost
	body.add_child(UiKit.label(("✔ " if coin_ok else "✘ ") + "%s monedas" % UiKit.fmt_num(cost), 28, UiKit.GREEN if coin_ok else UiKit.RED))
	var adj: bool = GameState.zone_adjacent(zone)
	body.add_child(UiKit.label(("✔ " if adj else "✘ ") + "Debe tocar una zona ya desbloqueada", 28, UiKit.GREEN if adj else UiKit.RED))

	body.add_child(UiKit.label("Materiales de expansión necesarios (se consiguen al cobrar impuestos, pedidos e incidentes):", 23, UiKit.MUTED))
	var chips: HBoxContainer = UiKit.hbox(12)
	for sid in items:
		chips.add_child(UiKit.special_chip(sid, int(items[sid]), GameState.special_count(sid)))
	body.add_child(chips)

	var base_ok: bool = GameState.zone_block_reason(zone, true) == ""
	var row: HBoxContainer = UiKit.hbox(14)
	var go: Button = UiKit.button("Desbloquear zona", UiKit.GREEN, Vector2(0.0, 80.0), 30)
	go.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	go.disabled = not base_ok or miss > 0
	go.pressed.connect(_unlock.bind(false))
	row.add_child(go)
	if miss > 0:
		var sc_cost: int = miss * GameData.SPECIAL_SIMCASH
		var go_sc: Button = UiKit.button("Suplir %d materiales (%d Diamantes)" % [miss, sc_cost], UiKit.BLUE, Vector2(0.0, 80.0), 26)
		go_sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		go_sc.disabled = not base_ok or GameState.simcash < sc_cost
		go_sc.pressed.connect(_unlock.bind(true))
		row.add_child(go_sc)
	body.add_child(row)


func _unlock(use_simcash: bool) -> void:
	if GameState.unlock_zone(zone, use_simcash):
		close()
