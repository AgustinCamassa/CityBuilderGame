extends ModalBase
## Panel de pedidos: entrega bienes del almacen a cambio de monedas y XP.

var _wait_labels: Array = []     # [{"label": Label, "slot": int}]


func _init() -> void:
	title = "Pedidos"
	panel_width = 1650.0


func refresh() -> void:
	UiKit.clear(body)
	_wait_labels.clear()
	body.add_child(UiKit.label("Entrega los bienes pedidos para ganar monedas y experiencia.", 26, UiKit.MUTED))
	var row: HBoxContainer = UiKit.hbox(16)
	for i in range(GameState.orders.size()):
		row.add_child(_card(i))
	body.add_child(row)
	var ad: Button = UiKit.button("Ver anuncio: pedidos nuevos al instante", UiKit.BLUE, Vector2(0.0, 76.0), 28)
	ad.pressed.connect(_watch_ad)
	body.add_child(ad)


func _card(i: int) -> Control:
	var o: Dictionary = GameState.orders[i]
	var card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 20, 16.0)
	card.custom_minimum_size = Vector2(370.0, 380.0)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var v: VBoxContainer = UiKit.vbox(10)
	card.add_child(v)
	if int(o["id"]) == -1:
		v.add_child(UiKit.label("Pedido %d" % (i + 1), 30, UiKit.MUTED))
		v.add_child(UiKit.spacer())
		var wait: Label = UiKit.label("", 28, UiKit.MUTED, HORIZONTAL_ALIGNMENT_CENTER)
		v.add_child(wait)
		_wait_labels.append({"label": wait, "slot": i})
		v.add_child(UiKit.spacer())
		return card

	v.add_child(UiKit.label("Pedido %d" % (i + 1), 30))
	var items: Dictionary = o["items"]
	for g in items:
		v.add_child(UiKit.good_chip(g, int(items[g]), GameState.good_count(g)))
	v.add_child(UiKit.spacer())
	var reward: HBoxContainer = UiKit.hbox(8)
	reward.add_child(IconBadge.new("coin", 30.0))
	reward.add_child(UiKit.label(UiKit.fmt_num(int(o["coins"])), 28, UiKit.GOLD))
	reward.add_child(UiKit.spacer())
	reward.add_child(IconBadge.new("star", 30.0))
	reward.add_child(UiKit.label("%d XP" % int(o["xp"]), 26, UiKit.TEXT))
	v.add_child(reward)
	var deliver: Button = UiKit.button("Entregar", UiKit.GREEN, Vector2(0.0, 70.0), 28)
	deliver.disabled = not GameState.can_fulfill_order(i)
	deliver.pressed.connect(_deliver.bind(i))
	v.add_child(deliver)
	var drop: Button = UiKit.button("Descartar", UiKit.GRAY, Vector2(0.0, 56.0), 24)
	drop.pressed.connect(_discard.bind(i))
	v.add_child(drop)
	return card


func _deliver(i: int) -> void:
	GameState.complete_order(i)


func _discard(i: int) -> void:
	GameState.discard_order(i)


func _watch_ad() -> void:
	Monetization.show_rewarded_ad(GameState.instant_new_orders)


func update_dynamic() -> void:
	for entry in _wait_labels:
		var l: Label = entry["label"]
		if not is_instance_valid(l):
			continue
		var o: Dictionary = GameState.orders[int(entry["slot"])]
		var left: float = maxf(0.0, float(o["wait_until"]) - GameState.now())
		l.text = "Nuevo pedido en\n" + UiKit.fmt_time(left)
