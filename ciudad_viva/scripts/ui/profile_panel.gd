extends ModalBase
## Perfil de la ciudad: cambio de nombre (max. 16 caracteres) y estadisticas completas.

var _name_input: LineEdit
var _count_lbl: Label
var _stats_scroll: ScrollContainer
var _stats_host: VBoxContainer


func _init() -> void:
	title = "Perfil de la ciudad"
	panel_width = 1280.0


func _build() -> void:
	var card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 18, 16.0)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var col: VBoxContainer = UiKit.vbox(10)
	card.add_child(col)

	col.add_child(UiKit.label("Nombre de la ciudad (máx. 16 caracteres)", 28, UiKit.GOLD))

	var row: HBoxContainer = UiKit.hbox(12)
	_name_input = LineEdit.new()
	_name_input.max_length = GameState.CITY_NAME_MAX_LEN
	_name_input.placeholder_text = "Escribe el nombre de tu ciudad"
	_name_input.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_name_input.custom_minimum_size = Vector2(0.0, 68.0)
	_name_input.add_theme_font_size_override("font_size", 30)
	_name_input.add_theme_color_override("font_color", UiKit.TEXT)
	_name_input.add_theme_color_override("font_placeholder_color", UiKit.MUTED)
	var input_sb: StyleBoxFlat = UiKit.style(Color(0.08, 0.11, 0.16), 14, 12.0)
	var focus_sb: StyleBoxFlat = UiKit.style(Color(0.10, 0.15, 0.22), 14, 12.0)
	focus_sb.border_color = UiKit.GOLD
	focus_sb.set_border_width_all(2)
	_name_input.add_theme_stylebox_override("normal", input_sb)
	_name_input.add_theme_stylebox_override("focus", focus_sb)
	_name_input.text = GameState.city_name
	_name_input.text_changed.connect(_on_name_changed)
	_name_input.text_submitted.connect(_on_name_submitted)
	row.add_child(_name_input)

	_count_lbl = UiKit.label("", 24, UiKit.MUTED)
	_count_lbl.custom_minimum_size = Vector2(72.0, 0.0)
	_count_lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	row.add_child(_count_lbl)

	var save_btn: Button = UiKit.button("Guardar nombre", UiKit.GREEN, Vector2(250.0, 68.0), 27)
	save_btn.pressed.connect(_save_name)
	row.add_child(save_btn)

	col.add_child(row)
	body.add_child(card)
	_on_name_changed(_name_input.text)

	body.add_child(UiKit.label("Estadísticas de la ciudad", 30, UiKit.GOLD))
	_stats_scroll = UiKit.scroll(false, Vector2(0.0, 460.0))
	_stats_scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_stats_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_stats_host = UiKit.vbox(10)
	_stats_host.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_stats_scroll.add_child(_stats_host)
	body.add_child(_stats_scroll)


