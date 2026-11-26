extends Node
## Datos estaticos del juego: edificios, bienes, niveles y balance.
## Se carga como autoload con el nombre "GameData".
## Todo el balance (costes, tiempos, recompensas) se ajusta desde este archivo.

# Modos de interaccion con el mapa.
enum Mode { NORMAL, PLACE, ROAD, ERASE, UPGRADE }

# --- Mapa isometrico -------------------------------------------------------
const MAP_W := 60
const MAP_H := 60
const ZONE_SIZE := 12             # el mapa se divide en 5x5 zonas de 12x12 casillas
const ZONES := 5
const START_ZONE := Vector2i(2, 4)
const ENTRY := Vector2i(29, 59)   # casilla de entrada de la autopista (borde sur del mapa)
const HIGHWAY_LEN := 26           # casillas de autopista dibujadas fuera del mapa
const TILE_W := 128
const TILE_H := 64

# --- Economia general ------------------------------------------------------
const START_COINS := 2500
const START_SIMCASH := 20
const ROAD_COST := 10
const DEMOLISH_REFUND := 0.5      # fraccion del coste que se devuelve al demoler
const TAX_INTERVAL := 40.0        # segundos hasta que las casas vuelven a tener impuestos listos
const DAILY_REWARD_INTERVAL := 86400.0 # cada 24 horas (Ayuntamiento y Agencia de Turismo)
const TUTORIAL_BUILD_TIME := 3.0  # obras rapidas durante el tutorial
const WAREHOUSE_START := 80       # capacidad inicial del almacen
const WAREHOUSE_STEP := 30        # capacidad extra por ampliacion
const ORDER_SLOTS := 4
const ORDER_COOLDOWN := 40.0      # segundos hasta que aparece un pedido nuevo
const SLOT_COST_SIMCASH := 3      # coste en Diamantes por ranura extra
const LEVEL_UP_SIMCASH := 2       # Diamantes al subir de nivel

# Reglas de industria y comercio (niveles 1 -> 2 -> 3):
# Nv.1: 2x2, 3 ranuras base (+3 Diamantes), 100% tiempo
# Nv.2: 3x3, +2 ranuras gratis (5 base) y +2 Diamantes (5 extra = 10 max), -20% tiempo (x0.80)
# Nv.3: 4x4, +3 ranuras gratis (8 base) y +3 Diamantes (8 extra = 16 max), -50% tiempo (x0.50)
const PROD_BASE_SLOTS := [3, 5, 8]
const PROD_MAX_EXTRA_SLOTS := [3, 5, 8]
const PROD_SPEED_MULT := [1.0, 0.80, 0.50]
const HALF_MAP_ZONES := 13        # mitad del mapa (13 de 25 zonas) para desbloquear el 2.o edificio igual

# --- Mercado (estilo Comercio Global de SimCity BuildIt, con compradores simulados) ---
const MARKET_LEVEL := 3           # nivel de jugador para abrir el mercado
const MARKET_SLOTS := 6           # cajas de venta propias
const MARKET_OFFERS := 6          # ofertas de otros alcaldes (simuladas)
const MARKET_REFRESH := 300.0     # segundos entre renovaciones de ofertas
const MARKET_MIN_RATIO := 0.5     # precio minimo = 50% del valor del bien
const MARKET_MAX_RATIO := 1.6     # precio maximo = 160%

# --- Materiales de expansion (SimCity BuildIt) -------------------------------
const SPECIAL_SIMCASH := 3        # Diamantes por cada material que falte
const DROP_TAX := 0.30            # probabilidad de material al cobrar impuestos
const DROP_GOOD := 0.04           # por cada bien recogido
const DROP_ORDER := 0.35          # al entregar un pedido
const DROP_INCIDENT := 0.45       # al resolver un incidente a mano

# --- Incidentes (incendios y delitos) ----------------------------------------
const INCIDENT_MIN := 100.0       # segundos minimos entre intentos de incidente
const INCIDENT_MAX := 200.0
const INCIDENT_AUTO := 25.0       # tiempo que tarda un servicio con cobertura en resolverlo
const INCIDENT_MAX_ACTIVE := 3
const INCIDENT_MIN_HOUSES := 5

# --- Contaminacion y bonus ---------------------------------------------------
const POLLUTION_SAFE := 0.15      # por debajo, el aire se considera limpio
const BOOST_CAP := 1.5            # +150% de poblacion como maximo por casa

# --- Categorias del menu de construccion -----------------------------------
const CATEGORIES := [
	{"id": "residencial", "name": "Residencial"},
	{"id": "industria", "name": "Industria"},
	{"id": "comercio", "name": "Comercio"},
	{"id": "servicios", "name": "Servicios"},
	{"id": "utilidades", "name": "Utilidades"},
	{"id": "parques", "name": "Ocio"},
	{"id": "educacion", "name": "Educación"},
	{"id": "administracion", "name": "Administración"},
	{"id": "transporte", "name": "Transporte"},
]

# --- Progresion unificada:
# Casa Nv1 (1) -> Casa Nv2 (2) -> Oficina Nv1 (3) -> Casa Nv3 (4) -> Casa Nv4 (5)
# -> Oficina Nv2 (6) -> Casa Nv5 (8) -> Oficina Nv3 (12)
const HOUSE_PLAYER_LEVEL := [1, 2, 4, 5, 8]
const HOUSE_LEVELS := [
	{"pop": 6, "tax": 12, "load": 1, "upgrade": {"metal": 2, "madera": 2}, "req": {"util": true, "svc": [], "road": 1}},
	{"pop": 14, "tax": 30, "load": 2, "upgrade": {"plastico": 2, "martillo": 1, "escalera": 1}, "req": {"util": true, "svc": ["policia"], "road": 1}},
	{"pop": 24, "tax": 60, "load": 3, "upgrade": {"pala": 1, "ladrillos": 2, "cemento": 1}, "req": {"util": true, "util2": true, "svc": ["policia", "bomberos"], "road": 1, "clean": true}},
	{"pop": 38, "tax": 110, "load": 5, "upgrade": {"pintura": 1, "cesped": 1, "sofa": 1, "mesa": 1}, "req": {"util": true, "util2": true, "svc": ["policia", "bomberos", "salud"], "road": 2, "clean": true, "boost": 0.10}},
	{"pop": 56, "tax": 180, "load": 8, "upgrade": {}, "req": {}},
]

const HOUSE_DESIGNS := [2, 2, 3, 4, 5]
const HOUSE_COLORS := [2, 2, 3, 4, 4]

# Nuevos estilos de vivienda (Lv1 = 2x2, Lv2 = 3x3, Lv3 = 4x4)
const NEW_HOUSE_DESIGNS := [2, 3, 4]
const NEW_HOUSE_COLORS := [2, 3, 4]
const SPECIAL_HOUSE_PLAYER_LEVELS := {
	"casa_turismo": [3, 6, 9],
	"casa_green": [2, 5, 8],
	"casa_clasica": [2, 5, 8],
}
var SPECIAL_HOUSE_LEVELS: Dictionary = {
	"casa_turismo": [
		{
			"pop": 6, "tax": 14, "load": 2, "util_mult": 2.0, "tax_mult": 1.0, "tourism": 3,
			"upgrade": {"metal": 2, "madera": 2, "pintura": 1},
			"req": {"util": true, "svc": ["policia"], "road": 1},
		},
		{
			"pop": 15, "tax": 34, "load": 3, "util_mult": 2.0, "tax_mult": 1.0, "tourism": 6,
			"upgrade": {"plastico": 2, "ladrillos": 2, "cemento": 1, "telefono": 1},
			"req": {"util": true, "util2": true, "svc": ["policia", "bomberos"], "road": 2, "clean": true},
		},
		{
			"pop": 27, "tax": 68, "load": 4, "util_mult": 2.0, "tax_mult": 1.0, "tourism": 10,
			"upgrade": {}, "req": {},
		},
	],
	"casa_green": [
		{
			"pop": 6, "tax": 12, "load": 1, "util_mult": 0.5, "tax_mult": 0.70, "tourism": 0,
			"upgrade": {"madera": 2, "semillas": 2, "cesped": 1},
			"req": {"util": true, "svc": [], "road": 1},
		},
		{
			"pop": 14, "tax": 30, "load": 2, "util_mult": 0.5, "tax_mult": 0.70, "tourism": 0,
			"upgrade": {"arbustos": 2, "maceta": 1, "ladrillos": 1},
			"req": {"util": true, "svc": ["policia"], "road": 1, "clean": true},
		},
		{
			"pop": 24, "tax": 60, "load": 3, "util_mult": 0.5, "tax_mult": 0.70, "tourism": 0,
			"upgrade": {}, "req": {},
		},
	],
	"casa_clasica": [
		{
			"pop": 2, "tax": 12, "load": 1, "util_mult": 1.0, "tax_mult": 2.0, "tourism": 0,
			"upgrade": {"madera": 3, "ladrillos": 2},
			"req": {"util": true, "svc": ["policia"], "road": 1},
		},
		{
			"pop": 5, "tax": 30, "load": 2, "util_mult": 1.0, "tax_mult": 2.0, "tourism": 0,
			"upgrade": {"cemento": 2, "pintura": 1, "mesa": 1, "cortinas": 1},
			"req": {"util": true, "util2": true, "svc": ["policia", "bomberos"], "road": 1, "clean": true},
		},
		{
			"pop": 8, "tax": 60, "load": 2, "util_mult": 1.0, "tax_mult": 2.0, "tourism": 0,
			"upgrade": {}, "req": {},
		},
	],
}

