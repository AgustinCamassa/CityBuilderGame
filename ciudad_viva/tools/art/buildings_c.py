"""Edificios (parte C): industria, utilidades, parques y obras."""
import math
import numpy as np
from PIL import ImageDraw
from engine import Sprite, K, EDGE, shade_color, to_img
from textures import *
from props import *

ASPHALT = (116, 118, 124)


def _lot(sp, color=(172, 170, 164), seed=0, tile=14.0):
    sp.lot(paving(color, seed, tile), border=(shade_color(color, 0.78), 1.4))


def _sawtooth(sp, x0, y0, x1, y1, z, n, rise, tex, wall, glass=(150, 196, 220)):
    """Cubierta en diente de sierra (n dientes a lo largo de x)."""
    step = (x1 - x0) / n
    for i in range(n):
        a, b = x0 + i * step, x0 + (i + 1) * step
        # hastial vertical acristalado en +x (cara derecha), pendiente hacia -x
        sp.box(a, y0, b, y1, z, z + rise, top=False,
               left=facade(wall(i), []), right=solid(glass, 0.03, i), ao=False, shadow=False)
        A = sp.P(a, y1, z + rise)
        U = sp.P(b, y1, z) - A
        V = sp.P(a, y0, z + rise) - A
        t = sp._tex(tex, (y1 - y0) * EDGE, math.hypot((b - a) * EDGE, rise))
        # faldon inclinado: de (a, z+rise) a (b, z)
        B0 = sp.P(a, y1, z + rise)
        sp.quad(B0, sp.P(a, y0, z + rise) - B0, sp.P(b, y1, z) - B0, t, (0.98, 0.96, 0.92), 0, grad=0.10)


def fab_metal():
    sp = Sprite(2, 2, 96)
    _lot(sp, (150, 152, 158), 1)
    sp.path(0.5, 1.55, 1.9, 2.0, solid((96, 98, 104), 0.04, 5))
    steel = lambda s: corrugated((146, 156, 170), 4.0, s)
    b = (0.24, 0.30, 1.50, 1.40)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(steel(1), [
        ("band", 0, 4, (110, 118, 130)),
        *[("win", wx * f, 25, 10, 8, {"mullion": True}) for f in (0.15, 0.38, 0.62, 0.85)],
        ("door", wx * 0.25, 8, 14.5, {"color": (90, 98, 112)}),
        ("door", wx * 0.56, 13, 16, {"color": (210, 170, 50), "frame": (90, 94, 104)}),
        ("band", 32, 35, (226, 126, 36)),
    ])
    right = facade(steel(2), [("band", 0, 4, (96, 102, 114)), ("band", 32, 35, (200, 108, 30)),
                              *[("win", wy * f, 25, 10, 8, {}) for f in (0.2, 0.5, 0.8)]])
    sp.box(*b, 0, 36, top=flat_roof((100, 108, 120), 2, parapet=False), left=left, right=right)
    for i in range(3):
        a = b[0] + 0.12 + i * 0.36
        sp.box(a, b[1] + 0.10, a + 0.26, b[3] - 0.10, 36, 43, top=solid((176, 184, 196)), left=solid((132, 142, 156)),
               right=solid((170, 214, 236), 0.03), ao=False, shadow=False)
    stack_pipe(sp, 1.62, 0.52, 0, 82, 4.0, (150, 154, 164), (50, 52, 58), (226, 126, 36))
    sp.frustum(1.68, 1.05, 0, 7, 7, 44, (176, 182, 192), band=(30, 34, (226, 126, 36)), top_color=(150, 154, 164))
    sp.box(1.50, 0.40, 1.60, 0.52, 22, 25, top=(160, 166, 176), left=(150, 156, 166), right=(112, 118, 130), ao=False, shadow=False)
    crate(sp, 0.36, 1.66, 0.15, 8, (226, 126, 36), seed=1)
    crate(sp, 0.66, 1.72, 0.15, 8, (60, 120, 190), seed=2)
    crate(sp, 0.56, 1.66, 0.11, 7, (170, 60, 50), z=8, seed=3)
    barrel(sp, 1.20, 1.66, (200, 70, 56), 8, 3.0)
    return sp


def fab_minerales():
    sp = Sprite(2, 2, 92)
    _lot(sp, (176, 162, 148), 2)
    wall = lambda s: concrete((178, 134, 116), s, 11)
    b = (0.28, 0.26, 1.28, 1.20)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [("band", 0, 4, (132, 98, 84)),
                            *[("win", wx * f, 23, 9.5, 8.5, {}) for f in (0.2, 0.5, 0.8)],
                            ("door", wx * 0.26, 8, 14.5, {"color": (110, 84, 72)}),
                            ("door", wx * 0.62, 12, 16, {"color": (84, 70, 62)}),
                            ("band", 30, 32.5, (232, 218, 196))])
    right = facade(wall(2), [("band", 0, 4, (110, 82, 70)), ("band", 30, 32.5, (212, 198, 176)),
                             *[("win", wy * f, 23, 9.5, 8.5, {}) for f in (0.25, 0.75)]])
    sp.box(*b, 0, 34, top=False, left=left, right=right)
    sp.gable(*b, 34, 12, standing_seam((132, 100, 90), 8, 2), wall(3), ridge="y", ov=0.05)
    sp.frustum(1.52, 0.62, 0, 12, 12, 52, (206, 196, 184), band=(34, 39, (170, 70, 60)), top_color=(176, 168, 156))
    sp.cone(1.52, 0.62, 52, 12.6, 11, (150, 144, 136))
    sp.frustum(1.60, 1.30, 0, 9, 9, 34, (206, 196, 184), top_color=(176, 168, 156))
    sp.box(1.30, 0.78, 1.46, 1.26, 18, 21, top=(70, 74, 82), left=(54, 58, 66), right=(40, 44, 50), ao=False, shadow=True)
    sp.cone(0.50, 1.62, 0, 16, 14, (176, 98, 80))
    sp.cone(0.84, 1.70, 0, 12, 10, (192, 122, 88))
    sp.cone(1.10, 1.58, 0, 10, 8, (140, 132, 126))
    crate(sp, 1.50, 1.72, 0.13, 7, (160, 130, 90), seed=3)
    stack_pipe(sp, 0.50, 0.40, 34, 26, 2.6, (150, 140, 134), (50, 50, 54), (170, 70, 60))
    return sp


