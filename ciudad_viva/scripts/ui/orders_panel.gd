extends ModalBase
## Panel de pedidos por niveles de transporte: camion, tren, puerto y aeropuerto.

var _wait_labels: Array = []     # [{"label": Label, "slot": int}]


func _init() -> void:
	title = "Pedidos"
	panel_width = 1650.0


func refresh() -> void:
	UiKit.clear(body)
	_wait_labels.clear()
	body.add_child(UiKit.label("Entrega los bienes pedidos según el transporte para ganar monedas, experiencia y Diamantes.", 26, UiKit.MUTED))
	var sc: ScrollContainer = UiKit.scroll(false, Vector2(0.0, 620.0))
	sc.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var tiers_col: VBoxContainer = UiKit.vbox(18)
	tiers_col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	sc.add_child(tiers_col)
	body.add_child(sc)

	var tiers: Array = GameData.ORDER_TIERS
	for tier in range(tiers.size()):
		tiers_col.add_child(_tier_section(tier, tiers[tier]))

	var ad: Button = UiKit.button("Ver anuncio: pedidos nuevos al instante", UiKit.BLUE, Vector2(0.0, 76.0), 28)
	ad.pressed.connect(_watch_ad)
	body.add_child(ad)


func _tier_section(tier: int, tinfo: Dictionary) -> Control:
	var sec: VBoxContainer = UiKit.vbox(10)
	sec.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var unlocked: bool = GameState.is_order_tier_unlocked(tier)

	var hdr_box: PanelContainer = UiKit.panel(Color(0.13, 0.21, 0.28) if unlocked else Color(0.13, 0.16, 0.21), 16, 12.0)
	hdr_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var hdr: HBoxContainer = UiKit.hbox(14)
	hdr_box.add_child(hdr)
	hdr.add_child(UiKit.label(String(tinfo.get("name", "Nivel %d" % (tier + 1))), 28, UiKit.GOLD if unlocked else UiKit.MUTED))
	hdr.add_child(UiKit.spacer())

	var has_diam: bool = tier >= 3 or bool(tinfo.get("diamonds", false))
	var rew_txt: String = String(tinfo.get("reward_text", "Monedas + XP + Diamantes" if has_diam else "Monedas + XP"))
	var rew_col: Color = Color("47d1eb") if has_diam else UiKit.TEXT
	var rew_badge: PanelContainer = UiKit.panel(Color(0.10, 0.28, 0.36) if has_diam else UiKit.PANEL_LIGHT, 12, 8.0)
	rew_badge.add_child(UiKit.label(rew_txt, 22, rew_col))
	hdr.add_child(rew_badge)

	hdr.add_child(UiKit.label("Desbloqueado" if unlocked else "Bloqueado", 24, UiKit.GREEN if unlocked else Color("f2a33a")))
	sec.add_child(hdr_box)

	if unlocked:
		var row: HBoxContainer = UiKit.hbox(14)
		row.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		for k in range(GameData.ORDER_SLOTS):
			var slot: int = tier * GameData.ORDER_SLOTS + k
			if slot < GameState.orders.size():
				row.add_child(_card(slot, k + 1))
		sec.add_child(row)
	else:
		var lock_box: PanelContainer = UiKit.panel(Color(0.14, 0.17, 0.22), 16, 16.0)
		lock_box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var lock_lbl: Label = UiKit.label("🔒 %s" % String(tinfo.get("req_text", "")), 25, UiKit.MUTED)
		lock_lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		lock_box.add_child(lock_lbl)
		sec.add_child(lock_box)
	return sec


func _card(slot: int, local_num: int) -> Control:
	var o: Dictionary = GameState.orders[slot]
	var card: PanelContainer = UiKit.panel(UiKit.PANEL_LIGHT, 20, 16.0)
	card.custom_minimum_size = Vector2(370.0, 340.0)
	card.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	var v: VBoxContainer = UiKit.vbox(10)
	card.add_child(v)
	if int(o["id"]) == -1:
		v.add_child(UiKit.label("Pedido %d" % local_num, 28, UiKit.MUTED))
		v.add_child(UiKit.spacer())
		var wait: Label = UiKit.label("", 26, UiKit.MUTED, HORIZONTAL_ALIGNMENT_CENTER)
		v.add_child(wait)
		_wait_labels.append({"label": wait, "slot": slot})
		v.add_child(UiKit.spacer())
		return card

	v.add_child(UiKit.label("Pedido %d" % local_num, 28))
	var items: Dictionary = o["items"]
	for g in items:
		v.add_child(UiKit.good_chip(g, int(items[g]), GameState.good_count(g)))
	v.add_child(UiKit.spacer())
	var reward: HBoxContainer = UiKit.hbox(8)
	reward.add_child(IconBadge.new("coin", 30.0))
	reward.add_child(UiKit.label(UiKit.fmt_num(int(o["coins"])), 26, UiKit.GOLD))
	reward.add_child(UiKit.spacer())
	reward.add_child(IconBadge.new("star", 30.0))
	reward.add_child(UiKit.label("%d XP" % int(o["xp"]), 24, UiKit.TEXT))
	var diam: int = int(o.get("diamonds", 0))
	if diam > 0:
		reward.add_child(UiKit.spacer())
		reward.add_child(IconBadge.new("simcash", 30.0))
		reward.add_child(UiKit.label("+%d" % diam, 26, Color("47d1eb")))
	v.add_child(reward)
	var deliver: Button = UiKit.button("Entregar", UiKit.GREEN, Vector2(0.0, 68.0), 27)
	deliver.disabled = not GameState.can_fulfill_order(slot)
	deliver.pressed.connect(_deliver.bind(slot))
	v.add_child(deliver)
	var drop: Button = UiKit.button("Descartar", UiKit.GRAY, Vector2(0.0, 54.0), 23)
	drop.pressed.connect(_discard.bind(slot))
	v.add_child(drop)
	return card


func _deliver(slot: int) -> void:
	GameState.complete_order(slot)


func _discard(slot: int) -> void:
	GameState.discard_order(slot)


func _watch_ad() -> void:
	Monetization.show_rewarded_ad(GameState.instant_new_orders)


func update_dynamic() -> void:
	for entry in _wait_labels:
		var l: Label = entry["label"]
		if not is_instance_valid(l):
			continue
		var slot: int = int(entry["slot"])
		if slot < 0 or slot >= GameState.orders.size():
			continue
		var o: Dictionary = GameState.orders[slot]
		if int(o["id"]) != -1:
			continue
		var left: float = maxf(0.0, float(o["wait_until"]) - GameState.now())
		l.text = "Nuevo pedido en\n" + UiKit.fmt_time(left)