# --- Niveles de las oficinas: capacidad administrativa (10 / 30 / 90 pts) e impuestos ---
# Nivel 1 (nv.3, 3 plantas): 2 disenos x 2 colores = 4 variantes
# Nivel 2 (nv.6, 6 plantas): 3 disenos x 3 colores = 9 variantes
# Nivel 3 (nv.12, 12 plantas): 4 disenos x 4 colores = 16 variantes
const OFFICE_DESIGNS := [2, 3, 4]
const OFFICE_COLORS := [2, 3, 4]
const OFFICE_PLAYER_LEVEL := [3, 6, 12]
const OFFICE_LEVELS := [
	{
		"admin": 10, "tax": 25, "load": 2, "floors": 3,
		"upgrade": {"ladrillos": 2, "cemento": 2, "pintura": 2},
		"req": {"util": true, "util2": true, "svc": ["policia"], "road": 1},
	},
	{
		"admin": 30, "tax": 65, "load": 4, "floors": 6,
		"upgrade": {"pastel": 2, "menu_gourmet": 1, "telefono": 1, "dron": 1},
		"req": {"util": true, "util2": true, "svc": ["policia", "bomberos", "salud"], "road": 2, "clean": true},
	},
	{
		"admin": 90, "tax": 150, "load": 7, "floors": 12,
		"upgrade": {}, "req": {},
	},
]

# Nuevas oficinas especializadas (Lv1 = 3x3, Lv2 = 4x4)
const SPECIAL_OFFICE_DESIGNS := [3, 4]
const SPECIAL_OFFICE_COLORS := [3, 4]
const SPECIAL_OFFICE_PLAYER_LEVELS := {
	"oficina_futurista": [3, 9],
	"oficina_admin": [2, 6],
}
var SPECIAL_OFFICE_LEVELS: Dictionary = {
	"oficina_futurista": [
		{
			"tech": 20, "tax": 32, "load": 3, "floors": 9,
			"upgrade": {"ladrillos": 2, "cemento": 2, "silicio": 2, "telefono": 1},
			"req": {"util": true, "util2": true, "svc": ["policia", "bomberos"], "road": 2, "clean": true},
		},
		{
			"tech": 60, "tax": 82, "load": 5, "floors": 15,
			"upgrade": {}, "req": {},
		},
	],
	"oficina_admin": [
		{
			"svc_admin": 15, "tax": 18, "load": 2, "floors": 2,
			"upgrade": {"ladrillos": 2, "cemento": 2, "pintura": 1},
			"req": {"util": true, "svc": [], "road": 1},
		},
		{
			"svc_admin": 45, "tax": 44, "load": 3, "floors": 4,
			"upgrade": {}, "req": {},
		},
	],
}

# --- Mejoras de Industria y Comercio (Niveles 1 -> 2 -> 3) ---
# Exigen Capacidad Administrativa (aportada por las oficinas), nivel de jugador, espacio libre (3x3 / 4x4), monedas y bienes.
var PROD_UPGRADES: Dictionary = {
	"fab_metal": [
		{"admin": 30, "level": 4, "coins": 1400, "goods": {"martillo": 2, "escalera": 1}},
		{"admin": 100, "level": 8, "coins": 3600, "goods": {"ladrillos": 2, "cemento": 2, "pala": 1}},
	],
	"fab_minerales": [
		{"admin": 80, "level": 6, "coins": 3800, "goods": {"ladrillos": 2, "cemento": 2, "pala": 2}},
		{"admin": 200, "level": 10, "coins": 8500, "goods": {"pintura": 2, "mesa": 2, "pan": 2}},
	],
	"fab_agro": [
		{"admin": 120, "level": 8, "coins": 6800, "goods": {"cesped": 2, "arbustos": 2, "pintura": 2}},
		{"admin": 260, "level": 12, "coins": 14000, "goods": {"sofa": 2, "cortinas": 2, "telefono": 1}},
	],
	"fab_alimentos": [
		{"admin": 160, "level": 10, "coins": 9500, "goods": {"pan": 2, "pastel": 2, "ladrillos": 2}},
		{"admin": 320, "level": 14, "coins": 19000, "goods": {"menu_gourmet": 2, "consola": 1, "ceramica": 1}},
	],
	"fab_tecnologia": [
		{"admin": 220, "level": 12, "coins": 14000, "goods": {"telefono": 2, "cemento": 3, "pintura": 2}},
		{"admin": 400, "level": 16, "coins": 28000, "goods": {"dron": 2, "consola": 2, "cuadro": 2}},
	],
	"fab_arte": [
		{"admin": 280, "level": 14, "coins": 18000, "goods": {"escultura": 2, "ceramica": 2, "mesa": 2}},
		{"admin": 480, "level": 18, "coins": 35000, "goods": {"cuadro": 2, "dron": 2, "menu_gourmet": 2}},
	],

	"tienda_ferreteria": [
		{"admin": 100, "level": 5, "coins": 1800, "goods": {"metal": 3, "madera": 3, "martillo": 2}},
		{"admin": 220, "level": 9, "coins": 4500, "goods": {"ladrillos": 2, "cemento": 2, "pintura": 1}},
	],
	"tienda_materiales": [
		{"admin": 140, "level": 7, "coins": 3800, "goods": {"ladrillos": 2, "cemento": 2, "escalera": 2}},
		{"admin": 270, "level": 11, "coins": 7800, "goods": {"pintura": 2, "maceta": 2, "mesa": 1}},
	],
	"tienda_jardin": [
		{"admin": 180, "level": 8, "coins": 6200, "goods": {"cesped": 2, "arbustos": 2, "pala": 2}},
		{"admin": 320, "level": 12, "coins": 12500, "goods": {"maceta": 3, "sofa": 1, "mesa": 2}},
	],
	"tienda_muebles": [
		{"admin": 210, "level": 9, "coins": 9500, "goods": {"sofa": 2, "mesa": 2, "cortinas": 2}},
		{"admin": 360, "level": 13, "coins": 18000, "goods": {"sofa": 3, "mesa": 3, "cuadro": 1}},
	],
	"tienda_panaderia": [
		{"admin": 240, "level": 10, "coins": 11000, "goods": {"pan": 2, "pastel": 2, "bombones": 2}},
		{"admin": 400, "level": 14, "coins": 22000, "goods": {"menu_gourmet": 2, "pastel": 3, "ceramica": 2}},
	],
	"tienda_comida": [
		{"admin": 280, "level": 11, "coins": 14000, "goods": {"pizza": 2, "batido": 2, "menu_gourmet": 1}},
		{"admin": 450, "level": 15, "coins": 26000, "goods": {"menu_gourmet": 3, "telefono": 2, "escultura": 1}},
	],
	"tienda_tecnologia": [
		{"admin": 340, "level": 13, "coins": 19000, "goods": {"telefono": 2, "dron": 1, "bateria": 3}},
		{"admin": 520, "level": 17, "coins": 34000, "goods": {"consola": 2, "dron": 2, "cuadro": 2}},
	],
	"tienda_arte": [
		{"admin": 400, "level": 15, "coins": 24000, "goods": {"escultura": 2, "cuadro": 2, "ceramica": 2}},
		{"admin": 600, "level": 19, "coins": 42000, "goods": {"cuadro": 3, "escultura": 2, "consola": 2}},
	],
}

# --- Carreteras (5 niveles): simple (1+1), doble (2+2), bulevar verde (2+2), autovia urbana (3+3 aceras anchas), gran via tranvia ---
const ROAD_LEVELS := [
	{"name": "Carretera simple (1+1)", "lanes": 2, "cap": 20, "cost": 10, "level": 1},
	{"name": "Carretera doble (2+2)", "lanes": 4, "cap": 45, "cost": 50, "level": 3},
	{"name": "Bulevar verde (2+2)", "lanes": 4, "cap": 70, "cost": 110, "level": 6},
	{"name": "Autovía urbana (3+3)", "lanes": 6, "cap": 115, "cost": 200, "level": 9},
	{"name": "Gran Vía con tranvía (3+3)", "lanes": 6, "cap": 180, "cost": 340, "level": 12},
]
const HIGHWAY_CAP := 100000

const KIND_LOAD := {"factory": 6, "shop": 3, "service": 1, "utility": 1, "park": 0, "hall": 0, "tourism_agency": 0, "special": 2, "transit": 0, "transit_hub": 1}

