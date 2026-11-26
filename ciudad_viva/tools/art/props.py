"""Objetos pequenos reutilizables: arboles, arbustos, chimeneas, farolas, cajas, bancos..."""
import math
import numpy as np
from PIL import ImageDraw
from engine import K, noise, shade_color
from textures import solid

GREENS = [(74, 150, 70), (92, 168, 74), (60, 134, 76), (110, 176, 82)]


def tree(sp, x, y, s=1.0, seed=0, greens=None, trunk=(112, 78, 50), z=0.0):
    """Arbol de copa redonda con 3 volumenes de follaje."""
    g = greens or GREENS
    rng = np.random.default_rng(seed)
    sp.cylinder(x, y, z, 2.2 * s, 15 * s, trunk, band=None, shadow=False)
    sp.add_shadow_ellipse(sp.P(x, y, z)[0], sp.P(x, y, z)[1], 12 * s * K, 6.2 * s * K, 16 * s)
    sp.blob(x - 0.02, y - 0.01, z + 17 * s, 10.5 * s, g[1], 0.92, seed + 1, shadow=False)
    sp.blob(x + 0.05, y + 0.04, z + 13 * s, 10.0 * s, g[0], 0.92, seed + 2, shadow=False)
    sp.blob(x - 0.01, y + 0.05, z + 23 * s, 8.5 * s, g[3], 0.92, seed + 3, shadow=False)


def pine(sp, x, y, s=1.0, color=(52, 118, 78), z=0.0):
    sp.cylinder(x, y, z, 1.8 * s, 8 * s, (100, 70, 46), shadow=False)
    sp.add_shadow_ellipse(sp.P(x, y, z)[0], sp.P(x, y, z)[1], 10 * s * K, 5 * s * K, 18 * s)
    for i, (r, h, dz) in enumerate([(12, 14, 5), (9.5, 13, 14), (7, 12, 22)]):
        sp.cone(x, y, z + dz * s, r * s, h * s, shade_color(color, 1.0 + 0.06 * i), shadow=False)


def bush(sp, x, y, r=6.0, color=(70, 150, 72), seed=0, z=0.0, shadow=True):
    sp.blob(x, y, z + r * 0.7, r, color, 0.85, seed, variation=0.14, shadow=shadow)


def flowers(sp, x, y, n=7, colors=((240, 90, 110), (250, 220, 90), (255, 255, 255)), spread=0.14, seed=0, z=0.0):
    rng = np.random.default_rng(seed)
    d = ImageDraw.Draw(sp.img)
    for i in range(n):
        px = x + (rng.random() - 0.5) * spread * 2
        py = y + (rng.random() - 0.5) * spread * 2
        c = sp.P(px, py, z + 4)
        r = (0.9 + rng.random() * 0.5) * K
        col = colors[i % len(colors)]
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=tuple(col) + (255,))


def smoke(sp, x, y, z):
    sp.smoke.append(sp.base_xy(x, y, z))


def chimney(sp, x, y, z0, h, color=(150, 80, 62), size=0.05, cap=(60, 56, 58), smoking=True):
    sp.box(x - size, y - size, x + size, y + size, z0, z0 + h, top=cap, left=color, right=color, ao=False, shadow=False)
    if smoking:
        smoke(sp, x, y, z0 + h + 2)


def lamp(sp, x, y, h=22, color=(60, 64, 72), glow=(255, 236, 170)):
    sp.cylinder(x, y, 0, 0.9, h, color, shadow=False)
    c = sp.P(x, y, h + 2)
    d = ImageDraw.Draw(sp.img)
    r = 2.4 * K
    d.ellipse([c[0] - r * 2.2, c[1] - r * 2.2, c[0] + r * 2.2, c[1] + r * 2.2], fill=tuple(glow) + (40,))
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=tuple(glow) + (255,), outline=(70, 70, 70, 255))


def crate(sp, x, y, s=0.12, h=7, color=(176, 128, 74), z=0.0, seed=0):
    sp.box(x - s, y - s, x + s, y + s, z, z + h, top=solid(shade_color(color, 1.08), 0.05, seed),
           left=solid(color, 0.06, seed + 1), right=solid(shade_color(color, 0.85), 0.06, seed + 2), ao=True)


def barrel(sp, x, y, color=(200, 70, 56), h=9, r=3.2):
    sp.cylinder(x, y, 0, r, h, color, band=(h * 0.3, h * 0.38, shade_color(color, 0.7)), shadow=True)


def bench(sp, x, y, axis="x", color=(130, 90, 56)):
    if axis == "x":
        sp.box(x - 0.16, y - 0.04, x + 0.16, y + 0.04, 3.5, 5.0, top=color, left=color, right=shade_color(color, 0.8), ao=False)
        sp.box(x - 0.15, y - 0.05, x + 0.15, y - 0.03, 5, 10, top=color, left=color, right=shade_color(color, 0.8), ao=False, shadow=False)
        for dx in (-0.13, 0.13):
            sp.box(x + dx - 0.02, y - 0.03, x + dx + 0.02, y + 0.03, 0, 3.5, top=(50, 50, 56), left=(60, 60, 66), right=(40, 40, 46), ao=False, shadow=False)
    else:
        sp.box(x - 0.04, y - 0.16, x + 0.04, y + 0.16, 3.5, 5.0, top=color, left=color, right=shade_color(color, 0.8), ao=False)
        sp.box(x - 0.05, y - 0.15, x - 0.03, y + 0.15, 5, 10, top=color, left=color, right=shade_color(color, 0.8), ao=False, shadow=False)


