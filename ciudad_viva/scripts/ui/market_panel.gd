extends ModalBase
## Mercado Global y Deposito Comercial (estilo SimCity BuildIt):
## - Pestana "Comercio Global": compra bienes y materiales de otras ciudades simuladas.
## - Pestana "Mi Deposito": pon tus bienes a la venta eligiendo cantidad y precio (hasta +60%).

var _tab: String = "buy"         # "buy" | "sell"
var _sel_slot: int = 0
var _sel_good: String = ""
var _sel_qty: int = 1
var _sel_mult: float = 1.3       # multiplicador de precio elegido (0.5 .. 1.6)
var _timer_label: Label
var _slot_timers: Array = []     # [{"label": Label, "slot": int}]


func _init() -> void:
	title = "Comercio Global y Depósito"
	panel_width = 1650.0


func refresh() -> void:
	UiKit.clear(body)
	_timer_label = null
	_slot_timers.clear()
	GameState.ensure_market()

	var tabs: HBoxContainer = UiKit.hbox(14)
	var b_buy: Button = UiKit.button("Comercio Global (Comprar)", UiKit.BLUE if _tab == "buy" else UiKit.GRAY, Vector2(440.0, 70.0), 28)
	b_buy.pressed.connect(_set_tab.bind("buy"))
	tabs.add_child(b_buy)
	var ready_n: int = GameState.depot_ready_count()
	var sell_txt: String = "Mi Depósito · Cobrar (%d)" % ready_n if ready_n > 0 else "Mi Depósito Comercial (Vender)"
	var b_sell: Button = UiKit.button(sell_txt, UiKit.GOLD if ready_n > 0 else (UiKit.BLUE if _tab == "sell" else UiKit.GRAY), Vector2(460.0, 70.0), 28)
	b_sell.pressed.connect(_set_tab.bind("sell"))
	tabs.add_child(b_sell)
	tabs.add_child(UiKit.spacer())
	tabs.add_child(UiKit.label("Almacén: %d / %d" % [GameState.goods_total(), GameState.warehouse_cap], 26, UiKit.MUTED))
	body.add_child(tabs)

	if _tab == "buy":
		_build_buy()
	else:
		_build_sell()


func _set_tab(t: String) -> void:
	_tab = t
	refresh()


# --- Comercio Global (Comprar) -----------------------------------------------------
func _build_buy() -> void:
	body.add_child(UiKit.label("Ofertas de otros alcaldes. ¡A veces aparecen materiales de expansión!", 25, UiKit.MUTED))
	var grid: GridContainer = UiKit.grid(3, 14)
	for i in range(GameState.market_offers.size()):
		grid.add_child(_offer_card(i))
	body.add_child(grid)

	var foot: HBoxContainer = UiKit.hbox(14)
	_timer_label = UiKit.label("", 26, UiKit.MUTED)
	foot.add_child(_timer_label)
	foot.add_child(UiKit.spacer())
	var ad: Button = UiKit.button("Ver anuncio: renovar ofertas", UiKit.BLUE, Vector2(380.0, 70.0), 26)
	ad.pressed.connect(_refresh_ad)
	foot.add_child(ad)
	var sc: Button = UiKit.button("Renovar ahora (1 Diamante)", UiKit.GREEN, Vector2(360.0, 70.0), 26)
	sc.disabled = GameState.simcash < 1
	sc.pressed.connect(_refresh_simcash)
	foot.add_child(sc)
	body.add_child(foot)


func _offer_card(i: int) -> Control:
	var o: Dictionary = GameState.market_offers[i]
	var card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 18, 14.0)
	card.custom_minimum_size = Vector2(500.0, 170.0)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var v: VBoxContainer = UiKit.vbox(8)
	card.add_child(v)
	v.add_child(UiKit.label(String(o["city"]), 24, UiKit.MUTED))
	var is_spec: bool = bool(o.get("special", false))
	var item: String = String(o["item"])
	var qty: int = int(o["qty"])
	var row: HBoxContainer = UiKit.hbox(12)
	if is_spec:
		row.add_child(UiKit.special_chip(item, qty))
		row.add_child(UiKit.label("¡Material raro!", 22, UiKit.GOLD))
	else:
		row.add_child(UiKit.good_chip(item, qty))
		row.add_child(UiKit.label("Tienes: %d" % GameState.good_count(item), 22, UiKit.MUTED))
	v.add_child(row)
	v.add_child(UiKit.spacer())

	var sold: bool = bool(o["sold"])
	var price: int = int(o["price"])
	if sold:
		var done: Button = UiKit.button("Comprado", UiKit.GRAY, Vector2(0.0, 58.0), 24)
		done.disabled = true
		v.add_child(done)
	else:
		var buy: Button = UiKit.button("Comprar por %s monedas" % UiKit.fmt_num(price), UiKit.GREEN, Vector2(0.0, 58.0), 25)
		buy.disabled = GameState.coins < price or (not is_spec and GameState.goods_free() < qty)
		buy.pressed.connect(_buy_offer.bind(i))
		v.add_child(buy)
	return card


