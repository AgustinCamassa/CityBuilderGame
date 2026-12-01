extends Node2D
## Mapa de la ciudad: camara (arrastrar / pellizcar para zoom), modos de
## interaccion (normal, colocar, carreteras, borrar) y toques sobre edificios.
##
## Gestos:  1 dedo = mover mapa / tocar edificio | 2 dedos = zoom y mover
## Escritorio:  clic izquierdo = igual que 1 dedo | rueda = zoom | clic derecho = mover

signal building_tapped(uid: int)
signal empty_tapped
signal zone_tapped(zone: Vector2i)
signal mode_changed
signal ghost_changed

const GroundScript = preload("res://scripts/city_ground.gd")
const CarsScript = preload("res://scripts/city_cars.gd")
const RendererScript = preload("res://scripts/city_renderer.gd")
const OverlayScript = preload("res://scripts/city_overlay.gd")

const ZOOM_MIN := 0.16
const ZOOM_MAX := 1.5
const TAP_SLOP := 18.0

var cam: Camera2D
var ground
var cars
var renderer
var overlay
var hud_ref = null

var mode: int = GameData.Mode.NORMAL
var ghost_type: String = ""
var ghost_level: int = 1
var ghost_cell: Vector2i = Vector2i.ZERO
var ghost_ok: bool = false
var hint_cells: Array = []             # casillas resaltadas por el tutorial
var moving_uid: int = -1
var selected_uid: int = -1
var lens: String = ""                  # capa de informacion activa ("" = ninguna)

var _touches: Dictionary = {}          # indice de dedo -> posicion en pantalla
var _pinch_dist: float = 0.0
var _multi: bool = false               # el gesto actual uso dos dedos
var _pressed: bool = false
var _moved: bool = false
var _press_pos: Vector2 = Vector2.ZERO
var _right_pan: bool = false
var _ghost_drag: bool = false
var _ghost_offset: Vector2i = Vector2i.ZERO
var _last_paint_pos: Vector2 = Vector2.ZERO
var _last_paint_cell: Vector2i = Vector2i(-999, -999)
var _paint_halt: bool = false
var _last_cam_pos: Vector2 = Vector2.INF
var _last_zoom: float = 0.0


func _ready() -> void:
	cam = Camera2D.new()
	cam.position = GameData.iso(float(GameData.ENTRY.x) + 0.5, float(GameData.ENTRY.y) - 6.0)
	cam.zoom = Vector2(0.7, 0.7)
	add_child(cam)
	cam.make_current()

	ground = GroundScript.new()
	add_child(ground)
	ground.setup(self)
	cars = CarsScript.new()
	add_child(cars)
	cars.setup(self)
	renderer = RendererScript.new()
	add_child(renderer)
	renderer.setup(self)
	overlay = OverlayScript.new()
	add_child(overlay)
	overlay.setup(self)

	GameState.city_changed.connect(_on_city_changed)
	get_viewport().size_changed.connect(_on_viewport_resized)


func _redraw_all() -> void:
	ground.queue_redraw()
	renderer.queue_redraw()


func _on_viewport_resized() -> void:
	_redraw_all()


func _on_city_changed() -> void:
	if selected_uid != -1 and not GameState.buildings.has(selected_uid):
		selected_uid = -1
	if mode == GameData.Mode.PLACE and ghost_type != "":
		set_ghost_cell(ghost_cell)


func _process(_delta: float) -> void:
	if cam.position != _last_cam_pos or cam.zoom.x != _last_zoom:
		_last_cam_pos = cam.position
		_last_zoom = cam.zoom.x
		_redraw_all()


# --- Camara -----------------------------------------------------------------------
func view_rect() -> Rect2:
	var vs: Vector2 = get_viewport_rect().size / cam.zoom
	return Rect2(cam.position - vs * 0.5, vs).grow(200.0)


func screen_to_world(p: Vector2) -> Vector2:
	var vs: Vector2 = get_viewport_rect().size
	return cam.position + (p - vs * 0.5) / cam.zoom


func screen_to_cell(p: Vector2) -> Vector2i:
	return GameData.world_to_cell(screen_to_world(p))


func focus_cell(cell: Vector2i) -> void:
	cam.position = GameData.iso(cell.x + 0.5, cell.y + 0.5)
	_clamp_camera()


func _clamp_camera() -> void:
	var x_min: float = -float(GameData.MAP_H + 8) * GameData.TILE_W * 0.5
	var x_max: float = float(GameData.MAP_W + 18) * GameData.TILE_W * 0.5
	var y_min: float = -300.0
	var y_max: float = float(GameData.MAP_W + GameData.MAP_H + GameData.HIGHWAY_LEN + 8) * GameData.TILE_H * 0.5
	cam.position = Vector2(clampf(cam.position.x, x_min, x_max), clampf(cam.position.y, y_min, y_max))


func _pan(relative: Vector2) -> void:
	cam.position -= relative / cam.zoom.x
	_clamp_camera()


