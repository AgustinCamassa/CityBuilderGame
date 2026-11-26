"""Edificios (parte A): casas niveles 1-5 con escala humana coherente y 53 variantes
(Nivel 1: 2 disenos x 2 colores = 4 | Nivel 2: 2x2 = 4 | Nivel 3: 3x3 = 9 |
 Nivel 4: 4x4 = 16 | Nivel 5: 5x4 = 20)."""
from engine import Sprite, K, EDGE, shade_color
from textures import *
from props import *

# Escala arquitectonica unificada (en px base, donde 1 casilla = 71.55 px de lado):
# - Puerta estandar humana: 8 px de ancho x 14.5 px de alto
# - Altura por planta:      16.5 - 17 px
# - Ventana estandar:       7.5 px de ancho x 9.5 px de alto
DOOR_W = 8.0
DOOR_H = 14.5
FLOOR_H = 17.0
WIN_W = 7.5
WIN_H = 9.5


def _lawn(sp, seed=0):
    sp.lot(grass_top((104, 166, 74), seed), border=((84, 140, 62), 1.4))


def _urban_lot(sp, color=(194, 192, 186), seed=0):
    sp.lot(paving(color, seed, 9.0), border=(shade_color(color, 0.78), 1.2))


def _house_box(sp, b, floors, wall_fn, band, roof_col, seed=0, shutter=None, door_col=(112, 70, 44),
               glass=None, door_x=0.28, win_xs=None, flat=True):
    """Cuerpo residencial con escala de puerta y altura por planta unificadas."""
    x0, y0, x1, y1 = b
    wx, wy = (x1 - x0) * EDGE, (y1 - y0) * EDGE
    h = FLOOR_H * floors + 2.0
    opts = {}
    if shutter:
        opts["shutter"] = shutter
    if glass:
        opts["glass"] = glass
    if win_xs is None:
        win_xs = [0.62, 0.84] if wx < 45 else [0.20, 0.46, 0.70, 0.88]
    r_xs = [0.28, 0.72] if wy < 44 else [0.22, 0.50, 0.78]
    il, ir = [], []
    for f in range(floors):
        zc = 2.0 + f * FLOOR_H + FLOOR_H * 0.55
        if f == 0:
            xs0 = [x for x in win_xs if abs(x - door_x) > 0.16]
            il += window_row([wx * x for x in xs0], zc, WIN_W, WIN_H, **opts)
        else:
            il += window_row([wx * x for x in win_xs], zc, WIN_W, WIN_H, **opts)
        ir += window_row([wy * x for x in r_xs], zc, WIN_W, WIN_H, **opts)
        if f > 0 and band is not None:
            zb = 2.0 + f * FLOOR_H
            il.insert(0, ("band", zb - 0.8, zb + 0.8, band))
            ir.insert(0, ("band", zb - 0.8, zb + 0.8, band))
    il.append(("door", wx * door_x, DOOR_W, DOOR_H, {"color": door_col, "glass": floors >= 3}))
    L = facade(wall_fn(seed), il)
    R = facade(wall_fn(seed + 1), ir)
    top_tex = flat_roof(roof_col, seed) if flat else False
    sp.box(x0, y0, x1, y1, 0, h, top=top_tex, left=L, right=R)
    if flat and band is not None:
        sp.box(x0 - 0.015, y0 - 0.015, x1 + 0.015, y1 + 0.015, h, h + 2.5,
               top=flat_roof(roof_col, seed + 2), left=solid(band),
               right=solid(shade_color(band, 0.82)), ao=False, shadow=False)
        return h + 2.5
    return h


# ==============================================================================
# NIVEL 1: 2 disenos x 2 colores = 4 combinaciones (1 planta)
# ==============================================================================
PAL_1 = [
    # c=1: Crema calido + teja terracota + contraventanas verdes
    {"wall": lambda s: stucco((238, 224, 190), s), "roof": (178, 76, 54), "shutter": (74, 128, 94), "band": (222, 208, 178)},
    # c=2: Celeste madera + pizarra azul + contraventanas blancas
    {"wall": lambda s: siding((192, 216, 236), 4.5, s), "roof": (74, 96, 126), "shutter": (244, 242, 236), "band": (236, 240, 246)},
]


