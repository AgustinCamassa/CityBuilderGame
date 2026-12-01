"""Edificios (parte B): comercios 1x1, servicios 2x2 y ayuntamiento."""
from engine import Sprite, K, EDGE, shade_color
from textures import *
from props import *

CONCRETE_LOT = (176, 174, 168)
ASPHALT = (112, 114, 120)


def _lot(sp, color=CONCRETE_LOT, seed=0, tile=10.0):
    sp.lot(paving(color, seed, tile), border=(shade_color(color, 0.78), 1.4))


def _shop(sp, b, wall_tex, roof_color, h, awning, sign, items_extra=(), parapet=(236, 232, 222), seed=0, floors=1):
    """Comercio sobre parcela 2x2 con escala de puerta humana (15 px de alto, ~18 px por planta)."""
    x0, y0, x1, y1 = b
    wx, wy = (x1 - x0) * EDGE, (y1 - y0) * EDGE
    il = [
        ("door", wx * 0.26, 9.5, 15.0, {"glass": True}),
        ("win", wx * 0.56, 10.5, 14.0, 10.5, {"mullion": False}),
        ("win", wx * 0.80, 10.5, 14.0, 10.5, {"mullion": False}),
        ("awn", wx * 0.54, 18.0, wx * 0.84, 5.5, {"colors": awning, "stripes": 8}),
        ("sign", wx * 0.54, h - 2.0, wx * 0.54, 6.0, {}),
        *items_extra,
    ]
    if floors >= 2:
        il += window_row([wx * 0.24, wx * 0.54, wx * 0.80], 27.5, 11.0, 9.5)
        il.insert(0, ("band", 18.5, 20.0, parapet))
    ir = window_row([wy * 0.28, wy * 0.72], 10.5, 9.0, 10.0)
    if floors >= 2:
        ir += window_row([wy * 0.28, wy * 0.72], 27.5, 9.0, 9.5)
        ir.insert(0, ("band", 18.5, 20.0, parapet))
    left = facade(wall_tex(seed), il)
    right = facade(wall_tex(seed + 1), ir)
    sp.box(x0, y0, x1, y1, 0, h, top=flat_roof(roof_color, seed), left=left, right=right)
    sp.box(x0 - 0.02, y0 - 0.02, x1 + 0.02, y1 + 0.02, h, h + 2.5, top=flat_roof(roof_color, seed + 2),
           left=solid(parapet), right=solid(shade_color(parapet, 0.82)), ao=False, shadow=False)


def tienda_ferreteria():
    sp = Sprite(2, 2, 64)
    _lot(sp, (184, 178, 164), 1, 12.0)
    sp.path(0.30, 1.38, 1.70, 2.0, paving((206, 196, 172), 2, 6.0))
    _shop(sp, (0.24, 0.24, 1.56, 1.24), lambda s: brick((196, 140, 96), (232, 220, 200), 11, 5.0, s), (88, 92, 102), 23,
          ((224, 120, 40), (250, 244, 232)), "ferreteria", seed=2, floors=1)
    crate(sp, 0.34, 1.62, 0.13, 7, (176, 128, 74), seed=3)
    crate(sp, 0.54, 1.68, 0.13, 7, (160, 116, 66), seed=4)
    crate(sp, 0.44, 1.64, 0.11, 6, (186, 138, 80), z=7, seed=5)
    barrel(sp, 1.68, 1.48, (60, 100, 170), 8, 3.0)
    barrel(sp, 1.76, 1.60, (200, 70, 56), 8, 3.0)
    car(sp, 1.20, 1.68, "x", (224, 136, 48), roof=(242, 240, 234), length=0.42, width=0.19)
    lamp(sp, 0.20, 1.84, 20)
    return sp


