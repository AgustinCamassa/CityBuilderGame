"""Sprites definitivos por nivel (2x2, 3x3 y 4x4) para las 6 fabricas y 8 comercios.
Combina la seleccion aprobada de ambas ediciones (0 faltantes, 0 duplicados):
  - Edicion clasica (v1): fab_tecnologia, fab_arte, tienda_comida (Lv 1-3)
  - Edicion tematica (v2): fab_metal, fab_minerales, fab_agro, fab_alimentos,
    tienda_ferreteria, tienda_materiales, tienda_jardin, tienda_muebles,
    tienda_panaderia, tienda_tecnologia, tienda_arte (Lv 1-3)
"""
from PIL import ImageDraw
from engine import Sprite, K, EDGE, shade_color
from textures import *
from props import *

DOOR_W = 9.5
DOOR_H = 15.0


def _lot(sp, color=(174, 172, 166), seed=0, tile=12.0):
    sp.lot(paving(color, seed, tile), border=(shade_color(color, 0.78), 1.4))


def _mullions(im, w, h, cols=6):
    d = ImageDraw.Draw(im)
    for i in range(1, cols):
        x = int(w * i / cols)
        d.line([x, 0, x, h], fill=(246, 250, 252, 255), width=max(2, int(0.8 * K)))
    for y in (int(h * 0.35), int(h * 0.68)):
        d.line([0, y, w, y], fill=(246, 250, 252, 255), width=max(2, int(0.8 * K)))
    d.rectangle([0, 0, w - 1, h - 1], outline=(246, 250, 252, 255), width=max(2, int(1.0 * K)))


def _glass_box(sp, b, z0, z1, tint=(152, 208, 232), frame=(238, 244, 248), cols=6, gable_rise=0.0):
    x0, y0, x1, y1 = b
    gl = lambda s: facade(solid(tint, 0.03, s), [("fn", lambda im, w, h: _mullions(im, w, h, cols))])
    top_t = solid(shade_color(tint, 1.06), 0.03) if gable_rise <= 0 else False
    sp.box(x0, y0, x1, y1, z0, z1, top=top_t, left=gl(1), right=gl(2), ao=(z0 <= 0.01))
    if gable_rise > 0:
        sp.gable(x0, y0, x1, y1, z1, gable_rise, solid(shade_color(tint, 1.08), 0.03), gl(3), ridge="x", ov=0.02,
                 shades={"py": (1.02, 1.02, 1.04), "px": (0.80, 0.84, 0.94)})


def _shop_box(sp, b, wall_tex, roof_col, floors, awning, sign, seed=0, parapet=(238, 234, 224), door_x=0.25, gable_rise=0.0):
    x0, y0, x1, y1 = b
    wx, wy = (x1 - x0) * EDGE, (y1 - y0) * EDGE
    h = 22.0 if floors == 1 else 36.0
    il = [
        ("door", wx * door_x, DOOR_W, DOOR_H, {"glass": True}),
        ("win", wx * 0.58, 10.5, 13.5, 10.5, {"mullion": False}),
        ("win", wx * 0.82, 10.5, 13.5, 10.5, {"mullion": False}),
        ("awn", wx * 0.56, 18.0, wx * 0.82, 5.5, {"colors": awning, "stripes": 8}),
        ("sign", wx * 0.54, h - 2.0, wx * 0.52, 6.0, {}),
    ]
    ir = window_row([wy * 0.28, wy * 0.72], 10.5, 9.0, 10.0)
    if floors >= 2:
        il += window_row([wx * 0.24, wx * 0.54, wx * 0.80], 27.5, 11.0, 9.5)
        il.insert(0, ("band", 18.5, 20.0, parapet))
        ir += window_row([wy * 0.28, wy * 0.72], 27.5, 9.0, 9.5)
        ir.insert(0, ("band", 18.5, 20.0, parapet))
    sp.box(x0, y0, x1, y1, 0, h, top=False if gable_rise > 0 else flat_roof(roof_col, seed),
           left=facade(wall_tex(seed), il), right=facade(wall_tex(seed + 1), ir))
    if gable_rise > 0:
        sp.gable(x0, y0, x1, y1, h, gable_rise, clay_tile(roof_col, 7, 5, seed), wall_tex(seed + 2), ridge="x", ov=0.04)
        return h + gable_rise
    sp.box(x0 - 0.02, y0 - 0.02, x1 + 0.02, y1 + 0.02, h, h + 2.5, top=flat_roof(roof_col, seed + 2),
           left=solid(parapet), right=solid(shade_color(parapet, 0.82)), ao=False, shadow=False)
    return h + 2.5


def _factory_hall(sp, b, wall_tex, roof_col, band_col, h=32.0, seed=0, gable_roof=False):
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


def _umbrella(sp, x, y, col=(230, 84, 68)):
    sp.cylinder(x, y, 0, 1.1, 13, (110, 96, 84), shadow=False)
    sp.cone(x, y, 13, 12, 6.5, col, shadow=True)


