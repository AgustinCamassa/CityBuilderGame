class_name Art
extends RefCounted
## Acceso a los sprites pre-renderizados (carpeta assets/, generados por tools/art/build_all.py).
## Si falta algun PNG, las funciones devuelven null/false y quien llama usa el dibujo procedural.

const Meta = preload("res://scripts/art_meta.gd")

const P_BUILDINGS := "res://assets/buildings/%s.png"
const P_WORLD := "res://assets/world/%s.png"
const P_UI := "res://assets/ui/%s.png"
const P_GOODS := "res://assets/goods/%s.png"

static var _mip: Dictionary = {}       # ruta -> Texture2D (con mipmaps)
static var _raw: Dictionary = {}       # ruta -> Texture2D (tal cual, para interfaz)
static var _roads_by_level: Dictionary = {}
static var _rails: Array = []
static var _rails_loaded: bool = false
static var _rail_crossings: Array = []
static var _rail_crossings_loaded: bool = false


## Textura con mipmaps (para el mapa: se ve nitida con zoom alejado). null si no existe.
static func tex(path: String) -> Texture2D:
	if _mip.has(path):
		return _mip[path]
	var out: Texture2D = null
	if ResourceLoader.exists(path):
		var res: Texture2D = load(path) as Texture2D
		if res != null:
			out = res
			var img: Image = res.get_image()
			if img != null and not img.is_compressed():
				img.generate_mipmaps()
				out = ImageTexture.create_from_image(img)
	_mip[path] = out
	return out


## Textura sin tocar (interfaz: botones, iconos).
static func raw(path: String) -> Texture2D:
	if _raw.has(path):
		return _raw[path]
	var out: Texture2D = null
	if ResourceLoader.exists(path):
		out = load(path) as Texture2D
	_raw[path] = out
	return out


# --- Edificios -------------------------------------------------------------------------
static func building_key(b: Dictionary) -> String:
	var t: String = String(b["type"])
	var kind: String = String(GameData.BUILDINGS[t]["kind"])
	if kind == "house":
		var max_lv: int = GameData.house_max_level(t)
		var lv: int = clampi(int(b.get("level", 1)), 1, max_lv)
		var d: int = maxi(1, int(b.get("design", 1)))
		var c: int = maxi(1, int(b.get("color", 1)))
		var k: String = "%s_%d_%d_%d" % [t, lv, d, c]
		if Meta.BUILDINGS.has(k):
			return k
		var fallback: String = "%s_%d" % [t, lv]
		if Meta.BUILDINGS.has(fallback):
			return fallback
		return "%s_%d_1_1" % [t, lv]
	if kind == "office":
		var max_lvo: int = GameData.office_max_level(t)
		var lv_o: int = clampi(int(b.get("level", 1)), 1, max_lvo)
		var d_o: int = maxi(1, int(b.get("design", 1)))
		var c_o: int = maxi(1, int(b.get("color", 1)))
		var k_o: String = "%s_%d_%d_%d" % [t, lv_o, d_o, c_o]
		if Meta.BUILDINGS.has(k_o):
			return k_o
		var fallback_o: String = "%s_%d" % [t, lv_o]
		if Meta.BUILDINGS.has(fallback_o):
			return fallback_o
		return "%s_%d_1_1" % [t, lv_o]
	if kind == "factory" or kind == "shop":
		var lv_p: int = clampi(int(b.get("level", 1)), 1, 3)
		if lv_p > 1:
			var k_p: String = "%s_%d" % [t, lv_p]
			if Meta.BUILDINGS.has(k_p):
				return k_p
	return t


static func building_tex(key: String) -> Texture2D:
	if not Meta.BUILDINGS.has(key):
		return null
	return tex(P_BUILDINGS % key)


