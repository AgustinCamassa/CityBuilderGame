extends Node
## Autoload "AudioManager": musica en bucle perfecto, sonido de clic en todo el HUD,
## fanfarria motivante al subir de nivel y ambiente residual por cercania y zoom
## (viviendas, trafico/coches e industria), siempre limitado a <= 85% respecto a la musica.

const AMBIENT_MAX_RATIO_TO_MUSIC := 0.85
const BGM_BASE_LINEAR := 0.82
const SFX_BASE_LINEAR := 0.90
const MIN_AUDIBLE_LINEAR := 0.0015
const AMBIENT_SCAN_INTERVAL := 0.16
const SFX_POOL_SIZE := 5

const PATH_BGM := "res://assets/audio/bgm_ciudad_viva.wav"
const PATH_AMB_RES := "res://assets/audio/amb_residential.wav"
const PATH_AMB_TRAF := "res://assets/audio/amb_traffic.wav"
const PATH_AMB_IND := "res://assets/audio/amb_industrial.wav"
const PATH_SFX_CLICK := "res://assets/audio/sfx_ui_click.wav"
const PATH_SFX_CLOSE := "res://assets/audio/sfx_ui_close.wav"
const PATH_SFX_LEVEL := "res://assets/audio/sfx_level_up.wav"
const PATH_SFX_COIN := "res://assets/audio/sfx_coin.wav"
const PATH_SFX_BUILD := "res://assets/audio/sfx_build.wav"
const PATH_SFX_ROAD_BUILD := "res://assets/audio/sfx_road_build.wav"
const PATH_SFX_DEMOLISH := "res://assets/audio/sfx_demolish.wav"

var _bgm_player: AudioStreamPlayer
var _amb_res_player: AudioStreamPlayer
var _amb_traf_player: AudioStreamPlayer
var _amb_ind_player: AudioStreamPlayer
var _sfx_pool: Array[AudioStreamPlayer] = []
var _sfx_cursor: int = 0
var _level_player: AudioStreamPlayer

var _sfx_click: AudioStream
var _sfx_close: AudioStream
var _sfx_level: AudioStream
var _sfx_coin: AudioStream
var _sfx_build: AudioStream
var _sfx_road_build: AudioStream
var _sfx_demolish: AudioStream

var _city_map: Node2D = null
var _scan_acc: float = 0.0
var _target_res: float = 0.0
var _target_traf: float = 0.0
var _target_ind: float = 0.0
var _cur_res: float = 0.0
var _cur_traf: float = 0.0
var _cur_ind: float = 0.0
var _bgm_duck: float = 1.0
var _duck_tween: Tween = null
var _app_paused: bool = false
var _last_click_ms: int = 0
var _last_road_ms: int = 0
var _last_demolish_ms: int = 0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_load_streams()
	_setup_players()
	_connect_signals()
	call_deferred("_wire_existing_buttons")


func _load_streams() -> void:
	_sfx_click = _load_audio(PATH_SFX_CLICK, false)
	_sfx_close = _load_audio(PATH_SFX_CLOSE, false)
	_sfx_level = _load_audio(PATH_SFX_LEVEL, false)
	_sfx_coin = _load_audio(PATH_SFX_COIN, false)
	_sfx_build = _load_audio(PATH_SFX_BUILD, false)
	_sfx_road_build = _load_audio(PATH_SFX_ROAD_BUILD, false)
	_sfx_demolish = _load_audio(PATH_SFX_DEMOLISH, false)


func _load_audio(path: String, looping: bool) -> AudioStream:
	if not ResourceLoader.exists(path):
		return null
	var res: Resource = load(path)
	var stream: AudioStream = res as AudioStream
	if stream == null:
		return null
	if looping and stream is AudioStreamWAV:
		var wav: AudioStreamWAV = stream as AudioStreamWAV
		if wav.loop_mode != AudioStreamWAV.LOOP_FORWARD or wav.loop_end <= 0:
			wav = wav.duplicate() as AudioStreamWAV
			wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
			wav.loop_begin = 0
			var total_frames: int = roundi(wav.get_length() * float(wav.mix_rate))
			if total_frames > 0:
				wav.loop_end = total_frames
		return wav
	return stream


func _make_player(stream: AudioStream, autoplay_loop: bool = false) -> AudioStreamPlayer:
	var p: AudioStreamPlayer = AudioStreamPlayer.new()
	p.bus = "Master"
	if stream != null:
		p.stream = stream
	p.volume_db = -80.0
	add_child(p)
	if autoplay_loop and stream != null:
		p.play()
	return p


