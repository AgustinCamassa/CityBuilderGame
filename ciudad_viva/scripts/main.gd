extends Node
## Punto de entrada: crea el mapa de la ciudad y la interfaz.

const CityMapScript = preload("res://scripts/city_map.gd")
const HudScript = preload("res://scripts/hud.gd")

var city_map
var hud


func _ready() -> void:
	# Para poder guardar la partida antes de cerrar la aplicacion.
	get_tree().set_auto_accept_quit(false)
	GameState.start()

	city_map = CityMapScript.new()
	city_map.name = "CityMap"
	add_child(city_map)

	hud = HudScript.new()
	hud.name = "Hud"
	add_child(hud)
	hud.setup(city_map)
	AudioManager.attach_map(city_map)


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		GameState.save_game()
	elif what == NOTIFICATION_WM_CLOSE_REQUEST:
		GameState.save_game()
		get_tree().quit()
	elif what == NOTIFICATION_WM_GO_BACK_REQUEST:
		# Boton "atras" de Android.
		if hud != null:
			hud.on_back_pressed()


## Atajos de desarrollador:
##   I = +10.000 monedas
##   U = subir 1 nivel
##   O = +1.000 Simcash (diamantes especiales)
##   P = +1.000 de cada material (industrial, comercial y de expansion)
func _unhandled_key_input(event: InputEvent) -> void:
	var k: InputEventKey = event as InputEventKey
	if k == null or not k.pressed or k.echo:
		return
	if k.keycode == KEY_I:
		GameState.add_coins(10000)
		GameState.notify("[DEV] +10.000 monedas")
	elif k.keycode == KEY_U:
		var need: int = maxi(1, GameData.xp_needed(GameState.level) - GameState.xp)
		GameState.add_xp(need)
		GameState.recompute_stats()
		GameState.state_changed.emit()
	elif k.keycode == KEY_O:
		GameState.add_simcash(1000)
		GameState.notify("[DEV] +1.000 Diamantes")
	elif k.keycode == KEY_P:
		for g in GameData.GOODS:
			GameState.warehouse[g] = GameState.good_count(g) + 1000
		for s in GameData.SPECIALS:
			GameState.specials[s] = GameState.special_count(s) + 1000
		GameState.warehouse_cap = maxi(GameState.warehouse_cap, GameState.goods_total() + 1000)
		GameState.state_changed.emit()
		GameState.notify("[DEV] +1.000 de todos los materiales industriales, comerciales y especiales")
