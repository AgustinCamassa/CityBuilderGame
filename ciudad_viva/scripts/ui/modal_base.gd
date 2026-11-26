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
var _dirty: bool = false


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

	var dim: ColorRect = ColorRect.new()
	dim.color = Color(0.0, 0.0, 0.0, 0.5)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	dim.gui_input.connect(_on_dim_input)
	add_child(dim)

	box = UiKit.panel(UiKit.PANEL, 28, 24.0)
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
	title_label = UiKit.label(title, 40)
	title_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(title_label)
	var close_btn: Button = UiKit.button("Cerrar", UiKit.GRAY, Vector2(170.0, 72.0), 28)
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
	var mb: InputEventMouseButton = ev as InputEventMouseButton
	if mb != null and mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT:
		close()


# --- A sobrescribir en las subclases -------------------------------------------------
func _build() -> void:
	pass


func refresh() -> void:
	pass


func update_dynamic() -> void:
	pass
