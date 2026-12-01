class_name ModalBase
extends Control
## Ventana modal tactil: fondo oscuro (tocarlo la cierra) + panel con titulo.
## Las subclases rellenan 'body' en _build()/refresh():
##   _build()          -> se llama una vez al abrir (crea widgets fijos)
##   refresh()         -> reconstruye el contenido cuando cambia el estado del juego
##   update_dynamic()  -> cada medio segundo; solo debe cambiar textos/barras
##                        (nunca reconstruir botones: se perderian los toques)

signal closed

var title: String = ""
var bottom_sheet: bool = false
var panel_width: float = 1300.0
var panel_min_height: float = 0.0

var box: PanelContainer
var body: VBoxContainer
var title_label: Label
var _dim: ColorRect
var _dirty: bool = false


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

	_dim = ColorRect.new()
	_dim.color = Color(0.0, 0.0, 0.0, 0.5)
	_dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_dim.mouse_filter = Control.MOUSE_FILTER_STOP
	_dim.gui_input.connect(_on_dim_input)
	add_child(_dim)

	box = UiKit.panel(UiKit.PANEL, 28, 24.0)
	box.mouse_filter = Control.MOUSE_FILTER_STOP
	box.gui_input.connect(_on_box_input)
	box.custom_minimum_size = Vector2(panel_width, panel_min_height)
	if bottom_sheet:
		var col: VBoxContainer = VBoxContainer.new()
		col.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		col.mouse_filter = Control.MOUSE_FILTER_IGNORE
		col.add_child(UiKit.spacer())
		box.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
		col.add_child(box)
		add_child(col)
	else:
		var center: CenterContainer = CenterContainer.new()
		center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		center.mouse_filter = Control.MOUSE_FILTER_IGNORE
		center.add_child(box)
		add_child(center)

	var outer: VBoxContainer = UiKit.vbox(14)
	box.add_child(outer)
	var head: HBoxContainer = UiKit.hbox(12)
	title_label = UiKit.label(title, 42)
	title_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title_label)
	var close_btn: Button = UiKit.button("Cerrar", UiKit.GRAY, Vector2(200.0, 76.0), 30)
	close_btn.mouse_filter = Control.MOUSE_FILTER_STOP
	close_btn.pressed.connect(close)
	head.add_child(close_btn)
	outer.add_child(head)
	body = UiKit.vbox(14)
	body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	outer.add_child(body)

	GameState.state_changed.connect(_mark_dirty)
	GameState.ticked.connect(update_dynamic)
	_build()
	refresh()
	update_dynamic()


func _process(_delta: float) -> void:
	if _dirty:
		_dirty = false
		refresh()
		update_dynamic()


func _mark_dirty() -> void:
	_dirty = true


func close() -> void:
	closed.emit()
	queue_free()


func _on_dim_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton:
		var mb: InputEventMouseButton = ev as InputEventMouseButton
		if mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT:
			close()
		_dim.accept_event()
	elif ev is InputEventScreenTouch or ev is InputEventScreenDrag:
		_dim.accept_event()


func _on_box_input(ev: InputEvent) -> void:
	if ev is InputEventMouseButton or ev is InputEventScreenTouch or ev is InputEventScreenDrag:
		box.accept_event()


# --- A sobrescribir en las subclases -------------------------------------------------
func _build() -> void:
	pass


func refresh() -> void:
	pass


func update_dynamic() -> void:
	pass