func _buy_offer(i: int) -> void:
	GameState.buy_market_offer(i)


func _refresh_ad() -> void:
	Monetization.show_rewarded_ad(GameState.refresh_market_offers)


func _refresh_simcash() -> void:
	if GameState.spend(0, 1):
		GameState.refresh_market_offers()


# --- Mi Deposito Comercial (Vender) ------------------------------------------------
func _build_sell() -> void:
	body.add_child(UiKit.label("Cajas de venta: pon tus bienes al precio que quieras (hasta +60%) y los alcaldes vecinos los comprarán.", 24, UiKit.MUTED))
	var grid: GridContainer = UiKit.grid(3, 12)
	for i in range(GameState.depot.size()):
		grid.add_child(_depot_slot_card(i))
	body.add_child(grid)

	if _sel_slot >= 0 and _sel_slot < GameState.depot.size() and String(GameState.depot[_sel_slot]["good"]) == "":
		body.add_child(_build_listing_editor())


func _depot_slot_card(i: int) -> Control:
	var s: Dictionary = GameState.depot[i]
	var selected: bool = (i == _sel_slot) and String(s["good"]) == ""
	var bg: Color = Color(0.22, 0.32, 0.42) if selected else UiKit.PANEL_LIGHT
	var card: PanelContainer = UiKit.panel(bg, 16, 12.0)
	card.custom_minimum_size = Vector2(500.0, 145.0)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var v: VBoxContainer = UiKit.vbox(6)
	card.add_child(v)
	var g: String = String(s["good"])
	if g == "":
		v.add_child(UiKit.label("Caja %d · Libre" % (i + 1), 26, UiKit.TEXT if selected else UiKit.MUTED))
		var pick: Button = UiKit.button("Seleccionada" if selected else "Elegir esta caja", UiKit.BLUE if selected else UiKit.GRAY, Vector2(0.0, 56.0), 24)
		pick.pressed.connect(_select_slot.bind(i))
		v.add_child(pick)
		return card

	var qty: int = int(s["qty"])
	var price: int = int(s["price"])
	var head: HBoxContainer = UiKit.hbox(10)
	head.add_child(UiKit.good_chip(g, qty))
	head.add_child(UiKit.spacer())
	head.add_child(UiKit.label("%s monedas" % UiKit.fmt_num(price), 26, UiKit.GOLD))
	v.add_child(head)
	if bool(s["sold"]):
		var collect: Button = UiKit.button("¡Vendido a %s! Cobrar +%d" % [String(s.get("buyer", "Daniel")), price], UiKit.GOLD, Vector2(0.0, 58.0), 24)
		collect.pressed.connect(_collect_sale.bind(i))
		v.add_child(collect)
	else:
		var wait_lbl: Label = UiKit.label("", 23, UiKit.MUTED)
		v.add_child(wait_lbl)
		_slot_timers.append({"label": wait_lbl, "slot": i})
	return card