def fab_agro():
    sp = Sprite(2, 2, 96)
    sp.lot(grass_top((150, 176, 90), 4), border=((120, 150, 70), 1.4))
    sp.path(0.0, 1.50, 2.0, 1.72, paving((200, 180, 140), 4, 6))
    tree(sp, 0.14, 0.14, 0.85, 9)
    wall = lambda s: siding((196, 78, 62), 4.6, s)
    b = (0.24, 0.26, 1.18, 1.22)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE

    def barn_door(im, w, h):
        d = ImageDraw.Draw(im)
        x0, x1, y0 = int(w * 0.32), int(w * 0.68), int(h - 17 * K)
        d.rectangle([x0 - 3, y0 - 3, x1 + 3, h], fill=(246, 240, 226, 255))
        d.rectangle([x0, y0, x1, h], fill=(150, 56, 46, 255))
        d.line([x0, y0, x1, h], fill=(246, 240, 226, 255), width=max(2, int(0.9 * K)))
        d.line([x1, y0, x0, h], fill=(246, 240, 226, 255), width=max(2, int(0.9 * K)))
        d.line([(x0 + x1) // 2, y0, (x0 + x1) // 2, h], fill=(246, 240, 226, 255), width=max(2, int(0.9 * K)))
    left = facade(wall(1), [("fn", barn_door), ("win", wx * 0.50, 22, 8, 7, {})])
    right = facade(wall(2), [("win", wy * 0.3, 18, 8, 8.5, {}), ("win", wy * 0.7, 18, 8, 8.5, {})])
    sp.box(*b, 0, 28, top=False, left=left, right=right)
    sp.gable(*b, 28, 16, shingle((92, 82, 80), 8, 5.0, 3), wall(4), ridge="y", ov=0.05)
    # silos
    sp.frustum(1.46, 0.60, 0, 11, 11, 70, (196, 204, 206), band=(50, 56, (110, 150, 80)), top_color=(168, 176, 178))
    sp.cone(1.46, 0.60, 70, 11.6, 11, (140, 150, 154))
    sp.frustum(1.72, 0.90, 0, 8.5, 8.5, 52, (206, 212, 214), top_color=(176, 182, 184))
    sp.cone(1.72, 0.90, 52, 9.0, 9, (146, 156, 160))
    # balas de heno y tractor
    for i, (x, y) in enumerate([(0.44, 1.64), (0.66, 1.70)]):
        sp.cylinder(x, y, 0, 6.2, 9, (226, 200, 100), top_color=(236, 214, 120), shadow=True, band=(3.5, 4.5, (196, 168, 80)))
    car(sp, 1.20, 1.62, "x", (84, 160, 74), roof=(84, 160, 74), length=0.36, width=0.20, glass=(150, 190, 200))
    sp.cylinder(1.12, 1.62, 1, 3.6, 5, (34, 34, 38), shadow=False)
    sp.box(1.48, 1.38, 1.90, 1.70, 0, 2, top=solid((120, 84, 56), 0.08, 5), left=(110, 76, 50), right=(90, 62, 40), ao=False, shadow=False)
    for i in range(3):
        for j in range(2):
            bush(sp, 1.56 + i * 0.13, 1.44 + j * 0.15, 3.2, (96, 168, 72), i * 3 + j, shadow=False)
    fence_line(sp, (0.10, 1.88), (1.90, 1.88), 6, (186, 150, 100))
    return sp


# ------------------------------------------------------------------------------------------------
def _cooling_tower(sp, x, y, r=19, h=66):
    prof = lambda t: 1.0 - 0.34 * math.sin(min(1.0, t * 1.15) * math.pi) * (1 - 0.25 * t)
    sp.frustum(x, y, 0, r, r * 0.82, h, (214, 214, 210), profile=prof, top_color=(184, 184, 180))
    smoke(sp, x, y, h + 2)


def planta_electrica():
    sp = Sprite(2, 2, 110)
    _lot(sp, (150, 152, 150), 3)
    sp.path(0.2, 1.62, 1.9, 2.0, solid((96, 98, 104), 0.04, 6))
    wall = lambda s: concrete((170, 174, 184), s, 12)
    b = (0.20, 0.52, 1.06, 1.42)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [("band", 0, 5, (120, 126, 138)),
                            *[("win", wx * f, 28, 10, 12, {}) for f in (0.2, 0.5, 0.8)],
                            ("door", wx * 0.5, 11, 18, {"color": (210, 170, 50), "frame": (90, 94, 104)}),
                            ("band", 38, 41, (232, 182, 40))])
    right = facade(wall(2), [("band", 0, 5, (100, 106, 118)), ("band", 38, 41, (200, 154, 36)),
                             *[("win", wy * f, 28, 10, 12, {}) for f in (0.3, 0.7)]])
    sp.box(*b, 0, 44, top=False, left=left, right=right)
    sp.gable(*b, 44, 10, standing_seam((120, 126, 138), 8, 3), wall(3), ridge="y", ov=0.04)
    _cooling_tower(sp, 1.36, 0.60, 20, 76)
    _cooling_tower(sp, 1.70, 1.06, 17, 62)
    stack_pipe(sp, 1.20, 1.30, 0, 80, 3.4, (170, 172, 180), (50, 52, 58), (210, 60, 52))
    # torre electrica
    for dx in (-0.05, 0.05):
        for dy in (-0.05, 0.05):
            a, bb = sp.P(0.48 + dx, 0.30 + dy, 0), sp.P(0.48 + dx * 0.3, 0.30 + dy * 0.3, 44)
            ImageDraw.Draw(sp.img).line([tuple(a), tuple(bb)], fill=(110, 116, 126, 255), width=max(2, int(0.9 * K)))
    for z in (30, 40):
        a, bb = sp.P(0.38, 0.30, z), sp.P(0.58, 0.30, z)
        ImageDraw.Draw(sp.img).line([tuple(a), tuple(bb)], fill=(110, 116, 126, 255), width=max(2, int(0.9 * K)))
    # rayo
    sp.box(0.18, 0.26, 0.30, 0.36, 0, 8, top=(236, 214, 70), left=(236, 200, 60), right=(190, 160, 40), ao=True)
    barrel(sp, 0.50, 1.62, (236, 200, 60), 8, 3.0)
    return sp


def planta_solar():
    sp = Sprite(2, 2, 60)
    sp.lot(paving((170, 180, 176), 6, 12), border=((130, 140, 138), 1.4))
    for r in range(3):
        for c in range(2):
            x0, y0 = 0.14 + c * 0.88, 0.18 + r * 0.50
            solar_panel(sp, x0, y0, x0 + 0.78, y0 + 0.38, z=9.0, tilt=5.0)
    # casa de control
    sp.box(0.20, 1.62, 0.60, 1.88, 0, 18, top=flat_roof((150, 156, 166), 2), left=facade(concrete((226, 226, 222), 3), [("door", 14, 9, 14, {})]),
           right=facade(concrete((200, 200, 196), 4), [("win", 14, 11, 7, 6, {})]))
    # inversor + farola
    sp.box(1.50, 1.70, 1.66, 1.84, 0, 11, top=(200, 204, 210), left=(180, 186, 194), right=(140, 146, 156), ao=True)
    lamp(sp, 1.86, 1.86, 20)
    return sp


def torre_agua():
    sp = Sprite(1, 1, 96)
    sp.lot(paving((176, 182, 180), 7, 8), border=((136, 142, 140), 1.4))
    # patas
    d = ImageDraw.Draw(sp.img)
    for dx, dy in ((-0.17, -0.17), (0.17, -0.17), (-0.17, 0.17), (0.17, 0.17)):
        a = sp.P(0.5 + dx, 0.5 + dy, 0)
        bb = sp.P(0.5 + dx * 0.55, 0.5 + dy * 0.55, 42)
        d.line([tuple(a), tuple(bb)], fill=(118, 124, 134, 255), width=max(3, int(1.7 * K)))
    for z, f in ((14, 0.85), (28, 0.7)):
        pts = [sp.P(0.5 + dx * f, 0.5 + dy * f, z) for dx, dy in ((-0.17, -0.17), (0.17, -0.17), (0.17, 0.17), (-0.17, 0.17), (-0.17, -0.17))]
        d.line([tuple(p) for p in pts], fill=(150, 156, 166, 255), width=max(2, int(0.9 * K)))
    sp.box(0.38, 0.38, 0.62, 0.62, 0, 6, top=solid((196, 200, 206)), left=solid((178, 184, 192)), right=solid((140, 146, 156)), ao=True)
    # deposito
    sp.frustum(0.5, 0.5, 42, 15.5, 15.5, 22, (100, 168, 216), band=(7, 10, (232, 240, 248)), top_color=(150, 196, 232))
    sp.cone(0.5, 0.5, 64, 16, 10, (210, 222, 232))
    d = ImageDraw.Draw(sp.img)
    c = sp.P(0.5, 0.5, 78)
    r = 2.0 * K
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=(220, 60, 52, 255))
    bush(sp, 0.18, 0.84, 4.5, (66, 148, 72), 1)
    bush(sp, 0.86, 0.86, 4.0, (80, 160, 76), 2)
    return sp