func _zoom_at(screen_pos: Vector2, factor: float) -> void:
	var before: Vector2 = screen_to_world(screen_pos)
	var z: float = clampf(cam.zoom.x * factor, ZOOM_MIN, ZOOM_MAX)
	cam.zoom = Vector2(z, z)
	var after: Vector2 = screen_to_world(screen_pos)
	cam.position += before - after
	_clamp_camera()


# --- Modos ------------------------------------------------------------------------
func select(uid: int) -> void:
	selected_uid = uid


func set_lens(l: String) -> void:
	lens = "" if lens == l else l
	_redraw_all()
	overlay.queue_redraw()
	mode_changed.emit()


func cancel_mode() -> void:
	mode = GameData.Mode.NORMAL
	ghost_type = ""
	moving_uid = -1
	_ghost_drag = false
	_redraw_all()
	mode_changed.emit()


func start_placing(type: String) -> void:
	select(-1)
	mode = GameData.Mode.PLACE
	ghost_type = type
	ghost_level = 1
	moving_uid = -1
	var c: Vector2i = GameData.world_to_cell(cam.position)
	set_ghost_cell(c - _half(type, 1))
	_redraw_all()
	mode_changed.emit()


func start_moving(uid: int) -> void:
	if not GameState.buildings.has(uid):
		return
	var b: Dictionary = GameState.buildings[uid]
	mode = GameData.Mode.PLACE
	ghost_type = b["type"]
	ghost_level = int(b.get("level", 1))
	moving_uid = uid
	select(-1)
	set_ghost_cell(Vector2i(int(b["x"]), int(b["y"])))
	_redraw_all()
	mode_changed.emit()


func start_road_mode(erase: bool = false) -> void:
	select(-1)
	ghost_type = ""
	moving_uid = -1
	mode = GameData.Mode.ERASE if erase else GameData.Mode.ROAD
	_paint_halt = false
	_redraw_all()
	mode_changed.emit()


func start_rail_mode() -> void:
	select(-1)
	ghost_type = ""
	moving_uid = -1
	mode = GameData.Mode.RAIL
	_paint_halt = false
	_last_paint_cell = Vector2i(-999, -999)
	_redraw_all()
	mode_changed.emit()


func start_upgrade_mode() -> void:
	select(-1)
	ghost_type = ""
	moving_uid = -1
	mode = GameData.Mode.UPGRADE
	_paint_halt = false
	_redraw_all()
	mode_changed.emit()


func _is_paint_mode() -> bool:
	return mode == GameData.Mode.ROAD or mode == GameData.Mode.RAIL or mode == GameData.Mode.ERASE or mode == GameData.Mode.UPGRADE


func _half(type: String, b_level: int = 1) -> Vector2i:
	var s: Vector2i = GameData.size_of(type, b_level)
	return Vector2i(floori(s.x * 0.5), floori(s.y * 0.5))


func set_ghost_cell(c: Vector2i) -> void:
	var s: Vector2i = GameData.size_of(ghost_type, ghost_level)
	ghost_cell = Vector2i(clampi(c.x, 0, GameData.MAP_W - s.x), clampi(c.y, 0, GameData.MAP_H - s.y))
	ghost_ok = GameState.can_place(ghost_type, ghost_cell, moving_uid, ghost_level)
	ghost_changed.emit()


## Confirma la colocacion (o el movimiento) del edificio fantasma.
func confirm_placement() -> bool:
	if mode != GameData.Mode.PLACE or not ghost_ok:
		return false
	if moving_uid != -1:
		var moved_ok: bool = GameState.move_building(moving_uid, ghost_cell)
		if moved_ok:
			cancel_mode()
		return moved_ok
	var uid: int = GameState.place_building(ghost_type, ghost_cell)
	if uid == -1:
		return false
	cancel_mode()
	return true


# --- Entrada ------------------------------------------------------------------------
func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		_on_screen_touch(event as InputEventScreenTouch)
	elif event is InputEventScreenDrag:
		_on_screen_drag(event as InputEventScreenDrag)
	elif event is InputEventMouseButton:
		_on_mouse_button(event as InputEventMouseButton)
	elif event is InputEventMouseMotion:
		_on_mouse_motion(event as InputEventMouseMotion)


func _is_over_ui(pos: Vector2) -> bool:
	if hud_ref != null and is_instance_valid(hud_ref) and hud_ref.has_method("is_ui_blocking"):
		if bool(hud_ref.call("is_ui_blocking", pos)):
			return true
	return false


func _on_screen_touch(e: InputEventScreenTouch) -> void:
	if e.pressed:
		if _is_over_ui(e.position):
			return
		_touches[e.index] = e.position
		if _touches.size() >= 2:
			_multi = true
			_ghost_drag = false
			_pinch_dist = _touch_distance()
	else:
		_touches.erase(e.index)


func _touch_distance() -> float:
	var keys: Array = _touches.keys()
	if keys.size() < 2:
		return 0.0
	var a: Vector2 = _touches[keys[0]]
	var b: Vector2 = _touches[keys[1]]
	return a.distance_to(b)