func _build_listing_editor() -> Control:
	var avail: Array = []
	for g in GameData.GOODS:
		if GameState.good_count(g) > 0:
			avail.append(g)
	var box_p: PanelContainer = UiKit.panel(Color(0.14, 0.20, 0.26), 18, 14.0)
	var v: VBoxContainer = UiKit.vbox(10)
	box_p.add_child(v)
	if avail.is_empty():
		v.add_child(UiKit.label("No tienes bienes en el almacén para poner a la venta.", 25, UiKit.MUTED))
		return box_p
	if _sel_good == "" or not avail.has(_sel_good):
		_sel_good = avail[0]
	var max_q: int = mini(5, GameState.good_count(_sel_good))
	_sel_qty = clampi(_sel_qty, 1, max_q)

	var sc: ScrollContainer = UiKit.scroll(true, Vector2(0.0, 64.0))
	var goods_row: HBoxContainer = UiKit.hbox(10)
	sc.add_child(goods_row)
	for g in avail:
		var active: bool = g == _sel_good
		var b: Button = UiKit.button("%s (%d)" % [GameData.GOODS[g]["name"], GameState.good_count(g)], UiKit.BLUE if active else UiKit.GRAY, Vector2(0.0, 56.0), 23)
		b.pressed.connect(_pick_good.bind(g))
		goods_row.add_child(b)
	v.add_child(sc)

	var unit: int = int(GameData.GOODS[_sel_good]["price"])
	var total_price: int = maxi(1, roundi(float(unit * _sel_qty) * _sel_mult))
	var ctrl: HBoxContainer = UiKit.hbox(12)
	ctrl.add_child(UiKit.label("Cantidad: %d / %d" % [_sel_qty, max_q], 26))
	var q_minus: Button = UiKit.button("-", UiKit.GRAY, Vector2(68.0, 58.0), 28)
	q_minus.disabled = _sel_qty <= 1
	q_minus.pressed.connect(_change_qty.bind(-1))
	ctrl.add_child(q_minus)
	var q_plus: Button = UiKit.button("+", UiKit.GRAY, Vector2(68.0, 58.0), 28)
	q_plus.disabled = _sel_qty >= max_q
	q_plus.pressed.connect(_change_qty.bind(1))
	ctrl.add_child(q_plus)

	ctrl.add_child(UiKit.spacer())
	ctrl.add_child(UiKit.label("Precio: %d monedas (%+d%%)" % [total_price, roundi((_sel_mult - 1.0) * 100.0)], 26, UiKit.GOLD))
	var p_low: Button = UiKit.button("Rápido (-20%)", UiKit.GRAY, Vector2(185.0, 58.0), 22)
	p_low.pressed.connect(_set_mult.bind(0.8))
	ctrl.add_child(p_low)
	var p_base: Button = UiKit.button("Normal", UiKit.GRAY, Vector2(140.0, 58.0), 22)
	p_base.pressed.connect(_set_mult.bind(1.0))
	ctrl.add_child(p_base)
	var p_max: Button = UiKit.button("Máximo (+60%)", UiKit.GRAY, Vector2(195.0, 58.0), 22)
	p_max.pressed.connect(_set_mult.bind(GameData.MARKET_MAX_RATIO))
	ctrl.add_child(p_max)

	var sell_btn: Button = UiKit.button("Poner en venta", UiKit.GREEN, Vector2(240.0, 58.0), 26)
	sell_btn.pressed.connect(_confirm_sale.bind(total_price))
	ctrl.add_child(sell_btn)
	v.add_child(ctrl)
	return box_p


func _select_slot(i: int) -> void:
	_sel_slot = i
	refresh()


func _pick_good(g: String) -> void:
	_sel_good = g
	_sel_qty = mini(5, GameState.good_count(g))
	refresh()


func _change_qty(d: int) -> void:
	_sel_qty += d
	refresh()


func _set_mult(m: float) -> void:
	_sel_mult = m
	refresh()


func _confirm_sale(price: int) -> void:
	if GameState.list_in_depot(_sel_slot, _sel_good, _sel_qty, price):
		for i in range(GameState.depot.size()):
			if String(GameState.depot[i]["good"]) == "":
				_sel_slot = i
				break


func _collect_sale(i: int) -> void:
	GameState.collect_depot_sale(i)


func update_dynamic() -> void:
	if _timer_label != null and is_instance_valid(_timer_label):
		var left: float = maxf(0.0, GameState.market_refresh_at - GameState.now())
		_timer_label.text = "Nuevas ofertas automáticas en " + UiKit.fmt_time(left)
	for entry in _slot_timers:
		var l: Label = entry["label"]
		if not is_instance_valid(l):
			continue
		var s: Dictionary = GameState.depot[int(entry["slot"])]
		var wait: float = maxf(0.0, float(s["sell_at"]) - GameState.now())
		l.text = "Buscando comprador... (" + UiKit.fmt_time(wait) + ")"
