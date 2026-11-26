extends Node
## Capa de monetizacion (autoload "Monetization").
##
## IMPORTANTE: en esta version todo funciona en modo DEMO: los anuncios y las compras
## se simulan sin cobrar nada real. Para publicar, conectar AdMob / Google Play Billing.

signal demo_ad_requested(on_reward: Callable)

var demo_mode: bool = true

## Segundos que descuenta un anuncio recompensado al acelerar una obra/produccion.
const AD_SKIP_SECONDS := 300.0

var PACKS: Array = [
	{"id": "simcash_s", "name": "Puñado de Diamantes", "simcash": 50, "price": "0,99 €", "badge": ""},
	{"id": "simcash_m", "name": "Bolsa de Diamantes", "simcash": 280, "price": "4,99 €", "badge": "Popular"},
	{"id": "simcash_l", "name": "Cofre de Diamantes", "simcash": 650, "price": "9,99 €", "badge": "+30%"},
	{"id": "simcash_xl", "name": "Bóveda de Diamantes", "simcash": 1500, "price": "19,99 €", "badge": "Mejor valor"},
]

var COIN_PACKS: Array = [
	{"id": "coins_s", "name": "Saco de Monedas", "coins": 5000, "price": "0,99 €", "badge": ""},
	{"id": "coins_m", "name": "Furgón de Monedas", "coins": 30000, "price": "4,99 €", "badge": "Popular"},
	{"id": "coins_l", "name": "Tesoro Municipal", "coins": 100000, "price": "9,99 €", "badge": "x2 valor"},
]

const PASS_SUB_PACK := {
	"id": "pass_premium",
	"name": "Pase de Alcalde Premium (30 días)",
	"price": "4,99 € / mes",
	"desc": "Desbloquea toda la fila Premium, +1 ranura permanente en fábricas/tiendas y +15% velocidad de producción.",
}


## Videos ilimitados (acelerar obras/produccion, boost x2, +2 espacios, monedas, mercado).
func show_rewarded_ad(on_reward: Callable) -> void:
	if demo_mode:
		demo_ad_requested.emit(on_reward)
		return
	# TODO (produccion): llamar al plugin de anuncios y, en user_earned_reward, ejecutar on_reward.call().
	GameState.notify("Anuncios no disponibles")


## Videos con recompensa de Gemas/Diamantes: limite estricto de 5 al dia.
func show_gem_rewarded_ad(on_reward: Callable) -> void:
	if not GameState.can_watch_gem_ad():
		GameState.notify("Límite diario de gemas alcanzado: máximo %d vídeos de gemas al día" % GameData.AD_DAILY_LIMIT)
		return
	var wrapped := func() -> void:
		if not GameState.consume_daily_gem_ad():
			return
		if on_reward.is_valid():
			on_reward.call()
	if demo_mode:
		demo_ad_requested.emit(wrapped)
		return
	# TODO (produccion): llamar al plugin de anuncios y, en user_earned_reward, ejecutar wrapped.call().
	GameState.notify("Anuncios no disponibles")


func purchase(pack_id: String) -> void:
	if pack_id == PASS_SUB_PACK["id"]:
		if demo_mode:
			GameState.activate_premium_pass()
			return
		GameState.notify("Compras no disponibles")
		return
	for p in PACKS:
		if p["id"] != pack_id:
			continue
		if demo_mode:
			GameState.add_simcash(int(p["simcash"]))
			GameState.notify("[DEMO] +%d Diamantes (sin cobro real)" % int(p["simcash"]))
			return
		GameState.notify("Compras no disponibles")
		return
	for cp in COIN_PACKS:
		if cp["id"] != pack_id:
			continue
		if demo_mode:
			GameState.add_coins(int(cp["coins"]))
			GameState.notify("[DEMO] +%d monedas (sin cobro real)" % int(cp["coins"]))
			return
		GameState.notify("Compras no disponibles")
		return