# ==============================================================================
# CONSERVADAS DE LA EDICION CLASICA (v1): fab_tecnologia, fab_arte, tienda_comida
# ==============================================================================
V1_FACTORY_CFG = {
    "fab_tecnologia": {"lot": (158, 168, 180), "wall": lambda s: concrete((208, 218, 228), s, 12), "roof": (64, 92, 128), "band": (64, 178, 224), "gable": False, "smoke": False},
    "fab_arte": {"lot": (186, 176, 168), "wall": lambda s: brick((208, 132, 102), (238, 228, 214), 12, 5.5, s), "roof": (132, 76, 86), "band": (218, 98, 146), "gable": True, "smoke": True},
}

V1_SHOP_CFG = {
    "tienda_comida": {"lot": (186, 182, 178), "wall": lambda s: brick((196, 86, 72), (238, 228, 216), 11, 5.2, s), "roof": (118, 48, 44), "awn": ((214, 58, 54), (250, 244, 232))},
}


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
    _factory_hall(sp, (0.24, 0.28, 1.56, 1.34), wall, (132, 76, 86), (218, 98, 146), 32.0, seed=5, gable_roof=True)
    sp.cylinder(1.68, 0.62, 0, 12, 34, (196, 102, 74), band=(20, 26, (236, 188, 72)), top_color=(150, 72, 52))
    smoke(sp, 1.68, 0.62, 38)
    for i, col in enumerate(((226, 76, 118), (242, 196, 60), (74, 152, 224))):
        barrel(sp, 0.36 + i * 0.24, 1.68, col, 8, 3.0)
    tree(sp, 1.80, 1.62, 0.80, 7)
    return sp


def tienda_comida():
    sp = Sprite(2, 2, 72)
    _lot(sp, (186, 182, 178), 45)
    _shop_box(sp, (0.24, 0.24, 1.64, 1.28), lambda s: brick((196, 86, 72), (238, 228, 216), 11, 5.2, s),
              (118, 48, 44), 2, ((214, 58, 54), (250, 244, 232)), "gourmet", seed=12)
    for cx in (0.56, 1.20):
        sp.cylinder(cx, 1.66, 0, 1.2, 14, (110, 96, 84), shadow=False)
        sp.cone(cx, 1.66, 14, 12, 7, (230, 84, 68), shadow=True)
    lamp(sp, 0.20, 1.82, 19)
    return sp


def _v1_make_factory_tier(fid, lv):
    cfg = V1_FACTORY_CFG[fid]
    n = 3 if lv == 2 else 4
    sp = Sprite(n, n, 112 if lv == 2 else 128)
    seed = sum(ord(ch) for ch in fid) + lv * 13
    _lot(sp, cfg["lot"], seed, 14.0)
    sp.path(0.20, n - 0.55, n - 0.20, n, solid((96, 98, 106), 0.04, seed))
    if lv == 2:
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


def _v1_make_shop_tier(sid, lv):
    cfg = V1_SHOP_CFG[sid]
    n = 3 if lv == 2 else 4
    sp = Sprite(n, n, 82 if lv == 2 else 104)
    seed = sum(ord(ch) for ch in sid) + lv * 17
    _lot(sp, cfg["lot"], seed, 12.0)
    sp.path(0.25, n - 0.68, n - 0.25, n, paving((216, 210, 198), seed, 6.0))
    if lv == 2:
        _shop_box(sp, (0.26, 0.26, 2.04, 1.68), cfg["wall"], cfg["roof"], 2, cfg["awn"], sid, seed=seed)
        _shop_box(sp, (2.00, 0.46, 2.74, 1.76), cfg["wall"], cfg["roof"], 1, cfg["awn"], sid, seed=seed + 3)
        crate(sp, 0.48, 2.18, 0.14, 7, cfg["awn"][0], seed=1)
        crate(sp, 0.80, 2.24, 0.14, 7, cfg["roof"], seed=2)
        car(sp, 1.64, 2.48, "x", cfg["awn"][0], roof=(246, 246, 248), length=0.46, width=0.20)
        tree(sp, 2.54, 2.44, 0.85, seed + 1)
        lamp(sp, 0.22, 2.74, 20)
    else:
        _shop_box(sp, (0.36, 0.24, 3.64, 1.88), cfg["wall"], cfg["roof"], 2, cfg["awn"], sid, seed=seed)
        _shop_box(sp, (0.30, 1.84, 1.56, 2.94), cfg["wall"], cfg["roof"], 1, cfg["awn"], sid, seed=seed + 2)
        _shop_box(sp, (2.44, 1.84, 3.70, 2.94), cfg["wall"], cfg["roof"], 1, cfg["awn"], sid, seed=seed + 4)
        sp.box(1.56, 1.88, 2.44, 2.68, 16, 20, top=solid((168, 216, 238)), left=solid(cfg["awn"][0]), right=solid(shade_color(cfg["awn"][0], 0.8)), ao=False)
        car(sp, 0.88, 3.44, "x", cfg["awn"][0], roof=(244, 244, 248), length=0.50, width=0.21)
        car(sp, 2.00, 3.44, "x", (236, 238, 242), roof=cfg["roof"], length=0.50, width=0.21)
        car(sp, 3.12, 3.44, "x", cfg["roof"], roof=(244, 244, 248), length=0.50, width=0.21)
        tree(sp, 0.22, 3.48, 0.90, seed + 5)
        tree(sp, 3.78, 3.48, 0.90, seed + 6)
        lamp(sp, 1.48, 3.68, 20)
        lamp(sp, 2.52, 3.68, 20)
    return sp


