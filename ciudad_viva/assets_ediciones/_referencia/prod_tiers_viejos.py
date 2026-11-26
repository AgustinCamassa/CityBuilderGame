"""Sprites por nivel (2x2, 3x3 y 4x4) para todas las fabricas (6) y comercios (8).
Todos mantienen la escala de puerta humana (9 x 15 px base)."""
from PIL import ImageDraw
from engine import Sprite, K, EDGE, shade_color
from textures import *
from props import *

DOOR_W = 9.5
DOOR_H = 15.0


def _lot(sp, color=(174, 172, 166), seed=0, tile=12.0):
    sp.lot(paving(color, seed, tile), border=(shade_color(color, 0.78), 1.4))


def _shop_block(sp, b, wall_tex, roof_col, floors, awning, sign, seed=0, parapet=(238, 234, 224)):
    x0, y0, x1, y1 = b
    wx, wy = (x1 - x0) * EDGE, (y1 - y0) * EDGE
    h = 22.0 if floors == 1 else 36.0
    il = [
        ("door", wx * 0.25, DOOR_W, DOOR_H, {"glass": True}),
        ("win", wx * 0.56, 10.5, 13.5, 10.5, {"mullion": False}),
        ("win", wx * 0.80, 10.5, 13.5, 10.5, {"mullion": False}),
        ("awn", wx * 0.54, 18.0, wx * 0.84, 5.5, {"colors": awning, "stripes": 8}),
        ("sign", wx * 0.54, h - 2.0, wx * 0.54, 6.0, {}),
    ]
    ir = window_row([wy * 0.28, wy * 0.72], 10.5, 9.0, 10.0)
    if floors >= 2:
        il += window_row([wx * 0.24, wx * 0.54, wx * 0.80], 27.5, 11.0, 9.5)
        il.insert(0, ("band", 18.5, 20.0, parapet))
        ir += window_row([wy * 0.28, wy * 0.72], 27.5, 9.0, 9.5)
        ir.insert(0, ("band", 18.5, 20.0, parapet))
    sp.box(x0, y0, x1, y1, 0, h, top=flat_roof(roof_col, seed),
           left=facade(wall_tex(seed), il), right=facade(wall_tex(seed + 1), ir))
    sp.box(x0 - 0.02, y0 - 0.02, x1 + 0.02, y1 + 0.02, h, h + 2.5, top=flat_roof(roof_col, seed + 2),
           left=solid(parapet), right=solid(shade_color(parapet, 0.82)), ao=False, shadow=False)
    return h + 2.5


def _factory_hall(sp, b, wall_tex, roof_col, band_col, h=34.0, seed=0, gable_roof=False):
    x0, y0, x1, y1 = b
    wx, wy = (x1 - x0) * EDGE, (y1 - y0) * EDGE
    il = [
        ("band", 0, 4, shade_color(band_col, 0.72)),
        ("band", h - 4, h - 1, band_col),
        ("door", wx * 0.26, DOOR_W, DOOR_H, {"color": (72, 78, 88)}),
        ("door", wx * 0.62, 13.0, 16.0, {"color": band_col, "frame": (84, 88, 96)}),
        *window_row([wx * 0.20, wx * 0.45, wx * 0.72, wx * 0.88], h - 10.0, 10.0, 8.0),
    ]
    ir = [
        ("band", 0, 4, shade_color(band_col, 0.65)),
        ("band", h - 4, h - 1, shade_color(band_col, 0.85)),
        *window_row([wy * 0.25, wy * 0.55, wy * 0.82], h - 10.0, 10.0, 8.0),
    ]
    sp.box(x0, y0, x1, y1, 0, h, top=False if gable_roof else flat_roof(roof_col, seed),
           left=facade(wall_tex(seed), il), right=facade(wall_tex(seed + 1), ir))
    if gable_roof:
        sp.gable(x0, y0, x1, y1, h, 11.0, standing_seam(roof_col, 8, seed), wall_tex(seed + 2), ridge="x", ov=0.04)
        return h + 11.0
    return h