## Dibuja un sprite de edificio con la esquina N de su huella en 'origin'. false si no hay sprite.
static func draw_building(canvas: CanvasItem, key: String, origin: Vector2, mod: Color = Color.WHITE) -> bool:
	var t: Texture2D = building_tex(key)
	if t == null:
		return false
	var m: Dictionary = Meta.BUILDINGS[key]
	var k: float = Meta.SCALE
	var pos: Vector2 = origin - Vector2(float(m["ox"]), float(m["oy"])) / k
	canvas.draw_texture_rect(t, Rect2(pos, Vector2(float(m["w"]), float(m["h"])) / k), false, mod)
	return true


## Dibuja el sprite escalado para caber en 'rect' (centrado abajo). false si no hay sprite.
static func draw_fit(canvas: CanvasItem, key: String, rect: Rect2) -> bool:
	var t: Texture2D = building_tex(key)
	if t == null:
		return false
	var m: Dictionary = Meta.BUILDINGS[key]
	var sz: Vector2 = Vector2(float(m["w"]), float(m["h"]))
	var k: float = minf(rect.size.x / sz.x, rect.size.y / sz.y)
	var dsz: Vector2 = sz * k
	canvas.draw_texture_rect(t, Rect2(rect.position + Vector2((rect.size.x - dsz.x) * 0.5, rect.size.y - dsz.y), dsz), false)
	return true


## Tamano de la obra (1 = 1x1, 2 = 2x2) segun el edificio.
static func construction_key(type: String, b_level: int = 1) -> String:
	var s: Vector2i = GameData.size_of(type, b_level)
	return "obra_%d" % clampi(s.x, 1, 2)


## Posiciones de humo (mundo) de un edificio segun su sprite. Vacio si no hay datos.
static func smoke_points(b: Dictionary) -> Array:
	var key: String = building_key(b)
	var out: Array = []
	if not Meta.BUILDINGS.has(key):
		return out
	var m: Dictionary = Meta.BUILDINGS[key]
	var origin: Vector2 = GameData.iso(float(b["x"]), float(b["y"]))
	for p in m["smoke"]:
		out.append(origin + Vector2(float(p[0]), float(p[1])))
	return out


static func has_sprite(b: Dictionary) -> bool:
	return Meta.BUILDINGS.has(building_key(b)) and building_tex(building_key(b)) != null


# --- Mundo --------------------------------------------------------------------------------
static func _load_grid_atlas(p: String, cols: int, rows: int) -> Array:
	var out: Array = []
	if not ResourceLoader.exists(p):
		return out
	var atlas: Texture2D = load(p) as Texture2D
	if atlas == null:
		return out
	var tw: int = maxi(1, floori(float(atlas.get_width()) / float(cols)))
	var th: int = maxi(1, floori(float(atlas.get_height()) / float(rows)))
	var total: int = cols * rows
	var img: Image = atlas.get_image()
	if img != null and not img.is_compressed():
		for i in range(total):
			var cx: int = i % cols
			var cy: int = floori(float(i) / float(cols))
			var part: Image = img.get_region(Rect2i(cx * tw, cy * th, tw, th))
			part.generate_mipmaps()
			out.append(ImageTexture.create_from_image(part))
	else:
		for i in range(total):
			var cx: int = i % cols
			var cy: int = floori(float(i) / float(cols))
			var at := AtlasTexture.new()
			at.atlas = atlas
			at.region = Rect2(float(cx * tw), float(cy * th), float(tw), float(th))
			out.append(at)
	return out


static func _load_4x4_atlas(p: String) -> Array:
	return _load_grid_atlas(p, 4, 4)


static func _load_roads(level: int) -> Array:
	if not _rails_loaded:
		_rails_loaded = true
		_rails = _load_4x4_atlas(P_WORLD % "rails")
	var p: String = P_WORLD % ("roads" if level == 1 else "roads_%d" % level)
	return _load_4x4_atlas(p)