def depuradora():
    sp = Sprite(2, 2, 56)
    _lot(sp, (160, 168, 166), 8, 12)
    # depositos circulares
    for (x, y, r) in ((0.62, 0.66, 20), (1.38, 0.66, 20), (1.00, 1.30, 20)):
        sp.cylinder(x, y, 0, r, 9, (200, 206, 210), top_color=(76, 160, 192), shadow=True)
        c = sp.P(x, y, 9)
        d = ImageDraw.Draw(sp.img)
        rr = r * K * 0.78
        d.ellipse([c[0] - rr, c[1] - rr * 0.5, c[0] + rr, c[1] + rr * 0.5], fill=(88, 176, 208, 255))
        d.ellipse([c[0] - rr * 0.5, c[1] - rr * 0.25, c[0] + rr * 0.1, c[1] - rr * 0.02], fill=(190, 230, 246, 150))
        sp.box(x - 0.01, y - 0.28, x + 0.01, y + 0.28, 9, 11, top=(130, 136, 146), left=(130, 136, 146), right=(100, 106, 116), ao=False, shadow=False)
    # edificio de control
    sp.box(1.30, 1.58, 1.84, 1.90, 0, 28, top=flat_roof((130, 138, 146), 4),
           left=facade(concrete((226, 230, 232), 5, 12), [("door", 22, 9, 17, {}), *window_row([40], 15, 9, 10)]),
           right=facade(concrete((196, 200, 202), 6, 12), [*window_row([14, 30], 15, 9, 10)]))
    # tuberias
    sp.box(0.30, 1.50, 1.20, 1.58, 3, 7, top=(108, 150, 176), left=(96, 138, 164), right=(70, 108, 132), ao=False)
    stack_pipe(sp, 0.30, 1.82, 0, 34, 2.8, (170, 176, 184), (56, 58, 64), (64, 150, 200), smoking=False)
    return sp


# ------------------------------------------------------------------------------------------------
def parque():
    sp = Sprite(1, 1, 64)
    sp.lot(grass_top((110, 176, 82), 11), border=((86, 144, 64), 1.4))
    sp.path(0.0, 0.44, 1.0, 0.56, paving((226, 214, 188), 9, 3.5))
    sp.path(0.44, 0.0, 0.56, 1.0, paving((226, 214, 188), 10, 3.5))
    sp.path(0.40, 0.40, 0.60, 0.60, paving((236, 224, 198), 12, 3.5))
    pine(sp, 0.20, 0.22, 0.95)
    tree(sp, 0.80, 0.22, 1.0, 5)
    bench(sp, 0.68, 0.40, "x")
    bush(sp, 0.50, 0.50, 3.2, (60, 140, 70), 3)
    flowers(sp, 0.50, 0.50, 6, seed=3, spread=0.05, z=4)
    tree(sp, 0.22, 0.78, 0.9, 7, greens=[(92, 160, 70), (110, 176, 78), (80, 148, 70), (128, 186, 86)])
    bush(sp, 0.78, 0.74, 5, (74, 156, 74), 9)
    flowers(sp, 0.78, 0.80, 8, seed=4, spread=0.12)
    lamp(sp, 0.38, 0.58, 20)
    return sp