def tienda_materiales():
    sp = Sprite(2, 2, 68)
    _lot(sp, (170, 164, 150), 2, 12.0)
    for i, (x, y) in enumerate([(0.38, 1.64), (0.72, 1.70), (1.06, 1.66)]):
        sp.box(x - 0.12, y - 0.09, x + 0.12, y + 0.09, 0, 7, top=brick((196, 84, 58), (210, 196, 180), 6, 3, i + 4),
               left=brick((190, 78, 54), (210, 196, 180), 6, 3, i + 5), right=brick((150, 60, 44), (200, 186, 170), 6, 3, i + 6))
        sp.box(x - 0.13, y - 0.10, x + 0.13, y + 0.10, 0, 1.6, top=(150, 112, 70), left=(140, 100, 60), right=(110, 80, 50), ao=False, shadow=False)
    b = (0.22, 0.22, 1.58, 1.22)
    _shop(sp, b, lambda s: concrete((206, 150, 120), s, 12), (96, 100, 108), 23,
          ((70, 110, 170), (250, 244, 232)), "materiales", seed=6, floors=1)
    sp.gable(*b, 25.5, 10, standing_seam((124, 130, 140), 8, 3), concrete((206, 150, 120), 7), ridge="x", ov=0.04)
    barrel(sp, 1.72, 1.48, (150, 150, 156), 8, 3.0)
    crate(sp, 1.52, 1.68, 0.14, 7, (176, 136, 86), seed=8)
    return sp


def tienda_jardin():
    sp = Sprite(2, 2, 64)
    sp.lot(grass_top((110, 172, 80), 3), border=((84, 140, 62), 1.4))
    sp.path(0.14, 1.22, 1.86, 1.46, paving((214, 204, 184), 3, 5.0))
    glass = lambda s: facade(solid((172, 214, 220), 0.03, s), [
        ("fn", lambda im, w, h: _mullions(im, w, h, 6))])
    sp.box(0.20, 0.22, 1.00, 1.04, 0, 19, top=False, left=glass(1), right=glass(2), ao=False)
    sp.gable(0.20, 0.22, 1.00, 1.04, 19, 9, solid((184, 222, 226), 0.03), glass(3), ridge="x", ov=0.02,
             shades={"py": (1.02, 1.02, 1.04), "px": (0.78, 0.82, 0.92)})
    _shop(sp, (1.06, 0.26, 1.80, 1.12), lambda s: siding((150, 190, 120), 4.6, s), (86, 120, 70), 21,
          ((70, 150, 84), (250, 244, 232)), "jardin", seed=9, floors=1)
    for i, (x, y, c) in enumerate([(0.32, 1.62, (214, 110, 90)), (0.58, 1.68, (230, 190, 70)), (0.86, 1.62, (200, 90, 150)), (1.14, 1.68, (120, 90, 200))]):
        sp.cylinder(x, y, 0, 3.6, 4.5, (206, 118, 82), top_color=(120, 82, 56), shadow=False)
        sp.blob(x, y, 8, 4.0, c, 0.9, i, shadow=False)
    bush(sp, 1.46, 1.66, 5, (66, 148, 72), 3)
    tree(sp, 1.74, 1.62, 0.85, 9)
    return sp


def _mullions(im, w, h, n):
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    for i in range(1, n):
        x = int(w * i / n)
        d.line([x, 0, x, h], fill=(250, 250, 248, 255), width=max(2, int(0.8 * K)))
    for y in (int(h * 0.33), int(h * 0.66)):
        d.line([0, y, w, y], fill=(250, 250, 248, 255), width=max(2, int(0.8 * K)))
    d.rectangle([0, 0, w - 1, h - 1], outline=(250, 250, 248, 255), width=max(2, int(1.0 * K)))


def tienda_muebles():
    sp = Sprite(2, 2, 72)
    _lot(sp, (190, 184, 196), 4, 12.0)
    wall = lambda s: stucco((226, 214, 238), s)
    b = (0.22, 0.22, 1.64, 1.24)
    _shop(sp, b, wall, (120, 104, 138), 36, ((140, 90, 176), (250, 244, 232)), "muebles",
          parapet=(244, 240, 250), seed=4, floors=2)
    # Sofa y mesa en exposicion exterior a escala humana
    sp.box(0.36, 1.54, 0.78, 1.72, 0, 5, top=solid((150, 100, 190)), left=solid((142, 92, 182)), right=solid((110, 70, 146)), ao=True)
    sp.box(0.36, 1.66, 0.78, 1.72, 5, 10, top=solid((158, 108, 198)), left=solid((142, 92, 182)), right=solid((110, 70, 146)), ao=False, shadow=False)
    sp.box(0.96, 1.56, 1.22, 1.70, 4.5, 6, top=solid((196, 150, 96)), left=solid((176, 130, 80)), right=solid((140, 100, 60)), ao=False)
    tree(sp, 1.72, 1.58, 0.80, 5)
    return sp