func _setup_players() -> void:
	var bgm_stream: AudioStream = _load_audio(PATH_BGM, true)
	var res_stream: AudioStream = _load_audio(PATH_AMB_RES, true)
	var traf_stream: AudioStream = _load_audio(PATH_AMB_TRAF, true)
	var ind_stream: AudioStream = _load_audio(PATH_AMB_IND, true)

	_bgm_player = _make_player(bgm_stream, true)
	_amb_res_player = _make_player(res_stream, true)
	_amb_traf_player = _make_player(traf_stream, true)
	_amb_ind_player = _make_player(ind_stream, true)
	_level_player = _make_player(_sfx_level, false)

	for _i in range(SFX_POOL_SIZE):
		_sfx_pool.append(_make_player(null, false))

	_apply_bgm_volume()


func _connect_signals() -> void:
	get_tree().node_added.connect(_on_node_added)
	if GameState != null:
		GameState.leveled_up.connect(_on_leveled_up)
		GameState.tax_collected.connect(_on_tax_collected)
		GameState.state_changed.connect(_apply_bgm_volume)


func attach_map(map_node: Node2D) -> void:
	_city_map = map_node
	_scan_acc = AMBIENT_SCAN_INTERVAL


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_app_paused = true
		_set_loops_paused(true)
	elif what == NOTIFICATION_APPLICATION_RESUMED or what == NOTIFICATION_APPLICATION_FOCUS_IN:
		_app_paused = false
		_set_loops_paused(false)


func _set_loops_paused(paused: bool) -> void:
	for p in [_bgm_player, _amb_res_player, _amb_traf_player, _amb_ind_player]:
		if p != null and p.stream != null:
			p.stream_paused = paused


# --- Conexion automatica de clic a todos los botones del HUD y modales -----------------

func _wire_existing_buttons() -> void:
	var root_node: Node = get_tree().root
	if root_node == null:
		return
	var stack: Array[Node] = [root_node]
	while not stack.is_empty():
		var cur: Node = stack.pop_back()
		_wire_button(cur)
		for ch in cur.get_children():
			stack.append(ch)


func _on_node_added(node: Node) -> void:
	_wire_button(node)


func _wire_button(node: Node) -> void:
	var btn: BaseButton = node as BaseButton
	if btn == null or btn.has_meta("_audio_wired"):
		return
	btn.set_meta("_audio_wired", true)
	btn.pressed.connect(_on_button_pressed.bind(btn))


func _on_button_pressed(btn: BaseButton) -> void:
	if not is_instance_valid(btn):
		return
	var now_ms: int = Time.get_ticks_msec()
	if now_ms - _last_click_ms < 35:
		return
	_last_click_ms = now_ms
	var b: Button = btn as Button
	if b != null:
		var t: String = b.text.strip_edges().to_lower()
		if t == "cerrar" or t == "cancelar" or t == "quitar":
			play_ui_close()
			return
	play_ui_click()


# --- Reproduccion de efectos -----------------------------------------------------------

func _sfx_volume() -> float:
	if GameState == null:
		return 1.0
	return clampf(float(GameState.sfx_vol), 0.0, 1.0)


func _music_volume() -> float:
	if GameState == null:
		return 1.0
	return clampf(float(GameState.music_vol), 0.0, 1.0)


func _ambient_volume() -> float:
	if GameState == null:
		return 1.0
	return clampf(float(GameState.ambient_vol), 0.0, 1.0)


func _play_sfx(stream: AudioStream, gain: float = 1.0, pitch_min: float = 0.97, pitch_max: float = 1.03) -> void:
	var sv: float = _sfx_volume()
	if stream == null or sv <= MIN_AUDIBLE_LINEAR or _sfx_pool.is_empty():
		return
	var lin: float = clampf(sv * SFX_BASE_LINEAR * gain, 0.0, 1.0)
	var p: AudioStreamPlayer = _sfx_pool[_sfx_cursor % _sfx_pool.size()]
	_sfx_cursor = (_sfx_cursor + 1) % _sfx_pool.size()
	p.stream = stream
	p.pitch_scale = randf_range(pitch_min, pitch_max)
	p.volume_db = linear_to_db(maxf(lin, 0.0001))
	p.play()


func play_ui_click() -> void:
	_play_sfx(_sfx_click, 0.92, 0.97, 1.04)