# ==============================================================================
# CONSERVADAS DE LA EDICION TEMATICA (v2): 4 fabricas + 7 comercios (Lv 1-3)
# ==============================================================================
def make_fab_metal(lv):
    n = lv + 1
    sp = Sprite(n, n, 94 + lv * 14)
    _lot(sp, (148, 152, 160), 10 + lv, 14.0)
    sp.path(0.25, n - 0.55, n - 0.15, n, solid((94, 98, 106), 0.04, 5))
    steel = lambda s: corrugated((146, 156, 170), 4.0, s)
    b = (0.24, 0.28, 1.48, 1.38) if lv == 1 else ((0.24, 0.24, 1.90, 1.66) if lv == 2 else (0.26, 0.26, 2.34, 2.00))
    top = _factory_hall(sp, b, steel, (98, 106, 118), (226, 126, 36), 34.0 + lv * 2, seed=1 + lv)
    ribs = 3 if lv == 1 else (4 if lv == 2 else 5)
    step = (b[2] - b[0] - 0.20) / ribs
    for i in range(ribs):
        a = b[0] + 0.10 + i * step
        sp.box(a, b[1] + 0.10, a + step * 0.72, b[3] - 0.10, top, top + 7, top=solid((176, 184, 196)),
               left=solid((132, 142, 156)), right=solid((170, 214, 236), 0.03), ao=False, shadow=False)
    if lv == 1:
        stack_pipe(sp, 1.66, 0.52, 0, 82, 4.0, (150, 154, 164), (50, 52, 58), (226, 126, 36))
        sp.frustum(1.70, 1.05, 0, 7, 7, 44, (176, 182, 192), band=(30, 34, (226, 126, 36)), top_color=(150, 154, 164))
    elif lv == 2:
        _factory_hall(sp, (1.88, 0.44, 2.74, 1.64), steel, (98, 106, 118), (226, 126, 36), 26.0, seed=4)
        stack_pipe(sp, 2.52, 2.02, 0, 90, 4.2, (150, 154, 164), (50, 52, 58), (226, 126, 36))
        stack_pipe(sp, 2.18, 2.12, 0, 76, 3.6, (150, 154, 164), (50, 52, 58), (226, 126, 36))
        sp.box(0.42, 2.20, 1.18, 2.42, 0, 6, top=(168, 176, 188), left=(146, 154, 168), right=(114, 122, 136))
    else:
        _factory_hall(sp, (2.32, 0.42, 3.68, 2.08), steel, (98, 106, 118), (226, 126, 36), 34.0, seed=7)
        for sx in (2.68, 3.08, 3.48):
            stack_pipe(sp, sx, 2.46, 0, 98, 4.2, (150, 154, 164), (50, 52, 58), (226, 126, 36))
        sp.box(0.42, 2.28, 1.88, 2.38, 26, 30, top=(232, 180, 44), left=(212, 162, 36), right=(174, 132, 28), ao=False)
        for px in (0.46, 1.82):
            sp.box(px, 2.28, px + 0.08, 2.38, 0, 26, top=(212, 162, 36), left=(200, 150, 32), right=(164, 122, 24))
    for i in range(lv + 1):
        crate(sp, 0.36 + i * 0.28, n - 0.34, 0.15, 8, (226, 126, 36) if i % 2 == 0 else (60, 120, 190), seed=i + 1)
    car(sp, n - 0.72, n - 0.30, "x", (226, 126, 36), roof=(242, 244, 248), length=0.46, width=0.20)
    return sp