# ------------------------------------------------------------------------------------------------
def comisaria():
    sp = Sprite(2, 2, 90)
    _lot(sp, ASPHALT, 1, 16)
    sp.path(0.9, 1.7, 1.5, 2.0, paving((200, 196, 188), 2, 5))
    wall = lambda s: brick((92, 124, 186), (226, 230, 238), 14, 6, s)
    b = (0.30, 0.26, 1.74, 1.28)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [
        ("band", 26, 28.5, (236, 238, 244)),
        *window_row([wx * 0.14, wx * 0.30, wx * 0.70, wx * 0.86], 14, 10, 14),
        *window_row([wx * 0.14, wx * 0.30, wx * 0.50, wx * 0.70, wx * 0.86], 38, 10, 14),
        ("door", wx * 0.50, 13, 21, {"glass": True}),
        ("sign", wx * 0.5, 31.5, 26, 5.5, {"bg": (40, 70, 140), "fg": (250, 250, 250)}),
    ])
    right = facade(wall(2), [
        ("band", 26, 28.5, (236, 238, 244)),
        *window_row([wy * 0.18, wy * 0.40, wy * 0.60, wy * 0.82], 14, 10, 14),
        *window_row([wy * 0.18, wy * 0.40, wy * 0.60, wy * 0.82], 38, 10, 14),
    ])
    sp.box(*b, 0, 50, top=flat_roof((132, 138, 150), 3), left=left, right=right)
    sp.box(b[0] - 0.02, b[1] - 0.02, b[2] + 0.02, b[3] + 0.02, 50, 53.5, top=flat_roof((148, 154, 168), 4),
           left=solid((236, 238, 244)), right=solid((196, 200, 210)), ao=False, shadow=False)
    # baliza azul + antena
    sp.box(1.34, 0.50, 1.50, 0.66, 53.5, 60, top=(240, 244, 250), left=(220, 226, 236), right=(184, 192, 206), ao=False)
    sp.cylinder(1.42, 0.58, 60, 3.2, 5, (60, 110, 240), top_color=(120, 170, 255), shadow=False)
    sp.cylinder(0.62, 0.52, 53.5, 0.7, 20, (190, 190, 196), shadow=False)
    # coches
    car(sp, 0.60, 1.62, "x", (244, 244, 248), light=(230, 60, 60))
    car(sp, 1.22, 1.70, "x", (244, 244, 248), light=(60, 110, 240))
    # mastil con bandera
    sp.cylinder(1.78, 1.50, 0, 0.8, 38, (200, 200, 206), shadow=False)
    sp.box(1.78 - 0.01, 1.50 - 0.15, 1.78 + 0.01, 1.50 + 0.01, 30, 38, top=(60, 100, 190), left=(70, 112, 210), right=(48, 80, 160), ao=False, shadow=False)
    bush(sp, 0.30, 1.40, 5, (64, 146, 72), 5)
    bush(sp, 1.88, 1.72, 4.5, (70, 150, 74), 6)
    lamp(sp, 0.30, 1.88, 22)
    return sp


