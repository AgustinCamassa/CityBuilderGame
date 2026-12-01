extends ModalBase
## Manual escrito de mecanicas con indice lateral y modo emergente al subir de nivel.

var unlock_mode: bool = false
var focus_guide_id: String = ""

var _topic_buttons: Dictionary = {}   # id (String) -> Button
var _reader_scroll: ScrollContainer = null
var _reader_title: Label = null
var _reader_level: Label = null
var _reader_summary: Label = null
var _reader_body: Label = null


func _init() -> void:
	title = "Guía y tutoriales"
	panel_width = 1480.0


func select_guide(guide_id: String) -> void:
	focus_guide_id = guide_id
	if not is_node_ready():
		return
	if unlock_mode:
		unlock_mode = false
		refresh()
		return
	var g: Dictionary = _resolve_guide()
	if not g.is_empty():
		_apply_reader_guide(g)
		_refresh_topic_highlights()


func refresh() -> void:
	UiKit.clear(body)
	_topic_buttons.clear()
	_reader_scroll = null
	_reader_title = null
	_reader_level = null
	_reader_summary = null
	_reader_body = null

	var guides: Array = _all_guides()
	if guides.is_empty():
		box.custom_minimum_size = Vector2(900.0, 0.0)
		title_label.text = "Guía y tutoriales"
		body.add_child(UiKit.label("No hay guías disponibles todavía.", 26, UiKit.MUTED))
		var ok_btn: Button = UiKit.button("¡Entendido!", UiKit.GREEN, Vector2(0.0, 74.0), 26)
		ok_btn.pressed.connect(close)
		body.add_child(ok_btn)
		box.reset_size()
		return

	var active: Dictionary = _resolve_guide()
	focus_guide_id = String(active.get("id", ""))

	if unlock_mode:
		_build_unlock_popup(active)
	else:
		_build_manual_view(guides, active)
	box.reset_size()


func _build_unlock_popup(g: Dictionary) -> void:
	var lv: int = int(g.get("unlock_level", GameState.level))
	box.custom_minimum_size = Vector2(980.0, 0.0)
	title_label.text = "¡Nueva mecánica desbloqueada! (Nivel %d)" % lv

	var card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 20, 18.0)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var v: VBoxContainer = UiKit.vbox(10)
	card.add_child(v)

	var g_title: Label = UiKit.label(String(g.get("title", "")), 32, UiKit.GOLD)
	g_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	g_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	v.add_child(g_title)

	var summary: String = String(g.get("summary", ""))
	if summary != "":
		var g_sum: Label = UiKit.label(summary, 24, UiKit.MUTED)
		g_sum.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		g_sum.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		v.add_child(g_sum)

	var sc: ScrollContainer = ScrollContainer.new()
	sc.scroll_deadzone = 10
	sc.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	sc.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	sc.custom_minimum_size = Vector2(0.0, 260.0)
	sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var g_body: Label = UiKit.label(String(g.get("body", "")), 25, UiKit.TEXT)
	g_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	g_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(g_body)
	v.add_child(sc)
	body.add_child(card)

	var row: HBoxContainer = UiKit.hbox(14)
	var index_btn: Button = UiKit.button("Abrir índice de guías", UiKit.BLUE, Vector2(0.0, 74.0), 25)
	index_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	index_btn.pressed.connect(_open_full_index)
	row.add_child(index_btn)

	var ok_btn: Button = UiKit.button("¡Entendido!", UiKit.GREEN, Vector2(0.0, 74.0), 26)
	ok_btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	ok_btn.pressed.connect(close)
	row.add_child(ok_btn)
	body.add_child(row)