def make_fab_minerales(lv):
    n = lv + 1
    sp = Sprite(n, n, 92 + lv * 12)
    _lot(sp, (176, 160, 144), 20 + lv, 14.0)
    sp.path(0.24, n - 0.56, n - 0.20, n, solid((116, 108, 100), 0.04, 7))
    wall = lambda s: concrete((178, 134, 116), s, 11)

    b = (0.26, 0.24, 1.24, 1.18) if lv == 1 else ((0.24, 0.24, 1.76, 1.46) if lv == 2 else (0.26, 0.24, 2.08, 1.68))
    _factory_hall(sp, b, wall, (132, 100, 90), (170, 70, 60), 32.0, seed=2 + lv, gable_roof=True)
    if lv < 3:
        stack_pipe(sp, 0.52, 0.42, 42, 24, 2.6, (150, 140, 134), (50, 50, 54), (170, 70, 60))

    # Silo principal y tolva trituradora apoyada en el suelo (sin baldas flotantes)
    sx = b[2] + 0.30
    sp.frustum(sx, 0.58, 0, 12, 12, 52 + lv * 6, (206, 196, 184), band=(34, 40, (170, 70, 60)), top_color=(176, 168, 156))
    sp.cone(sx, 0.58, 52 + lv * 6, 12.6, 11, (150, 144, 136))
    sp.box(b[2] + 0.02, 0.78, sx + 0.14, 1.08, 0, 15, top=(124, 128, 134), left=(92, 96, 104), right=(70, 74, 82))

    if lv == 1:
        sp.cylinder(sx, 1.32, 0, 10.5, 22, (196, 212, 202), band=(8, 15, (86, 178, 88)), top_color=(168, 186, 176))
    elif lv == 2:
        for k in range(2):
            sp.cylinder(sx + 0.36, 1.24 + k * 0.56, 0, 10.5, 22, (196, 212, 202), band=(8, 15, (86, 178, 88)), top_color=(168, 186, 176))
        sp.cone(1.36, n - 0.44, 0, 13, 11, (112, 106, 102))
    else:
        # Nv.3 (4x4): segundo silo, chimenea alta, nave lateral de refinado, nave izquierda y tanques quimicos
        sp.frustum(2.90, 0.58, 0, 11, 11, 62, (206, 196, 184), band=(38, 44, (170, 70, 60)), top_color=(176, 168, 156))
        sp.cone(2.90, 0.58, 62, 11.6, 10, (150, 144, 136))
        stack_pipe(sp, 3.48, 0.64, 0, 90, 3.8, (154, 144, 138), (50, 50, 54), (170, 70, 60))
        # Nave secundaria izquierda (clasificacion de mineral)
        _factory_hall(sp, (0.28, 1.94, 1.56, 2.98), wall, (132, 100, 90), (170, 70, 60), 26.0, seed=6)
        # Bateria de 3 tanques quimicos en el centro-derecha
        for k in range(3):
            sp.cylinder(1.94 + k * 0.42, 1.90, 0, 10.5, 24, (196, 212, 202), band=(9, 16, (86, 178, 88)), top_color=(168, 186, 176))
        # Nave delantera derecha de procesos quimicos
        _factory_hall(sp, (2.18, 2.28, 3.66, 3.34), wall, (132, 100, 90), (86, 178, 88), 28.0, seed=9)
        sp.cone(1.42, 3.46, 0, 14, 12, (112, 106, 102))
        crate(sp, 1.88, 3.48, 0.14, 7, (170, 70, 60), seed=3)
        crate(sp, 2.16, 3.52, 0.14, 7, (86, 178, 88), seed=4)
        car(sp, 3.04, 3.60, "x", (184, 92, 62), roof=(238, 234, 224), length=0.48, width=0.20)

    sp.cone(0.52, n - 0.42, 0, 16 + lv * 2, 14 + lv * 2, (176, 96, 78))
    sp.cone(0.94, n - 0.36, 0, 12 + lv * 2, 10 + lv * 2, (196, 124, 86))
    return sp