def bomberos():
    sp = Sprite(2, 2, 96)
    _lot(sp, ASPHALT, 2, 16)
    sp.path(0.3, 1.45, 1.8, 2.0, solid((84, 86, 92), 0.04, 3))
    wall = lambda s: brick((196, 72, 62), (230, 214, 200), 14, 6, s)
    b = (0.30, 0.24, 1.70, 1.26)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE

    def bays(im, w, h):
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        for cx in (w * 0.28, w * 0.72):
            x0, x1, y0 = int(cx - 13 * K), int(cx + 13 * K), int(h - 24 * K)
            d.rectangle([x0 - 3, y0 - 3, x1 + 3, h], fill=(246, 242, 232, 255))
            for i in range(6):
                yy = y0 + i * (h - y0) / 6
                g = 226 - i * 6
                d.rectangle([x0, yy, x1, yy + (h - y0) / 6 - 1], fill=(g, g + 2, g + 8, 255))
        d.rectangle([0, int(h - 40 * K), w, int(h - 37.5 * K)], fill=(246, 242, 232, 255))

    left = facade(wall(1), [("fn", bays), ("win", wx * 0.5, 50, 10, 8, {})])
    right = facade(wall(2), [
        ("band", 36, 38.5, (246, 242, 232)),
        *window_row([wy * 0.22, wy * 0.50, wy * 0.78], 19, 10, 14),
        *window_row([wy * 0.22, wy * 0.50, wy * 0.78], 48, 9, 9),
    ])
    sp.box(*b, 0, 46, top=flat_roof((128, 54, 48), 3), left=left, right=right)
    sp.box(b[0] - 0.02, b[1] - 0.02, b[2] + 0.02, b[3] + 0.02, 46, 49.5, top=flat_roof((168, 62, 54), 4),
           left=solid((246, 242, 232)), right=solid((204, 198, 188)), ao=False, shadow=False)
    # torre de mangueras
    tb = (1.40, 0.22, 1.74, 0.56)
    sp.box(*tb, 0, 72, top=flat_roof((128, 54, 48), 5), left=brick((196, 72, 62), (230, 214, 200), 12, 5.6, 7),
           right=brick((158, 56, 48), (210, 196, 184), 12, 5.6, 8))
    sp.box(tb[0] - 0.02, tb[1] - 0.02, tb[2] + 0.02, tb[3] + 0.02, 72, 75, top=solid((230, 94, 82)),
           left=solid((246, 242, 232)), right=solid((204, 198, 188)), ao=False, shadow=False)
    # camion
    car(sp, 0.80, 1.74, "x", (224, 52, 44), roof=(240, 240, 244), length=0.56, width=0.22, glass=(150, 190, 220), light=(240, 70, 60))
    sp.box(0.70, 1.62, 1.04, 1.86, 6.5, 9, top=(210, 212, 218), left=(196, 198, 206), right=(150, 152, 162), ao=False, shadow=False)
    bush(sp, 1.86, 1.70, 4.5, (70, 150, 74), 6)
    lamp(sp, 0.28, 1.86, 22)
    return sp