## Loseta de carretera segun mascara de vecinos y nivel (1-5). null si faltan los PNG.
static func road_tex(mask: int, level: int = 1) -> Texture2D:
	var lv: int = clampi(level, 1, 5)
	if not _roads_by_level.has(lv):
		_roads_by_level[lv] = _load_roads(lv)
	var arr: Array = _roads_by_level[lv]
	if arr.size() == 16:
		return arr[clampi(mask, 0, 15)]
	return null


## Loseta de via ferrea segun mascara de vecinos (N=1, E=2, S=4, W=8). null si falta rails.png.
static func rail_tex(mask: int) -> Texture2D:
	if not _rails_loaded:
		_rails_loaded = true
		_rails = _load_4x4_atlas(P_WORLD % "rails")
	if _rails.size() == 16:
		return _rails[clampi(mask, 0, 15)]
	return null


## Loseta de paso a nivel (0 = via N-S, 1 = via E-W, 2 = cruce multiple). null si falta rail_crossing.png.
static func rail_crossing_tex(variant: int) -> Texture2D:
	if not _rail_crossings_loaded:
		_rail_crossings_loaded = true
		_rail_crossings = _load_grid_atlas(P_WORLD % "rail_crossing", 3, 1)
	if _rail_crossings.size() == 3:
		return _rail_crossings[clampi(variant, 0, 2)]
	return null


static func highway_tex() -> Texture2D:
	return tex(P_WORLD % "highway")


static func world_tex(name: String) -> Texture2D:
	return tex(P_WORLD % name)


static func deco_keys() -> Array:
	return Meta.DECOS.keys()


static func deco_tex(key: String) -> Texture2D:
	if not Meta.DECOS.has(key):
		return null
	return tex(P_WORLD % key)


static func draw_deco(canvas: CanvasItem, key: String, origin: Vector2) -> bool:
	var t: Texture2D = deco_tex(key)
	if t == null:
		return false
	var m: Dictionary = Meta.DECOS[key]
	var k: float = Meta.SCALE
	var pos: Vector2 = origin - Vector2(float(m["ox"]), float(m["oy"])) / k
	canvas.draw_texture_rect(t, Rect2(pos, Vector2(float(m["w"]), float(m["h"])) / k), false)
	return true


# --- Interfaz -----------------------------------------------------------------------------
static func skin(skin_name: String, margin: Vector4, tint: Color, content: float) -> StyleBoxTexture:
	var t: Texture2D = raw(P_UI % skin_name)
	if t == null:
		return null
	var sb: StyleBoxTexture = StyleBoxTexture.new()
	sb.texture = t
	sb.texture_margin_left = margin.x
	sb.texture_margin_top = margin.y
	sb.texture_margin_right = margin.z
	sb.texture_margin_bottom = margin.w
	sb.modulate_color = tint
	sb.set_content_margin_all(content)
	return sb


static func icon(kind: String) -> Texture2D:
	return tex(P_UI % ("icon_" + kind))


static func good_icon(id: String) -> Texture2D:
	return tex(P_GOODS % id)


# --- Vehiculos animados (coches, buses, tranvia y tren) -------------------------------
const CAR_COLORS := 6
const BUS_COLORS := 2


static func dir_tag(d: Vector2i) -> String:
	if d.x > 0:
		return "px"
	if d.x < 0:
		return "nx"
	if d.y > 0:
		return "py"
	return "ny"


static func car_key(color: int, dir_s: String) -> String:
	var k: String = "car_%d_%s" % [color % CAR_COLORS, dir_s]
	if Meta.BUILDINGS.has(k):
		return k
	return "car_%d_%s" % [color % CAR_COLORS, "y" if (dir_s == "py" or dir_s == "ny") else "x"]


static func bus_key(color: int, dir_s: String) -> String:
	return "bus_%d_%s" % [color % BUS_COLORS, dir_s]


static func tram_key(dir_s: String) -> String:
	return "tram_0_%s" % dir_s


static func train_key(kind_tag: String, dir_s: String) -> String:
	return "train_%s_%s" % [kind_tag, dir_s]