def make_casa_1(d_idx, c_idx):
    p = PAL_1[c_idx]
    sp = Sprite(1, 1, 56)
    seed = 10 + d_idx * 7 + c_idx * 3
    _lawn(sp, seed)
    if d_idx == 0:
        # Diseno 1: Casita clasica a dos aguas con chimenea y valla
        sp.path(0.32, 0.72, 0.48, 1.0, paving((208, 198, 174), seed, 4.0))
        tree(sp, 0.84, 0.24, 0.80, seed + 1)
        b = (0.20, 0.22, 0.76, 0.72)
        fh = _house_box(sp, b, 1, p["wall"], p["band"], p["roof"], seed=seed, shutter=p["shutter"], flat=False)
        sp.gable(*b, fh, 14, shingle(p["roof"], 8, 5, seed), p["wall"](seed + 2), ridge="x", ov=0.06)
        chimney(sp, 0.62, 0.36, fh + 5, 13, (168, 94, 72))
        bush(sp, 0.14, 0.78, 4.2, (64, 148, 72), seed)
        flowers(sp, 0.68, 0.84, 6, seed=seed)
        fence_line(sp, (0.08, 0.95), (0.30, 0.95), 5.5)
    else:
        # Diseno 2: Bungalow con tejado a cuatro aguas y porche delantero centrado
        sp.path(0.46, 0.78, 0.64, 1.0, paving((214, 204, 182), seed, 4.0))
        tree(sp, 0.86, 0.24, 0.78, seed + 2)
        b = (0.18, 0.22, 0.78, 0.72)
        fh = _house_box(sp, b, 1, p["wall"], p["band"], p["roof"], seed=seed, shutter=p["shutter"], door_x=0.55, flat=False)
        sp.pyramid(*b, fh, 14, clay_tile(p["roof"], 7, 5, seed), ov=0.06)
        # Porche de entrada con puerta visible
        porch_w = (0.70 - 0.40) * EDGE
        porch_l = facade(p["wall"](seed + 3), [("door", porch_w * 0.50, DOOR_W, 11.5, {"color": (112, 70, 44)})])
        sp.box(0.40, 0.72, 0.70, 0.82, 0, 12.5, top=solid(p["roof"]), left=porch_l, right=solid(shade_color(p["band"], 0.85)), ao=False)
        chimney(sp, 0.32, 0.36, fh + 5, 13, (156, 88, 68))
        bush(sp, 0.84, 0.82, 4.4, (72, 156, 76), seed + 1)
        flowers(sp, 0.22, 0.84, 6, seed=seed + 3)
    return sp


# ==============================================================================
# NIVEL 2: 2 disenos x 2 colores = 4 combinaciones (2 plantas)
# ==============================================================================
PAL_2 = [
    # c=1: Ladrillo ocre/ambar + tejado borgona
    {"wall": lambda s: brick((224, 162, 98), (238, 226, 206), 11, 5.0, s), "roof": (152, 54, 44), "shutter": (96, 52, 44), "band": (238, 228, 208)},
    # c=2: Estuco verde salvia + tejado teja rojiza
    {"wall": lambda s: stucco((194, 220, 194), s), "roof": (172, 82, 58), "shutter": (62, 108, 76), "band": (242, 244, 236)},
]


def make_casa_2(d_idx, c_idx):
    p = PAL_2[c_idx]
    sp = Sprite(1, 1, 74)
    seed = 30 + d_idx * 7 + c_idx * 3
    _lawn(sp, seed)
    if d_idx == 0:
        # Diseno 1: Casa de 2 plantas con garaje delantero alineado con su camino y puerta de garaje
        sp.path(0.20, 0.82, 0.46, 1.0, paving((192, 186, 172), seed, 4.0))
        sp.path(0.58, 0.72, 0.72, 1.0, paving((212, 202, 180), seed + 1, 4.0))
        tree(sp, 0.88, 0.22, 0.82, seed + 1)
        b = (0.18, 0.20, 0.82, 0.72)
        fh = _house_box(sp, b, 2, p["wall"], p["band"], p["roof"], seed=seed, shutter=p["shutter"],
                        door_x=0.72, win_xs=[0.24, 0.50, 0.76], flat=False)
        sp.gable(*b, fh, 15, shingle(p["roof"], 8, 5, seed), p["wall"](seed + 2), ridge="y", ov=0.06)
        # Garaje centrado con el camino izquierdo (0.18..0.48) y con puerta de garaje
        gw = (0.48 - 0.18) * EDGE
        g_left = facade(p["wall"](seed + 3), [
            ("door", gw * 0.50, 14.0, 12.0, {"color": (232, 228, 218), "frame": (120, 108, 96)}),
        ])
        sp.box(0.18, 0.72, 0.48, 0.84, 0, 15.0, top=flat_roof(p["roof"], seed), left=g_left,
               right=p["wall"](seed + 4), ao=False)
        chimney(sp, 0.32, 0.34, fh + 6, 14, (186, 102, 78))
        bush(sp, 0.84, 0.84, 4.6, (66, 150, 74), seed)
    else:
        # Diseno 2: Chalet de 2 plantas con ala adelantada y balcon superior
        sp.path(0.52, 0.76, 0.68, 1.0, paving((212, 202, 180), seed, 4.0))
        tree(sp, 0.88, 0.20, 0.82, seed + 2)
        b = (0.16, 0.18, 0.82, 0.70)
        fh = _house_box(sp, b, 2, p["wall"], p["band"], p["roof"], seed=seed, shutter=p["shutter"], door_x=0.62, flat=False)
        sp.gable(*b, fh, 14, clay_tile(p["roof"], 7, 5, seed), p["wall"](seed + 2), ridge="x", ov=0.06)
        # Cuerpo delantero en planta baja
        sp.box(0.18, 0.70, 0.48, 0.82, 0, FLOOR_H + 2, top=flat_roof(p["band"], seed),
               left=facade(p["wall"](seed + 3), [("win", 10, 10, WIN_W, WIN_H, {})]),
               right=p["wall"](seed + 4), ao=False)
        chimney(sp, 0.68, 0.32, fh + 5, 14, (176, 96, 74))
        flowers(sp, 0.28, 0.90, 6, seed=seed)
    return sp