def clinica():
    sp = Sprite(2, 2, 100)
    sp.lot(paving((214, 214, 210), 3, 12), border=((176, 178, 176), 1.4))
    sp.path(0.80, 1.62, 1.30, 2.0, paving((190, 196, 200), 3, 5))
    wall = lambda s: concrete((238, 242, 244), s, 14)
    b = (0.28, 0.24, 1.72, 1.34)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    glass = {"mullion": False, "glass": ((170, 218, 240), (110, 164, 206))}
    left = facade(wall(1), [
        ("band", 17, 19, (92, 168, 214)),
        *[("win", wx * f, 9, 11, 9, glass) for f in (0.14, 0.32, 0.68, 0.86)],
        *[("win", wx * f, 31, 11, 13, glass) for f in (0.14, 0.30, 0.46, 0.62, 0.78, 0.90)],
        *[("win", wx * f, 52, 11, 13, glass) for f in (0.14, 0.30, 0.46, 0.62, 0.78, 0.90)],
        ("door", wx * 0.5, 14, 19, {"glass": True}),
    ])
    right = facade(wall(2), [
        ("band", 17, 19, (92, 168, 214)),
        *[("win", wy * f, 31, 11, 13, glass) for f in (0.16, 0.36, 0.56, 0.76, 0.92)],
        *[("win", wy * f, 52, 11, 13, glass) for f in (0.16, 0.36, 0.56, 0.76, 0.92)],
    ])
    sp.box(*b, 0, 62, top=flat_roof((150, 158, 166), 3), left=left, right=right)
    sp.box(b[0] - 0.02, b[1] - 0.02, b[2] + 0.02, b[3] + 0.02, 62, 65, top=flat_roof((226, 230, 232), 4),
           left=solid((248, 250, 250)), right=solid((208, 214, 218)), ao=False, shadow=False)
    # cruz roja sobre el tejado (cartel)
    sp.box(1.14, 0.60, 1.30, 0.64, 65, 83, top=(250, 250, 250), left=(250, 250, 250), right=(220, 224, 226), ao=False)

    def cross(im, w, h):
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        cx, cy, r = w // 2, h // 2, int(min(w, h) * 0.38)
        t = max(3, int(r * 0.38))
        d.rectangle([cx - t, cy - r, cx + t, cy + r], fill=(214, 44, 52, 255))
        d.rectangle([cx - r, cy - t, cx + r, cy + t], fill=(214, 44, 52, 255))
    # panel con la cruz en la cara +x del cartel: dibujar como quad
    from engine import to_img
    from PIL import Image
    A = sp.P(1.30, 0.64, 83)
    sp.quad(A, sp.P(1.30, 0.60, 83) - A, sp.P(1.30, 0.64, 65) - A, _cross_tex(), LIGHT_PX_LOCAL, 0, grad=0)
    # ambulancia
    car(sp, 0.60, 1.66, "x", (248, 248, 250), roof=(252, 252, 254), length=0.50, width=0.20, glass=(150, 200, 230), light=(230, 60, 60))
    sp.box(0.46, 1.58, 0.82, 1.74, 6.5, 8, top=(220, 60, 60), left=(214, 54, 56), right=(170, 40, 44), ao=False, shadow=False)
    tree(sp, 1.80, 1.62, 0.85, 3)
    bush(sp, 0.30, 1.50, 5, (66, 148, 74), 4)
    bush(sp, 0.42, 1.60, 4, (80, 160, 78), 5)
    bench(sp, 1.50, 1.74, "x")
    return sp


LIGHT_PX_LOCAL = (0.80, 0.82, 0.90)


def _cross_tex():
    from PIL import Image, ImageDraw
    w, h = int(0.9 * 71.55 * K * 0.22 * 4), int(18 * K)
    img = Image.new("RGBA", (max(8, int(0.16 * 71.55 * K)), h), (250, 250, 250, 255))
    d = ImageDraw.Draw(img)
    cx, cy, r = img.width // 2, h // 2, int(min(img.width, h) * 0.40)
    t = max(3, int(r * 0.36))
    d.rectangle([cx - t, cy - r, cx + t, cy + r], fill=(214, 44, 52, 255))
    d.rectangle([cx - r, cy - t, cx + r, cy + t], fill=(214, 44, 52, 255))
    return img