# ==============================================================================
# 3 NUEVAS FABRICAS (Nv.1 2x2)
# ==============================================================================
def fab_alimentos():
    sp = Sprite(2, 2, 86)
    _lot(sp, (186, 178, 158), 41)
    wall = lambda s: stucco((238, 224, 186), s)
    top = _factory_hall(sp, (0.24, 0.26, 1.38, 1.32), wall, (164, 92, 62), (222, 148, 56), 30.0, seed=1, gable_roof=True)
    sp.frustum(1.66, 0.56, 0, 12, 12, 50, (226, 222, 210), band=(34, 40, (222, 148, 56)), top_color=(196, 192, 182))
    sp.cone(1.66, 0.56, 50, 12.6, 10, (196, 106, 62))
    sp.frustum(1.66, 1.06, 0, 10, 10, 40, (226, 222, 210), band=(26, 31, (120, 74, 48)), top_color=(196, 192, 182))
    crate(sp, 0.36, 1.66, 0.14, 7, (216, 182, 112), seed=1)
    crate(sp, 0.60, 1.70, 0.14, 7, (132, 82, 52), seed=2)
    car(sp, 1.24, 1.68, "x", (236, 176, 68), roof=(248, 244, 232), length=0.44, width=0.20)
    return sp


def fab_tecnologia():
    sp = Sprite(2, 2, 88)
    _lot(sp, (158, 168, 180), 42)
    wall = lambda s: concrete((208, 218, 228), s, 12)
    top = _factory_hall(sp, (0.24, 0.26, 1.68, 1.36), wall, (64, 92, 128), (64, 178, 224), 34.0, seed=3)
    solar_panel(sp, 0.40, 0.42, 1.48, 1.08, z=top + 1.0, tilt=4.0)
    stack_pipe(sp, 1.74, 0.44, 0, 56, 3.0, (176, 186, 198), (64, 178, 224), (72, 188, 134), smoking=False)
    crate(sp, 0.42, 1.68, 0.15, 8, (64, 178, 224), seed=4)
    crate(sp, 0.72, 1.72, 0.15, 8, (72, 188, 134), seed=5)
    car(sp, 1.32, 1.68, "x", (72, 146, 214), roof=(236, 242, 248), length=0.44, width=0.20)
    return sp


def fab_arte():
    sp = Sprite(2, 2, 84)
    _lot(sp, (186, 176, 168), 43)
    wall = lambda s: brick((208, 132, 102), (238, 228, 214), 12, 5.5, s)
    top = _factory_hall(sp, (0.24, 0.28, 1.56, 1.34), wall, (132, 76, 86), (218, 98, 146), 32.0, seed=5, gable_roof=True)
    # Horno de ceramica y botes de pigmento
    sp.cylinder(1.68, 0.62, 0, 12, 34, (196, 102, 74), band=(20, 26, (236, 188, 72)), top_color=(150, 72, 52))
    smoke(sp, 1.68, 0.62, 38)
    for i, col in enumerate(((226, 76, 118), (242, 196, 60), (74, 152, 224))):
        barrel(sp, 0.36 + i * 0.24, 1.68, col, 8, 3.0)
    tree(sp, 1.80, 1.62, 0.80, 7)
    return sp


# ==============================================================================
# 4 NUEVOS COMERCIOS (Nv.1 2x2)
# ==============================================================================
def tienda_panaderia():
    sp = Sprite(2, 2, 66)
    _lot(sp, (198, 188, 170), 44)
    b = (0.24, 0.24, 1.66, 1.28)
    _shop_block(sp, b, lambda s: stucco((242, 216, 172), s), (176, 98, 56), 1,
                ((226, 132, 62), (252, 246, 232)), "panaderia", seed=10)
    sp.gable(*b, 24.5, 10, clay_tile((176, 98, 56), 7, 5, 4), stucco((242, 216, 172), 11), ridge="x", ov=0.04)
    bench(sp, 0.50, 1.62, "x")
    bench(sp, 1.10, 1.62, "x")
    tree(sp, 1.76, 1.64, 0.80, 3)
    return sp


def tienda_comida():
    sp = Sprite(2, 2, 72)
    _lot(sp, (186, 182, 178), 45)
    _shop_block(sp, (0.24, 0.24, 1.64, 1.28), lambda s: brick((196, 86, 72), (238, 228, 216), 11, 5.2, s),
                (118, 48, 44), 2, ((214, 58, 54), (250, 244, 232)), "gourmet", seed=12)
    # Terraza exterior con sombrillas
    for cx in (0.56, 1.20):
        sp.cylinder(cx, 1.66, 0, 1.2, 14, (110, 96, 84), shadow=False)
        sp.cone(cx, 1.66, 14, 12, 7, (230, 84, 68), shadow=True)
    lamp(sp, 0.20, 1.82, 19)
    return sp