# ==============================================================================
# NIVEL 3: 3 disenos x 3 colores = 9 variantes (3 plantas)
# ==============================================================================
PAL_3 = [
    # c=1: Ladrillo terracota + bandas crema
    {"wall": lambda s: brick((204, 122, 88), (236, 224, 206), 11, 5.0, s), "band": (240, 232, 214), "roof": (114, 110, 108), "shutter": (68, 102, 132)},
    # c=2: Piedra arena dorada + bandas blancas
    {"wall": lambda s: stucco((232, 212, 170), s), "band": (248, 246, 238), "roof": (88, 98, 114), "shutter": (126, 84, 58)},
    # c=3: Azul acero + bandas gris perla
    {"wall": lambda s: concrete((168, 194, 218), s, 11), "band": (236, 240, 246), "roof": (82, 88, 100), "shutter": (54, 78, 108)},
]


def make_casa_3(d_idx, c_idx):
    p = PAL_3[c_idx]
    sp = Sprite(1, 1, 90)
    seed = 60 + d_idx * 11 + c_idx * 3
    _urban_lot(sp, (192, 190, 184), seed)
    sp.path(0.0, 0.84, 1.0, 1.0, grass_top((104, 166, 74), seed))
    if d_idx == 0:
        # Diseno 1: Bloque urbano clasico de 3 plantas con caseton en azotea
        b = (0.14, 0.14, 0.86, 0.78)
        top = _house_box(sp, b, 3, p["wall"], p["band"], p["roof"], seed=seed, shutter=p["shutter"])
        sp.box(0.56, 0.22, 0.74, 0.38, top, top + 8, top=solid(p["roof"]), left=solid(p["band"]), right=solid(shade_color(p["band"], 0.82)), ao=False)
    elif d_idx == 1:
        # Diseno 2: Edificio de 3 plantas con cubierta mansarda a cuatro aguas
        b = (0.14, 0.16, 0.86, 0.78)
        fh = _house_box(sp, b, 3, p["wall"], p["band"], p["roof"], seed=seed, shutter=p["shutter"], door_x=0.50, flat=False)
        sp.pyramid(*b, fh, 13, shingle(p["roof"], 8, 5, seed), ov=0.04)
    else:
        # Diseno 3: Bloque escalonado (3 plantas + ala lateral de 2 plantas con terraza limpia)
        b_main = (0.14, 0.14, 0.66, 0.78)
        _house_box(sp, b_main, 3, p["wall"], p["band"], p["roof"], seed=seed, shutter=p["shutter"])
        b_wing = (0.64, 0.22, 0.88, 0.78)
        _house_box(sp, b_wing, 2, p["wall"], p["band"], p["roof"], seed=seed + 4, shutter=p["shutter"], win_xs=[0.55])
    tree(sp, 0.92, 0.88, 0.72, seed + 1)
    bush(sp, 0.12, 0.90, 4.4, (64, 148, 72), seed + 2)
    return sp