func _on_screen_drag(e: InputEventScreenDrag) -> void:
	_touches[e.index] = e.position
	if _touches.size() < 2:
		return
	var keys: Array = _touches.keys()
	var a: Vector2 = _touches[keys[0]]
	var b: Vector2 = _touches[keys[1]]
	var dist: float = a.distance_to(b)
	if _pinch_dist > 10.0 and dist > 10.0:
		_zoom_at((a + b) * 0.5, dist / _pinch_dist)
	_pinch_dist = dist
	_pan(e.relative * 0.5)


func _on_mouse_button(e: InputEventMouseButton) -> void:
	if e.button_index == MOUSE_BUTTON_WHEEL_UP:
		if e.pressed and not _is_over_ui(e.position):
			_zoom_at(e.position, 1.1)
		return
	if e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
		if e.pressed and not _is_over_ui(e.position):
			_zoom_at(e.position, 1.0 / 1.1)
		return
	if e.button_index == MOUSE_BUTTON_RIGHT or e.button_index == MOUSE_BUTTON_MIDDLE:
		if e.pressed and _is_over_ui(e.position):
			return
		_right_pan = e.pressed
		return
	if e.button_index != MOUSE_BUTTON_LEFT:
		return
	if e.pressed:
		if _is_over_ui(e.position):
			_pressed = false
			return
		_pressed = true
		_moved = false
		_multi = false
		_press_pos = e.position
		_on_press(e.position)
	else:
		if not _pressed:
			return
		_pressed = false
		_ghost_drag = false
		if not _multi and not _moved:
			_on_tap(e.position)


func _on_press(pos: Vector2) -> void:
	if _is_paint_mode():
		_moved = true  # pintar carreteras nunca cuenta como toque
		_paint_halt = false
		_last_paint_cell = Vector2i(-999, -999)
		_last_paint_pos = pos
		_paint_at(pos)
	elif mode == GameData.Mode.PLACE:
		var cell: Vector2i = screen_to_cell(pos)
		var s: Vector2i = GameData.size_of(ghost_type, ghost_level)
		var inside: bool = cell.x >= ghost_cell.x and cell.x < ghost_cell.x + s.x \
				and cell.y >= ghost_cell.y and cell.y < ghost_cell.y + s.y
		if inside:
			_ghost_drag = true
			_ghost_offset = ghost_cell - cell


func _on_mouse_motion(e: InputEventMouseMotion) -> void:
	if _right_pan:
		_pan(e.relative)
		return
	if not _pressed or _multi:
		return
	if _is_paint_mode():
		_paint_line(_last_paint_pos, e.position)
		_last_paint_pos = e.position
		return
	var rel: Vector2 = e.relative
	if not _moved:
		if e.position.distance_to(_press_pos) <= TAP_SLOP:
			return
		_moved = true
		rel = e.position - _press_pos
	if mode == GameData.Mode.PLACE and _ghost_drag:
		set_ghost_cell(screen_to_cell(e.position) + _ghost_offset)
	else:
		_pan(rel)


func _on_tap(pos: Vector2) -> void:
	var cell: Vector2i = screen_to_cell(pos)
	if mode == GameData.Mode.NORMAL:
		var uid: int = GameState.building_at(cell)
		if uid != -1:
			select(uid)
			building_tapped.emit(uid)
		elif GameData.in_bounds(cell) and GameData.is_valid_zone(GameData.zone_of(cell)) and not GameState.is_unlocked(cell):
			select(-1)
			zone_tapped.emit(GameData.zone_of(cell))
		else:
			select(-1)
			empty_tapped.emit()
	elif mode == GameData.Mode.PLACE:
		set_ghost_cell(cell - _half(ghost_type, ghost_level))


# --- Pintar / borrar carreteras ------------------------------------------------------
func _paint_line(from: Vector2, to: Vector2) -> void:
	var dist: float = from.distance_to(to)
	var steps: int = maxi(1, int(dist / 10.0))
	for i in range(1, steps + 1):
		_paint_at(from.lerp(to, float(i) / float(steps)))


func _paint_at(pos: Vector2) -> void:
	if _paint_halt:
		return
	var cell: Vector2i = screen_to_cell(pos)
	if cell == _last_paint_cell or not GameData.in_bounds(cell):
		return
	_last_paint_cell = cell
	if mode == GameData.Mode.ERASE:
		if GameState.rails.has(cell) and GameState.remove_rail(cell):
			return
		GameState.remove_road(cell)
	elif mode == GameData.Mode.UPGRADE:
		if not GameState.roads.has(cell):
			return
		var why: String = GameState.upgrade_road(cell, true)
		if why != "" and why != "x" and why != "Ya es de nivel máximo":
			GameState.notify(why)
			_paint_halt = true
	elif mode == GameData.Mode.RAIL:
		if GameState.rails.has(cell):
			return
		if GameState.coins < GameData.RAIL_COST:
			GameState.notify("No tienes suficientes monedas")
			_paint_halt = true
			return
		GameState.place_rail(cell)
	else:
		if GameState.roads.has(cell) or not GameState.is_cell_free(cell):
			return
		if GameState.coins < GameData.ROAD_COST:
			GameState.notify("No tienes suficientes monedas")
			_paint_halt = true
			return
		GameState.place_road(cell)
