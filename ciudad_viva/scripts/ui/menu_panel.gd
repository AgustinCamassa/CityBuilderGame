extends ModalBase
## Menu de la ciudad: estadisticas, guardado y reinicio de la partida.

var _confirm_reset: bool = false


func _init() -> void:
	title = "Mi ciudad"
	panel_width = 1200.0


func refresh() -> void:
	UiKit.clear(body)
	var s: Dictionary = GameState.stats
	var grid: GridContainer = UiKit.grid(2, 10)
	_stat(grid, "Nivel", "%d  (%d / %d XP)" % [GameState.level, GameState.xp, GameData.xp_needed(GameState.level)])
	_stat(grid, "Rango de ciudad", GameState.city_title(), UiKit.GOLD)
	_stat(grid, "Población", str(int(s.get("pop", 0))))
	_stat(grid, "Capacidad administrativa", "%d pts  (%d oficinas)" % [int(s.get("admin", 0)), int(s.get("offices", 0))], Color(0.58, 0.84, 1.0))
	_stat(grid, "Felicidad", "%d%%  (Impuestos: %d%%)" % [int(s.get("happiness", 0)), int(GameState.tax_data()["pct"])])
	_stat(grid, "Energía", "%d / %d" % [int(s.get("power_supply", 0)), int(s.get("power_demand", 0))],
			UiKit.GREEN if bool(s.get("power_ok", true)) else UiKit.RED)
	_stat(grid, "Agua", "%d / %d" % [int(s.get("water_supply", 0)), int(s.get("water_demand", 0))],
			UiKit.GREEN if bool(s.get("water_ok", true)) else UiKit.RED)
	var util: Dictionary = s.get("util", {})
	var sew: Dictionary = util.get("alcantarillado", {})
	var wst: Dictionary = util.get("residuos", {})
	_stat(grid, "Alcantarillado", "%d / %d" % [int(sew.get("supply", 0)), int(sew.get("demand", 0))],
			UiKit.GREEN if bool(sew.get("ok", true)) else UiKit.RED)
	_stat(grid, "Residuos", "%d / %d" % [int(wst.get("supply", 0)), int(wst.get("demand", 0))],
			UiKit.GREEN if bool(wst.get("ok", true)) else UiKit.RED)
	var lcap: int = int(s.get("leisure_cap", 0))
	var lbst: int = roundi(float(s.get("leisure_boost", 0.0)) * 100.0)
	_stat(grid, "Ocio global (2x2)", "+%d%%  (%d / %d hab.)" % [lbst, lcap, int(s.get("pop", 0))],
			UiKit.GREEN if bool(s.get("leisure_ok", true)) else UiKit.GOLD)
	_stat(grid, "Casas contaminadas", str(int(s.get("polluted", 0))),
			UiKit.GREEN if int(s.get("polluted", 0)) == 0 else UiKit.RED)
	_stat(grid, "Edificios", str(GameState.buildings.size()))
	_stat(grid, "Carreteras", str(GameState.roads.size()))
	var wt: float = float(s.get("worst_traffic", 0.0))
	_stat(grid, "Tráfico (tramo más cargado)", "%d%%" % int(wt * 100.0), UiKit.GREEN if wt <= 0.85 else (Color("f2a33a") if wt <= 1.0 else UiKit.RED))
	_stat(grid, "Zonas desbloqueadas", "%d / %d" % [GameState.zones.size(), GameData.ZONES * GameData.ZONES])
	body.add_child(grid)

	var row0: HBoxContainer = UiKit.hbox(14)
	var anim: Button = UiKit.button("Animaciones: " + ("sí" if GameState.anim_on else "no"), UiKit.GRAY, Vector2(0.0, 76.0), 28)
	anim.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	anim.pressed.connect(_toggle_anim)
	row0.add_child(anim)
	var tut: Button = UiKit.button("Repetir tutorial", UiKit.GOLD, Vector2(0.0, 76.0), 28)
	tut.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tut.pressed.connect(_replay_tutorial)
	row0.add_child(tut)
	body.add_child(row0)

	var row: HBoxContainer = UiKit.hbox(14)
	var save: Button = UiKit.button("Guardar partida", UiKit.BLUE, Vector2(0.0, 76.0), 28)
	save.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	save.pressed.connect(_save)
	row.add_child(save)
	var reset_text: String = "Pulsa de nuevo para borrar TODO" if _confirm_reset else "Reiniciar partida"
	var reset: Button = UiKit.button(reset_text, UiKit.RED, Vector2(0.0, 76.0), 28)
	reset.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	reset.pressed.connect(_reset)
	row.add_child(reset)
	body.add_child(row)
	body.add_child(UiKit.label("Ciudad Viva · prototipo en Godot 4", 22, UiKit.MUTED))


func _stat(grid: GridContainer, stat_name: String, value: String, color: Color = UiKit.TEXT) -> void:
	var l: Label = UiKit.label(stat_name, 28, UiKit.MUTED)
	l.custom_minimum_size = Vector2(300.0, 0.0)
	grid.add_child(l)
	grid.add_child(UiKit.label(value, 30, color))


func _toggle_anim() -> void:
	GameState.anim_on = not GameState.anim_on
	GameState.state_changed.emit()


func _replay_tutorial() -> void:
	GameState.tutorial_step = 0
	GameState.state_changed.emit()
	close()


func _save() -> void:
	GameState.save_game()
	GameState.notify("Partida guardada")


func _reset() -> void:
	if not _confirm_reset:
		_confirm_reset = true
		refresh()
		return
	GameState.reset_game()
	close()