def plaza():
    sp = Sprite(2, 2, 70)
    sp.lot(paving((226, 216, 196), 2, 10), border=((176, 166, 146), 1.4))
    sp.path(0.20, 0.20, 1.80, 1.80, paving((236, 226, 206), 3, 7), border=((196, 186, 166), 1.0))
    # fuente
    sp.cylinder(1.0, 1.0, 0, 26, 7, (226, 220, 206), top_color=(236, 232, 220), shadow=True)
    c = sp.P(1.0, 1.0, 7)
    d = ImageDraw.Draw(sp.img)
    rr = 22 * K
    d.ellipse([c[0] - rr, c[1] - rr * 0.5, c[0] + rr, c[1] + rr * 0.5], fill=(90, 178, 214, 255))
    d.ellipse([c[0] - rr * 0.6, c[1] - rr * 0.3, c[0] - rr * 0.05, c[1] - rr * 0.1], fill=(200, 238, 250, 150))
    sp.cylinder(1.0, 1.0, 7, 5, 18, (224, 218, 204), top_color=(236, 232, 220), shadow=False)
    sp.cylinder(1.0, 1.0, 25, 10, 4, (226, 220, 206), top_color=(110, 190, 220), shadow=False)
    c = sp.P(1.0, 1.0, 36)
    for a in np.linspace(0, math.pi, 7):
        pts = [tuple(sp.P(1.0, 1.0, 29) + [math.cos(a + math.pi) * 6 * K * t, -t * 14 * K * math.sin(a + 0.4)]) for t in np.linspace(0, 1, 6)]
        d.line(pts, fill=(200, 236, 250, 200), width=max(2, int(1.0 * K)))
    for (x, y, ax) in ((0.50, 1.00, "y"), (1.50, 1.00, "y"), (1.00, 1.55, "x")):
        bench(sp, x, y, ax)
    for (x, y) in ((0.30, 0.30), (1.70, 0.30), (0.30, 1.70), (1.70, 1.70)):
        sp.cylinder(x, y, 0, 6, 5, (206, 120, 86), top_color=(120, 82, 56), shadow=True)
        sp.blob(x, y, 8, 6, (74, 156, 74), 0.9, int(x * 10), shadow=False)
    tree(sp, 0.34, 0.50, 0.9, 5)
    tree(sp, 1.66, 0.50, 0.9, 6)
    lamp(sp, 0.58, 0.30, 22)
    lamp(sp, 1.42, 1.70, 22)
    return sp


