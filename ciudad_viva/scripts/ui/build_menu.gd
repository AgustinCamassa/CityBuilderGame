extends ModalBase
## Menu de construccion: pestanas por categoria y tarjetas desplazables.

signal building_chosen(type: String)

var _cat: String = "residencial"
var _tabs: HBoxContainer
var _cards: HBoxContainer


## Vista previa de un edificio dibujada con el mismo arte que el mapa.
class Preview extends Control:
	var type: String = ""

	func _init(t: String = "") -> void:
		type = t
		custom_minimum_size = Vector2(300.0, 175.0)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _draw() -> void:
		var key: String = type
		var knd: String = String(GameData.BUILDINGS[type]["kind"])
		if knd == "house" or knd == "office":
			key = type + "_1_1_1"
			if not Art.Meta.BUILDINGS.has(key):
				key = type + "_1"
		if Art.draw_fit(self, key, Rect2(Vector2.ZERO, size)):
			return
		var d: Dictionary = GameData.BUILDINGS[type]
		var s: Vector2i = d["size"]
		var k: float = 0.62 if s.x == 1 else 0.44
		var origin: Vector2 = Vector2(size.x * 0.5, size.y * 0.90 - float(s.x + s.y) * 32.0 * k)
		draw_set_transform(origin, 0.0, Vector2(k, k))
		var fake: Dictionary = {"type": type, "x": 0, "y": 0, "level": 1}
		BuildingArt.draw(self, fake, true, 1.0)


func _init() -> void:
	title = "Construir"
	bottom_sheet = true
	panel_width = 1700.0


func _build() -> void:
	var tabs_sc: ScrollContainer = UiKit.scroll(true, Vector2(0.0, 86.0))
	tabs_sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_tabs = UiKit.hbox(10)
	tabs_sc.add_child(_tabs)
	body.add_child(tabs_sc)
	var sc: ScrollContainer = UiKit.scroll(true, Vector2(0.0, 520.0))
	sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_cards = UiKit.hbox(16)
	sc.add_child(_cards)
	body.add_child(sc)


func refresh() -> void:
	UiKit.clear(_tabs)
	for cat in GameData.CATEGORIES:
		var active: bool = cat["id"] == _cat
		var btn: Button = UiKit.button(cat["name"], UiKit.BLUE if active else UiKit.GRAY, Vector2(0.0, 72.0), 25)
		btn.pressed.connect(_select_cat.bind(cat["id"]))
		_tabs.add_child(btn)
	UiKit.clear(_cards)
	for id in GameData.buildings_in_category(_cat):
		_cards.add_child(_make_card(id))


func _select_cat(id: String) -> void:
	_cat = id
	refresh()


func _make_card(id: String) -> Control:
	var d: Dictionary = GameData.BUILDINGS[id]
	var block_why: String = GameState.build_block_reason(id)
	var biome_locked: bool = d.has("biome") and not GameState.is_biome_unlocked(String(d["biome"]))
	var locked: bool = GameState.level < int(d["level"]) or biome_locked or block_why != ""
	var affordable: bool = GameState.coins >= int(d["cost"])
	var card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT if not locked else Color(0.14, 0.18, 0.23), 20, 16.0)
	card.custom_minimum_size = Vector2(340.0, 0.0)
	var v: VBoxContainer = UiKit.vbox(8)
	card.add_child(v)
	v.add_child(Preview.new(id))
	var name_lbl: Label = UiKit.label(d["name"], 30, UiKit.TEXT if not locked else UiKit.MUTED)
	name_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	name_lbl.custom_minimum_size = Vector2(308.0, 0.0)
	v.add_child(name_lbl)
	if d.has("biome"):
		var b_id: String = String(d["biome"])
		var b_info: Dictionary = GameData.BIOMES.get(b_id, {})
		if not b_info.is_empty():
			v.add_child(UiKit.label("Isla: %s" % String(b_info["name"]), 21, Color(b_info["color"])))

	var price: HBoxContainer = UiKit.hbox(8)
	price.add_child(IconBadge.new("coin", 32.0))
	var price_col: Color = UiKit.GOLD if affordable else UiKit.RED
	price.add_child(UiKit.label(UiKit.fmt_num(int(d["cost"])), 26, price_col))
	price.add_child(UiKit.spacer())
	price.add_child(UiKit.label(UiKit.fmt_time(float(d["time"])), 24, UiKit.MUTED))
	v.add_child(price)

	var desc: Label = UiKit.label(d.get("desc", ""), 24, UiKit.MUTED)
	desc.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	desc.custom_minimum_size = Vector2(308.0, 0.0)
	v.add_child(desc)
	v.add_child(UiKit.spacer())

	var kind: String = String(d["kind"])
	var is_second: bool = (kind == "factory" or kind == "shop") and GameState.buildings_of_type(id).size() == 1
	var action: Button
	if block_why != "":
		var reason_lbl: Label = UiKit.label(block_why, 21, Color("f2a33a"))
		reason_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		reason_lbl.custom_minimum_size = Vector2(308.0, 0.0)
		v.add_child(reason_lbl)
		action = UiKit.button("Bloqueado", UiKit.GRAY, Vector2(0.0, 74.0), 25)
		action.disabled = true
	else:
		action = UiKit.button("Construir (2.º)" if is_second else "Construir", UiKit.GREEN, Vector2(0.0, 74.0), 26)
		action.pressed.connect(_choose.bind(id))
	v.add_child(action)
	return card


func _choose(id: String) -> void:
	var d: Dictionary = GameData.BUILDINGS[id]
	if GameState.coins < int(d["cost"]):
		GameState.notify("No tienes suficientes monedas")
		return
	building_chosen.emit(id)
	close()
