extends Control
## Anuncio recompensado SIMULADO (modo demo). Sustituir por un plugin real
## de anuncios en monetization.gd para publicar el juego.

var on_reward: Callable
var _left: float = 3.0
var _bar: ProgressBar
var _label: Label


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var dim: ColorRect = ColorRect.new()
	dim.color = Color(0.0, 0.0, 0.0, 0.85)
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	dim.mouse_filter = Control.MOUSE_FILTER_STOP
	add_child(dim)
	var center: CenterContainer = CenterContainer.new()
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	var box: PanelContainer = UiKit.panel(UiKit.PANEL, 28, 40.0)
	box.custom_minimum_size = Vector2(900.0, 0.0)
	center.add_child(box)
	var v: VBoxContainer = UiKit.vbox(20)
	box.add_child(v)
	v.add_child(UiKit.label("ANUNCIO DE PRUEBA", 44, UiKit.GOLD, HORIZONTAL_ALIGNMENT_CENTER))
	_label = UiKit.label("", 30, UiKit.TEXT, HORIZONTAL_ALIGNMENT_CENTER)
	v.add_child(_label)
	_bar = UiKit.progress(UiKit.GOLD, 24.0)
	v.add_child(_bar)


func _process(delta: float) -> void:
	_left -= delta
	_bar.value = 1.0 - clampf(_left / 3.0, 0.0, 1.0)
	_label.text = "Recompensa en %d s..." % maxi(0, ceili(_left))
	if _left <= 0.0:
		set_process(false)
		if on_reward.is_valid():
			on_reward.call()
		queue_free()