func _build_manual_view(guides: Array, active: Dictionary) -> void:
	box.custom_minimum_size = Vector2(1480.0, 0.0)
	title_label.text = "Guía y tutoriales"

	var split: HBoxContainer = UiKit.hbox(16)
	split.custom_minimum_size = Vector2(0.0, 560.0)
	split.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_child(split)

	var left_panel: PanelContainer = UiKit.panel(Color(0.08, 0.11, 0.15, 0.92), 18, 12.0)
	left_panel.custom_minimum_size = Vector2(380.0, 0.0)
	left_panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	split.add_child(left_panel)

	var left_col: VBoxContainer = UiKit.vbox(10)
	left_panel.add_child(left_col)
	left_col.add_child(UiKit.label("Índice", 26, UiKit.GOLD))

	var index_scroll: ScrollContainer = ScrollContainer.new()
	index_scroll.scroll_deadzone = 10
	index_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	index_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	index_scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	index_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left_col.add_child(index_scroll)

	var index_list: VBoxContainer = UiKit.vbox(8)
	index_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	index_scroll.add_child(index_list)

	for item in guides:
		if not (item is Dictionary):
			continue
		var g: Dictionary = item
		var gid: String = String(g.get("id", ""))
		var lv: int = int(g.get("unlock_level", 1))
		var lbl_text: String = "Nv.%d · %s" % [lv, String(g.get("title", ""))]
		var is_active: bool = gid == focus_guide_id
		var btn: Button = UiKit.button(lbl_text, UiKit.BLUE if is_active else UiKit.GRAY, Vector2(0.0, 62.0), 21)
		btn.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.clip_text = true
		btn.pressed.connect(_on_topic_pressed.bind(gid))
		index_list.add_child(btn)
		_topic_buttons[gid] = btn

	var right_panel: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 20, 20.0)
	right_panel.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	right_panel.size_flags_vertical = Control.SIZE_EXPAND_FILL
	split.add_child(right_panel)

	_reader_scroll = ScrollContainer.new()
	_reader_scroll.scroll_deadzone = 10
	_reader_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_reader_scroll.vertical_scroll_mode = ScrollContainer.SCROLL_MODE_AUTO
	_reader_scroll.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_reader_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right_panel.add_child(_reader_scroll)

	var reader_col: VBoxContainer = UiKit.vbox(12)
	reader_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_reader_scroll.add_child(reader_col)

	_reader_title = UiKit.label("", 34, UiKit.GOLD)
	_reader_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_reader_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	reader_col.add_child(_reader_title)

	_reader_level = UiKit.label("", 22, UiKit.MUTED)
	_reader_level.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	reader_col.add_child(_reader_level)

	_reader_summary = UiKit.label("", 25, UiKit.TEXT)
	_reader_summary.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_reader_summary.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	reader_col.add_child(_reader_summary)

	_reader_body = UiKit.label("", 24, Color(0.88, 0.91, 0.95))
	_reader_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_reader_body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	reader_col.add_child(_reader_body)

	_apply_reader_guide(active)


func _on_topic_pressed(gid: String) -> void:
	select_guide(gid)


func _open_full_index() -> void:
	unlock_mode = false
	refresh()


func _apply_reader_guide(g: Dictionary) -> void:
	if _reader_title == null:
		return
	var lv: int = int(g.get("unlock_level", 1))
	var unlocked: bool = GameState.level >= lv
	_reader_title.text = String(g.get("title", ""))
	_reader_level.text = ("Nivel %d · Desbloqueada" if unlocked else "Se desbloquea en el nivel %d") % lv
	_reader_level.add_theme_color_override("font_color", UiKit.GREEN if unlocked else UiKit.MUTED)
	var summary: String = String(g.get("summary", ""))
	_reader_summary.text = summary
	_reader_summary.visible = summary != ""
	_reader_body.text = String(g.get("body", ""))
	if _reader_scroll != null:
		_reader_scroll.scroll_vertical = 0


func _refresh_topic_highlights() -> void:
	for gid in _topic_buttons:
		var btn: Button = _topic_buttons[gid]
		if not is_instance_valid(btn):
			continue
		var col: Color = UiKit.BLUE if gid == focus_guide_id else UiKit.GRAY
		btn.add_theme_stylebox_override("normal", UiKit.btn_style(col))
		btn.add_theme_stylebox_override("hover", UiKit.btn_style(col.lightened(0.08)))
		btn.add_theme_stylebox_override("pressed", UiKit.btn_style(col.darkened(0.25)))


func _all_guides() -> Array:
	var raw: Variant = GameData.get("MECHANIC_GUIDES")
	if raw is Array:
		return raw
	return []


func _resolve_guide() -> Dictionary:
	var guides: Array = _all_guides()
	if guides.is_empty():
		return {}
	if focus_guide_id != "":
		for item in guides:
			if item is Dictionary and String(item.get("id", "")) == focus_guide_id:
				return item
	for item in guides:
		if item is Dictionary:
			return item
	return {}