# ------------------------------------------------------------------------------------------------
def _scaffold(sp, x0, y0, x1, y1, h, color=(176, 132, 82)):
    d = ImageDraw.Draw(sp.img)
    cw = max(2, int(1.0 * K))
    for (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        d.line([tuple(sp.P(x, y, 0)), tuple(sp.P(x, y, h))], fill=tuple(color) + (255,), width=cw + 1)
    for z in range(10, int(h), 14):
        pts = [tuple(sp.P(x, y, z)) for (x, y) in ((x0, y1), (x1, y1), (x1, y0))]
        d.line(pts, fill=tuple(shade_color(color, 1.1)) + (255,), width=cw)
    for z in (0, h):
        pass
    for (xa, ya, xb, yb) in ((x0, y1, x1, y1), (x1, y1, x1, y0)):
        d.line([tuple(sp.P(xa, ya, 0)), tuple(sp.P(xb, yb, h * 0.9))], fill=tuple(shade_color(color, 0.85)) + (255,), width=cw)


def _obra(n, with_crane):
    sp = Sprite(n, n, 100 if with_crane else 60, padx=40)
    sp.lot(solid((156, 120, 84), 0.10, 7 + n), border=((124, 92, 62), 1.4))
    sp.path(0.12 * n, 0.12 * n, n - 0.12 * n, n - 0.12 * n, solid((176, 140, 98), 0.08, 9))
    # estructura a medio hacer
    a, b = (0.22 * n, 0.22 * n), (n * 0.78, n * 0.72)
    sp.box(a[0], a[1], b[0], b[1], 0, 6, top=solid((190, 186, 178), 0.05), left=solid((176, 172, 164), 0.05), right=solid((140, 136, 130), 0.05))
    H = 24 if n == 1 else 38
    _scaffold(sp, a[0] + 0.02, a[1] + 0.02, b[0] - 0.02, b[1] - 0.02, H)
    # muros parciales
    sp.box(a[0] + 0.04, b[1] - 0.10, b[0] - 0.04, b[1] - 0.04, 6, H * 0.5, top=solid((200, 100, 70)),
           left=brick((200, 96, 66), (214, 200, 180), 10, 5, 3), right=brick((160, 70, 50), (200, 184, 166), 10, 5, 4), ao=False)
    # materiales
    sp.box(0.10 * n, 0.82 * n, 0.30 * n, 0.92 * n, 0, 6, top=brick((196, 84, 58), (210, 196, 180), 6, 3, 1),
           left=brick((190, 78, 54), (210, 196, 180), 6, 3, 2), right=brick((150, 60, 44), (200, 186, 170), 6, 3, 3))
    crate(sp, 0.44 * n, 0.90 * n, 0.07 * n + 0.03, 6, (170, 124, 72), seed=4)
    # valla a rayas
    d = ImageDraw.Draw(sp.img)
    for (p, q) in (((0.04, 0.96 * n), (0.96 * n, 0.96 * n)), ((0.96 * n, 0.04), (0.96 * n, 0.96 * n))):
        pass
    fence_line(sp, (0.06, 0.96 * n), (0.70 * n, 0.96 * n), 8, (236, 130, 40), n=int(10 * n))
    fence_line(sp, (0.06, 0.96 * n), (0.06, 0.60 * n), 8, (236, 130, 40), n=int(6 * n))
    if with_crane:
        cx, cy = 0.30 * n, 0.30 * n
        sp.box(cx - 0.05, cy - 0.05, cx + 0.05, cy + 0.05, 0, 3, top=(90, 94, 104), left=(80, 84, 94), right=(60, 64, 72), ao=True)
        for dx, dy in ((-0.03, -0.03), (0.03, -0.03), (-0.03, 0.03), (0.03, 0.03)):
            a1, a2 = sp.P(cx + dx, cy + dy, 3), sp.P(cx + dx, cy + dy, 84)
            d.line([tuple(a1), tuple(a2)], fill=(236, 190, 40, 255), width=max(2, int(1.0 * K)))
        for z in range(10, 84, 10):
            d.line([tuple(sp.P(cx - 0.03, cy - 0.03, z)), tuple(sp.P(cx + 0.03, cy + 0.03, z + 10))], fill=(236, 190, 40, 255), width=max(1, int(0.6 * K)))
        top = sp.P(cx, cy, 86)
        tip = sp.P(cx + 0.9, cy + 0.62, 86)
        back = sp.P(cx - 0.34, cy - 0.20, 86)
        d.line([tuple(back), tuple(tip)], fill=(240, 196, 44, 255), width=max(3, int(1.8 * K)))
        d.line([tuple(top), tuple(sp.P(cx + 0.45, cy + 0.31, 96))], fill=(200, 160, 30, 255), width=max(1, int(0.7 * K)))
        d.line([tuple(sp.P(cx + 0.45, cy + 0.31, 96)), tuple(tip)], fill=(200, 160, 30, 255), width=max(1, int(0.7 * K)))
        hook = sp.P(cx + 0.76, cy + 0.53, 86)
        d.line([tuple(hook), tuple(sp.P(cx + 0.76, cy + 0.53, 58))], fill=(40, 40, 44, 255), width=max(1, int(0.7 * K)))
        sp.box(cx - 0.40, cy - 0.23, cx - 0.30, cy - 0.17, 80, 88, top=(120, 124, 134), left=(110, 114, 124), right=(86, 90, 100), ao=False, shadow=False)
        sp.box(cx - 0.05, cy - 0.05, cx + 0.05, cy + 0.05, 80, 90, top=(230, 230, 232), left=(244, 200, 60), right=(200, 160, 40), ao=False, shadow=False)
    return sp


def obra_1():
    return _obra(1, False)


def obra_2():
    return _obra(2, True)


# --- Nuevas utilidades, especializaciones y transporte ---------------------------
def alcantarilla():
    sp = Sprite(1, 1, 56)
    _lot(sp, (156, 162, 152), 11, 8)
    sp.cylinder(0.45, 0.45, 0, 14, 14, (140, 150, 142), top_color=(88, 128, 86), shadow=True)
    sp.box(0.55, 0.55, 0.88, 0.88, 0, 22, top=flat_roof((110, 120, 112), 2),
           left=facade(concrete((178, 184, 174), 3), [("door", 10, 8, 14, {})]),
           right=facade(concrete((156, 162, 152), 4), [("win", 10, 12, 7, 6, {})]))
    stack_pipe(sp, 0.25, 0.78, 0, 32, 2.8, (130, 140, 130), (50, 56, 50), (110, 160, 90), smoking=False)
    return sp


def planta_residual():
    sp = Sprite(2, 2, 64)
    _lot(sp, (156, 168, 160), 12, 12)
    for (x, y) in ((0.62, 0.68), (1.38, 0.68)):
        sp.cylinder(x, y, 0, 21, 10, (190, 202, 196), top_color=(72, 148, 126), shadow=True)
        sp.box(x - 0.26, y - 0.02, x + 0.26, y + 0.02, 10, 12, top=(130, 140, 136), left=(120, 130, 126), right=(96, 106, 102), ao=False, shadow=False)
    b = (0.30, 1.32, 1.72, 1.84)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(concrete((214, 226, 220), 5, 12), [
        ("band", 22, 25, (76, 160, 130)),
        ("door", wx * 0.3, 11, 17, {}),
        *window_row([wx * 0.6, wx * 0.82], 14, 10, 9),
    ])
    right = facade(concrete((190, 204, 198), 6, 12), [("band", 22, 25, (64, 140, 114))])
    sp.box(*b, 0, 30, top=flat_roof((116, 136, 128), 4), left=left, right=right)
    tree(sp, 1.84, 1.24, 0.8, 4)
    return sp


def vertedero():
    sp = Sprite(2, 2, 60)
    sp.lot(solid((152, 132, 102), 0.09, 14), border=((116, 98, 72), 1.4))
    sp.cone(0.65, 0.72, 0, 24, 20, (142, 126, 98))
    sp.cone(1.22, 0.68, 0, 20, 17, (158, 138, 108))
    sp.cone(0.95, 1.12, 0, 18, 15, (130, 118, 96))
    sp.box(0.22, 1.42, 0.76, 1.82, 0, 22, top=corrugated((130, 120, 102), 4, 2),
           left=facade(corrugated((164, 150, 126), 4, 1), [("door", 18, 12, 16, {})]),
           right=corrugated((138, 126, 104), 4, 3))
    car(sp, 1.38, 1.56, "x", (232, 184, 48), roof=(240, 200, 70), length=0.44, width=0.22)
    crate(sp, 0.94, 1.66, 0.14, 9, (76, 140, 86), seed=6)
    crate(sp, 1.14, 1.72, 0.14, 9, (68, 116, 176), seed=7)
    fence_line(sp, (0.08, 1.90), (1.90, 1.90), 7, (176, 152, 116))
    return sp


def reciclaje():
    sp = Sprite(2, 2, 74)
    _lot(sp, (164, 176, 166), 15, 12)
    b = (0.24, 0.28, 1.66, 1.34)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    wall = lambda s: corrugated((216, 230, 218), 4.5, s)
    left = facade(wall(1), [
        ("band", 0, 5, (72, 156, 96)),
        ("band", 34, 38, (72, 156, 96)),
        ("door", wx * 0.35, 14, 20, {"color": (64, 140, 84)}),
        *window_row([wx * 0.68, wx * 0.86], 24, 11, 10),
    ])
    right = facade(wall(2), [
        ("band", 0, 5, (60, 136, 82)),
        ("band", 34, 38, (60, 136, 82)),
        *window_row([wy * 0.3, wy * 0.7], 24, 11, 10),
    ])
    sp.box(*b, 0, 42, top=flat_roof((84, 152, 98), 3), left=left, right=right)
    solar_panel(sp, 0.42, 0.46, 1.46, 0.96, z=43.0, tilt=4.0)
    for i, col in enumerate(((64, 136, 210), (76, 170, 90), (232, 190, 56))):
        crate(sp, 0.42 + i * 0.32, 1.66, 0.16, 10, col, seed=i + 1)
    tree(sp, 1.82, 1.60, 0.85, 8)
    return sp


def cine():
    sp = Sprite(1, 1, 78)
    _lot(sp, (182, 176, 184), 16, 8)
    b = (0.14, 0.14, 0.86, 0.76)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    wall = lambda s: stucco((212, 86, 78), s)
    left = facade(wall(1), [
        ("band", 0, 6, (90, 36, 42)),
        ("band", 36, 41, (244, 202, 78)),
        ("door", wx * 0.50, 14, 19, {"glass": True}),
        ("awn", wx * 0.50, 24, wx * 0.82, 7, {"colors": ((244, 196, 68), (180, 44, 48)), "stripes": 7}),
        ("sign", wx * 0.50, 35, wx * 0.70, 8, {"bg": (250, 236, 180), "fg": (180, 40, 44)}),
    ])
    right = facade(wall(2), [
        ("band", 0, 6, (76, 30, 36)),
        ("band", 36, 41, (220, 180, 66)),
        *window_row([wy * 0.32, wy * 0.68], 20, 9, 14),
    ])
    sp.box(*b, 0, 44, top=flat_roof((110, 48, 52), 2), left=left, right=right)
    sp.box(0.36, 0.68, 0.64, 0.78, 44, 56, top=(244, 202, 78), left=(230, 72, 68), right=(184, 54, 52), ao=False)
    lamp(sp, 0.18, 0.90, 20)
    lamp(sp, 0.82, 0.90, 20)
    return sp


def estadio():
    sp = Sprite(2, 2, 92)
    _lot(sp, (176, 180, 184), 17, 14)
    # Gradas exteriores y césped central
    sp.cylinder(1.0, 1.0, 0, 52, 28, (224, 228, 234), band=(14, 19, (64, 128, 210)), top_color=(196, 202, 212), shadow=True)
    sp.cylinder(1.0, 1.0, 28, 38, 4, (170, 178, 188), top_color=(82, 168, 74), shadow=False)
    c = sp.P(1.0, 1.0, 27)
    d = ImageDraw.Draw(sp.img)
    rx, ry = 34 * K, 17 * K
    d.ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], fill=(78, 168, 72, 255), outline=(245, 248, 245, 255), width=max(2, int(1.0 * K)))
    d.line([c[0], c[1] - ry * 0.85, c[0], c[1] + ry * 0.85], fill=(245, 248, 245, 230), width=max(2, int(0.8 * K)))
    # 4 torres de iluminación
    for (tx, ty) in ((0.24, 0.24), (1.76, 0.24), (0.24, 1.76), (1.76, 1.76)):
        sp.cylinder(tx, ty, 0, 1.4, 52, (160, 166, 176), shadow=False)
        sp.box(tx - 0.06, ty - 0.06, tx + 0.06, ty + 0.06, 52, 58, top=(255, 250, 210), left=(250, 244, 190), right=(220, 214, 160), ao=False, shadow=False)
    return sp