# ==============================================================================
# NIVEL 4: 4 disenos x 4 colores = 16 variantes (5 plantas)
# ==============================================================================
PAL_4 = [
    # c=1: Lavanda/perla
    {"wall": lambda s: concrete((226, 218, 234), s, 12), "band": (186, 176, 202), "roof": (106, 102, 116)},
    # c=2: Ladrillo rojo urbano
    {"wall": lambda s: brick((196, 104, 86), (234, 224, 210), 11, 5.0, s), "band": (236, 228, 214), "roof": (98, 92, 90)},
    # c=3: Crema marfil y bronce
    {"wall": lambda s: concrete((238, 228, 204), s, 12), "band": (172, 150, 122), "roof": (112, 104, 94)},
    # c=4: Verde agua moderno
    {"wall": lambda s: concrete((184, 216, 208), s, 12), "band": (240, 246, 244), "roof": (88, 108, 104)},
]


def make_casa_4(d_idx, c_idx):
    p = PAL_4[c_idx]
    sp = Sprite(1, 1, 126)
    seed = 100 + d_idx * 13 + c_idx * 3
    _urban_lot(sp, (196, 194, 188), seed)
    glass = ((190, 222, 240), (120, 170, 210))
    if d_idx == 0:
        # Diseno 1: Bloque de 5 plantas con atico retranqueado central
        b = (0.12, 0.12, 0.88, 0.80)
        top = _house_box(sp, b, 5, p["wall"], p["band"], p["roof"], seed=seed, glass=glass)
        sp.box(0.26, 0.24, 0.74, 0.62, top, top + 13, top=flat_roof(p["roof"], seed + 1),
               left=solid(p["band"]), right=solid(shade_color(p["band"], 0.82)), ao=False)
    elif d_idx == 1:
        # Diseno 2: Edificio escalonado en dos volumenes (5 plantas + ala de 4 plantas con azotea limpia)
        _house_box(sp, (0.12, 0.12, 0.62, 0.80), 5, p["wall"], p["band"], p["roof"], seed=seed, glass=glass, win_xs=[0.30, 0.72])
        _house_box(sp, (0.60, 0.18, 0.88, 0.80), 4, p["wall"], p["band"], p["roof"], seed=seed + 3, glass=glass, win_xs=[0.55])
    elif d_idx == 2:
        # Diseno 3: Bloque con torreon de esquina y remate piramidal
        b = (0.12, 0.14, 0.86, 0.78)
        top = _house_box(sp, b, 5, p["wall"], p["band"], p["roof"], seed=seed, glass=glass)
        tb = (0.54, 0.46, 0.86, 0.78)
        sp.box(*tb, top, top + 14, top=False, left=p["wall"](seed + 2), right=p["wall"](seed + 3), ao=False)
        sp.pyramid(*tb, top + 14, 11, standing_seam(p["roof"], 8, seed), ov=0.03)
    else:
        # Diseno 4: Residencial moderno con invernadero solar y terraza en azotea
        b = (0.12, 0.12, 0.88, 0.80)
        top = _house_box(sp, b, 5, p["wall"], p["band"], p["roof"], seed=seed, glass=glass, door_x=0.50)
        solar_panel(sp, 0.24, 0.24, 0.76, 0.56, z=top + 1.0, tilt=4.0)
    lamp(sp, 0.08, 0.92, 20)
    tree(sp, 0.92, 0.90, 0.70, seed + 2)
    return sp


# ==============================================================================
# NIVEL 5: 5 disenos x 4 colores = 20 combinaciones (8 plantas)
# ==============================================================================
PAL_5 = [
    # c=1: Cristal azul corporativo
    {"wall": lambda s: concrete((122, 158, 196), s, 8), "band": (226, 232, 238), "roof": (82, 88, 100)},
    # c=2: Torre dorada / champan
    {"wall": lambda s: concrete((214, 194, 148), s, 8), "band": (132, 110, 82), "roof": (96, 86, 72)},
    # c=3: Rascacielos esmeralda / turquesa
    {"wall": lambda s: concrete((110, 168, 160), s, 8), "band": (234, 244, 242), "roof": (74, 104, 100)},
    # c=4: Grafito y cobre
    {"wall": lambda s: concrete((134, 138, 150), s, 8), "band": (208, 136, 98), "roof": (78, 80, 88)},
]