def fence_line(sp, p0, p1, h=7, color=(250, 248, 240), n=None, post=0.9):
    """Cerca de estacas entre dos puntos (x,y en casillas)."""
    d = ImageDraw.Draw(sp.img)
    (x0, y0), (x1, y1) = p0, p1
    length = math.hypot(x1 - x0, y1 - y0)
    n = n or max(2, int(length * 7))
    for i in range(n + 1):
        t = i / n
        a = sp.P(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 0)
        b = sp.P(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h)
        d.line([tuple(a), tuple(b)], fill=tuple(color) + (255,), width=max(2, int(post * K)))
    for z in (2.0, h - 1.8):
        a, b = sp.P(x0, y0, z), sp.P(x1, y1, z)
        d.line([tuple(a), tuple(b)], fill=tuple(shade_color(color, 0.92)) + (255,), width=max(2, int(0.8 * K)))


def stack_pipe(sp, x, y, z0, h, r=3.0, color=(158, 160, 168), top=(60, 60, 66), stripe=(210, 70, 56), smoking=True):
    sp.cylinder(x, y, z0, r, h, color, top_color=top, band=(h * 0.72, h * 0.84, stripe), shadow=True)
    if smoking:
        smoke(sp, x, y, z0 + h + 1)


def solar_panel(sp, x0, y0, x1, y1, z=8.0, tilt=5.0):
    """Panel solar inclinado: marco claro + celdas azules."""
    from textures import _arr, _img
    def cells(w, h):
        a = _arr(w, h, (34, 62, 118), 0.04, 5, 1.2)
        nx, ny = 6, 4
        for i in range(1, nx):
            xx = int(w * i / nx)
            a[:, max(0, xx - 1):xx + 1, :3] *= 0.45
        for j in range(1, ny):
            yy = int(h * j / ny)
            a[max(0, yy - 1):yy + 1, :, :3] *= 0.45
        g = np.linspace(1.18, 0.9, h, dtype=np.float32)[:, None, None]
        a[..., :3] *= g
        a[:3, :, :3] = 0.82
        a[-3:, :, :3] = 0.82
        a[:, :3, :3] = 0.82
        a[:, -3:, :3] = 0.82
        return _img(a)
    A = sp.P(x0, y0, z + tilt)
    U = sp.P(x1, y0, z + tilt) - A
    V = sp.P(x0, y1, z) - A
    t = sp._tex(cells, (x1 - x0) * 71.55, (y1 - y0) * 71.55)
    sp.quad(A, U, V, t, (1.05, 1.05, 1.1), 0.0, grad=0.0)
    # patas
    d = ImageDraw.Draw(sp.img)
    for xx in (x0 + 0.05, x1 - 0.05):
        a, b = sp.P(xx, y1 - 0.02, z), sp.P(xx, y1 - 0.02, 0)
        d.line([tuple(a), tuple(b)], fill=(90, 94, 104, 255), width=max(2, int(0.9 * K)))
    sp.add_shadow_box(x0, y0, x1, y1, z * 0.8)


def car(sp, x, y, axis="x", body=(210, 60, 52), roof=None, length=0.36, width=0.18, glass=(120, 168, 206), z=0.0, light=None):
    """Coche sencillo con carroceria, cabina de cristal y ruedas."""
    roof = roof or shade_color(body, 1.08)
    if axis == "x":
        lx, ly = length / 2, width / 2
    else:
        lx, ly = width / 2, length / 2
    wheel = (36, 36, 40)
    for sxx in (-1, 1):
        for syy in (-1, 1):
            px_, py_ = x + sxx * lx * 0.62, y + syy * ly * 0.62
            if axis == "y":
                px_, py_ = x + sxx * lx * 0.86, y + syy * ly * 0.62
            sp.box(px_ - 0.025, py_ - 0.025, px_ + 0.025, py_ + 0.025, z, z + 3, top=wheel, left=wheel, right=wheel, ao=False, shadow=False)
    sp.box(x - lx, y - ly, x + lx, y + ly, z + 1.5, z + 6.5, top=solid(shade_color(body, 1.08), 0.02), left=solid(body, 0.02),
           right=solid(shade_color(body, 0.8), 0.02), ao=False)
    if axis == "x":
        cx0, cx1, cy0, cy1 = x - lx * 0.45, x + lx * 0.55, y - ly * 0.82, y + ly * 0.82
    else:
        cx0, cx1, cy0, cy1 = x - lx * 0.82, x + lx * 0.82, y - ly * 0.45, y + ly * 0.55
    sp.box(cx0, cy0, cx1, cy1, z + 6.5, z + 11.5, top=solid(roof, 0.02), left=solid(glass, 0.02), right=solid(shade_color(glass, 0.78), 0.02),
           ao=False, shadow=False)
    if light:
        sp.box(x - 0.05, y - 0.03, x + 0.05, y + 0.03, z + 11.5, z + 13, top=light, left=light, right=shade_color(light, 0.7), ao=False, shadow=False)