def tienda_tecnologia():
    sp = Sprite(2, 2, 74)
    _lot(sp, (176, 186, 196), 46)
    _shop_block(sp, (0.22, 0.22, 1.68, 1.30), lambda s: concrete((220, 232, 244), s, 10),
                (62, 108, 166), 2, ((58, 144, 224), (242, 248, 254)), "tech", seed=14, parapet=(196, 218, 240))
    solar_panel(sp, 0.44, 0.40, 1.44, 1.00, z=39.0, tilt=4.0)
    car(sp, 0.80, 1.68, "x", (64, 152, 232), roof=(236, 244, 252), length=0.42, width=0.19)
    lamp(sp, 1.76, 1.76, 20)
    return sp


def tienda_arte():
    sp = Sprite(2, 2, 74)
    _lot(sp, (194, 186, 192), 47)
    _shop_block(sp, (0.24, 0.24, 1.66, 1.30), lambda s: stucco((238, 226, 234), s),
                (156, 76, 118), 2, ((212, 86, 146), (250, 244, 248)), "arte", seed=16)
    # Escultura decorativa en la entrada
    sp.box(0.46, 1.56, 0.72, 1.76, 0, 7, top=(214, 208, 200), left=(196, 190, 182), right=(164, 158, 150))
    sp.blob(0.59, 1.66, 12, 7.0, (226, 112, 152), 1.0, 2, shadow=False)
    tree(sp, 1.72, 1.62, 0.82, 8)
    return sp


# ==============================================================================
# VARIANTES NIVEL 2 (3x3) Y NIVEL 3 (4x4) PARA LAS 6 FABRICAS Y LOS 8 COMERCIOS
# ==============================================================================
FACTORY_CFG = {
    "fab_metal": {"lot": (150, 152, 158), "wall": lambda s: corrugated((146, 156, 170), 4.0, s), "roof": (100, 108, 120), "band": (226, 126, 36), "gable": False, "smoke": True},
    "fab_minerales": {"lot": (176, 162, 148), "wall": lambda s: concrete((178, 134, 116), s, 11), "roof": (132, 100, 90), "band": (170, 70, 60), "gable": True, "smoke": True},
    "fab_agro": {"lot": (140, 168, 86), "wall": lambda s: siding((196, 78, 62), 4.6, s), "roof": (92, 82, 80), "band": (110, 150, 80), "gable": True, "smoke": False},
    "fab_alimentos": {"lot": (186, 178, 158), "wall": lambda s: stucco((238, 224, 186), s), "roof": (164, 92, 62), "band": (222, 148, 56), "gable": True, "smoke": False},
    "fab_tecnologia": {"lot": (158, 168, 180), "wall": lambda s: concrete((208, 218, 228), s, 12), "roof": (64, 92, 128), "band": (64, 178, 224), "gable": False, "smoke": False},
    "fab_arte": {"lot": (186, 176, 168), "wall": lambda s: brick((208, 132, 102), (238, 228, 214), 12, 5.5, s), "roof": (132, 76, 86), "band": (218, 98, 146), "gable": True, "smoke": True},
}

SHOP_CFG = {
    "tienda_ferreteria": {"lot": (184, 178, 164), "wall": lambda s: brick((196, 140, 96), (232, 220, 200), 11, 5.0, s), "roof": (88, 92, 102), "awn": ((224, 120, 40), (250, 244, 232))},
    "tienda_materiales": {"lot": (170, 164, 150), "wall": lambda s: concrete((206, 150, 120), s, 12), "roof": (96, 100, 108), "awn": ((70, 110, 170), (250, 244, 232))},
    "tienda_jardin": {"lot": (110, 172, 80), "wall": lambda s: siding((150, 190, 120), 4.6, s), "roof": (86, 120, 70), "awn": ((70, 150, 84), (250, 244, 232))},
    "tienda_muebles": {"lot": (190, 184, 196), "wall": lambda s: stucco((226, 214, 238), s), "roof": (120, 104, 138), "awn": ((140, 90, 176), (250, 244, 232))},
    "tienda_panaderia": {"lot": (198, 188, 170), "wall": lambda s: stucco((242, 216, 172), s), "roof": (176, 98, 56), "awn": ((226, 132, 62), (252, 246, 232))},
    "tienda_comida": {"lot": (186, 182, 178), "wall": lambda s: brick((196, 86, 72), (238, 228, 216), 11, 5.2, s), "roof": (118, 48, 44), "awn": ((214, 58, 54), (250, 244, 232))},
    "tienda_tecnologia": {"lot": (176, 186, 196), "wall": lambda s: concrete((220, 232, 244), s, 10), "roof": (62, 108, 166), "awn": ((58, 144, 224), (242, 248, 254))},
    "tienda_arte": {"lot": (194, 186, 192), "wall": lambda s: stucco((238, 226, 234), s), "roof": (156, 76, 118), "awn": ((212, 86, 146), (250, 244, 248))},
}