func play_ui_close() -> void:
	_play_sfx(_sfx_close, 0.85, 0.96, 1.02)


func play_coin() -> void:
	_play_sfx(_sfx_coin, 0.88, 0.98, 1.04)


func play_build() -> void:
	_play_sfx(_sfx_build, 0.92, 0.96, 1.04)


func play_road_build() -> void:
	var now_ms: int = Time.get_ticks_msec()
	if now_ms - _last_road_ms < 85:
		return
	_last_road_ms = now_ms
	var stream: AudioStream = _sfx_road_build if _sfx_road_build != null else _sfx_build
	_play_sfx(stream, 0.78, 0.93, 1.08)


func play_demolish(throttled: bool = false) -> void:
	if throttled:
		var now_ms: int = Time.get_ticks_msec()
		if now_ms - _last_demolish_ms < 110:
			return
		_last_demolish_ms = now_ms
	_play_sfx(_sfx_demolish, 0.88 if not throttled else 0.74, 0.94, 1.06)


func play_level_up() -> void:
	var sv: float = _sfx_volume()
	if _level_player == null or _sfx_level == null or sv <= MIN_AUDIBLE_LINEAR:
		return
	var lin: float = clampf(sv * 0.96, 0.0, 1.0)
	_level_player.stream = _sfx_level
	_level_player.pitch_scale = 1.0
	_level_player.volume_db = linear_to_db(maxf(lin, 0.0001))
	_level_player.play()
	# Atenuacion suave y breve de la musica para que brille la fanfarria
	if _duck_tween != null and _duck_tween.is_valid():
		_duck_tween.kill()
	_duck_tween = create_tween()
	_duck_tween.tween_property(self, "_bgm_duck", 0.62, 0.14)
	_duck_tween.tween_interval(1.35)
	_duck_tween.tween_property(self, "_bgm_duck", 1.0, 0.55)


func _on_leveled_up(_new_level: int) -> void:
	play_level_up()


func _on_tax_collected(count: int) -> void:
	if count > 0:
		play_coin()


# --- Musica y mezcla de ambiente residual por zoom y cercania --------------------------

## Nivel lineal efectivo actual de la musica (sin ducking momentaneo).
func effective_music_linear() -> float:
	return _music_volume() * BGM_BASE_LINEAR


## Tope maximo lineal permitido para el ruido residual combinado (<= 85% de la musica).
func max_ambient_linear() -> float:
	var av: float = _ambient_volume()
	if av <= MIN_AUDIBLE_LINEAR:
		return 0.0
	var mv: float = _music_volume()
	var ref_linear: float = (mv * BGM_BASE_LINEAR) if mv > MIN_AUDIBLE_LINEAR else BGM_BASE_LINEAR
	return ref_linear * AMBIENT_MAX_RATIO_TO_MUSIC * av


func _apply_bgm_volume() -> void:
	if _bgm_player == null or _bgm_player.stream == null:
		return
	var lin: float = effective_music_linear() * _bgm_duck
	if lin <= MIN_AUDIBLE_LINEAR:
		_bgm_player.volume_db = -80.0
	else:
		_bgm_player.volume_db = linear_to_db(lin)
		if not _bgm_player.playing and not _app_paused:
			_bgm_player.play()


func _process(delta: float) -> void:
	if _app_paused:
		return
	_apply_bgm_volume()
	_scan_acc += delta
	if _scan_acc >= AMBIENT_SCAN_INTERVAL:
		_scan_acc = 0.0
		_recompute_ambient_targets()
	var rate: float = clampf(delta * 4.2, 0.0, 1.0)
	_cur_res = lerpf(_cur_res, _target_res, rate)
	_cur_traf = lerpf(_cur_traf, _target_traf, rate)
	_cur_ind = lerpf(_cur_ind, _target_ind, rate)
	_apply_ambient_player(_amb_res_player, _cur_res)
	_apply_ambient_player(_amb_traf_player, _cur_traf)
	_apply_ambient_player(_amb_ind_player, _cur_ind)


func _apply_ambient_player(p: AudioStreamPlayer, lin: float) -> void:
	if p == null or p.stream == null:
		return
	if lin <= MIN_AUDIBLE_LINEAR:
		p.volume_db = -80.0
	else:
		p.volume_db = linear_to_db(lin)
		if not p.playing and not _app_paused:
			p.play()