# --- Zonas desbloqueables ---
const ZONE_LEVELS := [0, 3, 5, 8, 11, 14, 18, 22, 26]
const ZONE_POP := [0, 25, 70, 150, 280, 460, 700, 1000, 1400]
const ZONE_COSTS := [0, 3000, 10000, 24000, 45000, 70000, 100000, 140000, 190000]

# --- Impuestos (estilo Cities: Skylines) ---
const TAX_LEVELS := [
	{"name": "Muy bajos", "pct": 6, "tax": 0.60, "happy": 1.10},
	{"name": "Bajos", "pct": 8, "tax": 0.80, "happy": 1.05},
	{"name": "Normales", "pct": 10, "tax": 1.00, "happy": 1.00},
	{"name": "Altos", "pct": 12, "tax": 1.20, "happy": 0.92},
	{"name": "Muy altos", "pct": 14, "tax": 1.40, "happy": 0.84},
]
const TAX_DEFAULT := 2

# --- Politicas de la ciudad (estilo Cities: Skylines) ---
var POLICIES: Dictionary = {
	"detectores": {"name": "Detectores de humo", "desc": "Un 60% menos de incendios.", "cost": 0.03, "level": 3},
	"vigilancia": {"name": "Vigilancia vecinal", "desc": "La mitad de delitos.", "cost": 0.03, "level": 3},
	"barrios_verdes": {"name": "Barrios verdes", "desc": "-30% de contaminación y ocio un 25% más eficaz.", "cost": 0.04, "level": 4},
	"ahorro_agua": {"name": "Ahorro de agua", "desc": "Las casas consumen un 25% menos de agua.", "cost": 0.03, "level": 4},
	"fomento_industrial": {"name": "Fomento industrial", "desc": "Las fábricas producen un 25% más rápido, pero contaminan un 50% más.", "cost": 0.05, "level": 5},
	"reciclaje": {"name": "Reciclaje obligatorio", "desc": "Las casas generan un 30% menos de residuos.", "cost": 0.04, "level": 6},
	"transporte_gratis": {"name": "Transporte gratuito", "desc": "Las paradas y estaciones quitan un 50% más de tráfico.", "cost": 0.05, "level": 8},
}

# --- Hitos de poblacion (estilo Cities: Skylines) ---
const MILESTONE_START := "Asentamiento"
const MILESTONES := [
	{"pop": 60, "name": "Aldea", "coins": 500, "simcash": 2, "items": 1},
	{"pop": 150, "name": "Pueblo", "coins": 1000, "simcash": 3, "items": 2},
	{"pop": 350, "name": "Villa", "coins": 2500, "simcash": 5, "items": 3},
	{"pop": 800, "name": "Ciudad pequeña", "coins": 6000, "simcash": 8, "items": 4},
	{"pop": 1600, "name": "Ciudad", "coins": 12000, "simcash": 10, "items": 5},
	{"pop": 3200, "name": "Gran ciudad", "coins": 25000, "simcash": 15, "items": 6},
	{"pop": 6000, "name": "Metrópolis", "coins": 50000, "simcash": 20, "items": 8},
	{"pop": 12000, "name": "Megalópolis", "coins": 100000, "simcash": 30, "items": 10},
]

var UTILITIES: Dictionary = {
	"energia": {"name": "Energía", "icon": "power", "penalty": 0.5},
	"agua": {"name": "Agua", "icon": "water", "penalty": 0.7},
	"alcantarillado": {"name": "Alcantarillado", "icon": "sewage", "penalty": 0.8},
	"residuos": {"name": "Residuos", "icon": "waste", "penalty": 0.8},
}

var HOUSE_STYLE: Array = [
	{"wall": Color("e8d9b8"), "roof": Color("b5523b")},
	{"wall": Color("f0c98a"), "roof": Color("9c3d2e")},
	{"wall": Color("d9e4ee"), "roof": Color("3f6f9c")},
	{"wall": Color("ecd6e8"), "roof": Color("7b4f8f")},
	{"wall": Color("f4f1e8"), "roof": Color("3d3d46")},
]

var SPECIALS: Dictionary = {
	"excavadora": {"name": "Excavadora", "color": Color("f2b632"), "use": "zona"},
	"apisonadora": {"name": "Apisonadora", "color": Color("e0743c"), "use": "zona"},
	"hormigonera": {"name": "Hormigonera", "color": Color("9aa8b4"), "use": "zona"},
	"camara": {"name": "Cámara", "color": Color("5f6b78"), "use": "almacen"},
	"candado": {"name": "Candado", "color": Color("d0a050"), "use": "almacen"},
	"viga": {"name": "Viga de acero", "color": Color("7f8fa6"), "use": "almacen"},
}

# --- Bienes (13 materias primas + 24 refinados = 37 bienes) ----------------
var GOODS: Dictionary = {
	# Materias primas (6 fabricas)
	"metal": {"name": "Metal", "color": Color("8c98a4"), "time": 20, "price": 6, "xp": 2, "need": {}},
	"madera": {"name": "Madera", "color": Color("a8743c"), "time": 30, "price": 8, "xp": 2, "need": {}},
	"plastico": {"name": "Plástico", "color": Color("e0743c"), "time": 45, "price": 10, "xp": 3, "need": {}},
	"minerales": {"name": "Minerales", "color": Color("b24a4a"), "time": 60, "price": 12, "xp": 3, "need": {}},
	"quimicos": {"name": "Químicos", "color": Color("6bbf59"), "time": 75, "price": 14, "xp": 4, "need": {}},
	"semillas": {"name": "Semillas", "color": Color("c9b23c"), "time": 60, "price": 12, "xp": 3, "need": {}},
	"textiles": {"name": "Textiles", "color": Color("5f8fd0"), "time": 80, "price": 16, "xp": 4, "need": {}},
	"harina": {"name": "Harina", "color": Color("e8dec2"), "time": 70, "price": 15, "xp": 4, "need": {}},
	"cacao": {"name": "Cacao", "color": Color("7d4b32"), "time": 90, "price": 18, "xp": 5, "need": {}},
	"silicio": {"name": "Silicio", "color": Color("5b7896"), "time": 105, "price": 22, "xp": 5, "need": {}},
	"bateria": {"name": "Baterías", "color": Color("47b881"), "time": 120, "price": 25, "xp": 6, "need": {}},
	"arcilla": {"name": "Arcilla", "color": Color("c47451"), "time": 95, "price": 20, "xp": 5, "need": {}},
	"pigmento": {"name": "Pigmentos", "color": Color("d95f9c"), "time": 115, "price": 24, "xp": 6, "need": {}},

	# Ferreteria
	"martillo": {"name": "Martillo", "color": Color("d0a050"), "time": 40, "price": 28, "xp": 5, "need": {"metal": 1, "madera": 1}},
	"escalera": {"name": "Escalera", "color": Color("c08a4a"), "time": 55, "price": 40, "xp": 6, "need": {"madera": 2, "metal": 1}},
	"pala": {"name": "Pala", "color": Color("9aa8b4"), "time": 70, "price": 42, "xp": 7, "need": {"metal": 1, "plastico": 1}},

	# Materiales de construccion
	"ladrillos": {"name": "Ladrillos", "color": Color("c4583c"), "time": 60, "price": 48, "xp": 8, "need": {"minerales": 2}},
	"cemento": {"name": "Cemento", "color": Color("a9a9a0"), "time": 75, "price": 56, "xp": 9, "need": {"minerales": 1, "quimicos": 1}},
	"pintura": {"name": "Pintura", "color": Color("4fa0d8"), "time": 90, "price": 66, "xp": 10, "need": {"quimicos": 2}},

	# Jardineria
	"cesped": {"name": "Césped", "color": Color("5cb85c"), "time": 70, "price": 52, "xp": 9, "need": {"semillas": 2}},
	"arbustos": {"name": "Arbustos", "color": Color("3f9a4f"), "time": 85, "price": 60, "xp": 10, "need": {"semillas": 1, "plastico": 1}},
	"maceta": {"name": "Macetas", "color": Color("d0785a"), "time": 95, "price": 70, "xp": 11, "need": {"semillas": 1, "minerales": 1}},

	# Muebles
	"sofa": {"name": "Sofá", "color": Color("8e5fb0"), "time": 100, "price": 90, "xp": 13, "need": {"textiles": 2, "madera": 1}},
	"mesa": {"name": "Mesa", "color": Color("b98c5a"), "time": 90, "price": 80, "xp": 12, "need": {"madera": 2, "plastico": 1}},
	"cortinas": {"name": "Cortinas", "color": Color("d86a8c"), "time": 95, "price": 84, "xp": 12, "need": {"textiles": 2, "plastico": 1}},

	# Panaderia (Comida 1)
	"pan": {"name": "Pan artesanal", "color": Color("d6a25c"), "time": 80, "price": 72, "xp": 11, "need": {"harina": 2, "semillas": 1}},
	"pastel": {"name": "Pastel", "color": Color("e8869a"), "time": 105, "price": 96, "xp": 14, "need": {"harina": 2, "cacao": 1}},
	"bombones": {"name": "Bombones", "color": Color("6e3f28"), "time": 110, "price": 104, "xp": 15, "need": {"cacao": 2, "plastico": 1}},

	# Restaurante Gourmet (Comida 2)
	"pizza": {"name": "Pizza", "color": Color("e06c3c"), "time": 100, "price": 98, "xp": 14, "need": {"harina": 2, "semillas": 1, "quimicos": 1}},
	"batido": {"name": "Batido", "color": Color("b87856"), "time": 90, "price": 86, "xp": 13, "need": {"cacao": 1, "semillas": 2}},
	"menu_gourmet": {"name": "Menú gourmet", "color": Color("c99e42"), "time": 130, "price": 126, "xp": 18, "need": {"harina": 2, "cacao": 2, "madera": 1}},

	# Tienda de Tecnologia
	"telefono": {"name": "Teléfono", "color": Color("4a90d9"), "time": 135, "price": 140, "xp": 19, "need": {"silicio": 2, "bateria": 1, "plastico": 1}},
	"dron": {"name": "Dron", "color": Color("58b4d1"), "time": 155, "price": 164, "xp": 22, "need": {"silicio": 2, "bateria": 2, "metal": 1}},
	"consola": {"name": "Consola", "color": Color("6d5fc4"), "time": 145, "price": 152, "xp": 20, "need": {"silicio": 1, "bateria": 2, "pintura": 1}},

	# Estudio de Arte
	"escultura": {"name": "Escultura", "color": Color("c9b38c"), "time": 130, "price": 136, "xp": 18, "need": {"arcilla": 2, "metal": 1}},
	"cuadro": {"name": "Cuadro", "color": Color("e0708c"), "time": 150, "price": 158, "xp": 21, "need": {"pigmento": 2, "madera": 1, "textiles": 1}},
	"ceramica": {"name": "Cerámica", "color": Color("52a8b8"), "time": 125, "price": 130, "xp": 17, "need": {"arcilla": 2, "pigmento": 1}},
}