def make_factory_tier(fid, lv):
    cfg = FACTORY_CFG[fid]
    n = 3 if lv == 2 else 4
    sp = Sprite(n, n, 112 if lv == 2 else 128)
    seed = sum(ord(ch) for ch in fid) + lv * 13
    if fid == "fab_agro":
        sp.lot(grass_top(cfg["lot"], seed), border=((108, 138, 66), 1.4))
        sp.path(0.15, n - 0.55, n - 0.15, n - 0.20, paving((200, 180, 140), seed, 6))
    else:
        _lot(sp, cfg["lot"], seed, 14.0)
        sp.path(0.20, n - 0.55, n - 0.20, n, solid((96, 98, 106), 0.04, seed))

    if lv == 2:
        # 3x3: Nave principal + ala lateral de almacenamiento + 2 silos/chimeneas + zona de carga
        _factory_hall(sp, (0.24, 0.24, 1.88, 1.62), cfg["wall"], cfg["roof"], cfg["band"], 38.0, seed, cfg["gable"])
        _factory_hall(sp, (1.84, 0.42, 2.72, 1.62), cfg["wall"], cfg["roof"], cfg["band"], 27.0, seed + 3, False)
        sp.frustum(2.44, 2.02, 0, 11, 11, 56, (210, 214, 220), band=(36, 42, cfg["band"]), top_color=(176, 180, 188))
        if cfg["smoke"]:
            stack_pipe(sp, 1.96, 2.06, 0, 88, 4.0, (156, 160, 170), (50, 52, 58), cfg["band"])
        else:
            solar_panel(sp, 0.44, 0.44, 1.64, 1.24, z=39.0 if not cfg["gable"] else 28.0, tilt=4.0)
        for i in range(3):
            crate(sp, 0.40 + i * 0.28, 2.46, 0.16, 9, cfg["band"] if i % 2 == 0 else cfg["roof"], seed=i + 1)
        car(sp, 1.46, 2.58, "x", cfg["band"], roof=(242, 242, 246), length=0.52, width=0.22)
    else:
        # 4x4: Complejo industrial con doble nave conectada, puente de tuberias, 3 silos y patio logistico
        _factory_hall(sp, (0.28, 0.28, 2.26, 1.94), cfg["wall"], cfg["roof"], cfg["band"], 44.0, seed, cfg["gable"])
        _factory_hall(sp, (2.22, 0.44, 3.64, 2.16), cfg["wall"], cfg["roof"], cfg["band"], 34.0, seed + 4, False)
        _factory_hall(sp, (0.34, 2.12, 1.62, 3.16), cfg["wall"], cfg["roof"], cfg["band"], 26.0, seed + 8, False)
        for sx in (2.46, 2.98, 3.50):
            sp.frustum(sx, 2.66, 0, 11, 11, 64, (214, 218, 224), band=(42, 48, cfg["band"]), top_color=(180, 184, 192))
        if cfg["smoke"]:
            stack_pipe(sp, 3.42, 0.68, 0, 98, 4.4, (156, 160, 170), (50, 52, 58), cfg["band"])
            stack_pipe(sp, 3.66, 1.04, 0, 86, 3.8, (156, 160, 170), (50, 52, 58), cfg["band"])
        else:
            solar_panel(sp, 2.42, 0.64, 3.44, 1.88, z=35.0, tilt=4.0)
        for i in range(4):
            crate(sp, 1.88 + i * 0.28, 3.42, 0.17, 9, cfg["band"] if i % 2 == 0 else (66, 128, 196), seed=i + 2)
        car(sp, 0.78, 3.58, "x", cfg["band"], roof=(244, 244, 248), length=0.58, width=0.22)
        car(sp, 3.18, 3.58, "x", (236, 238, 242), roof=cfg["band"], length=0.58, width=0.22)
        tree(sp, 3.74, 3.24, 0.90, seed)
    return sp