def escuela():
    sp = Sprite(2, 2, 86)
    _lot(sp, (196, 190, 176), 18, 12)
    sp.path(0.20, 1.36, 1.80, 1.88, grass_top((116, 178, 84), 5))
    wall = lambda s: brick((208, 134, 82), (236, 226, 210), 13, 6, s)
    b = (0.24, 0.24, 1.74, 1.22)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [
        ("band", 22, 24.5, (244, 238, 224)),
        *window_row([wx * 0.16, wx * 0.32, wx * 0.68, wx * 0.84], 12, 10, 12),
        *window_row([wx * 0.16, wx * 0.32, wx * 0.50, wx * 0.68, wx * 0.84], 34, 10, 12),
        ("door", wx * 0.50, 13, 19, {"color": (120, 74, 44)}),
    ])
    right = facade(wall(2), [
        ("band", 22, 24.5, (244, 238, 224)),
        *window_row([wy * 0.24, wy * 0.50, wy * 0.76], 12, 10, 12),
        *window_row([wy * 0.24, wy * 0.50, wy * 0.76], 34, 10, 12),
    ])
    sp.box(*b, 0, 44, top=False, left=left, right=right)
    sp.gable(*b, 44, 14, shingle((136, 68, 54), 9, 5.5, 4), wall(3), ridge="x", ov=0.05)
    car(sp, 0.66, 1.62, "x", (242, 192, 44), roof=(246, 204, 62), length=0.52, width=0.20)
    tree(sp, 1.56, 1.58, 0.9, 6)
    bush(sp, 1.24, 1.56, 4.5, (72, 156, 74), 3)
    return sp


def universidad():
    # Universidad mucho mas grande y de estilo neoclasico monumental (campus en U, portico, torre del reloj y cupula)
    sp = Sprite(2, 2, 165)
    sp.lot(grass_top((112, 170, 82), 19), border=((88, 138, 64), 1.4))
    sp.path(0.12, 0.12, 1.88, 1.88, paving((222, 214, 198), 8, 9))
    wall = lambda s: concrete((224, 214, 192), s, 12)
    wall_d = lambda s: concrete((202, 192, 172), s, 12)

    # Cuerpo principal clasico ancho y alto (z=0..64)
    b = (0.14, 0.16, 1.86, 1.18)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [
        ("band", 0, 5, (186, 174, 154)),
        ("band", 22, 25, (244, 238, 224)),
        ("band", 44, 47, (244, 238, 224)),
        *window_row([wx * f for f in (0.10, 0.22, 0.34, 0.66, 0.78, 0.90)], 13, 8.5, 11),
        *window_row([wx * f for f in (0.10, 0.22, 0.34, 0.66, 0.78, 0.90)], 34, 8.5, 11),
        *window_row([wx * f for f in (0.10, 0.22, 0.34, 0.50, 0.66, 0.78, 0.90)], 54, 8.5, 10),
        ("door", wx * 0.50, 18, 24, {"color": (96, 62, 40), "frame": (246, 240, 226)}),
    ])
    right = facade(wall_d(2), [
        ("band", 0, 5, (168, 158, 140)),
        ("band", 22, 25, (226, 220, 206)),
        ("band", 44, 47, (226, 220, 206)),
        *window_row([wy * f for f in (0.20, 0.50, 0.80)], 13, 9, 11),
        *window_row([wy * f for f in (0.20, 0.50, 0.80)], 34, 9, 11),
        *window_row([wy * f for f in (0.20, 0.50, 0.80)], 54, 9, 10),
    ])
    sp.box(*b, 0, 64, top=flat_roof((152, 144, 130), 2), left=left, right=right)
    sp.gable(*b, 64, 14, clay_tile((158, 72, 54), 7, 5.5, 3), wall(3), ridge="x", ov=0.04)

    # Alas laterales formando patio clasico (z=0..46)
    for ax0, ax1 in ((0.14, 0.56), (1.44, 1.86)):
        axw, ayw = (ax1 - ax0) * EDGE, 0.44 * EDGE
        al = facade(wall(4), [("band", 22, 25, (242, 236, 222)),
                              *window_row([axw * 0.32, axw * 0.68], 13, 8, 10),
                              *window_row([axw * 0.32, axw * 0.68], 34, 8, 10)])
        ar = facade(wall_d(5), [("band", 22, 25, (222, 216, 202)),
                                *window_row([ayw * 0.35, ayw * 0.65], 13, 8, 10),
                                *window_row([ayw * 0.35, ayw * 0.65], 34, 8, 10)])
        sp.box(ax0, 1.18, ax1, 1.62, 0, 44, top=flat_roof((148, 140, 128), 3), left=al, right=ar)
        sp.gable(ax0, 1.18, ax1, 1.62, 44, 9, clay_tile((158, 72, 54), 7, 5.5, 4), wall(6), ridge="y", ov=0.03)

    # Portico neoclasico con escalinata y columnas blancas delante del edificio principal
    sp.box(0.68, 1.16, 1.32, 1.38, 0, 4, top=solid((232, 224, 208)), left=solid((236, 228, 212)), right=solid((204, 196, 180)), ao=False)
    for cx in (0.72, 0.90, 1.10, 1.28):
        sp.cylinder(cx, 1.32, 4, 2.2, 40, (248, 244, 234), shadow=False)
    sp.box(0.68, 1.16, 1.32, 1.36, 44, 49, top=solid((242, 236, 222)), left=solid((246, 240, 226)), right=solid((212, 204, 190)), ao=False)

    # Gran torre clasica central y cupula de cobre patinado hasta z=132
    tb = (0.76, 0.44, 1.24, 0.92)
    sp.box(*tb, 70, 98, top=flat_roof((232, 224, 208), 4), left=wall(7), right=wall_d(8), ao=False, shadow=False)
    sp.cylinder(1.0, 0.68, 98, 20, 16, (238, 230, 214), top_color=(220, 212, 196), shadow=False)
    sp.cone(1.0, 0.68, 114, 21, 22, (74, 146, 132), shadow=False)

    tree(sp, 0.34, 1.76, 0.85, 4)
    tree(sp, 1.66, 1.76, 0.85, 7)
    return sp