## Calcula objetivos lineales (res, traf, ind) segun posicion de camara, zoom y cercania.
## Garantiza matematicamente que la energia combinada nunca supere 85% de la musica.
func compute_ambient_mix(cam_pos: Vector2, zoom_val: float) -> Vector3:
	var cap: float = max_ambient_linear()
	if cap <= MIN_AUDIBLE_LINEAR or GameState == null:
		return Vector3.ZERO

	# Curva de zoom estilo city-builder: muy suave de lejos, mas presente al acercar
	var z_min: float = 0.22
	var z_max: float = 1.50
	var z_norm: float = clampf((zoom_val - z_min) / (z_max - z_min), 0.0, 1.0)
	var zoom_gain: float = 0.05 + 0.95 * pow(z_norm, 1.35)

	var center_cell: Vector2i = GameData.world_to_cell(cam_pos)
	var radius: float = clampf(15.0 / maxf(zoom_val, 0.25), 8.0, 30.0)
	var r2: float = radius * radius

	var res_score: float = 0.0
	var ind_score: float = 0.0
	var traf_score: float = 0.0

	for b in GameState.buildings.values():
		var bx: float = float(b.get("x", 0)) + float(b.get("w", 1)) * 0.5
		var by: float = float(b.get("y", 0)) + float(b.get("h", 1)) * 0.5
		var dx: float = bx - float(center_cell.x)
		var dy: float = by - float(center_cell.y)
		var d2: float = dx * dx + dy * dy
		if d2 >= r2:
			continue
		var w: float = 1.0 - sqrt(d2) / radius
		var ww: float = w * w
		var kind: String = GameState.kind_of(b)
		var btype: String = String(b.get("type", ""))
		match kind:
			"house":
				res_score += ww * (1.0 + 0.18 * float(int(b.get("level", 1)) - 1))
			"office", "park", "leisure", "shop", "tourism", "hall", "service", "tourism_agency":
				res_score += ww * 0.65
			"factory":
				ind_score += ww * (1.45 + 0.25 * float(int(b.get("level", 1)) - 1))
			"utility":
				if btype.find("agua") == -1 and btype.find("solar") == -1 and btype.find("eolica") == -1:
					ind_score += ww * 0.85
				else:
					ind_score += ww * 0.35
			"transit", "transit_hub":
				traf_score += ww * 1.15
				ind_score += ww * 0.40

	for c in GameState.roads.keys():
		var rc: Vector2i = c
		var dx: float = float(rc.x - center_cell.x)
		var dy: float = float(rc.y - center_cell.y)
		var d2: float = dx * dx + dy * dy
		if d2 >= r2:
			continue
		var w: float = 1.0 - sqrt(d2) / radius
		var load_ratio: float = GameState.traffic_ratio(rc)
		traf_score += (w * w) * (0.35 + load_ratio * 1.5)

	# Sutil murmullo de autopista cerca de la entrada sur aunque aun haya pocas calles
	var eh_dx: float = float(GameData.ENTRY.x - center_cell.x)
	var eh_dy: float = float(GameData.ENTRY.y + 4 - center_cell.y)
	var eh_d2: float = eh_dx * eh_dx + eh_dy * eh_dy
	if eh_d2 < r2:
		var hw: float = 1.0 - sqrt(eh_d2) / radius
		traf_score += hw * hw * 1.2

	# Saturacion organica [0, 1] por capa
	var raw_res: float = (1.0 - exp(-res_score * 0.42)) * zoom_gain
	var raw_traf: float = (1.0 - exp(-traf_score * 0.14)) * zoom_gain
	var raw_ind: float = (1.0 - exp(-ind_score * 0.60)) * zoom_gain

	# Normalizacion de energia combinada: la suma RMS nunca supera 1.0 -> cap <= 85% de la musica
	var energy: float = sqrt(raw_res * raw_res + raw_traf * raw_traf + raw_ind * raw_ind)
	if energy > 1.0:
		var inv: float = 1.0 / energy
		raw_res *= inv
		raw_traf *= inv
		raw_ind *= inv

	return Vector3(raw_res * cap, raw_traf * cap, raw_ind * cap)


func _recompute_ambient_targets() -> void:
	if _city_map == null or not is_instance_valid(_city_map):
		_target_res = 0.0
		_target_traf = 0.0
		_target_ind = 0.0
		return
	var cam: Camera2D = _city_map.get("cam") as Camera2D
	if cam == null:
		return
	var mix: Vector3 = compute_ambient_mix(cam.position, cam.zoom.x)
	_target_res = mix.x
	_target_traf = mix.y
	_target_ind = mix.z
