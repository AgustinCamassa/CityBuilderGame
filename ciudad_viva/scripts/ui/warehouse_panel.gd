extends ModalBase
## Almacen: materiales de expansion, lista de bienes, venta y ampliacion de capacidad.

var _list: VBoxContainer
var _specials_row: HBoxContainer
var _footer: VBoxContainer


func _init() -> void:
	title = "Almacén"
	panel_width = 1400.0


func _build() -> void:
	body.add_child(UiKit.label("Materiales de expansión (no ocupan espacio en el almacén):", 24, UiKit.MUTED))
	_specials_row = UiKit.hbox(10)
	body.add_child(_specials_row)

	var sc: ScrollContainer = UiKit.scroll(false, Vector2(0.0, 360.0))
	sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_list = UiKit.vbox(10)
	_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(_list)
	body.add_child(sc)

	_footer = UiKit.vbox(10)
	body.add_child(_footer)


func refresh() -> void:
	title_label.text = "Almacén  %d / %d" % [GameState.goods_total(), GameState.warehouse_cap]
	UiKit.clear(_specials_row)
	for sid in GameData.SPECIALS:
		_specials_row.add_child(UiKit.special_chip(sid, GameState.special_count(sid)))

	UiKit.clear(_list)
	var any: bool = false
	for g in GameData.GOODS:
		var n: int = GameState.good_count(g)
		if n > 0:
			_list.add_child(_row(g, n))
			any = true
	if not any:
		_list.add_child(UiKit.label("El almacén está vacío. Produce bienes en fábricas y tiendas.", 28, UiKit.MUTED))

	UiKit.clear(_footer)
	var req: Dictionary = GameState.warehouse_upgrade_items()
	var miss: int = GameState.specials_missing(req)
	var req_row: HBoxContainer = UiKit.hbox(12)
	req_row.add_child(UiKit.label("Ampliar +%d capacidad:" % GameData.WAREHOUSE_STEP, 26, UiKit.TEXT))
	for sid in req:
		req_row.add_child(UiKit.special_chip(sid, int(req[sid]), GameState.special_count(sid)))
	req_row.add_child(UiKit.spacer())
	if miss == 0:
		var up: Button = UiKit.button("Ampliar almacén", UiKit.GREEN, Vector2(320.0, 72.0), 28)
		up.pressed.connect(GameState.upgrade_warehouse.bind(false))
		req_row.add_child(up)
	else:
		var sc_cost: int = miss * GameData.SPECIAL_SIMCASH
		var up_sc: Button = UiKit.button("Ampliar (%d Diamantes por %d que faltan)" % [sc_cost, miss], UiKit.BLUE, Vector2(480.0, 72.0), 24)
		up_sc.disabled = GameState.simcash < sc_cost
		up_sc.pressed.connect(GameState.upgrade_warehouse.bind(true))
		req_row.add_child(up_sc)
	_footer.add_child(req_row)


func _row(g: String, n: int) -> Control:
	var data: Dictionary = GameData.GOODS[g]
	var p: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 14, 10.0)
	var h: HBoxContainer = UiKit.hbox(14)
	p.add_child(h)
	var icon_tex: Texture2D = Art.good_icon(g)
	if icon_tex != null:
		var ic: TextureRect = TextureRect.new()
		ic.texture = icon_tex
		ic.custom_minimum_size = Vector2(42.0, 42.0)
		ic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		ic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		h.add_child(ic)
	else:
		var sw: ColorRect = ColorRect.new()
		sw.color = data["color"]
		sw.custom_minimum_size = Vector2(34.0, 34.0)
		sw.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		h.add_child(sw)
	var name_label: Label = UiKit.label(data["name"], 30)
	name_label.custom_minimum_size = Vector2(240.0, 0.0)
	h.add_child(name_label)
	h.add_child(UiKit.label("x%d" % n, 30, UiKit.TEXT))
	h.add_child(UiKit.spacer())
	h.add_child(UiKit.label(" Venta rápida: %d c/u" % int(data["price"]), 24, UiKit.MUTED))
	var one: Button = UiKit.button("Vender 1", UiKit.GRAY, Vector2(180.0, 64.0), 24)
	one.pressed.connect(_sell.bind(g, 1))
	h.add_child(one)
	var all: Button = UiKit.button("Vender todo (+%d)" % (n * int(data["price"])), UiKit.GOLD, Vector2(290.0, 64.0), 24)
	all.pressed.connect(_sell.bind(g, n))
	h.add_child(all)
	return p


func _sell(g: String, n: int) -> void:
	GameState.sell_good(g, n)