def make_shop_tier(sid, lv):
    cfg = SHOP_CFG[sid]
    n = 3 if lv == 2 else 4
    sp = Sprite(n, n, 82 if lv == 2 else 104)
    seed = sum(ord(ch) for ch in sid) + lv * 17
    if sid == "tienda_jardin":
        sp.lot(grass_top((110, 172, 80), seed), border=((84, 140, 62), 1.4))
        sp.path(0.20, n - 0.72, n - 0.20, n - 0.25, paving((214, 204, 184), seed, 6.0))
    else:
        _lot(sp, cfg["lot"], seed, 12.0)
        sp.path(0.25, n - 0.68, n - 0.25, n, paving((216, 210, 198), seed, 6.0))

    if lv == 2:
        # 3x3: Tienda principal de 2 plantas + ala acristalada / terraza de exposicion + arboles
        _shop_block(sp, (0.26, 0.26, 2.04, 1.68), cfg["wall"], cfg["roof"], 2, cfg["awn"], sid, seed=seed)
        _shop_block(sp, (2.00, 0.46, 2.74, 1.76), cfg["wall"], cfg["roof"], 1, cfg["awn"], sid, seed=seed + 3)
        crate(sp, 0.48, 2.18, 0.14, 7, cfg["awn"][0], seed=1)
        crate(sp, 0.80, 2.24, 0.14, 7, cfg["roof"], seed=2)
        car(sp, 1.64, 2.48, "x", cfg["awn"][0], roof=(246, 246, 248), length=0.46, width=0.20)
        tree(sp, 2.54, 2.44, 0.85, seed + 1)
        lamp(sp, 0.22, 2.74, 20)
    else:
        # 4x4: Gran centro comercial / Flagship store en U con atrio central y aparcamiento
        _shop_block(sp, (0.36, 0.24, 3.64, 1.88), cfg["wall"], cfg["roof"], 2, cfg["awn"], sid, seed=seed)
        _shop_block(sp, (0.30, 1.84, 1.56, 2.94), cfg["wall"], cfg["roof"], 1, cfg["awn"], sid, seed=seed + 2)
        _shop_block(sp, (2.44, 1.84, 3.70, 2.94), cfg["wall"], cfg["roof"], 1, cfg["awn"], sid, seed=seed + 4)
        # Marquesina acristalada del atrio central
        sp.box(1.56, 1.88, 2.44, 2.68, 16, 20, top=solid((168, 216, 238)), left=solid(cfg["awn"][0]), right=solid(shade_color(cfg["awn"][0], 0.8)), ao=False)
        car(sp, 0.88, 3.44, "x", cfg["awn"][0], roof=(244, 244, 248), length=0.50, width=0.21)
        car(sp, 2.00, 3.44, "x", (236, 238, 242), roof=cfg["roof"], length=0.50, width=0.21)
        car(sp, 3.12, 3.44, "x", cfg["roof"], roof=(244, 244, 248), length=0.50, width=0.21)
        tree(sp, 0.22, 3.48, 0.90, seed + 5)
        tree(sp, 3.78, 3.48, 0.90, seed + 6)
        lamp(sp, 1.48, 3.68, 20)
        lamp(sp, 2.52, 3.68, 20)
    return sp


def all_prod_sprites():
    out = {
        "fab_alimentos": fab_alimentos,
        "fab_tecnologia": fab_tecnologia,
        "fab_arte": fab_arte,
        "tienda_panaderia": tienda_panaderia,
        "tienda_comida": tienda_comida,
        "tienda_tecnologia": tienda_tecnologia,
        "tienda_arte": tienda_arte,
    }
    for fid in FACTORY_CFG:
        for lv in (2, 3):
            out[f"{fid}_{lv}"] = (lambda f=fid, l=lv: make_factory_tier(f, l))
    for sid in SHOP_CFG:
        for lv in (2, 3):
            out[f"{sid}_{lv}"] = (lambda s=sid, l=lv: make_shop_tier(s, l))
    return out