def make_casa_5(d_idx, c_idx):
    p = PAL_5[c_idx]
    sp = Sprite(1, 1, 184)
    seed = 200 + d_idx * 17 + c_idx * 5
    _urban_lot(sp, (206, 204, 198), seed)
    glass = ((176, 224, 246), (96, 152, 204))
    if d_idx == 0:
        # Diseno 1: Torre de cristal de 8 plantas con antena
        b = (0.12, 0.12, 0.88, 0.84)
        top = _house_box(sp, b, 8, p["wall"], p["band"], p["roof"], seed=seed, glass=glass, door_col=(60, 70, 84))
        sp.box(0.30, 0.28, 0.70, 0.66, top, top + 10, top=flat_roof(p["roof"], seed + 1),
               left=solid(p["band"]), right=solid(shade_color(p["band"], 0.82)), ao=False)
        sp.cylinder(0.50, 0.46, top + 10, 0.9, 26, (206, 206, 212), shadow=False)
        sp.cylinder(0.50, 0.46, top + 36, 1.8, 3, (230, 60, 56), shadow=False)
    elif d_idx == 1:
        # Diseno 2: Rascacielos Art-Deco escalonado con aguja
        top1 = _house_box(sp, (0.10, 0.10, 0.90, 0.84), 6, p["wall"], p["band"], p["roof"], seed=seed, glass=glass)
        top2 = top1 + 2 * FLOOR_H
        sp.box(0.22, 0.22, 0.78, 0.72, top1, top2, top=flat_roof(p["roof"], seed + 1),
               left=facade(p["wall"](seed + 2), window_row([10, 26], 16, WIN_W, WIN_H, glass=glass)),
               right=facade(p["wall"](seed + 3), window_row([10, 26], 16, WIN_W, WIN_H, glass=glass)), ao=False)
        sp.pyramid(0.30, 0.30, 0.70, 0.64, top2, 18, standing_seam(p["band"], 7, seed), ov=0.02)
        sp.cylinder(0.50, 0.47, top2 + 16, 0.8, 20, (220, 216, 200), shadow=False)
    elif d_idx == 2:
        # Diseno 3: Torres gemelas sobre podio comun
        _house_box(sp, (0.10, 0.12, 0.90, 0.84), 2, p["wall"], p["band"], p["roof"], seed=seed, glass=glass)
        t_left = _house_box(sp, (0.12, 0.16, 0.46, 0.80), 8, p["wall"], p["band"], p["roof"], seed=seed + 1, glass=glass, win_xs=[0.35, 0.72])
        t_right = _house_box(sp, (0.54, 0.16, 0.88, 0.80), 7, p["wall"], p["band"], p["roof"], seed=seed + 2, glass=glass, win_xs=[0.35, 0.72])
    elif d_idx == 3:
        # Diseno 4: Torre moderna con coronacion y helipuerto
        b = (0.12, 0.12, 0.88, 0.84)
        top = _house_box(sp, b, 8, p["wall"], p["band"], p["roof"], seed=seed, glass=glass, door_x=0.50)
        sp.cylinder(0.50, 0.48, top, 18, 3, p["band"], top_color=(96, 102, 112), shadow=False)
    else:
        # Diseno 5: Rascacielos con cupula acristalada
        b = (0.12, 0.14, 0.88, 0.82)
        top = _house_box(sp, b, 7, p["wall"], p["band"], p["roof"], seed=seed, glass=glass)
        sp.cylinder(0.50, 0.48, top, 16, 14, p["band"], top_color=(168, 216, 238), shadow=False)
        sp.cone(0.50, 0.48, top + 14, 16, 14, (140, 198, 226), shadow=False)
    lamp(sp, 0.06, 0.94, 20)
    return sp


def casa_1():
    return make_casa_1(0, 0)


def casa_2():
    return make_casa_2(0, 0)


def casa_3():
    return make_casa_3(0, 0)


def casa_4():
    return make_casa_4(0, 0)


def casa_5():
    return make_casa_5(0, 0)


def all_house_variants():
    """Devuelve un diccionario {nombre_sprite: funcion_constructora} con las 53 variantes
    mas los 5 alias base casa_1..5."""
    out = {
        "casa_1": casa_1, "casa_2": casa_2, "casa_3": casa_3, "casa_4": casa_4, "casa_5": casa_5,
    }
    specs = [
        (1, 2, 2, make_casa_1),
        (2, 2, 2, make_casa_2),
        (3, 3, 3, make_casa_3),
        (4, 4, 4, make_casa_4),
        (5, 5, 4, make_casa_5),
    ]
    for lv, nd, nc, fn in specs:
        for d in range(nd):
            for c in range(nc):
                out[f"casa_{lv}_{d + 1}_{c + 1}"] = (lambda f=fn, di=d, ci=c: f(di, ci))
    return out


HOUSES = [casa_1, casa_2, casa_3, casa_4, casa_5]