# --- Edificios --------------------------------------------------------------
var BUILDINGS: Dictionary = {
	"casa": {
		"name": "Casa", "cat": "residencial", "kind": "house", "size": Vector2i(1, 1),
		"cost": 200, "time": 15, "level": 1, "height": 30, "color": Color("e8d9b8"),
		"desc": "Aloja ciudadanos que pagan impuestos. Mejórala con bienes (niveles 1 a 5).",
	},
	"casa_turismo": {
		"name": "Vivienda de Turismo", "cat": "residencial", "kind": "house", "size": Vector2i(1, 1),
		"cost": 320, "time": 20, "level": 3, "height": 36, "color": Color("3fd4f0"),
		"desc": "Diseño atrevido con neón (Lv.1-3). Consume 2x utilidades y aporta puntos extra de turismo para Diamantes.",
	},
	"casa_green": {
		"name": "Vivienda Green", "cat": "residencial", "kind": "house", "size": Vector2i(1, 1),
		"cost": 260, "time": 18, "level": 2, "height": 32, "color": Color("7cc47a"),
		"desc": "Arquitectura minimalista ecológica (Lv.1-3). Consume la mitad de utilidades (-50%), pero paga 30% menos impuestos.",
	},
	"casa_clasica": {
		"name": "Vivienda Clásica", "cat": "residencial", "kind": "house", "size": Vector2i(1, 1),
		"cost": 300, "time": 20, "level": 2, "height": 34, "color": Color("d6b898"),
		"desc": "Caserío colonial vasco (Lv.1-3). Paga el doble de impuestos (2x), pero aloja un tercio de población.",
	},
	"oficina": {
		"name": "Oficina", "cat": "residencial", "kind": "office", "size": Vector2i(1, 1),
		"cost": 650, "time": 25, "level": 3, "height": 56, "color": Color("5b82a6"),
		"desc": "Genera Capacidad Administrativa (10 / 30 / 90 pts) necesaria para mejorar industrias y comercios.",
	},
	"oficina_futurista": {
		"name": "Oficina Futurista", "cat": "residencial", "kind": "office", "size": Vector2i(1, 1),
		"cost": 750, "time": 30, "level": 3, "height": 115, "color": Color("48c8ea"),
		"desc": "Torre redonda de telecomunicaciones (Lv.1-2, 9 y 15 plantas). Suministra red (20 / 60 pts) para turismo, transporte, ocio y educación.",
	},
	"oficina_admin": {
		"name": "Oficina Administrativa", "cat": "residencial", "kind": "office", "size": Vector2i(1, 1),
		"cost": 500, "time": 25, "level": 2, "height": 38, "color": Color("b8a890"),
		"desc": "Edificio institucional bajo (Lv.1-2, 2 y 4 plantas). Gestiona (15 / 45 pts) la capacidad de salud, bomberos y policía.",
	},
	"ayuntamiento": {
		"name": "Ayuntamiento", "cat": "administracion", "kind": "hall", "size": Vector2i(2, 2),
		"cost": 500, "time": 10, "level": 1, "height": 74, "color": Color("d8d2c0"),
		"unique": true,
		"desc": "Edificio administrativo central (máx. 1): cada 24 h entrega una recompensa extra en monedas según la felicidad (0-100%).",
	},
	"agencia_turismo": {
		"name": "Agencia de Turismo", "cat": "administracion", "kind": "tourism_agency", "size": Vector2i(2, 2),
		"cost": 4500, "time": 60, "level": 5, "height": 54, "color": Color("47a8bd"),
		"unique": true, "tech_req": 8,
		"desc": "Edificio administrativo (máx. 1, req. 8 pts Telecom): cada 24 h recolecta Diamantes según el turismo de tu ciudad.",
	},

	# --- Industria (6 fabricas: 2x2 -> 3x3 -> 4x4, producen en paralelo) ---
	"fab_metal": {
		"name": "Fábrica básica", "cat": "industria", "kind": "factory", "size": Vector2i(2, 2),
		"cost": 800, "time": 30, "level": 1, "height": 46, "color": Color("8a96a3"),
		"pollution": {"r": 4.0, "s": 0.9},
		"goods": ["metal", "madera", "plastico"], "desc": "Produce en paralelo metal, madera y plástico. Contamina: aléjala de las casas.",
	},
	"fab_minerales": {
		"name": "Fábrica de minerales", "cat": "industria", "kind": "factory", "size": Vector2i(2, 2),
		"cost": 3200, "time": 60, "level": 4, "height": 46, "color": Color("a2776a"),
		"pollution": {"r": 4.5, "s": 1.0},
		"goods": ["minerales", "quimicos"], "desc": "Produce minerales y químicos. Contamina mucho.",
	},
	"fab_agro": {
		"name": "Fábrica agrícola", "cat": "industria", "kind": "factory", "size": Vector2i(2, 2),
		"cost": 7500, "time": 90, "level": 6, "height": 46, "color": Color("7fa05a"),
		"pollution": {"r": 3.0, "s": 0.5},
		"goods": ["semillas", "textiles"], "desc": "Produce semillas y textiles. Contamina poco.",
	},
	"fab_alimentos": {
		"name": "Fábrica alimentaria", "cat": "industria", "kind": "factory", "size": Vector2i(2, 2),
		"cost": 12000, "time": 90, "level": 8, "height": 46, "color": Color("d4a862"),
		"pollution": {"r": 3.0, "s": 0.4},
		"goods": ["harina", "cacao"], "desc": "Produce harina y cacao para panadería y restaurante.",
	},
	"fab_tecnologia": {
		"name": "Fábrica tecnológica", "cat": "industria", "kind": "factory", "size": Vector2i(2, 2),
		"cost": 22000, "time": 120, "level": 10, "height": 48, "color": Color("4e7fa8"),
		"pollution": {"r": 4.0, "s": 0.7},
		"goods": ["silicio", "bateria"], "desc": "Produce silicio y baterías para dispositivos tecnológicos.",
	},
	"fab_arte": {
		"name": "Taller de materias artísticas", "cat": "industria", "kind": "factory", "size": Vector2i(2, 2),
		"cost": 30000, "time": 120, "level": 11, "height": 46, "color": Color("c47b60"),
		"pollution": {"r": 3.5, "s": 0.5},
		"goods": ["arcilla", "pigmento"], "desc": "Produce arcilla y pigmentos para el estudio de arte.",
	},

	# --- Comercio (8 comercios: 2x2 -> 3x3 -> 4x4, producen en cola) ---
	"tienda_ferreteria": {
		"name": "Ferretería", "cat": "comercio", "kind": "shop", "size": Vector2i(2, 2),
		"cost": 700, "time": 30, "level": 2, "height": 54, "color": Color("d9b07a"),
		"goods": ["martillo", "escalera", "pala"], "desc": "Herramientas para mejorar casas y fábricas.",
	},
	"tienda_materiales": {
		"name": "Tienda de materiales", "cat": "comercio", "kind": "shop", "size": Vector2i(2, 2),
		"cost": 2200, "time": 45, "level": 4, "height": 54, "color": Color("c98a6a"),
		"goods": ["ladrillos", "cemento", "pintura"], "desc": "Ladrillos, cemento y pintura.",
	},
	"tienda_jardin": {
		"name": "Tienda de jardinería", "cat": "comercio", "kind": "shop", "size": Vector2i(2, 2),
		"cost": 5200, "time": 60, "level": 6, "height": 54, "color": Color("8fc27a"),
		"goods": ["cesped", "arbustos", "maceta"], "desc": "Césped, arbustos y macetas.",
	},
	"tienda_muebles": {
		"name": "Tienda de muebles", "cat": "comercio", "kind": "shop", "size": Vector2i(2, 2),
		"cost": 9500, "time": 75, "level": 7, "height": 58, "color": Color("b79bd0"),
		"goods": ["sofa", "mesa", "cortinas"], "desc": "Sofás, mesas y cortinas.",
	},
	"tienda_panaderia": {
		"name": "Panadería y pastelería", "cat": "comercio", "kind": "shop", "size": Vector2i(2, 2),
		"cost": 14000, "time": 80, "level": 8, "height": 54, "color": Color("e0a96d"),
		"goods": ["pan", "pastel", "bombones"], "desc": "Pan artesanal, pasteles y bombones.",
	},
	"tienda_comida": {
		"name": "Restaurante gourmet", "cat": "comercio", "kind": "shop", "size": Vector2i(2, 2),
		"cost": 18000, "time": 90, "level": 9, "height": 56, "color": Color("d45d4a"),
		"goods": ["pizza", "batido", "menu_gourmet"], "desc": "Pizzas, batidos y menús gourmet.",
	},
	"tienda_tecnologia": {
		"name": "Tienda de tecnología", "cat": "comercio", "kind": "shop", "size": Vector2i(2, 2),
		"cost": 26000, "time": 110, "level": 10, "height": 58, "color": Color("4f89c4"),
		"goods": ["telefono", "dron", "consola"], "desc": "Teléfonos, drones y consolas.",
	},
	"tienda_arte": {
		"name": "Estudio de arte", "cat": "comercio", "kind": "shop", "size": Vector2i(2, 2),
		"cost": 34000, "time": 120, "level": 11, "height": 58, "color": Color("c76f96"),
		"goods": ["escultura", "cuadro", "ceramica"], "desc": "Esculturas, cuadros y cerámica.",
	},

	# --- Servicios (requieren Oficinas Administrativas para operar al 100%) ---
	"puesto_policia": {
		"name": "Puesto de policía", "cat": "servicios", "kind": "service", "size": Vector2i(1, 1),
		"cost": 450, "time": 25, "level": 2, "height": 34, "color": Color("5b78b5"),
		"service": "policia", "capacity": 65, "svc_admin_req": 5,
		"desc": "Policía pequeña (1x1, req. 5 pts Admin. Serv.): cubre hasta 65 hab.",
	},
	"comisaria": {
		"name": "Comisaría central", "cat": "servicios", "kind": "service", "size": Vector2i(2, 2),
		"cost": 1600, "time": 60, "level": 5, "height": 48, "color": Color("5b78b5"),
		"service": "policia", "capacity": 200, "svc_admin_req": 12,
		"desc": "Comisaría grande (2x2, req. 12 pts Admin. Serv.): cubre hasta 200 hab.",
	},
	"reten_bomberos": {
		"name": "Retén de bomberos", "cat": "servicios", "kind": "service", "size": Vector2i(1, 1),
		"cost": 700, "time": 30, "level": 3, "height": 36, "color": Color("c0473f"),
		"service": "bomberos", "capacity": 75, "svc_admin_req": 5,
		"desc": "Bomberos pequeños (1x1, req. 5 pts Admin. Serv.): cubre hasta 75 hab.",
	},
	"bomberos": {
		"name": "Parque de bomberos", "cat": "servicios", "kind": "service", "size": Vector2i(2, 2),
		"cost": 2600, "time": 75, "level": 6, "height": 48, "color": Color("c0473f"),
		"service": "bomberos", "capacity": 220, "svc_admin_req": 12,
		"desc": "Parque de bomberos (2x2, req. 12 pts Admin. Serv.): cubre hasta 220 hab.",
	},
	"consultorio": {
		"name": "Consultorio médico", "cat": "servicios", "kind": "service", "size": Vector2i(1, 1),
		"cost": 950, "time": 35, "level": 4, "height": 36, "color": Color("e6eef2"),
		"service": "salud", "capacity": 80, "svc_admin_req": 5,
		"desc": "Salud pequeña (1x1, req. 5 pts Admin. Serv.): atiende hasta 80 hab.",
	},
	"clinica": {
		"name": "Hospital / Clínica", "cat": "servicios", "kind": "service", "size": Vector2i(2, 2),
		"cost": 3400, "time": 90, "level": 7, "height": 52, "color": Color("e6eef2"),
		"service": "salud", "capacity": 240, "svc_admin_req": 12,
		"desc": "Clínica grande (2x2, req. 12 pts Admin. Serv.): atiende hasta 240 hab.",
	},

	# --- Utilidades ---
	"planta_electrica": {
		"name": "Planta eléctrica", "cat": "utilidades", "kind": "utility", "size": Vector2i(2, 2),
		"cost": 700, "time": 40, "level": 1, "height": 44, "color": Color("7a7d86"),
		"utility": "energia", "capacity": 120, "pollution": {"r": 3.5, "s": 0.7},
		"desc": "Suministra energía a 120 habitantes. Contamina el aire.",
	},
	"planta_solar": {
		"name": "Planta solar", "cat": "utilidades", "kind": "utility", "size": Vector2i(2, 2),
		"cost": 6500, "time": 80, "level": 5, "height": 18, "color": Color("3c5a8a"),
		"utility": "energia", "capacity": 260, "desc": "Energía limpia para 260 habitantes.",
	},
	"torre_agua": {
		"name": "Torre de agua", "cat": "utilidades", "kind": "utility", "size": Vector2i(1, 1),
		"cost": 500, "time": 30, "level": 1, "height": 56, "color": Color("6fa8d6"),
		"utility": "agua", "capacity": 100, "desc": "Suministra agua a 100 habitantes.",
	},
	"depuradora": {
		"name": "Planta potabilizadora", "cat": "utilidades", "kind": "utility", "size": Vector2i(2, 2),
		"cost": 5000, "time": 70, "level": 6, "height": 30, "color": Color("4d8fa8"),
		"utility": "agua", "capacity": 300, "desc": "Suministra agua a 300 habitantes.",
	},
	"alcantarilla": {
		"name": "Desagüe", "cat": "utilidades", "kind": "utility", "size": Vector2i(1, 1),
		"cost": 600, "time": 30, "level": 3, "height": 30, "color": Color("6b7f6a"),
		"utility": "alcantarillado", "capacity": 110, "pollution": {"r": 2.5, "s": 0.6},
		"desc": "Alcantarillado para 110 habitantes. Contamina un poco.",
	},
	"planta_residual": {
		"name": "Planta de aguas residuales", "cat": "utilidades", "kind": "utility", "size": Vector2i(2, 2),
		"cost": 6000, "time": 80, "level": 8, "height": 32, "color": Color("4f7a6a"),
		"utility": "alcantarillado", "capacity": 360, "pollution": {"r": 2.5, "s": 0.35},
		"desc": "Trata las aguas de 360 habitantes con poca contaminación.",
	},
	"vertedero": {
		"name": "Vertedero", "cat": "utilidades", "kind": "utility", "size": Vector2i(2, 2),
		"cost": 1400, "time": 45, "level": 4, "height": 26, "color": Color("8a7a5a"),
		"utility": "residuos", "capacity": 140, "pollution": {"r": 4.0, "s": 0.9},
		"desc": "Recoge la basura de 140 habitantes. Contamina bastante.",
	},
	"reciclaje": {
		"name": "Planta de reciclaje", "cat": "utilidades", "kind": "utility", "size": Vector2i(2, 2),
		"cost": 9000, "time": 90, "level": 9, "height": 40, "color": Color("4c9a5c"),
		"utility": "residuos", "capacity": 380, "pollution": {"r": 3.0, "s": 0.35},
		"desc": "Recicla los residuos de 380 habitantes con poca contaminación.",
	},

	# --- Ocio (genera poblacion/felicidad y puntos de turismo) ---
	"parque": {
		"name": "Parque arbolado", "cat": "parques", "kind": "park", "size": Vector2i(1, 1),
		"cost": 150, "time": 5, "level": 1, "height": 6, "color": Color("6dbb5e"),
		"radius": 3, "boost": 0.06, "green": 0.25, "tourism": 2, "tech_req": 2,
		"desc": "Ocio local (1x1, req. 2 pts Telecom): +6% de felicidad/impuestos a 3 casillas, limpia el aire y suma +2 pts de turismo.",
	},
	"kiosco": {
		"name": "Quiosco y heladería", "cat": "parques", "kind": "park", "size": Vector2i(1, 1),
		"cost": 380, "time": 12, "level": 2, "height": 24, "color": Color("e87a90"),
		"radius": 3, "boost": 0.08, "green": 0.15, "tourism": 3, "tech_req": 2,
		"desc": "Ocio local (1x1, req. 2 pts Telecom): +8% de felicidad/impuestos a 3 casillas y +3 pts de turismo.",
	},
	"cancha_basket": {
		"name": "Cancha de básquet", "cat": "parques", "kind": "park", "size": Vector2i(1, 1),
		"cost": 700, "time": 20, "level": 3, "height": 18, "color": Color("d97a46"),
		"radius": 4, "boost": 0.10, "tourism": 3, "tech_req": 3,
		"desc": "Ocio local (1x1, req. 3 pts Telecom): +10% de felicidad/impuestos a 4 casillas y +3 pts de turismo.",
	},
	"fuente": {
		"name": "Fuente ornamental", "cat": "parques", "kind": "park", "size": Vector2i(1, 1),
		"cost": 1200, "time": 25, "level": 4, "height": 20, "color": Color("7ab8d6"),
		"radius": 4, "boost": 0.12, "green": 0.30, "tourism": 5, "tech_req": 3,
		"desc": "Ocio local (1x1, req. 3 pts Telecom): +12% de felicidad/impuestos a 4 casillas, limpia el aire y suma +5 pts de turismo.",
	},
	"cine": {
		"name": "Cine de barrio", "cat": "parques", "kind": "special", "size": Vector2i(1, 1),
		"cost": 3200, "time": 45, "level": 6, "height": 44, "color": Color("c0504a"),
		"radius": 5, "boost": 0.15, "tourism": 8, "tech_req": 4,
		"desc": "Ocio local (1x1, req. 4 pts Telecom): +15% de felicidad/impuestos a 5 casillas y +8 pts de turismo.",
	},
	"plaza": {
		"name": "Plaza con fuente", "cat": "parques", "kind": "park", "size": Vector2i(2, 2),
		"cost": 900, "time": 15, "level": 2, "height": 12, "color": Color("b9c9a0"),
		"boost": 0.08, "capacity": 90, "radius": 4, "green": 0.35, "tourism": 6, "tech_req": 4,
		"desc": "Ocio global (2x2, req. 4 pts Telecom): +8% felicidad/impuestos (90 hab.) y +6 pts de turismo.",
	},
	"cancha_futbol": {
		"name": "Cancha de fútbol", "cat": "parques", "kind": "special", "size": Vector2i(2, 2),
		"cost": 2400, "time": 40, "level": 4, "height": 22, "color": Color("4ca64c"),
		"boost": 0.12, "capacity": 160, "tourism": 10, "tech_req": 5,
		"desc": "Ocio global (2x2, req. 5 pts Telecom): +12% felicidad/impuestos (160 hab.) y +10 pts de turismo.",
	},
	"museo": {
		"name": "Museo de la Ciudad", "cat": "parques", "kind": "special", "size": Vector2i(2, 2),
		"cost": 4800, "time": 60, "level": 5, "height": 46, "color": Color("d2c3a4"),
		"boost": 0.14, "capacity": 190, "tourism": 18, "tech_req": 6,
		"desc": "Atracción cultural (2x2, req. 6 pts Telecom): +14% felicidad/impuestos (190 hab.) y +18 pts de turismo.",
	},
	"hotel_turistico": {
		"name": "Hotel Turístico", "cat": "parques", "kind": "special", "size": Vector2i(2, 2),
		"cost": 8500, "time": 80, "level": 6, "height": 68, "color": Color("5fa8d3"),
		"boost": 0.14, "capacity": 220, "tourism": 30, "tech_req": 8,
		"desc": "Alojamiento turístico (2x2, req. 8 pts Telecom): +14% felicidad/impuestos (220 hab.) y +30 pts de turismo.",
	},
	"teatro": {
		"name": "Teatro municipal", "cat": "parques", "kind": "special", "size": Vector2i(2, 2),
		"cost": 6500, "time": 75, "level": 7, "height": 48, "color": Color("b85d48"),
		"boost": 0.18, "capacity": 260, "tourism": 16, "tech_req": 6,
		"desc": "Ocio global (2x2, req. 6 pts Telecom): +18% felicidad/impuestos (260 hab.) y +16 pts de turismo.",
	},
	"salon_juego": {
		"name": "Salón de Juego", "cat": "parques", "kind": "special", "size": Vector2i(2, 2),
		"cost": 11000, "time": 90, "level": 8, "height": 54, "color": Color("d49a3a"),
		"boost": 0.20, "capacity": 300, "tourism": 24, "tech_req": 8,
		"desc": "Centro de entretenimiento y juego (2x2, req. 8 pts Telecom): +20% felicidad/impuestos (300 hab.) y +24 pts de turismo.",
	},
	"noria": {
		"name": "Noria Panorámica", "cat": "parques", "kind": "special", "size": Vector2i(2, 2),
		"cost": 13500, "time": 105, "level": 9, "height": 78, "color": Color("f08a5d"),
		"boost": 0.22, "capacity": 340, "tourism": 28, "tech_req": 8,
		"desc": "Atracción panorámica (2x2, req. 8 pts Telecom): +22% felicidad/impuestos (340 hab.) y +28 pts de turismo.",
	},
	"parque_atracciones": {
		"name": "Parque de atracciones", "cat": "parques", "kind": "special", "size": Vector2i(2, 2),
		"cost": 15000, "time": 120, "level": 10, "height": 64, "color": Color("e09040"),
		"boost": 0.25, "capacity": 400, "tourism": 26, "tech_req": 10,
		"desc": "Ocio global (2x2, req. 10 pts Telecom): +25% felicidad/impuestos (400 hab.) y +26 pts de turismo.",
	},
	"acuario": {
		"name": "Acuario Oceanográfico", "cat": "parques", "kind": "special", "size": Vector2i(2, 2),
		"cost": 21000, "time": 135, "level": 11, "height": 48, "color": Color("3293a8"),
		"boost": 0.28, "capacity": 460, "tourism": 36, "tech_req": 10,
		"desc": "Atracción marina (2x2, req. 10 pts Telecom): +28% felicidad/impuestos (460 hab.) y +36 pts de turismo.",
	},
	"gran_resort": {
		"name": "Gran Resort Turístico", "cat": "parques", "kind": "special", "size": Vector2i(3, 3),
		"cost": 26000, "time": 150, "level": 11, "height": 84, "color": Color("e8b468"),
		"boost": 0.26, "capacity": 500, "tourism": 60, "tech_req": 14,
		"desc": "Gran complejo hotelero (3x3, req. 14 pts Telecom): +26% felicidad/impuestos (500 hab.) y +60 pts de turismo.",
	},
	"estadio": {
		"name": "Estadio", "cat": "parques", "kind": "special", "size": Vector2i(2, 2),
		"cost": 28000, "time": 180, "level": 12, "height": 46, "color": Color("d8d8dc"),
		"boost": 0.35, "capacity": 600, "tourism": 32, "tech_req": 12,
		"desc": "Ocio global (2x2, req. 12 pts Telecom): +35% felicidad/impuestos (600 hab.) y +32 pts de turismo.",
	},
	"palacio_juego": {
		"name": "Palacio del Juego", "cat": "parques", "kind": "special", "size": Vector2i(3, 3),
		"cost": 38000, "time": 180, "level": 13, "height": 195, "color": Color("b84a62"),
		"boost": 0.38, "capacity": 750, "tourism": 55, "tech_req": 16,
		"desc": "Gran complejo de espectáculo y juego (3x3, req. 16 pts Telecom): +38% felicidad/impuestos (750 hab.) y +55 pts de turismo.",
	},
	"parque_acuatico": {
		"name": "Parque Acuático", "cat": "parques", "kind": "special", "size": Vector2i(3, 3),
		"cost": 44000, "time": 200, "level": 14, "height": 58, "color": Color("3bb4c1"),
		"boost": 0.40, "capacity": 800, "tourism": 65, "tech_req": 16,
		"desc": "Parque de atracciones acuáticas (3x3, req. 16 pts Telecom): +40% felicidad/impuestos (800 hab.) y +65 pts de turismo.",
	},

	# --- Educacion (funciona en radio como ocio local y sube la felicidad) ---
	"biblioteca": {
		"name": "Biblioteca pública", "cat": "educacion", "kind": "special", "size": Vector2i(1, 1),
		"cost": 900, "time": 25, "level": 3, "height": 34, "color": Color("8b6f56"),
		"radius": 4, "boost": 0.08, "happy_bonus": 0.06, "tech_req": 3,
		"desc": "Educación inicial (1x1, req. 3 pts Telecom): +6% felicidad y +8% impuestos a 4 casillas.",
	},
	"escuela": {
		"name": "Escuela (Básica)", "cat": "educacion", "kind": "special", "size": Vector2i(2, 2),
		"cost": 3000, "time": 60, "level": 5, "height": 44, "color": Color("e0a050"),
		"radius": 6, "boost": 0.15, "happy_bonus": 0.10, "tech_req": 6,
		"desc": "Formación básica (2x2, req. 6 pts Telecom): +10% felicidad y +15% impuestos a 6 casillas.",
	},
	"colegio": {
		"name": "Colegio (Media)", "cat": "educacion", "kind": "special", "size": Vector2i(2, 2),
		"cost": 7200, "time": 95, "level": 7, "height": 54, "color": Color("5c8ab8"),
		"radius": 7, "boost": 0.20, "happy_bonus": 0.14, "tech_req": 8,
		"desc": "Formación media (2x2, req. 8 pts Telecom): +14% felicidad y +20% impuestos a 7 casillas.",
	},
	"universidad": {
		"name": "Universidad (Alta)", "cat": "educacion", "kind": "special", "size": Vector2i(2, 2),
		"cost": 15000, "time": 150, "level": 10, "height": 130, "color": Color("b8a890"),
		"radius": 8, "boost": 0.25, "happy_bonus": 0.18, "tech_req": 12,
		"desc": "Formación alta (2x2, req. 12 pts Telecom): +18% felicidad y +25% impuestos a 8 casillas.",
	},

	# --- Transporte (centrales habilitan paradas 1x1; bus -20%, metro -50%, no acumulable) ---
	"central_bus": {
		"name": "Central de autobuses", "cat": "transporte", "kind": "transit_hub", "size": Vector2i(2, 2),
		"cost": 3500, "time": 60, "level": 5, "height": 34, "color": Color("3f8fd0"),
		"transit_type": "bus", "tech_req": 6,
		"desc": "Terminal central (2x2, req. 6 pts Telecom): habilita construir paradas de bus en todo el mapa.",
	},
	"parada_bus": {
		"name": "Parada de autobús", "cat": "transporte", "kind": "transit", "size": Vector2i(1, 1),
		"cost": 1200, "time": 20, "level": 5, "height": 24, "color": Color("58a8e8"),
		"transit_type": "bus", "radius": 6, "transit": 0.20, "tech_req": 2,
		"desc": "Parada (1x1, req. 2 pts Telecom): reduce un 20% el tráfico de casas en 6 casillas. No acumulable.",
	},
	"metro": {
		"name": "Estación central de metro", "cat": "transporte", "kind": "transit_hub", "size": Vector2i(2, 2),
		"cost": 12000, "time": 120, "level": 10, "height": 40, "color": Color("2f5f9f"),
		"transit_type": "metro", "tech_req": 10,
		"desc": "Central subterránea (2x2, req. 10 pts Telecom): habilita construir paradas de metro en todo el mapa.",
	},
	"parada_metro": {
		"name": "Parada de metro", "cat": "transporte", "kind": "transit", "size": Vector2i(1, 1),
		"cost": 4200, "time": 40, "level": 10, "height": 26, "color": Color("3872c4"),
		"transit_type": "metro", "radius": 8, "transit": 0.50, "tech_req": 4,
		"desc": "Boca de metro (1x1, req. 4 pts Telecom): reduce un 50% el tráfico en 8 casillas. Prevalece sobre el bus.",
	},
}