def make_fab_agro(lv):
    n = lv + 1
    sp = Sprite(n, n, 92 + lv * 10)
    sp.lot(grass_top((142, 174, 84), 30 + lv), border=((108, 138, 66), 1.4))
    sp.path(0.05, n - 0.52, n - 0.05, n - 0.28, paving((200, 180, 140), 4, 6))
    wall = lambda s: siding((196, 78, 62), 4.6, s)

    def barn_door(im, w, h):
        d = ImageDraw.Draw(im)
        x0, x1, y0 = int(w * 0.30), int(w * 0.70), int(h - 17 * K)
        d.rectangle([x0 - 3, y0 - 3, x1 + 3, h], fill=(246, 240, 226, 255))
        d.rectangle([x0, y0, x1, h], fill=(150, 56, 46, 255))
        d.line([x0, y0, x1, h], fill=(246, 240, 226, 255), width=max(2, int(0.9 * K)))
        d.line([x1, y0, x0, h], fill=(246, 240, 226, 255), width=max(2, int(0.9 * K)))

    b = (0.24, 0.24, 1.18, 1.22) if lv == 1 else ((0.24, 0.24, 1.42, 1.32) if lv == 2 else (0.24, 0.24, 1.62, 1.42))
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    sp.box(*b, 0, 28, top=False,
           left=facade(wall(1), [("fn", barn_door), ("win", wx * 0.50, 22, 8, 7, {})]),
           right=facade(wall(2), window_row([wy * 0.3, wy * 0.7], 18, 8, 8.5)))
    sp.gable(*b, 28, 16, shingle((92, 82, 80), 8, 5.0, 3), wall(4), ridge="y", ov=0.05)
    for k in range(lv + 1):
        sx = b[2] + 0.28 + (k % 2) * 0.36
        sy = 0.54 + (k // 2) * 0.44
        sp.frustum(sx, sy, 0, 10, 10, 56 + (k % 2) * 12, (200, 208, 210), band=(40, 46, (108, 152, 80)), top_color=(172, 180, 182))
        sp.cone(sx, sy, 56 + (k % 2) * 12, 10.6, 10, (144, 154, 158))
    plot_b = (1.42, 1.36, 1.90, 1.72) if lv == 1 else ((1.64, 1.46, 2.78, 2.38) if lv == 2 else (2.28, 1.72, 3.74, 3.24))
    sp.box(*plot_b, 0, 2.5, top=solid((120, 84, 56), 0.08, 5), left=(110, 76, 50), right=(90, 62, 40), ao=False, shadow=False)
    nx = int((plot_b[2] - plot_b[0]) / 0.22)
    ny = int((plot_b[3] - plot_b[1]) / 0.22)
    for ix in range(nx):
        for iy in range(ny):
            bush(sp, plot_b[0] + 0.12 + ix * 0.22, plot_b[1] + 0.12 + iy * 0.22, 3.4, (96, 168, 72), ix * 3 + iy, shadow=False)
    if lv == 2:
        _factory_hall(sp, (0.28, 1.68, 1.42, 2.44), lambda s: siding((84, 128, 186), 4.6, s), (68, 86, 114), (236, 212, 92), 26.0, seed=7, gable_roof=True)
    elif lv == 3:
        sp.path(0.24, 1.48, 1.62, 1.82, paving((200, 180, 140), 9, 6))
        _factory_hall(sp, (0.28, 1.84, 1.46, 2.74), lambda s: siding((84, 128, 186), 4.6, s), (68, 86, 114), (236, 212, 92), 26.0, seed=7, gable_roof=True)
        _glass_box(sp, (1.84, 0.34, 3.58, 1.44), 0, 18, tint=(182, 224, 214), cols=7, gable_rise=9.0)
    for k in range(2):
        sp.cylinder(0.42 + k * 0.24, n - 0.36, 0, 6.0, 8, (226, 200, 100), band=(3, 4.5, (196, 168, 80)))
    car(sp, 1.10, n - 0.36, "x", (84, 160, 74), roof=(84, 160, 74), length=0.36, width=0.20)
    return sp


def make_fab_alimentos(lv):
    n = lv + 1
    sp = Sprite(n, n, 94 + lv * 12)
    _lot(sp, (194, 184, 164), 40 + lv, 12.0)
    wall = lambda s: stucco((244, 234, 212), s)
    if lv == 3:
        sp.path(0.24, 1.50, 3.74, 3.74, paving((180, 170, 148), 44, 9.0))
    mx, my = (0.58, 0.62) if lv == 1 else (0.72, 0.72)
    mh = 46 if lv == 1 else (58 if lv == 2 else 70)
    sp.cylinder(mx, my, 0, 16 + lv * 2, mh, (244, 236, 218), band=(mh - 8, mh - 2, (206, 112, 62)), top_color=(226, 218, 200))
    sp.cone(mx, my, mh, 18 + lv * 2, 16, (186, 86, 54))
    b = (0.94, 0.34, 1.76, 1.32) if lv == 1 else ((1.22, 0.32, 2.66, 1.62) if lv == 2 else (1.40, 0.32, 3.58, 1.88))
    _factory_hall(sp, b, wall, (176, 94, 58), (124, 72, 46), 28.0 + lv * 2, seed=5, gable_roof=True)
    if lv == 3:
        # Nave secundaria bien asentada en suelo y dibujada ANTES que los silos frontales (orden pintor correcto)
        _factory_hall(sp, (0.32, 1.68, 1.48, 2.86), wall, (176, 94, 58), (222, 148, 56), 28.0, seed=8, gable_roof=True)
        for k in range(5):
            cx = 1.92 + k * 0.39
            cy = 2.74
            col = (122, 74, 48) if k % 2 == 0 else (232, 214, 172)
            sp.cylinder(cx, cy, 0, 10, 36 + (k % 2) * 8, col, band=(20, 25, (236, 178, 72)), top_color=shade_color(col, 0.85))
    else:
        cnt = 2 if lv == 1 else 3
        for k in range(cnt):
            cx = 1.48 + k * 0.44 if lv > 1 else 0.44 + k * 0.42
            cy = n - 0.88 if lv > 1 else 1.42
            col = (122, 74, 48) if k % 2 == 0 else (232, 214, 172)
            sp.cylinder(cx, cy, 0, 10, 36 + (k % 2) * 8, col, band=(20, 25, (236, 178, 72)), top_color=shade_color(col, 0.85))
    for k in range(lv + 1):
        scol = (238, 228, 202) if k % 2 == 0 else (154, 102, 64)
        crate(sp, 0.40 + k * 0.33, n - 0.34, 0.11, 6.5, scol, seed=k)
    car(sp, n - 0.72, n - 0.30, "x", (236, 176, 68), roof=(248, 244, 232), length=0.46, width=0.20)
    return sp


def make_tienda_ferreteria(lv):
    n = lv + 1
    sp = Sprite(n, n, 64 + lv * 12)
    _lot(sp, (184, 178, 164), 10 + lv, 12.0)
    sp.path(0.25, n - 0.65, n - 0.25, n, paving((206, 196, 172), 2, 6.0))
    wall = lambda s: brick((196, 140, 96), (232, 220, 200), 11, 5.0, s)
    awn = ((224, 120, 40), (250, 244, 232))
    if lv == 1:
        _shop_box(sp, (0.24, 0.24, 1.56, 1.24), wall, (88, 92, 102), 1, awn, "ferreteria", seed=2)
    elif lv == 2:
        _shop_box(sp, (0.24, 0.24, 2.04, 1.54), wall, (88, 92, 102), 2, awn, "ferreteria", seed=2)
        sp.box(2.04, 0.44, 2.76, 1.58, 0, 17, top=corrugated((224, 120, 40), 4, 2),
               left=solid((176, 128, 74)), right=solid((144, 102, 58)))
    else:
        _shop_box(sp, (0.30, 0.24, 3.66, 1.76), wall, (88, 92, 102), 2, awn, "ferreteria", seed=2)
        sp.box(0.30, 1.76, 1.48, 2.86, 0, 18, top=corrugated((224, 120, 40), 4, 3),
               left=solid((176, 128, 74)), right=solid((144, 102, 58)))
        sp.box(2.52, 1.76, 3.66, 2.86, 0, 18, top=corrugated((88, 92, 102), 4, 4),
               left=solid((160, 148, 134)), right=solid((130, 120, 108)))
    for i in range(lv + 2):
        crate(sp, 0.34 + i * 0.24, n - 0.42, 0.13, 7, (176, 128, 74) if i % 2 == 0 else (156, 112, 64), seed=i)
    barrel(sp, n - 0.30, n - 0.48, (200, 70, 56), 8, 3.0)
    car(sp, n - 0.80, n - 0.32, "x", (224, 136, 48), roof=(242, 240, 234), length=0.44, width=0.20)
    return sp


def make_tienda_materiales(lv):
    n = lv + 1
    sp = Sprite(n, n, 68 + lv * 14)
    _lot(sp, (170, 164, 150), 20 + lv, 12.0)
    wall = lambda s: concrete((206, 150, 120), s, 12)
    awn = ((70, 110, 170), (250, 244, 232))
    b = (0.22, 0.22, 1.58, 1.22) if lv == 1 else ((0.24, 0.24, 2.12, 1.54) if lv == 2 else (0.28, 0.24, 2.84, 1.76))
    top = _shop_box(sp, b, wall, (96, 100, 108), 1 if lv == 1 else 2, awn, "materiales", seed=6)
    sp.gable(*b, top, 10, standing_seam((124, 130, 140), 8, 3), wall(7), ridge="x", ov=0.04)
    cnt = 3 if lv == 1 else (4 if lv == 2 else 6)
    for i in range(cnt):
        px = 0.36 + i * 0.34
        py = n - 0.40
        sp.box(px - 0.11, py - 0.08, px + 0.11, py + 0.08, 0, 7,
               top=brick((196, 84, 58), (210, 196, 180), 6, 3, i + 4),
               left=brick((190, 78, 54), (210, 196, 180), 6, 3, i + 5),
               right=brick((150, 60, 44), (200, 186, 170), 6, 3, i + 6))
    if lv >= 2:
        sp.frustum(b[2] + 0.36, 0.72, 0, 10, 10, 46, (206, 204, 198), band=(28, 34, (70, 110, 170)), top_color=(180, 178, 172))
    if lv == 3:
        _factory_hall(sp, (2.68, 1.88, 3.68, 3.16), wall, (124, 130, 140), (70, 110, 170), 26.0, seed=10)
    return sp


def make_tienda_jardin(lv):
    n = lv + 1
    sp = Sprite(n, n, 64 + lv * 10)
    sp.lot(grass_top((110, 172, 80), 30 + lv), border=((84, 140, 62), 1.4))
    sp.path(0.14, n - 0.78, n - 0.14, n - 0.54, paving((214, 204, 184), 3, 5.0))
    if lv == 1:
        _glass_box(sp, (0.20, 0.22, 1.00, 1.04), 0, 19, cols=6, gable_rise=9.0)
        _shop_box(sp, (1.06, 0.26, 1.80, 1.12), lambda s: siding((150, 190, 120), 4.6, s), (86, 120, 70), 1, ((70, 150, 84), (250, 244, 232)), "jardin", seed=9)
    elif lv == 2:
        _glass_box(sp, (0.20, 0.24, 1.42, 1.38), 0, 22, cols=7, gable_rise=10.0)
        _glass_box(sp, (0.20, 1.54, 1.32, 2.26), 0, 18, cols=5, gable_rise=8.0)
        _shop_box(sp, (1.56, 0.34, 2.74, 1.48), lambda s: siding((150, 190, 120), 4.6, s), (86, 120, 70), 1, ((70, 150, 84), (250, 244, 232)), "jardin", seed=9)
    else:
        _glass_box(sp, (0.26, 0.24, 1.88, 1.52), 0, 24, cols=8, gable_rise=11.0)
        _glass_box(sp, (2.12, 0.24, 3.74, 1.52), 0, 24, cols=8, gable_rise=11.0)
        _glass_box(sp, (0.28, 1.86, 1.62, 2.94), 0, 20, cols=6, gable_rise=9.0)
        _shop_box(sp, (2.28, 1.86, 3.68, 2.94), lambda s: siding((150, 190, 120), 4.6, s), (86, 120, 70), 2, ((70, 150, 84), (250, 244, 232)), "jardin", seed=9)
        sp.cylinder(1.96, 2.38, 0, 14, 6, (226, 220, 206), top_color=(88, 178, 216))
    fcols = ((214, 110, 90), (230, 190, 70), (200, 90, 150), (120, 90, 200), (242, 140, 70), (246, 246, 246))
    for i in range(lv * 2 + 2):
        fx = 0.28 + i * 0.30
        fy = n - 0.36
        sp.cylinder(fx, fy, 0, 3.6, 4.5, (206, 118, 82), top_color=(120, 82, 56), shadow=False)
        sp.blob(fx, fy, 8, 4.0, fcols[i % len(fcols)], 0.9, i, shadow=False)
    tree(sp, n - 0.26, n - 0.34, 0.85, 9)
    return sp


def make_tienda_muebles(lv):
    n = lv + 1
    sp = Sprite(n, n, 72 + lv * 14)
    _lot(sp, (190, 184, 196), 40 + lv, 12.0)
    wall = lambda s: stucco((226, 214, 238), s)
    awn = ((140, 90, 176), (250, 244, 232))
    if lv == 1:
        _shop_box(sp, (0.22, 0.22, 1.64, 1.24), wall, (120, 104, 138), 2, awn, "muebles", seed=4, parapet=(244, 240, 250))
    elif lv == 2:
        _shop_box(sp, (0.24, 0.22, 2.24, 1.56), wall, (120, 104, 138), 2, awn, "muebles", seed=4, parapet=(244, 240, 250))
        _glass_box(sp, (1.84, 1.48, 2.74, 2.34), 0, 24, tint=(210, 226, 246), cols=5)
    else:
        _shop_box(sp, (0.28, 0.24, 3.68, 1.84), wall, (120, 104, 138), 2, awn, "muebles", seed=4, parapet=(244, 240, 250))
        _glass_box(sp, (0.48, 1.84, 2.24, 2.86), 0, 26, tint=(210, 226, 246), cols=7)
        _shop_box(sp, (2.36, 1.84, 3.64, 2.86), wall, (140, 120, 162), 1, awn, "muebles", seed=8, parapet=(244, 240, 250))
    for k in range(lv):
        sx = 0.36 + k * 0.86
        sy = n - 0.42
        sp.box(sx, sy - 0.14, sx + 0.40, sy + 0.04, 0, 5, top=solid((150, 100, 190)), left=solid((142, 92, 182)), right=solid((110, 70, 146)), ao=True)
        sp.box(sx, sy - 0.02, sx + 0.40, sy + 0.04, 5, 10, top=solid((158, 108, 198)), left=solid((142, 92, 182)), right=solid((110, 70, 146)), ao=False, shadow=False)
        sp.box(sx + 0.50, sy - 0.12, sx + 0.74, sy + 0.02, 4.5, 6, top=solid((196, 150, 96)), left=solid((176, 130, 80)), right=solid((140, 100, 60)), ao=False)
    tree(sp, n - 0.26, n - 0.36, 0.80, 5)
    return sp


def make_tienda_panaderia(lv):
    n = lv + 1
    sp = Sprite(n, n, 68 + lv * 12)
    _lot(sp, (204, 192, 172), 50 + lv, 11.0)
    wall = lambda s: stucco((244, 218, 174), s)
    awn = ((226, 132, 62), (252, 246, 232))
    b = (0.24, 0.24, 1.66, 1.28) if lv == 1 else ((0.24, 0.24, 2.28, 1.62) if lv == 2 else (0.34, 0.28, 3.44, 1.92))
    top = _shop_box(sp, b, wall, (176, 98, 56), 1 if lv == 1 else 2, awn, "panaderia", seed=10, gable_rise=10.0)
    chimney(sp, b[2] - 0.28, b[1] + 0.24, top - 2, 14, (168, 92, 62))
    if lv >= 2:
        px = b[2] + 0.34 if lv == 2 else 0.72
        py = 1.12 if lv == 2 else 2.52
        sp.cylinder(px, py, 0, 11, 12, (238, 150, 172), band=(4, 7, (250, 242, 234)), top_color=(250, 242, 234))
        sp.blob(px, py, 14, 3.5, (214, 48, 62), 0.9, 1, shadow=False)
    if lv == 3:
        _glass_box(sp, (1.28, 1.92, 2.84, 2.74), 0, 22, tint=(246, 224, 186), cols=6)
    for k in range(lv + 1):
        bx = 0.48 + k * 0.58
        bench(sp, bx, n - 0.36, "x")
        if lv >= 2:
            _umbrella(sp, bx, n - 0.56, (238, 176, 86))
    tree(sp, n - 0.24, n - 0.34, 0.80, 3)
    return sp


def make_tienda_tecnologia(lv):
    n = lv + 1
    sp = Sprite(n, n, 76 + lv * 14)
    _lot(sp, (176, 186, 198), 70 + lv, 12.0)
    wall = lambda s: concrete((224, 236, 248), s, 10)
    awn = ((58, 144, 224), (242, 248, 254))
    if lv == 1:
        top = _shop_box(sp, (0.22, 0.22, 1.68, 1.30), wall, (62, 108, 166), 2, awn, "tech", seed=14, parapet=(196, 218, 240))
        solar_panel(sp, 0.44, 0.40, 1.44, 1.00, z=top + 0.5, tilt=4.0)
    elif lv == 2:
        top = _shop_box(sp, (0.24, 0.24, 2.04, 1.56), wall, (62, 108, 166), 2, awn, "tech", seed=14, parapet=(196, 218, 240))
        _glass_box(sp, (1.88, 0.48, 2.74, 1.64), 0, 26, tint=(124, 196, 244), cols=5)
        solar_panel(sp, 0.44, 0.40, 1.76, 1.24, z=top + 0.5, tilt=4.0)
        sp.cylinder(2.30, 2.34, 0, 14, 3, (74, 84, 98), top_color=(58, 152, 230))
        sp.cylinder(2.30, 2.34, 3, 5, 4, (236, 242, 248))
    else:
        sp.path(0.24, 1.72, 3.74, 2.08, paving((212, 222, 234), 7, 8.0))
        sp.path(2.24, 0.28, 2.58, 3.20, paving((212, 222, 234), 8, 8.0))
        top = _shop_box(sp, (0.24, 0.22, 2.22, 1.68), wall, (62, 108, 166), 2, awn, "tech", seed=14, parapet=(196, 218, 240))
        _glass_box(sp, (2.58, 0.32, 3.74, 1.82), 0, 38, tint=(112, 192, 246), cols=6)
        _glass_box(sp, (0.32, 2.10, 1.94, 3.04), 0, 24, tint=(138, 206, 248), cols=6)
        solar_panel(sp, 0.42, 0.40, 2.02, 1.38, z=top + 0.5, tilt=4.0)
        sp.cylinder(3.04, 2.74, 0, 18, 4, (74, 84, 98), top_color=(58, 152, 230))
        sp.cylinder(3.04, 2.74, 4, 6, 4, (236, 242, 248))
    car(sp, 0.80, n - 0.32, "x", (64, 152, 232), roof=(236, 244, 252), length=0.44, width=0.20)
    lamp(sp, n - 0.24, n - 0.24, 20)
    return sp


def make_tienda_arte(lv):
    n = lv + 1
    sp = Sprite(n, n, 76 + lv * 14)
    _lot(sp, (198, 190, 196), 80 + lv, 12.0)
    wall = lambda s: stucco((242, 232, 238), s)
    awn = ((212, 86, 146), (250, 244, 248))
    b = (0.24, 0.24, 1.64, 1.28) if lv == 1 else ((0.24, 0.24, 2.24, 1.56) if lv == 2 else (0.32, 0.26, 3.54, 1.86))
    top = _shop_box(sp, b, wall, (156, 76, 118), 2, awn, "arte", seed=16)
    luc_n = 2 if lv == 1 else (3 if lv == 2 else 4)
    step = (b[2] - b[0] - 0.24) / luc_n
    for i in range(luc_n):
        lx = b[0] + 0.12 + i * step
        sp.box(lx, b[1] + 0.16, lx + step * 0.72, b[3] - 0.16, top, top + 6.5, top=solid((218, 108, 158)),
               left=solid((236, 224, 232)), right=solid((176, 222, 240), 0.03), ao=False, shadow=False)
    if lv == 3:
        _glass_box(sp, (0.38, 1.86, 1.82, 2.86), 0, 24, tint=(236, 186, 214), cols=6)
        _shop_box(sp, (2.28, 1.86, 3.64, 2.86), wall, (156, 76, 118), 1, awn, "arte", seed=20)
    scols = ((226, 112, 152), (76, 168, 192), (240, 188, 72))
    for k in range(lv):
        sx = 0.56 + k * 0.88
        sy = n - 0.42
        sp.box(sx - 0.14, sy - 0.12, sx + 0.14, sy + 0.12, 0, 7, top=(214, 208, 200), left=(196, 190, 182), right=(164, 158, 150))
        sp.blob(sx, sy, 12, 7.5, scols[k % 3], 1.0, k + 2, shadow=False)
    tree(sp, n - 0.26, n - 0.36, 0.82, 8)
    return sp


def all_prod_sprites():
    out = {
        "fab_tecnologia": fab_tecnologia,
        "fab_arte": fab_arte,
        "tienda_comida": tienda_comida,
    }
    for fid in ("fab_tecnologia", "fab_arte"):
        for lv in (2, 3):
            out[f"{fid}_{lv}"] = (lambda f=fid, l=lv: _v1_make_factory_tier(f, l))
    out["tienda_comida_2"] = lambda: _v1_make_shop_tier("tienda_comida", 2)
    out["tienda_comida_3"] = lambda: _v1_make_shop_tier("tienda_comida", 3)

    new_builders = {
        "fab_metal": make_fab_metal,
        "fab_minerales": make_fab_minerales,
        "fab_agro": make_fab_agro,
        "fab_alimentos": make_fab_alimentos,
        "tienda_ferreteria": make_tienda_ferreteria,
        "tienda_materiales": make_tienda_materiales,
        "tienda_jardin": make_tienda_jardin,
        "tienda_muebles": make_tienda_muebles,
        "tienda_panaderia": make_tienda_panaderia,
        "tienda_tecnologia": make_tienda_tecnologia,
        "tienda_arte": make_tienda_arte,
    }
    for bid, fn in new_builders.items():
        for lv in (1, 2, 3):
            key = bid if lv == 1 else f"{bid}_{lv}"
            out[key] = (lambda f=fn, l=lv: f(l))
    return out