def ayuntamiento():
    sp = Sprite(2, 2, 136)
    sp.lot(paving((222, 214, 196), 1, 12), border=((176, 168, 148), 1.4))
    sp.path(0.78, 1.46, 1.22, 2.0, paving((236, 226, 204), 2, 5), border=((190, 178, 156), 0.8))
    stone = lambda s: concrete((230, 222, 204), s, 10)
    stone_dark = lambda s: concrete((214, 204, 182), s, 10)
    # nave principal
    b = (0.28, 0.28, 1.72, 1.36)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(stone(1), [
        ("band", 0, 4, (200, 190, 168)),
        *[("win", wx * f, 22, 9, 17, {"arch": False, "frame": (250, 246, 236)}) for f in (0.10, 0.22, 0.78, 0.90)],
        *[("win", wx * f, 52, 9, 13, {"frame": (250, 246, 236)}) for f in (0.10, 0.22, 0.34, 0.66, 0.78, 0.90)],
        ("band", 36, 38.5, (244, 238, 224)),
        ("door", wx * 0.5, 15, 26, {"color": (92, 64, 44), "frame": (250, 246, 236)}),
    ])
    right = facade(stone_dark(2), [
        ("band", 0, 4, (190, 178, 156)),
        ("band", 36, 38.5, (236, 228, 212)),
        *[("win", wy * f, 22, 9, 17, {"frame": (250, 246, 236)}) for f in (0.16, 0.36, 0.56, 0.76, 0.90)],
        *[("win", wy * f, 52, 9, 13, {"frame": (250, 246, 236)}) for f in (0.16, 0.36, 0.56, 0.76, 0.90)],
    ])
    sp.box(*b, 0, 66, top=False, left=left, right=right)
    sp.gable(*b, 66, 16, shingle((86, 118, 108), 9, 5.5, 2), stone(3), ridge="x", ov=0.06)
    # escalinata y columnas
    sp.box(0.56, 1.34, 1.44, 1.56, 0, 4, top=solid((220, 212, 194)), left=solid((226, 218, 200)), right=solid((196, 188, 170)), ao=False)
    for cx in (0.62, 0.84, 1.06, 1.28, 1.40):
        sp.cylinder(cx, 1.50, 4, 2.6, 40, (246, 240, 226), top_color=(232, 226, 210), shadow=False)
    sp.box(0.54, 1.30, 1.46, 1.58, 44, 49, top=solid((240, 234, 218)), left=solid((246, 240, 226)), right=solid((208, 202, 186)), ao=False)
    # torre del reloj
    def _tower_trim(im, w, h):
        from PIL import ImageDraw
        d = ImageDraw.Draw(im)
        t = max(2, int(1.6 * K))
        col = (242, 236, 222, 255)
        d.rectangle([0, 0, t, h], fill=col)
        d.rectangle([w - t, 0, w, h], fill=col)

    tb = (0.78, 0.50, 1.22, 0.94)
    sp.box(*tb, 64, 90, top=solid((226, 218, 200)),
           left=facade(stone(5), [("fn", _tower_trim)]),
           right=facade(stone_dark(6), [("fn", _tower_trim)]),
           ao=False, shadow=False)
    sp.box(tb[0] - 0.03, tb[1] - 0.03, tb[2] + 0.03, tb[3] + 0.03, 90, 93,
           top=solid((242, 236, 222)), left=solid((246, 240, 226)), right=solid((206, 200, 184)),
           ao=False, shadow=False)
    sp.pyramid(tb[0] - 0.02, tb[1] - 0.02, tb[2] + 0.02, tb[3] + 0.02, 93, 24, shingle((86, 118, 108), 6, 4, 8), ov=0.03)
    _clock(sp, 1.00, 0.94, 78)
    sp.cylinder(1.0, 0.72, 117, 0.7, 14, (210, 206, 196), shadow=False)
    sp.box(0.995, 0.70, 1.005, 0.84, 125, 129, top=(220, 60, 60), left=(226, 70, 66), right=(180, 44, 44), ao=False, shadow=False)
    bush(sp, 0.30, 1.62, 5, (66, 148, 74), 3)
    bush(sp, 1.70, 1.64, 5, (66, 148, 74), 4)
    tree(sp, 0.14, 1.86, 0.9, 5)
    tree(sp, 1.86, 1.86, 0.9, 6)
    lamp(sp, 0.60, 1.90, 22)
    lamp(sp, 1.40, 1.90, 22)
    return sp


def _clock(sp, x, y, z):
    from PIL import ImageDraw
    c = sp.P(x, y, z)
    # reloj en la cara +y (vista izquierda): elipse achatada
    r = 7.2 * K
    d = ImageDraw.Draw(sp.img)
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=(252, 250, 244, 255), outline=(80, 70, 60, 255), width=max(2, int(0.8 * K)))
    d.line([c[0], c[1], c[0], c[1] - r * 0.7], fill=(40, 40, 44, 255), width=max(2, int(0.8 * K)))
    d.line([c[0], c[1], c[0] + r * 0.45, c[1] + r * 0.1], fill=(40, 40, 44, 255), width=max(2, int(0.8 * K)))


SHOPS = [tienda_ferreteria, tienda_materiales, tienda_jardin, tienda_muebles]
SERVICES = [comisaria, bomberos, clinica, ayuntamiento]