var SERVICE_NAMES: Dictionary = {"policia": "Policía", "bomberos": "Bomberos", "salud": "Salud"}
var SERVICE_COLORS: Dictionary = {
	"policia": Color("5b78b5"), "bomberos": Color("c0473f"), "salud": Color("3fae7a"),
}


# --- Consultas --------------------------------------------------------------
func size_of(type: String, b_level: int = 1) -> Vector2i:
	var base: Vector2i = BUILDINGS[type]["size"]
	var kind: String = String(BUILDINGS[type]["kind"])
	if (kind == "factory" or kind == "shop") and b_level > 1:
		var side: int = base.x + clampi(b_level, 1, 3) - 1
		return Vector2i(side, side)
	return base


func is_buildable(type: String) -> bool:
	return BUILDINGS[type].get("buildable", true)


func is_global_leisure(type: String) -> bool:
	var d: Dictionary = BUILDINGS[type]
	return d.has("boost") and d.has("capacity")


func buildings_in_category(cat: String) -> Array:
	var out: Array = []
	for id in BUILDINGS:
		var b: Dictionary = BUILDINGS[id]
		if b["cat"] == cat and b.get("buildable", true):
			out.append(id)
	out.sort_custom(_sort_by_level_cost)
	return out


func _sort_by_level_cost(a: String, c: String) -> bool:
	var la: int = BUILDINGS[a]["level"]
	var lc: int = BUILDINGS[c]["level"]
	if la != lc:
		return la < lc
	return int(BUILDINGS[a]["cost"]) < int(BUILDINGS[c]["cost"])


