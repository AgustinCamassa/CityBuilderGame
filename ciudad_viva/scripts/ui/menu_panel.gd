extends ModalBase
## Ajustes y menu de la ciudad: capas del mapa, perfil, tutoriales, opciones y partida.

signal open_tutorials_requested
signal open_profile_requested
signal lens_selected(id: String)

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

const MUSIC_STEPS := [1.0, 0.7, 0.4, 0.0]
const SFX_STEPS := [1.0, 0.7, 0.35, 0.0]
const AMBIENT_STEPS := [1.0, 0.6, 0.0]

var active_lens: String = ""
var _confirm_reset: bool = false


func _init() -> void:
	title = "Ajustes y menú"
	panel_width = 1180.0


func refresh() -> void:
	UiKit.clear(body)

	var lens_card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 18, 16.0)
	lens_card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var lens_col: VBoxContainer = UiKit.vbox(10)
	lens_card.add_child(lens_col)
	lens_col.add_child(UiKit.label("Capas del mapa", 28, UiKit.GOLD))

	var lens_grid: GridContainer = UiKit.grid(4, 10)
	lens_grid.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	for l in LENSES:
		var lens_id: String = String(l["id"])
		var is_active: bool = active_lens == lens_id
		var lb: Button = UiKit.button(String(l["name"]), UiKit.BLUE if is_active else UiKit.GRAY, Vector2(0.0, 60.0), 24)
		lb.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		lb.pressed.connect(_select_lens.bind(lens_id))
		lens_grid.add_child(lb)
	lens_col.add_child(lens_grid)
	body.add_child(lens_card)

	var sound_card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 18, 14.0)
	sound_card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var sound_col: VBoxContainer = UiKit.vbox(8)
	sound_card.add_child(sound_col)
	sound_col.add_child(UiKit.label("Sonido y música", 26, UiKit.GOLD))

	var row_sound: HBoxContainer = UiKit.hbox(12)
	var music_btn: Button = UiKit.button(_vol_label("Música", GameState.music_vol), UiKit.GREEN if GameState.music_vol > 0.0 else UiKit.GRAY, Vector2(0.0, 68.0), 24)
	music_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	music_btn.pressed.connect(_cycle_music)
	row_sound.add_child(music_btn)

	var sfx_btn: Button = UiKit.button(_vol_label("Efectos", GameState.sfx_vol), UiKit.BLUE if GameState.sfx_vol > 0.0 else UiKit.GRAY, Vector2(0.0, 68.0), 24)
	sfx_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sfx_btn.pressed.connect(_cycle_sfx)
	row_sound.add_child(sfx_btn)

	var amb_btn: Button = UiKit.button(_vol_label("Ambiente", GameState.ambient_vol), Color(0.22, 0.56, 0.68) if GameState.ambient_vol > 0.0 else UiKit.GRAY, Vector2(0.0, 68.0), 24)
	amb_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	amb_btn.pressed.connect(_cycle_ambient)
	row_sound.add_child(amb_btn)
	sound_col.add_child(row_sound)
	body.add_child(sound_card)

	var row_nav: HBoxContainer = UiKit.hbox(14)
	var profile_btn: Button = UiKit.button("Perfil y estadísticas", Color(0.22, 0.56, 0.68), Vector2(0.0, 66.0), 26)
	profile_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	profile_btn.pressed.connect(_open_profile)
	row_nav.add_child(profile_btn)
	var guides_btn: Button = UiKit.button("Guía y tutoriales", UiKit.BLUE, Vector2(0.0, 66.0), 26)
	guides_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	guides_btn.pressed.connect(_open_tutorials)
	row_nav.add_child(guides_btn)
	body.add_child(row_nav)

	var row_opts: HBoxContainer = UiKit.hbox(14)
	var anim: Button = UiKit.button("Animaciones: " + ("sí" if GameState.anim_on else "no"), UiKit.GRAY, Vector2(0.0, 66.0), 26)
	anim.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	anim.pressed.connect(_toggle_anim)
	row_opts.add_child(anim)
	var tut: Button = UiKit.button("Repetir tutorial", UiKit.GOLD, Vector2(0.0, 66.0), 26)
	tut.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	tut.pressed.connect(_replay_tutorial)
	row_opts.add_child(tut)
	body.add_child(row_opts)

	var row_save: HBoxContainer = UiKit.hbox(14)
	var save: Button = UiKit.button("Guardar partida", UiKit.BLUE, Vector2(0.0, 66.0), 26)
	save.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	save.pressed.connect(_save)
	row_save.add_child(save)
	var reset_text: String = "Pulsa de nuevo para borrar TODO" if _confirm_reset else "Reiniciar partida"
	var reset: Button = UiKit.button(reset_text, UiKit.RED, Vector2(0.0, 66.0), 26)
	reset.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	reset.pressed.connect(_reset)
	row_save.add_child(reset)
	body.add_child(row_save)
	body.add_child(UiKit.label("Ciudad Viva · prototipo en Godot 4", 22, UiKit.MUTED))


func _select_lens(id: String) -> void:
	active_lens = id
	lens_selected.emit(id)
	close()


func _open_profile() -> void:
	open_profile_requested.emit()
	close()


func _toggle_anim() -> void:
	GameState.anim_on = not GameState.anim_on
	GameState.state_changed.emit()


func _replay_tutorial() -> void:
	GameState.tutorial_step = 0
	GameState.state_changed.emit()
	close()


func _open_tutorials() -> void:
	open_tutorials_requested.emit()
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


func _vol_label(prefix: String, val: float) -> String:
	if val <= 0.0:
		return "%s: No" % prefix
	return "%s: %d%%" % [prefix, roundi(val * 100.0)]


func _next_vol_step(cur: float, steps: Array) -> float:
	for s in steps:
		var step: float = float(s)
		if step < cur - 0.01:
			return step
	return float(steps[0])


func _cycle_music() -> void:
	GameState.music_vol = _next_vol_step(GameState.music_vol, MUSIC_STEPS)
	GameState.state_changed.emit()
	refresh()


func _cycle_sfx() -> void:
	GameState.sfx_vol = _next_vol_step(GameState.sfx_vol, SFX_STEPS)
	GameState.state_changed.emit()
	refresh()


func _cycle_ambient() -> void:
	GameState.ambient_vol = _next_vol_step(GameState.ambient_vol, AMBIENT_STEPS)
	GameState.state_changed.emit()
	refresh()