def parada_bus():
    from new_buildings import draw_bus
    sp = Sprite(1, 1, 60)
    _lot(sp, (170, 174, 180), 20, 8)
    # Marquesina abierta amarillo-azul y poste indicador de linea (distinto a la central)
    sp.box(0.16, 0.14, 0.72, 0.42, 0, 21, top=flat_roof((238, 176, 44), 1),
           left=facade(solid((164, 212, 236), 0.03), [("band", 18, 21, (48, 118, 194))]),
           right=facade(solid((144, 192, 218), 0.03), [("band", 18, 21, (38, 96, 164))]))
    sp.cylinder(0.84, 0.30, 0, 1.2, 28, (64, 70, 82), shadow=False)
    sp.box(0.79, 0.26, 0.89, 0.34, 24, 33, top=(242, 186, 48), left=(46, 118, 196), right=(36, 94, 160), ao=False, shadow=False)
    bench(sp, 0.44, 0.36, "x")
    # Autobus urbano real largo en la parada (en vez de un coche)
    draw_bus(sp, 0.50, 0.74, "x", length=0.74, width=0.25, body=(234, 168, 42), roof=(248, 248, 250), stripe=(44, 114, 196))
    return sp


def metro():
    sp = Sprite(2, 2, 74)
    _lot(sp, (186, 190, 196), 21, 12)
    b = (0.28, 0.32, 1.68, 1.30)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    glass_w = lambda s: solid((156, 206, 234), 0.03, s)
    left = facade(glass_w(1), [
        ("band", 0, 5, (46, 88, 156)),
        ("band", 32, 37, (46, 88, 156)),
        ("door", wx * 0.50, 18, 22, {"glass": True}),
        ("sign", wx * 0.50, 35, 32, 7, {"bg": (38, 84, 168), "fg": (250, 250, 252)}),
    ])
    right = facade(glass_w(2), [
        ("band", 0, 5, (38, 74, 136)),
        ("band", 32, 37, (38, 74, 136)),
    ])
    sp.box(*b, 0, 38, top=flat_roof((56, 98, 164), 3), left=left, right=right)
    sp.gable(*b, 38, 10, standing_seam((74, 126, 196), 8, 2), glass_w(3), ridge="x", ov=0.04)
    tree(sp, 0.32, 1.64, 0.85, 5)
    tree(sp, 1.68, 1.64, 0.85, 6)
    bench(sp, 1.0, 1.66, "x")
    return sp


# --- Servicios pequenos (1x1) y nuevos edificios de ocio (1x1 y 2x2) ---------------
def puesto_policia():
    sp = Sprite(1, 1, 64)
    _lot(sp, ASPHALT, 22, 10)
    wall = lambda s: brick((92, 124, 186), (226, 230, 238), 13, 6, s)
    b = (0.18, 0.16, 0.82, 0.68)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [
        ("band", 22, 24, (236, 238, 244)),
        ("door", wx * 0.35, 11, 17, {"glass": True}),
        ("win", wx * 0.72, 13, 12, 11, {}),
        ("sign", wx * 0.5, 29, 22, 5, {"bg": (40, 70, 140), "fg": (250, 250, 250)}),
    ])
    right = facade(wall(2), [("band", 22, 24, (236, 238, 244)), ("win", wy * 0.5, 13, 11, 11, {})])
    sp.box(*b, 0, 32, top=flat_roof((132, 138, 150), 3), left=left, right=right)
    sp.cylinder(0.62, 0.42, 32, 2.5, 4, (60, 110, 240), top_color=(120, 170, 255), shadow=False)
    car(sp, 0.52, 0.84, "x", (244, 244, 248), light=(60, 110, 240))
    return sp


def reten_bomberos():
    sp = Sprite(1, 1, 68)
    _lot(sp, ASPHALT, 23, 10)
    wall = lambda s: brick((196, 72, 62), (230, 214, 200), 13, 6, s)
    b = (0.16, 0.16, 0.84, 0.68)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [
        ("band", 24, 26, (246, 242, 232)),
        ("door", wx * 0.50, 18, 19, {"color": (220, 224, 230)}),
    ])
    right = facade(wall(2), [("band", 24, 26, (246, 242, 232)), ("win", wy * 0.5, 14, 11, 11, {})])
    sp.box(*b, 0, 34, top=flat_roof((128, 54, 48), 3), left=left, right=right)
    car(sp, 0.52, 0.84, "x", (224, 52, 44), roof=(240, 240, 244), length=0.44, width=0.19, light=(240, 70, 60))
    return sp


def consultorio():
    sp = Sprite(1, 1, 68)
    _lot(sp, (210, 214, 212), 24, 10)
    wall = lambda s: concrete((238, 242, 244), s, 12)
    b = (0.16, 0.16, 0.84, 0.70)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [
        ("band", 22, 24, (92, 168, 214)),
        ("door", wx * 0.35, 11, 17, {"glass": True}),
        ("win", wx * 0.72, 13, 12, 11, {}),
        ("sign", wx * 0.50, 31, 18, 6, {"bg": (250, 250, 250), "fg": (214, 44, 52)}),
    ])
    right = facade(wall(2), [("band", 22, 24, (92, 168, 214)), ("win", wy * 0.5, 13, 11, 11, {})])
    sp.box(*b, 0, 34, top=flat_roof((150, 162, 170), 3), left=left, right=right)
    bush(sp, 0.24, 0.86, 4.2, (66, 148, 74), 3)
    bush(sp, 0.78, 0.86, 4.2, (76, 158, 78), 4)
    return sp