func producer_of(good_id: String) -> String:
	for id in BUILDINGS:
		var b: Dictionary = BUILDINGS[id]
		if b.has("goods") and (b["goods"] as Array).has(good_id):
			return id
	return ""


func goods_available(player_level: int) -> Array:
	var out: Array = []
	for g in GOODS:
		var producer: String = producer_of(g)
		if producer != "" and int(BUILDINGS[producer]["level"]) <= player_level:
			out.append(g)
	return out


func utility_unlock_level(u: String) -> int:
	var best: int = 999
	for id in BUILDINGS:
		var b: Dictionary = BUILDINGS[id]
		if b.get("utility", "") == u:
			best = mini(best, int(b["level"]))
	return best


func special_name(id: String) -> String:
	return String(SPECIALS[id]["name"]) if SPECIALS.has(id) else id


func specials_for(use: String) -> Array:
	var out: Array = []
	for id in SPECIALS:
		if SPECIALS[id]["use"] == use:
			out.append(id)
	return out


func house_data(level: int) -> Dictionary:
	return HOUSE_LEVELS[clampi(level, 1, HOUSE_LEVELS.size()) - 1]


func house_max_level(type: String) -> int:
	if SPECIAL_HOUSE_LEVELS.has(type):
		return (SPECIAL_HOUSE_LEVELS[type] as Array).size()
	return HOUSE_LEVELS.size()