func refresh() -> void:
	if _stats_host == null:
		return
	UiKit.clear(_stats_host)
	var s: Dictionary = GameState.stats
	var grid: GridContainer = UiKit.grid(2, 12)
	grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL

	_stat(grid, "Nombre actual", GameState.display_city_name(), UiKit.GOLD)
	_stat(grid, "Rango de ciudad", GameState.city_title(), Color(0.95, 0.85, 0.45))
	_stat(grid, "Nivel", "%d  (%d / %d XP)" % [GameState.level, GameState.xp, GameData.xp_needed(GameState.level)])
	_stat(grid, "Población", "%s hab.  (%d viviendas)" % [UiKit.fmt_num(int(s.get("pop", 0))), int(s.get("houses", 0))])
	_stat(grid, "Felicidad", "%d%%  (Impuestos: %d%%)" % [int(s.get("happiness", 0)), int(GameState.tax_data()["pct"])],
			UiKit.GREEN if int(s.get("happiness", 0)) >= 70 else (UiKit.GOLD if int(s.get("happiness", 0)) >= 45 else UiKit.RED))
	_stat(grid, "Capacidad administrativa", "%d pts  (%d oficinas)" % [int(s.get("admin", 0)), int(s.get("offices", 0))],
			Color(0.58, 0.84, 1.0))

	var svc_adm_d: int = int(s.get("svc_admin_demand", 0))
	if svc_adm_d > 0:
		_stat(grid, "Gestión de servicios", "%d / %d" % [int(s.get("svc_admin_supply", 0)), svc_adm_d],
				UiKit.GREEN if bool(s.get("svc_admin_ok", true)) else UiKit.RED)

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

	var tech_d: int = int(s.get("tech_demand", 0))
	if tech_d > 0 or int(s.get("tech_supply", 0)) > 0:
		_stat(grid, "Cobertura tecnológica", "%d / %d" % [int(s.get("tech_supply", 0)), tech_d],
				UiKit.GREEN if bool(s.get("tech_ok", true)) else UiKit.RED)

	var lcap: int = int(s.get("leisure_cap", 0))
	var lbst: int = roundi(float(s.get("leisure_boost", 0.0)) * 100.0)
	_stat(grid, "Ocio y cultura", "%d / %d hab. (+%d%%)" % [lcap, int(s.get("pop", 0)), lbst],
			UiKit.GREEN if bool(s.get("leisure_ok", true)) else UiKit.GOLD)

	var tpts: int = int(s.get("tourism", 0))
	var tlv: int = int(s.get("tourism_level", 0))
	_stat(grid, "Turismo", "%d pts  (Nivel %d)" % [tpts, tlv], Color(0.95, 0.72, 0.92))

	var worst_t: int = roundi(float(s.get("worst_traffic", 0.0)) * 100.0)
	var cong: int = int(s.get("congested", 0))
	_stat(grid, "Tráfico", "pico %d%%  (%d atascos)" % [worst_t, cong],
			UiKit.RED if cong > 0 else UiKit.GREEN)

	var poll: int = int(s.get("polluted", 0))
	_stat(grid, "Contaminación", "%d casas afectadas" % poll,
			UiKit.RED if poll > 0 else UiKit.GREEN)

	_stat(grid, "Infraestructura", "%d edificios · %d calles · %d vías" % [
		GameState.buildings.size(), GameState.roads.size(), GameState.rails.size(),
	])
	_stat(grid, "Zonas desbloqueadas", "%d / %d" % [
		GameState.zones.size(), GameData.UNLOCKABLE_ZONES,
	])

	var stats_card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 18, 16.0)
	stats_card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stats_card.add_child(grid)
	_stats_host.add_child(stats_card)


func _stat(grid: GridContainer, stat_name: String, value: String, color: Color = UiKit.TEXT) -> void:
	var l: Label = UiKit.label(stat_name, 27, UiKit.MUTED)
	l.custom_minimum_size = Vector2(390.0, 0.0)
	grid.add_child(l)
	var v: Label = UiKit.label(value, 28, color)
	v.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	grid.add_child(v)


func _on_name_changed(new_text: String) -> void:
	if _count_lbl != null:
		var n: int = new_text.length()
		_count_lbl.text = "%d/%d" % [n, GameState.CITY_NAME_MAX_LEN]
		_count_lbl.add_theme_color_override("font_color", UiKit.GOLD if n >= GameState.CITY_NAME_MAX_LEN else UiKit.MUTED)


func _on_name_submitted(_new_text: String) -> void:
	_save_name()


func _save_name() -> void:
	if _name_input == null:
		return
	var saved: String = GameState.set_city_name(_name_input.text)
	_name_input.text = saved
	_on_name_changed(saved)
	if saved == "":
		GameState.notify("Nombre restablecido a %s" % GameState.display_city_name())
	else:
		GameState.notify("Ciudad renombrada: %s" % saved)
	refresh()