def kiosco():
    sp = Sprite(1, 1, 60)
    sp.lot(grass_top((116, 178, 84), 25), border=((88, 146, 66), 1.4))
    sp.path(0.16, 0.16, 0.84, 0.84, paving((228, 216, 192), 4, 5))
    sp.cylinder(0.50, 0.48, 0, 15, 20, (244, 232, 224), band=(10, 14, (232, 112, 136)), top_color=(236, 136, 156), shadow=True)
    sp.cone(0.50, 0.48, 20, 18, 14, (226, 92, 118))
    bench(sp, 0.26, 0.78, "x")
    tree(sp, 0.80, 0.24, 0.75, 5)
    return sp


def cancha_basket():
    sp = Sprite(1, 1, 56)
    _lot(sp, (176, 180, 184), 26, 8)
    sp.path(0.12, 0.16, 0.88, 0.84, solid((212, 114, 66), 0.04, 3), border=((246, 246, 246), 1.2))
    # Tableros y canastas
    for (x, y) in ((0.18, 0.50), (0.82, 0.50)):
        sp.cylinder(x, y, 0, 1.0, 22, (110, 116, 126), shadow=False)
        sp.box(x - 0.03, y - 0.08, x + 0.03, y + 0.08, 18, 25, top=(248, 248, 250), left=(248, 248, 250), right=(220, 90, 60), ao=False, shadow=False)
    lamp(sp, 0.14, 0.88, 20)
    lamp(sp, 0.86, 0.88, 20)
    return sp


def fuente():
    sp = Sprite(1, 1, 60)
    sp.lot(paving((222, 214, 196), 27, 7), border=((176, 168, 150), 1.4))
    sp.cylinder(0.50, 0.50, 0, 18, 7, (226, 220, 206), top_color=(88, 178, 216), shadow=True)
    sp.cylinder(0.50, 0.50, 7, 5, 15, (232, 226, 214), top_color=(110, 196, 228), shadow=False)
    sp.cylinder(0.50, 0.50, 22, 9, 4, (226, 220, 206), top_color=(126, 206, 236), shadow=False)
    for (x, y) in ((0.20, 0.20), (0.80, 0.20), (0.20, 0.80), (0.80, 0.80)):
        bush(sp, x, y, 4.2, (68, 154, 74), int(x * 10 + y * 5))
    return sp


def cancha_futbol():
    sp = Sprite(2, 2, 64)
    _lot(sp, (166, 172, 168), 28, 12)
    sp.path(0.18, 0.24, 1.82, 1.76, grass_top((76, 168, 72), 6), border=((246, 248, 246), 1.6))
    # Gradas laterales y porterias
    sp.box(0.24, 0.08, 1.76, 0.20, 0, 14, top=(210, 216, 224), left=(190, 198, 208), right=(160, 168, 178))
    sp.box(0.22, 0.82, 0.30, 1.18, 0, 12, top=(248, 248, 250), left=(244, 244, 248), right=(218, 220, 226), ao=False, shadow=False)
    sp.box(1.70, 0.82, 1.78, 1.18, 0, 12, top=(248, 248, 250), left=(244, 244, 248), right=(218, 220, 226), ao=False, shadow=False)
    for (tx, ty) in ((0.14, 0.14), (1.86, 0.14), (0.14, 1.86), (1.86, 1.86)):
        lamp(sp, tx, ty, 26)
    return sp


def teatro():
    sp = Sprite(2, 2, 92)
    _lot(sp, (198, 188, 178), 29, 12)
    wall = lambda s: stucco((198, 92, 74), s)
    b = (0.26, 0.24, 1.74, 1.36)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [
        ("band", 0, 6, (120, 48, 42)),
        ("band", 40, 45, (244, 206, 96)),
        ("door", wx * 0.50, 20, 24, {"color": (128, 36, 36)}),
        ("awn", wx * 0.50, 28, wx * 0.65, 8, {"colors": ((244, 196, 68), (176, 40, 44)), "stripes": 7}),
        *window_row([wx * 0.18, wx * 0.82], 22, 12, 16),
    ])
    right = facade(wall(2), [
        ("band", 0, 6, (104, 42, 36)),
        ("band", 40, 45, (222, 186, 82)),
        *window_row([wy * 0.25, wy * 0.50, wy * 0.75], 22, 11, 15),
    ])
    sp.box(*b, 0, 48, top=flat_roof((126, 56, 48), 2), left=left, right=right)
    sp.gable(0.36, 0.34, 1.64, 1.26, 48, 16, clay_tile((156, 68, 54), 7, 5.5, 3), wall(3), ridge="y", ov=0.04)
    lamp(sp, 0.36, 1.72, 22)
    lamp(sp, 1.64, 1.72, 22)
    return sp


def parque_atracciones():
    sp = Sprite(2, 2, 98)
    sp.lot(paving((218, 204, 184), 30, 10), border=((176, 158, 134), 1.4))
    # Carpa de circo / tiovivo colorido
    sp.cylinder(0.68, 0.78, 0, 24, 22, (244, 236, 218), band=(10, 16, (226, 72, 68)), top_color=(236, 186, 64), shadow=True)
    sp.cone(0.68, 0.78, 22, 26, 20, (226, 72, 68))
    # Torre / noria luminosa
    sp.box(1.30, 0.44, 1.56, 0.70, 0, 10, top=(96, 136, 196), left=(84, 120, 178), right=(66, 96, 148))
    sp.cylinder(1.43, 0.57, 10, 4, 46, (242, 186, 54), top_color=(250, 210, 86), shadow=True)
    sp.cone(1.43, 0.57, 56, 12, 14, (72, 152, 224), shadow=False)
    for (x, y) in ((0.36, 1.58), (1.62, 1.58)):
        tree(sp, x, y, 0.85, int(x * 10))
    bench(sp, 1.00, 1.66, "x")
    return sp


INDUSTRY = [fab_metal, fab_minerales, fab_agro]
UTILITIES = [planta_electrica, planta_solar, torre_agua, depuradora, alcantarilla, planta_residual, vertedero, reciclaje]
PARKS = [parque, plaza, cine, estadio, escuela, universidad, parada_bus, metro,
         puesto_policia, reten_bomberos, consultorio, kiosco, cancha_basket, fuente, cancha_futbol, teatro, parque_atracciones]
OBRAS = [obra_1, obra_2]