func house_player_level(type: String, level: int) -> int:
	if SPECIAL_HOUSE_PLAYER_LEVELS.has(type):
		var arr: Array = SPECIAL_HOUSE_PLAYER_LEVELS[type]
		return int(arr[clampi(level, 1, arr.size()) - 1])
	return int(HOUSE_PLAYER_LEVEL[clampi(level, 1, HOUSE_PLAYER_LEVEL.size()) - 1])


func house_type_data(type: String, level: int) -> Dictionary:
	if SPECIAL_HOUSE_LEVELS.has(type):
		var arr: Array = SPECIAL_HOUSE_LEVELS[type]
		return arr[clampi(level, 1, arr.size()) - 1]
	return house_data(level)


func random_house_variant(level: int) -> Vector2i:
	var idx: int = clampi(level, 1, HOUSE_DESIGNS.size()) - 1
	return Vector2i(1 + randi() % int(HOUSE_DESIGNS[idx]), 1 + randi() % int(HOUSE_COLORS[idx]))


func random_house_variant_for(type: String, level: int) -> Vector2i:
	if SPECIAL_HOUSE_LEVELS.has(type):
		var idx: int = clampi(level, 1, NEW_HOUSE_DESIGNS.size()) - 1
		return Vector2i(1 + randi() % int(NEW_HOUSE_DESIGNS[idx]), 1 + randi() % int(NEW_HOUSE_COLORS[idx]))
	return random_house_variant(level)


func office_data(level: int) -> Dictionary:
	return OFFICE_LEVELS[clampi(level, 1, OFFICE_LEVELS.size()) - 1]


func office_max_level(type: String) -> int:
	if SPECIAL_OFFICE_LEVELS.has(type):
		return (SPECIAL_OFFICE_LEVELS[type] as Array).size()
	return OFFICE_LEVELS.size()


func office_player_level(type: String, level: int) -> int:
	if SPECIAL_OFFICE_PLAYER_LEVELS.has(type):
		var arr: Array = SPECIAL_OFFICE_PLAYER_LEVELS[type]
		return int(arr[clampi(level, 1, arr.size()) - 1])
	return int(OFFICE_PLAYER_LEVEL[clampi(level, 1, OFFICE_PLAYER_LEVEL.size()) - 1])


func office_type_data(type: String, level: int) -> Dictionary:
	if SPECIAL_OFFICE_LEVELS.has(type):
		var arr: Array = SPECIAL_OFFICE_LEVELS[type]
		return arr[clampi(level, 1, arr.size()) - 1]
	return office_data(level)


func random_office_variant(level: int) -> Vector2i:
	var idx: int = clampi(level, 1, OFFICE_DESIGNS.size()) - 1
	return Vector2i(1 + randi() % int(OFFICE_DESIGNS[idx]), 1 + randi() % int(OFFICE_COLORS[idx]))


func random_office_variant_for(type: String, level: int) -> Vector2i:
	if SPECIAL_OFFICE_LEVELS.has(type):
		var idx: int = clampi(level, 1, SPECIAL_OFFICE_DESIGNS.size()) - 1
		return Vector2i(1 + randi() % int(SPECIAL_OFFICE_DESIGNS[idx]), 1 + randi() % int(SPECIAL_OFFICE_COLORS[idx]))
	return random_office_variant(level)


func prod_upgrade_data(type: String, cur_level: int) -> Dictionary:
	var arr: Array = PROD_UPGRADES.get(type, [])
	var idx: int = cur_level - 1
	if idx < 0 or idx >= arr.size():
		return {}
	return arr[idx]


## Nivel de turismo segun los puntos totales aportados por los edificios de ocio.
func tourism_level(pts: int) -> int:
	if pts <= 0:
		return 0
	if pts < 25:
		return 1
	if pts < 60:
		return 2
	if pts < 120:
		return 3
	if pts < 200:
		return 4
	if pts < 300:
		return 5
	@warning_ignore("integer_division")
	return 6 + (pts - 300) / 100


## Diamantes diarios que entrega la Agencia de Turismo segun el nivel de turismo.
func tourism_diamonds(pts: int) -> int:
	var lv: int = tourism_level(pts)
	match lv:
		0:
			return 0
		1:
			return 2
		2:
			return 4
		3:
			return 7
		4:
			return 11
		5:
			return 16
		_:
			return 16 + (lv - 5) * 5


## Recompensa especial diaria (en monedas) del Ayuntamiento segun la felicidad (0..100%).
func hall_happy_coins(pop: int, happiness: int) -> int:
	if happiness <= 0:
		return 0
	return maxi(1, roundi((200.0 + float(pop) * 3.0) * (float(happiness) / 100.0)))


# --- Monetizacion: Pase de Alcalde, Diario, Cofre Semanal y Videos ---------------
const AD_DAILY_LIMIT := 5                # max 5 videos/dia para ganar gemas (acelerar/boost son ilimitados)
const AD_BOOST_SECONDS := 900.0          # 15 min de velocidad x2 en industria y comercio
const AD_SLOTS_SECONDS := 900.0          # 15 min con +2 ranuras extra temporales
const AD_TEMP_SLOTS := 2
const AD_PROD_SPEED_MULT := 0.50
const WEEKLY_CHEST_INTERVAL := 604800.0  # 7 dias
const PASS_PREMIUM_DURATION := 2592000.0 # 30 dias de suscripcion
const PASS_SUB_SPEED_MULT := 0.85        # -15% tiempo de produccion mientras dure la suscripcion
const PASS_SUB_EXTRA_SLOTS := 1          # +1 ranura extra en industria/comercio mientras dure

const PASS_POINTS := {
	"good": 2,
	"order": 15,
	"house": 20,
	"office": 25,
	"prod_upgrade": 40,
	"incident": 10,
}

# 20 niveles de Pase (pista Freemium + pista Premium por suscripcion)
const PASS_TIERS := [
	{"pts": 30, "free": {"coins": 400}, "prem": {"coins": 1200, "simcash": 5}},
	{"pts": 70, "free": {"coins": 600}, "prem": {"coins": 1800, "items": 1}},
	{"pts": 120, "free": {"items": 1}, "prem": {"coins": 2400, "simcash": 6}},
	{"pts": 180, "free": {"coins": 900}, "prem": {"items": 2, "simcash": 5}},
	{"pts": 250, "free": {"coins": 1000, "simcash": 3}, "prem": {"coins": 4000, "simcash": 10}},
	{"pts": 330, "free": {"coins": 1200}, "prem": {"items": 2, "coins": 3000}},
	{"pts": 420, "free": {"items": 1}, "prem": {"coins": 4500, "simcash": 8}},
	{"pts": 520, "free": {"coins": 1600}, "prem": {"items": 3, "simcash": 8}},
	{"pts": 630, "free": {"coins": 1800}, "prem": {"coins": 6000, "simcash": 10}},
	{"pts": 750, "free": {"coins": 2500, "simcash": 5, "items": 1}, "prem": {"coins": 9000, "simcash": 15, "items": 2}},
	{"pts": 890, "free": {"coins": 2200}, "prem": {"coins": 6500, "simcash": 8}},
	{"pts": 1040, "free": {"items": 2}, "prem": {"items": 3, "coins": 7000}},
	{"pts": 1200, "free": {"coins": 2800}, "prem": {"coins": 8000, "simcash": 10}},
	{"pts": 1380, "free": {"coins": 3000, "simcash": 4}, "prem": {"items": 3, "simcash": 12}},
	{"pts": 1580, "free": {"coins": 4000, "simcash": 6}, "prem": {"coins": 14000, "simcash": 20, "items": 3}},
	{"pts": 1800, "free": {"items": 2}, "prem": {"coins": 10000, "simcash": 10}},
	{"pts": 2040, "free": {"coins": 4500}, "prem": {"items": 4, "coins": 12000}},
	{"pts": 2300, "free": {"coins": 5000}, "prem": {"coins": 14000, "simcash": 14}},
	{"pts": 2580, "free": {"items": 3, "simcash": 5}, "prem": {"items": 4, "simcash": 16}},
	{"pts": 2900, "free": {"coins": 8000, "simcash": 10, "items": 3}, "prem": {"coins": 25000, "simcash": 30, "items": 6}},
]


## Recompensa del calendario diario (dia 1..30) con bonus semanal, quincenal y mensual.
func daily_reward_for(day: int) -> Dictionary:
	var d: int = clampi(day, 1, 30)
	if d == 30:
		return {"day": 30, "tag": "Mensual", "coins": 15000, "simcash": 35, "items": 8}
	if d == 15:
		return {"day": 15, "tag": "Quincenal", "coins": 5000, "simcash": 12, "items": 4}
	if d % 7 == 0:
		@warning_ignore("integer_division")
		var wk: int = d / 7
		return {"day": d, "tag": "Semanal", "coins": 1800 + wk * 600, "simcash": 4 + wk, "items": 2}
	return {"day": d, "tag": "", "coins": 250 + d * 120, "simcash": 1 if d % 3 == 0 else 0, "items": 1 if d % 5 == 0 else 0}


func xp_needed(level: int) -> int:
	return int(110.0 * pow(float(level), 1.8)) + 90


func tax_level_data(i: int) -> Dictionary:
	return TAX_LEVELS[clampi(i, 0, TAX_LEVELS.size() - 1)]


# --- Geometria isometrica ---------------------------------------------------
func iso(x: float, y: float) -> Vector2:
	return Vector2((x - y) * TILE_W * 0.5, (x + y) * TILE_H * 0.5)


func world_to_cell(p: Vector2) -> Vector2i:
	var a: float = p.x / (TILE_W * 0.5)
	var b: float = p.y / (TILE_H * 0.5)
	return Vector2i(floori((a + b) * 0.5), floori((b - a) * 0.5))


func in_bounds(c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < MAP_W and c.y < MAP_H


func zone_of(c: Vector2i) -> Vector2i:
	return Vector2i(floori(float(c.x) / ZONE_SIZE), floori(float(c.y) / ZONE_SIZE))


func zone_dist(z: Vector2i) -> int:
	return absi(z.x - START_ZONE.x) + absi(z.y - START_ZONE.y)


func zone_level_req(z: Vector2i) -> int:
	return int(ZONE_LEVELS[mini(zone_dist(z), ZONE_LEVELS.size() - 1)])


func zone_pop_req(z: Vector2i) -> int:
	return int(ZONE_POP[mini(zone_dist(z), ZONE_POP.size() - 1)])


func zone_cost(z: Vector2i) -> int:
	return int(ZONE_COSTS[mini(zone_dist(z), ZONE_COSTS.size() - 1)])


func zone_items(z: Vector2i) -> Dictionary:
	var n: int = maxi(1, zone_dist(z))
	var out: Dictionary = {}
	for id in specials_for("zona"):
		out[id] = n
	return out


func zone_rect(z: Vector2i) -> Rect2i:
	return Rect2i(z.x * ZONE_SIZE, z.y * ZONE_SIZE, ZONE_SIZE, ZONE_SIZE)


func road_level_data(lv: int) -> Dictionary:
	return ROAD_LEVELS[clampi(lv, 1, ROAD_LEVELS.size()) - 1]


func is_highway(c: Vector2i) -> bool:
	return c.x == ENTRY.x and c.y >= MAP_H and c.y < MAP_H + HIGHWAY_LEN
