"""Generador procedural de sprites isometricos para los 8 biomas tematicos de Ciudad Viva:

- 96 viviendas tematicas (1x1 casilla, niveles 1, 2 y 3 x 4 disenos para cada uno de los 8 biomas):
    casa_<biome>_<lv>_<d>_1  (nieve, montana, desierto, playa, indigena, griega, fantasma, cyberpunk)
- 8 parques / plazas / ocio tematicos (2x2 casillas):
    plaza_hielo, mirador_montana, oasis_desierto, paseo_playa,
    plaza_totem, agora_griega, jardin_espectral, plaza_holo
"""
import math
import numpy as np
from PIL import Image, ImageDraw

from engine import Sprite, K, EDGE, shade_color, noise
from textures import (
    _arr, _img, solid, stucco, brick, siding, concrete, shingle, clay_tile,
    flat_roof, grass_top, paving, facade, window_row,
)
from props import tree, pine, bush, flowers, chimney, bench, fence_line

# Escala arquitectonica base (coherente con buildings_a.py)
DOOR_W = 8.0
DOOR_H = 14.5
FLOOR_H = 17.0
WIN_W = 7.5
WIN_H = 9.5


# ==============================================================================
# Texturas procedurales especificas de bioma
# ==============================================================================
def snow_tex(base=(240, 247, 255), seed=0):
    """Nieve fresca con brillos suaves y depresiones azuladas."""
    def fn(w, h):
        a = _arr(w, h, base, 0.04, seed, 3.2)
        n = noise(w, h, 5.0 * K, seed + 17)
        a[..., 0] *= 0.94 + 0.06 * n
        a[..., 1] *= 0.96 + 0.04 * n
        a[..., 2] *= 0.99 + 0.01 * n
        return _img(a)
    return fn


def ice_tex(base=(170, 224, 248), seed=0):
    """Superficie de hielo glacial pulido con vetas y marcas de patinaje."""
    def fn(w, h):
        a = _arr(w, h, base, 0.05, seed, 4.0)
        img = _img(a)
        if w > 24 and h > 24:
            d = ImageDraw.Draw(img)
            rng = np.random.default_rng(seed + 41)
            for _ in range(14):
                x0, y0 = int(rng.integers(0, w)), int(rng.integers(0, h))
                x1, y1 = x0 + int(rng.integers(-w // 3, w // 3)), y0 + int(rng.integers(-h // 4, h // 4))
                d.line([(x0, y0), (x1, y1)], fill=(235, 250, 255, 110), width=max(1, int(0.6 * K)))
            for _ in range(5):
                cx, cy = int(rng.integers(w // 6, 5 * w // 6)), int(rng.integers(h // 6, 5 * h // 6))
                rx, ry = int(rng.integers(int(6 * K), int(16 * K))), int(rng.integers(int(4 * K), int(10 * K)))
                d.arc([cx - rx, cy - ry, cx + rx, cy + ry], 15, 210, fill=(255, 255, 255, 145), width=max(1, int(0.55 * K)))
        return img
    return fn


def stone_masonry_tex(base=(136, 132, 126), mortar=(92, 88, 84), bw=11.0, bh=6.5, seed=0):
    """Mamposteria alpina de piedra irregular."""
    return brick(base, mortar=mortar, bw=bw, bh=bh, seed=seed)


def timber_log_tex(base=(136, 88, 52), seed=0):
    """Tablones/troncos nordicos horizontales con vetas oscuras."""
    return siding(base, board=4.5, seed=seed)


def adobe_tex(base=(216, 154, 102), seed=0):
    """Estuco de adobe calido del canon con textura terrosa."""
    def fn(w, h):
        a = _arr(w, h, base, 0.07, seed, 3.0)
        n = noise(w, h, 7.0 * K, seed + 19)
        a[..., :3] *= (0.92 + 0.16 * n)[..., None]
        return _img(a)
    return fn


def sand_tex(base=(232, 206, 150), seed=0):
    """Arena dorada de playa/desierto con ondulaciones."""
    def fn(w, h):
        a = _arr(w, h, base, 0.06, seed, 2.8)
        yy = np.arange(h, dtype=np.float32)[:, None] / max(1.0, 4.5 * K)
        rip = 0.96 + 0.05 * np.sin(yy * math.pi * 2.0)
        a[..., :3] *= rip[..., None]
        return _img(a)
    return fn


def thatch_tex(base=(196, 160, 90), seed=0):
    """Techo de palma/paja trenzada costera."""
    def fn(w, h):
        a = _arr(w, h, base, 0.07, seed, 2.2)
        xs = np.arange(w, dtype=np.float32)[None, :]
        reeds = 0.88 + 0.22 * np.sin(xs / max(1.0, 1.3 * K) * math.pi)
        a[..., :3] *= reeds[..., None]
        BH = max(4, int(5.5 * K))
        for y in range(BH, h, BH):
            a[y - max(1, int(0.8 * K)):y, :, :3] *= 0.72
        return _img(a)
    return fn


def tribal_weave_tex(base=(174, 126, 70), band_col=(184, 62, 46), seed=0):
    """Techo ceremonial tejido con cenefa ocre-rojiza."""
    def fn(w, h):
        a = _arr(w, h, base, 0.06, seed, 2.0)
        xs = np.arange(w, dtype=np.float32)[None, :]
        a[..., :3] *= (0.90 + 0.18 * np.sin(xs / max(1.0, 1.6 * K) * math.pi))[..., None]
        y0, y1 = int(h * 0.72), int(h * 0.88)
        bc = np.array(band_col[:3], dtype=np.float32) / 255.0
        a[y0:y1, :, :3] = a[y0:y1, :, :3] * 0.25 + bc[None, None, :] * 0.75
        return _img(a)
    return fn


def marble_tex(base=(244, 242, 236), vein=(204, 210, 220), seed=0):
    """Marmol clasico blanco con vetas sutiles y juntas de sillares."""
    def fn(w, h):
        a = _arr(w, h, base, 0.025, seed, 4.0)
        n = noise(w, h, 8.0 * K, seed + 29)
        vc = np.array(vein[:3], dtype=np.float32) / 255.0
        vm = np.clip((np.abs(n - 0.5) < 0.035).astype(np.float32) * 0.5, 0, 1)
        a[..., :3] = a[..., :3] * (1 - vm[..., None]) + vc[None, None, :] * vm[..., None]
        BH = max(4, int(7.5 * K))
        for y in range(BH, h, BH):
            a[y:y + max(1, int(0.45 * K)), :, :3] *= 0.88
        return _img(a)
    return fn


def gothic_slate_tex(base=(62, 64, 78), seed=0):
    """Piedra/pizarra gotica oscura con vetas de musgo espectral."""
    return brick(base, mortar=(40, 42, 52), bw=10.0, bh=5.5, seed=seed)


def cyber_panel_tex(base=(32, 36, 48), seed=0):
    """Paneles oscuros de basalto y titanio con juntas tecnologicas."""
    return concrete(base, seed=seed, panel=9.0)


# ==============================================================================
# Helpers geometricos y ornamentales reutilizables
# ==============================================================================
def _arch_windows_fn(xs_fracs, width_px, zc, ww, wh, frame=(50, 52, 62),
                     glass_top=(140, 248, 228), glass_bot=(56, 174, 170),
                     glow=None, pointed=False):
    """Dibuja ventanas en arco (goticas apuntadas o de medio punto) sobre una cara."""
    def draw_fn(img, w, h):
        d = ImageDraw.Draw(img)
        for xf in xs_fracs:
            cx = int(width_px * xf * K)
            W_ = int(ww * K)
            H_ = int(wh * K)
            x0, x1 = cx - W_ // 2, cx + W_ // 2
            y1 = int(h - (zc - wh * 0.5) * K)
            y0 = y1 - H_
            arch_h = int(W_ * 0.55)
            ym = y0 + arch_h
            if glow:
                pad = max(3, int(2.2 * K))
                d.ellipse([x0 - pad, y0 - pad, x1 + pad, y1 + pad], fill=tuple(glow) + (55,))
            # Marco exterior
            if pointed:
                pts = [(x0, y1), (x0, ym), (cx, y0), (x1, ym), (x1, y1)]
                d.polygon(pts, fill=tuple(frame) + (255,))
                f = max(2, int(0.9 * K))
                ipts = [(x0 + f, y1 - f), (x0 + f, ym), (cx, y0 + f), (x1 - f, ym), (x1 - f, y1 - f)]
                d.polygon(ipts, fill=tuple(glass_bot) + (255,))
                ipts_top = [(x0 + f, ym), (cx, y0 + f), (x1 - f, ym), (x1 - f, (ym + y1) // 2), (x0 + f, (ym + y1) // 2)]
                d.polygon(ipts_top, fill=tuple(glass_top) + (255,))
                d.line([(cx, y0 + f), (cx, y1 - f)], fill=tuple(frame) + (255,), width=max(1, int(0.7 * K)))
            else:
                d.rectangle([x0, ym, x1, y1], fill=tuple(frame) + (255,))
                d.pieslice([x0, y0, x1, y0 + W_], 180, 360, fill=tuple(frame) + (255,))
                f = max(2, int(0.9 * K))
                d.rectangle([x0 + f, ym, x1 - f, y1 - f], fill=tuple(glass_bot) + (255,))
                d.pieslice([x0 + f, y0 + f, x1 - f, y0 + W_ - f], 180, 360, fill=tuple(glass_top) + (255,))
    return ("fn", draw_fn)


def _icicle_eaves(sp, x0, y0, x1, y1, zr, n=6):
    """Carambanos de hielo colgando bajo los aleros frontales (+y y +x)."""
    d = ImageDraw.Draw(sp.img)
    for i in range(n):
        t = (i + 0.5) / n
        # Cara +y
        px = x0 + (x1 - x0) * t
        a = sp.P(px, y1 + 0.04, zr - 2.0)
        b = sp.P(px + 0.025, y1 + 0.04, zr - 2.0)
        tip = sp.P(px + 0.012, y1 + 0.04, zr - 6.2 - (i % 2) * 2.2)
        d.polygon([tuple(a), tuple(b), tuple(tip)], fill=(214, 242, 255, 240))
        # Cara +x
        py = y0 + (y1 - y0) * t
        a = sp.P(x1 + 0.04, py, zr - 2.0)
        b = sp.P(x1 + 0.04, py + 0.025, zr - 2.0)
        tip = sp.P(x1 + 0.04, py + 0.012, zr - 6.0 - ((i + 1) % 2) * 2.0)
        d.polygon([tuple(a), tuple(b), tuple(tip)], fill=(182, 220, 242, 240))


def _vigas(sp, x0, y0, x1, y1, z, n=4, col=(106, 68, 42)):
    """Vigas de madera sobresalientes tipicas de la arquitectura Pueblo/adobe."""
    d = ImageDraw.Draw(sp.img)
    w = max(2, int(1.3 * K))
    for i in range(n):
        t = (i + 0.6) / (n + 0.2)
        px = x0 + (x1 - x0) * t
        p0, p1 = sp.P(px, y1, z), sp.P(px, y1 + 0.045, z)
        d.line([tuple(p0), tuple(p1)], fill=tuple(col) + (255,), width=w)
        py = y0 + (y1 - y0) * t
        q0, q1 = sp.P(x1, py, z), sp.P(x1 + 0.045, py, z)
        d.line([tuple(q0), tuple(q1)], fill=tuple(shade_color(col, 0.8)) + (255,), width=w)


def _snow_pine(sp, x, y, s=1.0, z=0.0):
    """Pino alpino cubierto de capas de nieve blanca."""
    sp.cylinder(x, y, z, 1.9 * s, 9 * s, (96, 66, 44), shadow=False)
    sp.add_shadow_ellipse(sp.P(x, y, z)[0], sp.P(x, y, z)[1], 10 * s * K, 5 * s * K, 19 * s)
    for r, h, dz, col in (
        (12.0, 13.0, 6.0, (44, 96, 72)),
        (10.8, 7.5, 11.5, (238, 246, 255)),
        (9.5, 12.0, 14.5, (52, 110, 82)),
        (8.4, 7.0, 19.5, (244, 250, 255)),
        (6.8, 11.0, 22.5, (60, 122, 92)),
        (5.5, 6.5, 27.0, (248, 252, 255)),
    ):
        sp.cone(x, y, z + dz * s, r * s, h * s, col, shadow=False)


def _palm_tree(sp, x, y, s=1.0, lean=(0.06, 0.03), z=0.0, seed=0):
    """Palmera tropical/datilera con tronco curvado y penacho de frondas."""
    d = ImageDraw.Draw(sp.img)
    c0 = sp.P(x, y, z)
    sp.add_shadow_ellipse(c0[0], c0[1], 11 * s * K, 5.5 * s * K, 22 * s)
    segs = 6
    pts = []
    for i in range(segs + 1):
        t = i / segs
        px = x + lean[0] * s * (t ** 1.4)
        py = y + lean[1] * s * (t ** 1.4)
        pz = z + 26.0 * s * t
        pts.append((px, py, pz))
    for i in range(segs):
        p0 = sp.P(*pts[i])
        p1 = sp.P(*pts[i + 1])
        w = max(2, int((2.8 - 0.28 * i) * s * K))
        col = (142, 102, 66) if i % 2 == 0 else (122, 86, 54)
        d.line([tuple(p0), tuple(p1)], fill=col + (255,), width=w)
    tx, ty, tz = pts[-1]
    top = sp.P(tx, ty, tz)
    rng = np.random.default_rng(seed + 3)
    greens = [(66, 152, 68), (84, 172, 76), (54, 134, 64), (104, 186, 82)]
    for i in range(7):
        ang = i * (2 * math.pi / 7) + rng.random() * 0.25
        rad = (12.0 + rng.random() * 2.5) * s * K
        mid = (top[0] + math.cos(ang) * rad * 0.55, top[1] + math.sin(ang) * rad * 0.30 - 4.0 * s * K)
        tip = (top[0] + math.cos(ang) * rad, top[1] + math.sin(ang) * rad * 0.52 + 3.5 * s * K)
        perp = (-math.sin(ang) * 2.2 * s * K, math.cos(ang) * 1.3 * s * K)
        col = greens[i % len(greens)]
        d.polygon([tuple(top), (mid[0] + perp[0], mid[1] + perp[1]), tip, (mid[0] - perp[0], mid[1] - perp[1])],
                  fill=col + (255,))


def _cypress_tree(sp, x, y, s=1.0, z=0.0):
    """Cipres mediterraneo alto y esbelto."""
    sp.cylinder(x, y, z, 1.4 * s, 7 * s, (104, 74, 48), shadow=False)
    sp.add_shadow_ellipse(sp.P(x, y, z)[0], sp.P(x, y, z)[1], 6.5 * s * K, 3.5 * s * K, 26 * s)
    for dz, r, col in (
        (11, 5.2, (46, 98, 54)),
        (18, 4.8, (54, 112, 62)),
        (24, 4.0, (62, 122, 68)),
        (30, 3.0, (70, 132, 74)),
    ):
        sp.blob(x, y, z + dz * s, r * s, col, 1.35, int(dz), shadow=False)


def _twisted_tree(sp, x, y, s=1.0, z=0.0, wisp=True):
    """Arbol espectral retorcido con ramas secas y orbes fantasmales."""
    d = ImageDraw.Draw(sp.img)
    p0 = sp.P(x, y, z)
    p1 = sp.P(x + 0.02, y - 0.01, z + 11 * s)
    p2 = sp.P(x - 0.03, y + 0.02, z + 21 * s)
    sp.add_shadow_ellipse(p0[0], p0[1], 8 * s * K, 4 * s * K, 18 * s)
    d.line([tuple(p0), tuple(p1), tuple(p2)], fill=(54, 48, 58, 255), width=max(3, int(2.6 * s * K)))
    branches = [
        (p1, sp.P(x - 0.09 * s, y + 0.05 * s, z + 18 * s)),
        (p1, sp.P(x + 0.09 * s, y + 0.03 * s, z + 19 * s)),
        (p2, sp.P(x - 0.07 * s, y - 0.05 * s, z + 27 * s)),
        (p2, sp.P(x + 0.06 * s, y + 0.06 * s, z + 26 * s)),
    ]
    for a, b in branches:
        d.line([tuple(a), tuple(b)], fill=(66, 58, 70, 255), width=max(2, int(1.3 * s * K)))
    if wisp:
        for wx, wy, wz in ((x - 0.08 * s, y + 0.05 * s, z + 17 * s), (x + 0.06 * s, y + 0.06 * s, z + 25 * s)):
            c = sp.P(wx, wy, wz)
            r = 2.2 * s * K
            d.ellipse([c[0] - r * 2, c[1] - r * 2, c[0] + r * 2, c[1] + r * 2], fill=(100, 246, 224, 50))
            d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=(156, 255, 240, 220))


def _cactus(sp, x, y, s=1.0, z=0.0):
    """Cactus saguaro del desierto."""
    col = (74, 146, 76)
    sp.cylinder(x, y, z, 2.0 * s, 14.0 * s, col, top_color=(98, 170, 94), shadow=True)
    d = ImageDraw.Draw(sp.img)
    p1 = sp.P(x - 0.04 * s, y + 0.02 * s, z + 7 * s)
    p2 = sp.P(x - 0.04 * s, y + 0.02 * s, z + 12 * s)
    p0 = sp.P(x, y, z + 6.5 * s)
    d.line([tuple(p0), tuple(p1), tuple(p2)], fill=col + (255,), width=max(2, int(2.2 * s * K)))
    q0 = sp.P(x, y, z + 8.5 * s)
    q1 = sp.P(x + 0.04 * s, y - 0.01 * s, z + 9.0 * s)
    q2 = sp.P(x + 0.04 * s, y - 0.01 * s, z + 13.0 * s)
    d.line([tuple(q0), tuple(q1), tuple(q2)], fill=shade_color(col, 0.9) + (255,), width=max(2, int(2.0 * s * K)))


def _wrought_iron_fence(sp, p0, p1, h=6.5, col=(34, 36, 44), n=None):
    """Verja gotica de hierro forjado con puntas."""
    fence_line(sp, p0, p1, h=h, color=col, n=n, post=0.75)


def _lantern(sp, x, y, h=18, pole=(54, 58, 68), glow=(255, 220, 130), z=0.0):
    """Farol tematico con halo luminoso."""
    sp.cylinder(x, y, z, 0.9, h, pole, shadow=False)
    c = sp.P(x, y, z + h + 1.8)
    d = ImageDraw.Draw(sp.img)
    r = 2.3 * K
    d.ellipse([c[0] - r * 2.4, c[1] - r * 2.4, c[0] + r * 2.4, c[1] + r * 2.4], fill=tuple(glow) + (48,))
    d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=tuple(glow) + (255,), outline=tuple(pole) + (255,))


def _balcony_rail(sp, x0, y0, x1, y1, z0, h=5.5, col=(128, 86, 52)):
    """Barandilla de madera o hierro sobre las caras +y y +x."""
    d = ImageDraw.Draw(sp.img)
    w = max(2, int(0.85 * K))
    for z in (z0 + h * 0.45, z0 + h):
        d.line([tuple(sp.P(x0, y1, z)), tuple(sp.P(x1, y1, z)), tuple(sp.P(x1, y0, z))],
               fill=tuple(col) + (255,), width=w)
    for t in (0.0, 0.25, 0.5, 0.75, 1.0):
        px = x0 + (x1 - x0) * t
        d.line([tuple(sp.P(px, y1, z0)), tuple(sp.P(px, y1, z0 + h))], fill=tuple(col) + (255,), width=w)
        py = y0 + (y1 - y0) * t
        d.line([tuple(sp.P(x1, py, z0)), tuple(sp.P(x1, py, z0 + h))], fill=tuple(shade_color(col, 0.85)) + (255,), width=w)


def _flower_box(sp, x, y, z, length=0.14, axis="x"):
    """Jardinera alpina de madera con flores de colores."""
    if axis == "x":
        sp.box(x - length / 2, y - 0.025, x + length / 2, y + 0.025, z, z + 3.2,
               top=(110, 74, 44), left=(122, 82, 50), right=(92, 60, 36), ao=False, shadow=False)
    else:
        sp.box(x - 0.025, y - length / 2, x + 0.025, y + length / 2, z, z + 3.2,
               top=(110, 74, 44), left=(122, 82, 50), right=(92, 60, 36), ao=False, shadow=False)
    flowers(sp, x, y, n=5, colors=((232, 68, 86), (250, 214, 72), (248, 248, 250)), spread=0.045, seed=int((x + y) * 10), z=z + 0.5)


def _water_pool(sp, cx, cy, rx_t, ry_t, z=0.0, rim_col=(200, 168, 128), water_col=(52, 186, 210), on_ground=False):
    """Estanque o piscina isometrica con borde de piedra y reflejo turquesa."""
    target = sp.ground if on_ground else sp.img
    d = ImageDraw.Draw(target)
    c = sp.P(cx, cy, z)
    rx = rx_t * EDGE * 0.9
    ry = ry_t * EDGE * 0.45
    d.ellipse([c[0] - (rx + 3 * K), c[1] - (ry + 1.6 * K), c[0] + (rx + 3 * K), c[1] + (ry + 1.6 * K)],
              fill=tuple(rim_col) + (255,), outline=tuple(shade_color(rim_col, 0.72)) + (255,))
    d.ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], fill=tuple(water_col) + (255,))
    d.ellipse([c[0] - rx * 0.65, c[1] - ry * 0.55, c[0] + rx * 0.10, c[1] - ry * 0.05],
              fill=(186, 244, 252, 130))


def _dome(sp, x, y, z, r, h, color, finial_col=(240, 200, 74)):
    """Cupula hemisferica clasica con remate superior."""
    sp.frustum(
        x, y, z, r, r, h, color,
        profile=lambda t: math.sqrt(max(0.08, 1.0 - 0.90 * t * t)),
        top_color=shade_color(color, 1.15), shadow=False,
    )
    sp.cylinder(x, y, z + h, 1.6, 5.5, finial_col, top_color=(255, 232, 128), shadow=False)


def _umbrella(sp, x, y, z=0.0, col1=(232, 86, 68), col2=(250, 246, 238)):
    """Sombrilla de playa rayada."""
    sp.cylinder(x, y, z, 0.85, 13.0, (142, 98, 56), shadow=False)
    sp.add_shadow_ellipse(sp.P(x, y, z)[0], sp.P(x, y, z)[1], 9 * K, 4.5 * K, 12)
    c = sp.P(x, y, z + 12.0)
    R, H = 9.5 * K, 5.5 * K
    apex = (c[0], c[1] - H)
    d = ImageDraw.Draw(sp.img)
    segs = 6
    for i in range(segs):
        a0 = math.pi * i / segs
        a1 = math.pi * (i + 1) / segs
        p0 = (c[0] - math.cos(a0) * R, c[1] + math.sin(a0) * R * 0.45)
        p1 = (c[0] - math.cos(a1) * R, c[1] + math.sin(a1) * R * 0.45)
        d.polygon([apex, p0, p1], fill=tuple(col1 if i % 2 == 0 else col2) + (255,))


def _campfire_pit(sp, x, y, z=0.0):
    """Fogata ceremonial rodeada de piedras con llamas calidas."""
    d = ImageDraw.Draw(sp.img)
    c = sp.P(x, y, z)
    rx, ry = 8.5 * K, 4.3 * K
    d.ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], fill=(82, 74, 68, 255))
    for i in range(8):
        ang = i * math.pi / 4
        sx = x + math.cos(ang) * 0.11
        sy = y + math.sin(ang) * 0.11
        sp.blob(sx, sy, z + 1.8, 2.4, (132, 124, 114), 0.75, i, shadow=False, specular=0.05)
    # Brasas y llamas
    d.ellipse([c[0] - rx * 0.6, c[1] - ry * 0.55, c[0] + rx * 0.6, c[1] + ry * 0.55], fill=(228, 92, 34, 255))
    for dx, h_f, col in ((-0.02, 9.0, (255, 136, 36)), (0.02, 7.5, (255, 174, 48)), (0.0, 11.5, (255, 224, 96))):
        b0 = sp.P(x + dx - 0.025, y, z + 1.0)
        b1 = sp.P(x + dx + 0.025, y, z + 1.0)
        tip = sp.P(x + dx, y, z + h_f)
        d.polygon([tuple(b0), tuple(b1), tuple(tip)], fill=col + (245,))


def _simple_facade(wall_fn, wx, wy, floors, floor_h=FLOOR_H, z_base=0.0,
                   door_x=0.30, win_xs=None, r_xs=None, win_opts=None,
                   door_opts=None, bands=None, extra_items=None):
    """Construye (left_fn, right_fn) parametricamente para cualquier caja de casa."""
    win_opts = win_opts or {}
    door_opts = door_opts or {}
    win_xs = win_xs or ([0.65, 0.85] if wx < 46 else [0.22, 0.56, 0.82])
    r_xs = r_xs or ([0.28, 0.72] if wy < 46 else [0.22, 0.50, 0.78])
    il, ir = [], []
    if bands:
        for z0, z1, col in bands:
            il.append(("band", z0, z1, col))
            ir.append(("band", z0, z1, col))
    for f in range(floors):
        zc = z_base + f * floor_h + floor_h * 0.54
        xs = [x for x in win_xs if (f > 0 or door_x is None or abs(x - door_x) > 0.16)]
        il += window_row([wx * x for x in xs], zc, WIN_W, WIN_H, **win_opts)
        ir += window_row([wy * x for x in r_xs], zc, WIN_W, WIN_H, **win_opts)
    if door_x is not None:
        il.append(("door", wx * door_x, DOOR_W, DOOR_H, door_opts))
    if extra_items:
        il += extra_items.get("left", [])
        ir += extra_items.get("right", [])
    return facade(wall_fn(0), il), facade(wall_fn(1), ir)


def _pergola(sp, x0, y0, x1, y1, z0, z1, post_col=(118, 78, 46), beam_col=(136, 92, 54), n_beams=4, axis="x"):
    """Pergola abierta isometrica con postes en esquinas y vigas superiores."""
    d = ImageDraw.Draw(sp.img)
    pw = max(2, int(1.25 * K))
    bw = max(2, int(0.95 * K))
    for px in (x0, x1):
        for py in (y0, y1):
            d.line([tuple(sp.P(px, py, z0)), tuple(sp.P(px, py, z1))], fill=tuple(post_col[:3]) + (255,), width=pw)
    # Vigas longitudinales del marco
    d.line([tuple(sp.P(x0, y0, z1)), tuple(sp.P(x0, y1, z1)), tuple(sp.P(x1, y1, z1)), tuple(sp.P(x1, y0, z1)), tuple(sp.P(x0, y0, z1))],
           fill=tuple(beam_col[:3]) + (255,), width=bw)
    if axis == "x":
        for t in np.linspace(x0, x1, n_beams):
            d.line([tuple(sp.P(float(t), y0 - 0.015, z1)), tuple(sp.P(float(t), y1 + 0.015, z1))],
                   fill=tuple(beam_col[:3]) + (255,), width=bw)
    else:
        for t in np.linspace(y0, y1, n_beams):
            d.line([tuple(sp.P(x0 - 0.015, float(t), z1)), tuple(sp.P(x1 + 0.015, float(t), z1))],
                   fill=tuple(beam_col[:3]) + (255,), width=bw)


def _porch_posts(sp, coords, z0, z1, col=(116, 74, 44)):
    """Postes de madera/piedra para porches y terrazas cubiertas."""
    d = ImageDraw.Draw(sp.img)
    pw = max(2, int(1.35 * K))
    for px, py in coords:
        d.line([tuple(sp.P(px, py, z0)), tuple(sp.P(px, py, z1))], fill=tuple(col[:3]) + (255,), width=pw)


# ==============================================================================
# 1. BIOMA NIEVE — Glaciares Boreales (Chalets nordicos con nieve)
# ==============================================================================
def _nieve_lot(sp, seed):
    sp.lot(snow_tex((234, 242, 252), seed), border=((196, 212, 228), 1.4))
    sp.path(0.30, 0.70, 0.48, 1.0, paving((178, 186, 198), seed, 4.5))


def _nieve_box(sp, b, z0, z1, material="log", door_x=None, win_xs=None, r_xs=None, warm=0.90, seed=10):
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    if material == "stone":
        wall_fn = lambda s: stone_masonry_tex((138, 140, 150), (94, 96, 108), seed=seed + s)
    else:
        wall_fn = lambda s: timber_log_tex((140, 90, 54), seed + s)
    L, R = _simple_facade(
        wall_fn, wx, wy, 1, floor_h=float(z1 - z0),
        door_x=door_x, win_xs=win_xs, r_xs=r_xs,
        win_opts={"frame": (240, 234, 222), "warm": warm},
        door_opts={"color": (106, 64, 38), "frame": (236, 224, 206), "glass": (z1 - z0 >= 16.5)},
    )
    sp.box(*b, z0, z1, top=False, left=L, right=R, ao=(z0 == 0), shadow=(z0 == 0))


def _build_nieve(lv, d):
    sd = 1000 + lv * 100 + d * 17
    if d == 1:
        if lv == 1:
            sp = Sprite(1, 1, 68)
            _nieve_lot(sp, 11)
            _snow_pine(sp, 0.84, 0.22, 0.82)
            b = (0.20, 0.24, 0.76, 0.72)
            _nieve_box(sp, b, 0, 14, "log", door_x=0.32, win_xs=[0.68], r_xs=[0.32, 0.70], warm=0.90, seed=10)
            sp.gable(*b, 14, 22, snow_tex((246, 250, 255), 12), timber_log_tex((122, 76, 46), 13), ridge="x", ov=0.07)
            _icicle_eaves(sp, *b, 13, n=5)
            chimney(sp, 0.62, 0.36, 25, 14, (132, 128, 134), size=0.05)
            _lantern(sp, 0.20, 0.84, 15, glow=(255, 222, 130))
            return sp
        if lv == 2:
            sp = Sprite(1, 1, 90)
            _nieve_lot(sp, 21)
            _snow_pine(sp, 0.86, 0.20, 0.85)
            _snow_pine(sp, 0.14, 0.22, 0.72)
            b = (0.18, 0.22, 0.78, 0.74)
            _nieve_box(sp, b, 0, 16, "stone", door_x=0.30, win_xs=[0.68], r_xs=[0.30, 0.72], warm=0.88, seed=20)
            _nieve_box(sp, b, 16, 33, "log", door_x=None, win_xs=[0.28, 0.68], r_xs=[0.28, 0.70], warm=0.92, seed=22)
            _balcony_rail(sp, b[0], b[1], b[2], b[3], 16, h=5.0, col=(116, 74, 44))
            sp.gable(*b, 33, 21, snow_tex((246, 250, 255), 24), timber_log_tex((132, 82, 48), 25), ridge="x", ov=0.07)
            _icicle_eaves(sp, *b, 32, n=6)
            chimney(sp, 0.64, 0.34, 43, 15, (124, 122, 130), size=0.055)
            _lantern(sp, 0.56, 0.86, 16, glow=(255, 222, 130))
            return sp
        sp = Sprite(1, 1, 118)
        _nieve_lot(sp, 31)
        _snow_pine(sp, 0.14, 0.22, 0.84)
        tw = (0.60, 0.14, 0.86, 0.40)
        tx, ty = (tw[2] - tw[0]) * EDGE, (tw[3] - tw[1]) * EDGE
        LT, RT = _simple_facade(
            lambda s: stone_masonry_tex((134, 136, 146), (92, 94, 106), seed=30 + s), tx, ty, 3, floor_h=17.0,
            door_x=None, win_xs=[0.50], r_xs=[0.50],
            win_opts={"frame": (242, 236, 224), "warm": 0.92},
        )
        sp.box(*tw, 0, 56, top=False, left=LT, right=RT)
        sp.pyramid(*tw, 56, 20, snow_tex((246, 250, 255), 32), ov=0.07)
        b = (0.14, 0.28, 0.76, 0.78)
        _nieve_box(sp, b, 0, 17, "stone", door_x=0.34, win_xs=[0.70], r_xs=[0.30, 0.70], warm=0.90, seed=34)
        _nieve_box(sp, b, 17, 35, "log", door_x=None, win_xs=[0.24, 0.56, 0.82], r_xs=[0.28, 0.70], warm=0.92, seed=36)
        _balcony_rail(sp, b[0], b[1], b[2], b[3], 17, h=5.2, col=(116, 74, 44))
        sp.gable(*b, 35, 22, snow_tex((246, 250, 255), 37), timber_log_tex((128, 80, 46), 38), ridge="x", ov=0.07)
        sp.box(0.32, 0.54, 0.54, 0.74, 40, 50, top=False,
               left=facade(timber_log_tex((140, 88, 52), 39), [("win", 0.11 * EDGE, 5.0, 6.0, 6.5, {"warm": 0.95})]),
               right=solid((118, 72, 42)), ao=False, shadow=False)
        sp.gable(0.32, 0.54, 0.54, 0.74, 50, 7, snow_tex((248, 252, 255), 40), timber_log_tex((128, 80, 46), 41), ridge="y", ov=0.04)
        _icicle_eaves(sp, *b, 34, n=7)
        chimney(sp, 0.28, 0.42, 47, 16, (124, 122, 130), size=0.05)
        _snow_pine(sp, 0.86, 0.78, 0.76)
        _lantern(sp, 0.22, 0.88, 16, glow=(255, 224, 134))
        return sp

    if d == 2:
        # L-shaped chalet + side timber porch/veranda
        heights = {1: 74, 2: 94, 3: 120}
        sp = Sprite(1, 1, heights[lv])
        _nieve_lot(sp, sd)
        _snow_pine(sp, 0.88, 0.18, 0.78)
        bw = (0.16, 0.16, 0.82, 0.48)
        fw = (0.16, 0.46, 0.54, 0.78)
        porch = (0.54, 0.48, 0.82, 0.76)
        if lv == 1:
            _nieve_box(sp, bw, 0, 14, "log", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 1)
            sp.gable(*bw, 14, 17, snow_tex((246, 250, 255), sd + 2), timber_log_tex((122, 76, 46), sd + 3), ridge="x", ov=0.06)
            chimney(sp, 0.68, 0.28, 22, 12, (128, 124, 132), size=0.048)
            _nieve_box(sp, fw, 0, 15, "log", door_x=0.35, win_xs=[0.74], r_xs=[0.50], seed=sd + 4)
            sp.gable(*fw, 15, 16, snow_tex((246, 250, 255), sd + 5), timber_log_tex((122, 76, 46), sd + 6), ridge="y", ov=0.06)
            _icicle_eaves(sp, *fw, 14, n=4)
        elif lv == 2:
            _nieve_box(sp, bw, 0, 15, "stone", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 1)
            _nieve_box(sp, bw, 15, 31, "log", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 2)
            sp.gable(*bw, 31, 18, snow_tex((246, 250, 255), sd + 3), timber_log_tex((126, 78, 46), sd + 4), ridge="x", ov=0.06)
            chimney(sp, 0.68, 0.28, 39, 13, (124, 122, 130), size=0.05)
            _nieve_box(sp, fw, 0, 16, "stone", door_x=0.35, win_xs=[0.74], r_xs=[0.50], seed=sd + 5)
            _nieve_box(sp, fw, 16, 32, "log", door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], seed=sd + 6)
            _balcony_rail(sp, *fw, 16, h=4.8, col=(116, 74, 44))
            sp.gable(*fw, 32, 17, snow_tex((246, 250, 255), sd + 7), timber_log_tex((126, 78, 46), sd + 8), ridge="y", ov=0.06)
            _icicle_eaves(sp, *fw, 31, n=4)
        else:
            _nieve_box(sp, bw, 0, 17, "stone", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 1)
            _nieve_box(sp, bw, 17, 35, "log", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 2)
            sp.gable(*bw, 35, 19, snow_tex((246, 250, 255), sd + 3), timber_log_tex((126, 78, 46), sd + 4), ridge="x", ov=0.06)
            chimney(sp, 0.68, 0.28, 44, 14, (124, 122, 130), size=0.055)
            _nieve_box(sp, fw, 0, 17, "stone", door_x=0.35, win_xs=[0.74], r_xs=[0.50], seed=sd + 5)
            _nieve_box(sp, fw, 17, 33, "log", door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], seed=sd + 6)
            _nieve_box(sp, fw, 33, 49, "log", door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], seed=sd + 7)
            _balcony_rail(sp, *fw, 17, h=4.8, col=(116, 74, 44))
            _balcony_rail(sp, *fw, 33, h=4.8, col=(116, 74, 44))
            sp.gable(*fw, 49, 18, snow_tex((246, 250, 255), sd + 8), timber_log_tex((126, 78, 46), sd + 9), ridge="y", ov=0.06)
            _icicle_eaves(sp, *fw, 48, n=5)
        # Porche lateral de madera cubierto
        sp.box(*porch, 0, 2.5, top=siding((148, 102, 64), 4.0, sd + 10), left=(118, 78, 48), right=(96, 62, 38))
        _porch_posts(sp, [(0.80, 0.50), (0.56, 0.74), (0.80, 0.74)], 2.5, 13.5, col=(116, 74, 44))
        sp.box(porch[0], porch[1], porch[2] + 0.02, porch[3] + 0.02, 13.5, 16.0,
               top=snow_tex((246, 250, 255), sd + 11), left=(122, 78, 48), right=(100, 62, 38), ao=False, shadow=False)
        _lantern(sp, 0.76, 0.84, 15, glow=(255, 222, 130))
        return sp

    if d == 3:
        # Corner watchtower + dual-gable wing
        heights = {1: 82, 2: 102, 3: 130}
        sp = Sprite(1, 1, heights[lv])
        _nieve_lot(sp, sd)
        _snow_pine(sp, 0.14, 0.20, 0.78)
        tw = (0.58, 0.14, 0.86, 0.42)
        if lv == 1:
            _nieve_box(sp, tw, 0, 28, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 1)
            sp.pyramid(*tw, 28, 16, snow_tex((246, 250, 255), sd + 2), ov=0.07)
            b1 = (0.16, 0.28, 0.74, 0.58)
            b2 = (0.20, 0.48, 0.64, 0.78)
            _nieve_box(sp, b1, 0, 14, "log", door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], seed=sd + 3)
            sp.gable(*b1, 14, 16, snow_tex((246, 250, 255), sd + 4), timber_log_tex((122, 76, 46), sd + 5), ridge="x", ov=0.06)
            _nieve_box(sp, b2, 0, 14, "log", door_x=0.35, win_xs=[0.74], r_xs=[0.50], seed=sd + 6)
            sp.gable(*b2, 14, 15, snow_tex((246, 250, 255), sd + 7), timber_log_tex((122, 76, 46), sd + 8), ridge="y", ov=0.06)
            _icicle_eaves(sp, *b2, 13, n=4)
        elif lv == 2:
            _nieve_box(sp, tw, 0, 16, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 1)
            _nieve_box(sp, tw, 16, 44, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 2)
            sp.pyramid(*tw, 44, 18, snow_tex((246, 250, 255), sd + 3), ov=0.07)
            b1 = (0.16, 0.26, 0.74, 0.58)
            b2 = (0.20, 0.48, 0.64, 0.80)
            _nieve_box(sp, b1, 0, 15, "stone", door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], seed=sd + 4)
            _nieve_box(sp, b1, 15, 31, "log", door_x=None, win_xs=[0.28, 0.70], r_xs=[0.50], seed=sd + 5)
            sp.gable(*b1, 31, 17, snow_tex((246, 250, 255), sd + 6), timber_log_tex((126, 78, 46), sd + 7), ridge="x", ov=0.06)
            _nieve_box(sp, b2, 0, 15, "stone", door_x=0.34, win_xs=[0.74], r_xs=[0.50], seed=sd + 8)
            _nieve_box(sp, b2, 15, 31, "log", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 9)
            _balcony_rail(sp, *b2, 15, h=4.8, col=(116, 74, 44))
            sp.gable(*b2, 31, 16, snow_tex((246, 250, 255), sd + 10), timber_log_tex((126, 78, 46), sd + 11), ridge="y", ov=0.06)
            _icicle_eaves(sp, *b2, 30, n=5)
        else:
            tw3 = (0.14, 0.14, 0.42, 0.42)
            _nieve_box(sp, tw3, 0, 20, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 1)
            _nieve_box(sp, tw3, 20, 40, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 2)
            _nieve_box(sp, tw3, 40, 62, "log", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 3)
            sp.pyramid(*tw3, 62, 22, snow_tex((246, 250, 255), sd + 4), ov=0.07)
            _snow_pine(sp, 0.86, 0.20, 0.80)
            b1 = (0.36, 0.22, 0.84, 0.56)
            b2 = (0.18, 0.48, 0.78, 0.80)
            _nieve_box(sp, b1, 0, 17, "stone", door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], seed=sd + 5)
            _nieve_box(sp, b1, 17, 35, "log", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 6)
            sp.gable(*b1, 35, 19, snow_tex((246, 250, 255), sd + 7), timber_log_tex((126, 78, 46), sd + 8), ridge="x", ov=0.06)
            chimney(sp, 0.70, 0.34, 44, 15, (124, 122, 130), size=0.05)
            _nieve_box(sp, b2, 0, 17, "stone", door_x=0.34, win_xs=[0.72], r_xs=[0.50], seed=sd + 9)
            _nieve_box(sp, b2, 17, 35, "log", door_x=None, win_xs=[0.24, 0.56, 0.82], r_xs=[0.50], seed=sd + 10)
            _balcony_rail(sp, *b2, 17, h=5.0, col=(116, 74, 44))
            sp.gable(*b2, 35, 18, snow_tex((246, 250, 255), sd + 11), timber_log_tex((126, 78, 46), sd + 12), ridge="y", ov=0.06)
            _icicle_eaves(sp, *b2, 34, n=6)
        _lantern(sp, 0.22, 0.86, 15, glow=(255, 222, 130))
        return sp

    # d == 4: Twin-pavilion Nordic lodge + wide front patio/pergola
    heights = {1: 74, 2: 94, 3: 120}
    sp = Sprite(1, 1, heights[lv])
    _nieve_lot(sp, sd)
    _snow_pine(sp, 0.50, 0.16, 0.78)
    p1 = (0.12, 0.24, 0.42, 0.64)
    br = (0.40, 0.28, 0.60, 0.52)
    p2 = (0.58, 0.24, 0.88, 0.64)
    if lv == 1:
        _nieve_box(sp, p1, 0, 14, "log", door_x=0.45, win_xs=[0.80], r_xs=[0.50], seed=sd + 1)
        sp.gable(*p1, 14, 14, snow_tex((246, 250, 255), sd + 2), timber_log_tex((122, 76, 46), sd + 3), ridge="y", ov=0.05)
        _nieve_box(sp, br, 0, 12, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 4)
        sp.gable(*br, 12, 9, snow_tex((246, 250, 255), sd + 5), timber_log_tex((122, 76, 46), sd + 6), ridge="x", ov=0.04)
        _nieve_box(sp, p2, 0, 14, "log", door_x=None, win_xs=[0.35, 0.72], r_xs=[0.32, 0.70], seed=sd + 7)
        sp.gable(*p2, 14, 14, snow_tex((246, 250, 255), sd + 8), timber_log_tex((122, 76, 46), sd + 9), ridge="y", ov=0.05)
        chimney(sp, 0.74, 0.36, 22, 12, (128, 124, 132), size=0.045)
    elif lv == 2:
        _nieve_box(sp, p1, 0, 15, "stone", door_x=0.45, win_xs=[0.80], r_xs=[0.50], seed=sd + 1)
        _nieve_box(sp, p1, 15, 30, "log", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.50], seed=sd + 2)
        sp.gable(*p1, 30, 15, snow_tex((246, 250, 255), sd + 3), timber_log_tex((126, 78, 46), sd + 4), ridge="y", ov=0.05)
        _nieve_box(sp, br, 0, 15, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 5)
        _nieve_box(sp, br, 15, 27, "log", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 6)
        sp.gable(*br, 27, 10, snow_tex((246, 250, 255), sd + 7), timber_log_tex((126, 78, 46), sd + 8), ridge="x", ov=0.04)
        _nieve_box(sp, p2, 0, 15, "stone", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 9)
        _nieve_box(sp, p2, 15, 30, "log", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 10)
        sp.gable(*p2, 30, 15, snow_tex((246, 250, 255), sd + 11), timber_log_tex((126, 78, 46), sd + 12), ridge="y", ov=0.05)
        chimney(sp, 0.74, 0.36, 39, 13, (124, 122, 130), size=0.05)
    else:
        _nieve_box(sp, p1, 0, 16, "stone", door_x=0.45, win_xs=[0.80], r_xs=[0.50], seed=sd + 1)
        _nieve_box(sp, p1, 16, 31, "log", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.50], seed=sd + 2)
        _nieve_box(sp, p1, 31, 46, "log", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.50], seed=sd + 3)
        _balcony_rail(sp, *p1, 16, h=4.5, col=(116, 74, 44))
        sp.gable(*p1, 46, 17, snow_tex((246, 250, 255), sd + 4), timber_log_tex((126, 78, 46), sd + 5), ridge="y", ov=0.05)
        _nieve_box(sp, br, 0, 16, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 6)
        _nieve_box(sp, br, 16, 33, "log", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 7)
        sp.gable(*br, 33, 12, snow_tex((246, 250, 255), sd + 8), timber_log_tex((126, 78, 46), sd + 9), ridge="x", ov=0.04)
        _nieve_box(sp, p2, 0, 16, "stone", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 10)
        _nieve_box(sp, p2, 16, 31, "log", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 11)
        _nieve_box(sp, p2, 31, 46, "log", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 12)
        _balcony_rail(sp, *p2, 16, h=4.5, col=(116, 74, 44))
        sp.gable(*p2, 46, 17, snow_tex((246, 250, 255), sd + 13), timber_log_tex((126, 78, 46), sd + 14), ridge="y", ov=0.05)
        chimney(sp, 0.74, 0.36, 56, 14, (124, 122, 130), size=0.05)
    # Terraza frontal compartida + pergola de madera
    sp.box(0.16, 0.64, 0.84, 0.84, 0, 2.5, top=siding((148, 102, 64), 4.0, sd + 15), left=(118, 78, 48), right=(96, 62, 38))
    _pergola(sp, 0.22, 0.66, 0.78, 0.82, 2.5, 13.5, post_col=(116, 74, 44), beam_col=(140, 92, 54), n_beams=5, axis="x")
    _lantern(sp, 0.18, 0.88, 15, glow=(255, 222, 130))
    _lantern(sp, 0.82, 0.88, 15, glow=(255, 222, 130))
    return sp


# ==============================================================================
# 2. BIOMA MONTANA — Cordillera Alta (Chalets alpinos piedra y madera)
# ==============================================================================
def _montana_lot(sp, seed):
    sp.lot(grass_top((86, 138, 70), seed), border=((68, 114, 56), 1.4))
    sp.path(0.32, 0.72, 0.50, 1.0, paving((156, 152, 144), seed, 4.5))


def _montana_box(sp, b, z0, z1, material="stone", door_x=None, win_xs=None, r_xs=None, shutter=(76, 116, 78), warm=0.45, seed=100):
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    if material == "stone":
        wall_fn = lambda s: stone_masonry_tex((144, 140, 132), (94, 90, 84), seed=seed + s)
    else:
        wall_fn = lambda s: timber_log_tex((152, 104, 62), seed + s)
    L, R = _simple_facade(
        wall_fn, wx, wy, 1, floor_h=float(z1 - z0),
        door_x=door_x, win_xs=win_xs, r_xs=r_xs,
        win_opts={"frame": (238, 228, 210), "shutter": shutter, "warm": warm},
        door_opts={"color": (106, 68, 42), "glass": (z1 - z0 >= 17.0)},
    )
    sp.box(*b, z0, z1, top=False, left=L, right=R, ao=(z0 == 0), shadow=(z0 == 0))


def _build_montana(lv, d):
    sd = 2000 + lv * 100 + d * 17
    slate = lambda s: shingle((68, 76, 90), 8, 5, s)
    if d == 1:
        if lv == 1:
            sp = Sprite(1, 1, 68)
            _montana_lot(sp, 101)
            pine(sp, 0.84, 0.24, 0.85)
            b = (0.20, 0.22, 0.76, 0.72)
            _montana_box(sp, b, 0, 16, "stone", door_x=0.30, win_xs=[0.68], r_xs=[0.30, 0.72], warm=0.40, seed=102)
            sp.gable(*b, 16, 16, slate(104), timber_log_tex((138, 92, 54), 105), ridge="x", ov=0.06)
            _flower_box(sp, 0.58, 0.73, 4.5)
            chimney(sp, 0.60, 0.36, 24, 13, (124, 118, 112), size=0.05)
            bush(sp, 0.16, 0.82, 4.2, (62, 128, 66), 106)
            return sp
        if lv == 2:
            sp = Sprite(1, 1, 90)
            _montana_lot(sp, 111)
            pine(sp, 0.85, 0.22, 0.90)
            pine(sp, 0.14, 0.24, 0.74)
            b = (0.18, 0.22, 0.78, 0.74)
            _montana_box(sp, b, 0, 17, "stone", door_x=0.30, win_xs=[0.68], r_xs=[0.30, 0.72], shutter=(88, 56, 46), warm=0.45, seed=112)
            _montana_box(sp, b, 17, 34, "log", door_x=None, win_xs=[0.26, 0.68], r_xs=[0.28, 0.72], shutter=(76, 116, 78), warm=0.50, seed=114)
            _balcony_rail(sp, b[0], b[1], b[2], b[3], 17, h=5.5, col=(116, 76, 44))
            _flower_box(sp, 0.36, 0.75, 18.0)
            _flower_box(sp, 0.64, 0.75, 18.0)
            sp.gable(*b, 34, 17, slate(116), timber_log_tex((138, 92, 54), 117), ridge="x", ov=0.06)
            chimney(sp, 0.64, 0.36, 43, 15, (124, 118, 112), size=0.055)
            return sp
        sp = Sprite(1, 1, 118)
        _montana_lot(sp, 121)
        pine(sp, 0.14, 0.22, 0.88)
        tw = (0.58, 0.14, 0.86, 0.42)
        tx, ty = (tw[2] - tw[0]) * EDGE, (tw[3] - tw[1]) * EDGE
        LT, RT = _simple_facade(
            lambda s: stone_masonry_tex((142, 138, 130), (92, 88, 82), seed=122 + s), tx, ty, 3, floor_h=17.0,
            door_x=None, win_xs=[0.50], r_xs=[0.50],
            win_opts={"frame": (236, 226, 206), "warm": 0.55},
        )
        sp.box(*tw, 0, 56, top=False, left=LT, right=RT)
        sp.pyramid(*tw, 56, 20, shingle((66, 74, 88), 7, 5, 123), ov=0.07)
        b = (0.14, 0.26, 0.76, 0.76)
        _montana_box(sp, b, 0, 17, "stone", door_x=0.34, win_xs=[0.70], r_xs=[0.30, 0.70], shutter=(76, 116, 78), warm=0.50, seed=124)
        wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
        L2, R2 = _simple_facade(
            lambda s: timber_log_tex((152, 102, 60), 126 + s), wx, wy, 2, floor_h=16.0,
            door_x=None, win_xs=[0.24, 0.56, 0.82], r_xs=[0.28, 0.72],
            win_opts={"frame": (242, 232, 214), "shutter": (88, 56, 46), "warm": 0.55},
        )
        sp.box(*b, 17, 49, top=False, left=L2, right=R2, ao=False, shadow=False)
        _balcony_rail(sp, b[0], b[1], b[2], b[3], 17, h=5.2, col=(118, 76, 44))
        _balcony_rail(sp, b[0], b[1], b[2], b[3], 33, h=5.0, col=(118, 76, 44))
        _flower_box(sp, 0.34, 0.77, 18.0)
        _flower_box(sp, 0.62, 0.77, 34.0)
        sp.gable(*b, 49, 17, slate(128), timber_log_tex((138, 92, 54), 129), ridge="x", ov=0.06)
        chimney(sp, 0.28, 0.42, 59, 15, (124, 118, 112), size=0.055)
        pine(sp, 0.86, 0.78, 0.76)
        return sp

    if d == 2:
        # L-shaped alpine farmhouse + side stone terrace & wooden awning
        heights = {1: 74, 2: 94, 3: 120}
        sp = Sprite(1, 1, heights[lv])
        _montana_lot(sp, sd)
        pine(sp, 0.86, 0.18, 0.82)
        bw = (0.16, 0.16, 0.82, 0.48)
        fw = (0.16, 0.46, 0.54, 0.78)
        porch = (0.54, 0.48, 0.82, 0.76)
        if lv == 1:
            _montana_box(sp, bw, 0, 16, "stone", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 1)
            sp.gable(*bw, 16, 15, slate(sd + 2), timber_log_tex((138, 92, 54), sd + 3), ridge="x", ov=0.06)
            chimney(sp, 0.68, 0.28, 24, 12, (124, 118, 112), size=0.048)
            _montana_box(sp, fw, 0, 16, "stone", door_x=0.34, win_xs=[0.74], r_xs=[0.50], shutter=(88, 56, 46), seed=sd + 4)
            sp.gable(*fw, 16, 15, slate(sd + 5), timber_log_tex((138, 92, 54), sd + 6), ridge="y", ov=0.06)
        elif lv == 2:
            _montana_box(sp, bw, 0, 16, "stone", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 1)
            _montana_box(sp, bw, 16, 32, "log", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], shutter=(88, 56, 46), seed=sd + 2)
            sp.gable(*bw, 32, 16, slate(sd + 3), timber_log_tex((138, 92, 54), sd + 4), ridge="x", ov=0.06)
            chimney(sp, 0.68, 0.28, 40, 13, (124, 118, 112), size=0.05)
            _montana_box(sp, fw, 0, 17, "stone", door_x=0.34, win_xs=[0.74], r_xs=[0.50], seed=sd + 5)
            _montana_box(sp, fw, 17, 33, "log", door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], shutter=(88, 56, 46), seed=sd + 6)
            _balcony_rail(sp, *fw, 17, h=5.0, col=(116, 76, 44))
            _flower_box(sp, 0.35, 0.79, 18.0)
            sp.gable(*fw, 33, 16, slate(sd + 7), timber_log_tex((138, 92, 54), sd + 8), ridge="y", ov=0.06)
        else:
            _montana_box(sp, bw, 0, 17, "stone", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 1)
            _montana_box(sp, bw, 17, 34, "log", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], shutter=(88, 56, 46), seed=sd + 2)
            sp.gable(*bw, 34, 17, slate(sd + 3), timber_log_tex((138, 92, 54), sd + 4), ridge="x", ov=0.06)
            chimney(sp, 0.68, 0.28, 43, 14, (124, 118, 112), size=0.055)
            _montana_box(sp, fw, 0, 17, "stone", door_x=0.34, win_xs=[0.74], r_xs=[0.50], seed=sd + 5)
            _montana_box(sp, fw, 17, 33, "log", door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], shutter=(88, 56, 46), seed=sd + 6)
            _montana_box(sp, fw, 33, 49, "log", door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], shutter=(76, 116, 78), seed=sd + 7)
            _balcony_rail(sp, *fw, 17, h=4.8, col=(116, 76, 44))
            _balcony_rail(sp, *fw, 33, h=4.8, col=(116, 76, 44))
            _flower_box(sp, 0.35, 0.79, 34.0)
            sp.gable(*fw, 49, 16, slate(sd + 8), timber_log_tex((138, 92, 54), sd + 9), ridge="y", ov=0.06)
        # Terraza lateral de piedra y tejadillo de pizarra
        sp.box(*porch, 0, 3.0, top=paving((156, 152, 144), sd + 10, 4.5), left=(132, 128, 120), right=(112, 108, 102))
        _porch_posts(sp, [(0.80, 0.50), (0.56, 0.74), (0.80, 0.74)], 3.0, 14.0, col=(116, 76, 44))
        sp.box(porch[0], porch[1], porch[2] + 0.02, porch[3] + 0.02, 14.0, 16.5,
               top=slate(sd + 11), left=(122, 82, 48), right=(100, 66, 38), ao=False, shadow=False)
        _flower_box(sp, 0.68, 0.77, 3.2)
        bush(sp, 0.16, 0.84, 4.0, (62, 128, 66), sd + 12)
        return sp

    if d == 3:
        # Corner alpine stone watchtower + dual-gable cross wing
        heights = {1: 82, 2: 102, 3: 130}
        sp = Sprite(1, 1, heights[lv])
        _montana_lot(sp, sd)
        pine(sp, 0.14, 0.20, 0.82)
        tw = (0.58, 0.14, 0.86, 0.42)
        if lv == 1:
            _montana_box(sp, tw, 0, 29, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 1)
            sp.pyramid(*tw, 29, 16, slate(sd + 2), ov=0.07)
            b1 = (0.16, 0.28, 0.74, 0.58)
            b2 = (0.20, 0.48, 0.64, 0.78)
            _montana_box(sp, b1, 0, 15, "stone", door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], seed=sd + 3)
            sp.gable(*b1, 15, 15, slate(sd + 4), timber_log_tex((138, 92, 54), sd + 5), ridge="x", ov=0.06)
            _montana_box(sp, b2, 0, 15, "log", door_x=0.34, win_xs=[0.74], r_xs=[0.50], shutter=(88, 56, 46), seed=sd + 6)
            sp.gable(*b2, 15, 14, slate(sd + 7), timber_log_tex((138, 92, 54), sd + 8), ridge="y", ov=0.06)
            _flower_box(sp, 0.50, 0.79, 4.5)
        elif lv == 2:
            _montana_box(sp, tw, 0, 17, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 1)
            _montana_box(sp, tw, 17, 45, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 2)
            sp.pyramid(*tw, 45, 18, slate(sd + 3), ov=0.07)
            b1 = (0.16, 0.26, 0.74, 0.58)
            b2 = (0.20, 0.48, 0.64, 0.80)
            _montana_box(sp, b1, 0, 16, "stone", door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], seed=sd + 4)
            _montana_box(sp, b1, 16, 32, "log", door_x=None, win_xs=[0.28, 0.70], r_xs=[0.50], seed=sd + 5)
            sp.gable(*b1, 32, 16, slate(sd + 6), timber_log_tex((138, 92, 54), sd + 7), ridge="x", ov=0.06)
            _montana_box(sp, b2, 0, 16, "stone", door_x=0.34, win_xs=[0.74], r_xs=[0.50], seed=sd + 8)
            _montana_box(sp, b2, 16, 32, "log", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], shutter=(88, 56, 46), seed=sd + 9)
            _balcony_rail(sp, *b2, 16, h=5.0, col=(116, 76, 44))
            _flower_box(sp, 0.42, 0.81, 17.0)
            sp.gable(*b2, 32, 15, slate(sd + 10), timber_log_tex((138, 92, 54), sd + 11), ridge="y", ov=0.06)
        else:
            tw3 = (0.14, 0.14, 0.42, 0.42)
            _montana_box(sp, tw3, 0, 20, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 1)
            _montana_box(sp, tw3, 20, 40, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 2)
            _montana_box(sp, tw3, 40, 62, "log", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 3)
            sp.pyramid(*tw3, 62, 22, slate(sd + 4), ov=0.07)
            pine(sp, 0.86, 0.20, 0.84)
            b1 = (0.36, 0.22, 0.84, 0.56)
            b2 = (0.18, 0.48, 0.78, 0.80)
            _montana_box(sp, b1, 0, 17, "stone", door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], seed=sd + 5)
            _montana_box(sp, b1, 17, 35, "log", door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], shutter=(88, 56, 46), seed=sd + 6)
            sp.gable(*b1, 35, 17, slate(sd + 7), timber_log_tex((138, 92, 54), sd + 8), ridge="x", ov=0.06)
            chimney(sp, 0.70, 0.34, 44, 14, (124, 118, 112), size=0.05)
            _montana_box(sp, b2, 0, 17, "stone", door_x=0.34, win_xs=[0.72], r_xs=[0.50], seed=sd + 9)
            _montana_box(sp, b2, 17, 35, "log", door_x=None, win_xs=[0.24, 0.56, 0.82], r_xs=[0.50], seed=sd + 10)
            _balcony_rail(sp, *b2, 17, h=5.0, col=(116, 76, 44))
            _flower_box(sp, 0.48, 0.81, 18.0)
            sp.gable(*b2, 35, 16, slate(sd + 11), timber_log_tex((138, 92, 54), sd + 12), ridge="y", ov=0.06)
        bush(sp, 0.16, 0.84, 4.0, (62, 128, 66), sd + 13)
        return sp

    # d == 4: Twin-pavilion mountain lodge + wide front stone patio & pergola
    heights = {1: 74, 2: 94, 3: 120}
    sp = Sprite(1, 1, heights[lv])
    _montana_lot(sp, sd)
    pine(sp, 0.50, 0.16, 0.82)
    p1 = (0.12, 0.24, 0.42, 0.64)
    br = (0.40, 0.28, 0.60, 0.52)
    p2 = (0.58, 0.24, 0.88, 0.64)
    if lv == 1:
        _montana_box(sp, p1, 0, 15, "stone", door_x=0.45, win_xs=[0.80], r_xs=[0.50], seed=sd + 1)
        sp.gable(*p1, 15, 13, slate(sd + 2), timber_log_tex((138, 92, 54), sd + 3), ridge="y", ov=0.05)
        _montana_box(sp, br, 0, 13, "log", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 4)
        sp.gable(*br, 13, 9, slate(sd + 5), timber_log_tex((138, 92, 54), sd + 6), ridge="x", ov=0.04)
        _montana_box(sp, p2, 0, 15, "stone", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], shutter=(88, 56, 46), seed=sd + 7)
        sp.gable(*p2, 15, 13, slate(sd + 8), timber_log_tex((138, 92, 54), sd + 9), ridge="y", ov=0.05)
        chimney(sp, 0.74, 0.36, 22, 12, (124, 118, 112), size=0.045)
    elif lv == 2:
        _montana_box(sp, p1, 0, 16, "stone", door_x=0.45, win_xs=[0.80], r_xs=[0.50], seed=sd + 1)
        _montana_box(sp, p1, 16, 32, "log", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.50], seed=sd + 2)
        sp.gable(*p1, 32, 14, slate(sd + 3), timber_log_tex((138, 92, 54), sd + 4), ridge="y", ov=0.05)
        _montana_box(sp, br, 0, 16, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 5)
        _montana_box(sp, br, 16, 28, "log", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 6)
        sp.gable(*br, 28, 10, slate(sd + 7), timber_log_tex((138, 92, 54), sd + 8), ridge="x", ov=0.04)
        _montana_box(sp, p2, 0, 16, "stone", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], shutter=(88, 56, 46), seed=sd + 9)
        _montana_box(sp, p2, 16, 32, "log", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 10)
        sp.gable(*p2, 32, 14, slate(sd + 11), timber_log_tex((138, 92, 54), sd + 12), ridge="y", ov=0.05)
        chimney(sp, 0.74, 0.36, 40, 13, (124, 118, 112), size=0.05)
    else:
        _montana_box(sp, p1, 0, 16, "stone", door_x=0.45, win_xs=[0.80], r_xs=[0.50], seed=sd + 1)
        _montana_box(sp, p1, 16, 32, "log", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.50], seed=sd + 2)
        _montana_box(sp, p1, 32, 48, "log", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.50], shutter=(88, 56, 46), seed=sd + 3)
        _balcony_rail(sp, *p1, 16, h=4.5, col=(116, 76, 44))
        sp.gable(*p1, 48, 15, slate(sd + 4), timber_log_tex((138, 92, 54), sd + 5), ridge="y", ov=0.05)
        _montana_box(sp, br, 0, 16, "stone", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 6)
        _montana_box(sp, br, 16, 34, "log", door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 7)
        sp.gable(*br, 34, 12, slate(sd + 8), timber_log_tex((138, 92, 54), sd + 9), ridge="x", ov=0.04)
        _montana_box(sp, p2, 0, 16, "stone", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 10)
        _montana_box(sp, p2, 16, 32, "log", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 11)
        _montana_box(sp, p2, 32, 48, "log", door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], shutter=(88, 56, 46), seed=sd + 12)
        _balcony_rail(sp, *p2, 16, h=4.5, col=(116, 76, 44))
        sp.gable(*p2, 48, 15, slate(sd + 13), timber_log_tex((138, 92, 54), sd + 14), ridge="y", ov=0.05)
        chimney(sp, 0.74, 0.36, 56, 14, (124, 118, 112), size=0.05)
    sp.box(0.16, 0.64, 0.84, 0.84, 0, 3.0, top=paving((156, 152, 144), sd + 15, 4.5), left=(132, 128, 120), right=(112, 108, 102))
    _pergola(sp, 0.22, 0.66, 0.78, 0.82, 3.0, 14.0, post_col=(116, 76, 44), beam_col=(138, 92, 54), n_beams=5, axis="x")
    _flower_box(sp, 0.30, 0.83, 3.2)
    _flower_box(sp, 0.70, 0.83, 3.2)
    return sp


# ==============================================================================
# 3. BIOMA DESIERTO — Canon Colorado (Adobe Pueblo escalonado y vigas)
# ==============================================================================
def _desierto_lot(sp, seed):
    sp.lot(sand_tex((222, 176, 122), seed), border=((184, 134, 86), 1.4))
    sp.path(0.32, 0.74, 0.50, 1.0, paving((204, 146, 98), seed, 5.0))


def _adobe_tier(sp, b, z0, z1, door_x=None, win_xs=None, r_xs=None, seed=200):
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    h = z1 - z0
    if win_xs is None:
        win_xs = [0.68] if door_x is not None else [0.30, 0.70]
    if r_xs is None:
        r_xs = [0.32, 0.70] if wy >= 24 else [0.50]
    L = facade(adobe_tex((222, 162, 108), seed), [
        *[("win", wx * xf, h * 0.52, 6.8, 8.2, {"frame": (56, 172, 178), "warm": 0.35}) for xf in win_xs],
        *([("door", wx * door_x, DOOR_W, 13.5, {"color": (48, 168, 176), "frame": (236, 202, 164)})] if door_x is not None else []),
    ])
    R = facade(adobe_tex((206, 146, 96), seed + 1), [
        ("win", wy * xf, h * 0.52, 6.8, 8.2, {"frame": (56, 172, 178), "warm": 0.35}) for xf in r_xs
    ])
    sp.box(*b, z0, z1, top=flat_roof((208, 148, 96), seed + 2), left=L, right=R, ao=(z0 == 0), shadow=(z0 == 0))
    _vigas(sp, *b, z1 - 2.6, n=max(2, int((b[2] - b[0]) * 7)))


def _terracotta_pot(sp, x, y, z, seed=205):
    sp.cylinder(x, y, z, 3.0, 3.8, (188, 92, 58), shadow=False)
    sp.blob(x, y, z + 4.8, 2.8, (74, 146, 76), 1.2, seed, shadow=False)


def _build_desierto(lv, d):
    sd = 3000 + lv * 100 + d * 17
    if d == 1:
        if lv == 1:
            sp = Sprite(1, 1, 64)
            _desierto_lot(sp, 201)
            _cactus(sp, 0.84, 0.24, 0.90)
            b = (0.20, 0.24, 0.76, 0.74)
            _adobe_tier(sp, b, 0, 19, door_x=0.32, seed=202)
            _pergola(sp, 0.28, 0.30, 0.54, 0.56, 19, 29, post_col=(108, 70, 44), beam_col=(122, 82, 52), n_beams=4, axis="y")
            _terracotta_pot(sp, 0.68, 0.64, 19, 205)
            _cactus(sp, 0.16, 0.82, 0.72)
            return sp
        if lv == 2:
            sp = Sprite(1, 1, 86)
            _desierto_lot(sp, 211)
            _cactus(sp, 0.86, 0.20, 0.95)
            _adobe_tier(sp, (0.16, 0.22, 0.80, 0.76), 0, 20, door_x=0.30, seed=212)
            _adobe_tier(sp, (0.22, 0.24, 0.68, 0.64), 20, 38, door_x=None, seed=216)
            _pergola(sp, 0.68, 0.44, 0.78, 0.70, 20, 30, post_col=(108, 70, 44), beam_col=(122, 82, 52), n_beams=4, axis="y")
            _terracotta_pot(sp, 0.32, 0.68, 20, 219)
            _cactus(sp, 0.16, 0.84, 0.76)
            return sp
        sp = Sprite(1, 1, 112)
        _desierto_lot(sp, 221)
        _cactus(sp, 0.88, 0.18, 0.95)
        _adobe_tier(sp, (0.14, 0.20, 0.84, 0.80), 0, 20, door_x=0.34, seed=222)
        _adobe_tier(sp, (0.18, 0.22, 0.74, 0.68), 20, 39, door_x=None, seed=226)
        _adobe_tier(sp, (0.24, 0.24, 0.60, 0.54), 39, 57, door_x=None, seed=230)
        sp.box(0.30, 0.28, 0.50, 0.46, 57, 67, top=clay_tile((178, 86, 54), 5, 4, 232),
               left=adobe_tex((222, 162, 108), 233), right=adobe_tex((206, 146, 96), 234), ao=False, shadow=False)
        _pergola(sp, 0.22, 0.68, 0.56, 0.77, 20, 30, post_col=(108, 70, 44), beam_col=(122, 82, 52), n_beams=5, axis="x")
        _terracotta_pot(sp, 0.66, 0.60, 39, 235)
        _cactus(sp, 0.14, 0.86, 0.82)
        return sp

    if d == 2:
        # L-shaped Pueblo hacienda + shaded side terrace/porch
        heights = {1: 68, 2: 88, 3: 114}
        sp = Sprite(1, 1, heights[lv])
        _desierto_lot(sp, sd)
        _cactus(sp, 0.86, 0.18, 0.88)
        bw = (0.16, 0.16, 0.82, 0.48)
        fw = (0.16, 0.46, 0.54, 0.78)
        porch = (0.54, 0.48, 0.82, 0.76)
        _adobe_tier(sp, bw, 0, 19, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 1)
        _adobe_tier(sp, fw, 0, 20, door_x=0.36, win_xs=[0.76], r_xs=[0.50], seed=sd + 4)
        if lv >= 2:
            _adobe_tier(sp, (0.20, 0.18, 0.78, 0.44), 19, 36, door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], seed=sd + 7)
            _adobe_tier(sp, (0.20, 0.48, 0.50, 0.74), 20, 37, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 10)
        else:
            _pergola(sp, 0.24, 0.22, 0.72, 0.42, 19, 27, post_col=(108, 70, 44), beam_col=(122, 82, 52), n_beams=5, axis="x")
        if lv == 3:
            _adobe_tier(sp, (0.24, 0.20, 0.54, 0.42), 36, 53, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 13)
            _terracotta_pot(sp, 0.68, 0.34, 36, sd + 16)
        # Patio lateral techado con vigas y maceta
        sp.box(*porch, 0, 2.2, top=paving((204, 146, 98), sd + 17, 4.5), left=(182, 128, 84), right=(158, 110, 72))
        _pergola(sp, 0.56, 0.50, 0.80, 0.74, 2.2, 15.0, post_col=(108, 70, 44), beam_col=(126, 84, 52), n_beams=4, axis="y")
        _terracotta_pot(sp, 0.68, 0.64, 2.2, sd + 18)
        _cactus(sp, 0.14, 0.84, 0.72)
        return sp

    if d == 3:
        # Corner adobe watchtower / bell-gable + stepped wing
        heights = {1: 78, 2: 98, 3: 122}
        sp = Sprite(1, 1, heights[lv])
        _desierto_lot(sp, sd)
        _cactus(sp, 0.14, 0.20, 0.82)
        tw = (0.58, 0.14, 0.84, 0.40)
        th = {1: 31, 2: 47, 3: 64}[lv]
        _adobe_tier(sp, tw, 0, th if lv == 1 else 20, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 1)
        if lv >= 2:
            _adobe_tier(sp, tw, 20, 38 if lv == 3 else th, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 4)
        if lv == 3:
            _adobe_tier(sp, tw, 38, th, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 7)
        sp.box(tw[0] + 0.03, tw[1] + 0.03, tw[2] - 0.03, tw[3] - 0.03, th, th + 9,
               top=clay_tile((178, 86, 54), 5, 4, sd + 10),
               left=adobe_tex((222, 162, 108), sd + 11), right=adobe_tex((206, 146, 96), sd + 12), ao=False, shadow=False)
        # Alas escalonadas frontales
        b1 = (0.16, 0.28, 0.76, 0.60)
        b2 = (0.20, 0.50, 0.66, 0.80)
        _adobe_tier(sp, b1, 0, 19, door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], seed=sd + 13)
        _adobe_tier(sp, b2, 0, 19, door_x=0.35, win_xs=[0.74], r_xs=[0.50], seed=sd + 16)
        if lv >= 2:
            _adobe_tier(sp, (0.20, 0.30, 0.68, 0.56), 19, 36, door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], seed=sd + 19)
            _terracotta_pot(sp, 0.56, 0.70, 19, sd + 22)
        if lv == 3:
            _adobe_tier(sp, (0.24, 0.52, 0.60, 0.76), 19, 36, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 23)
            _pergola(sp, 0.24, 0.32, 0.56, 0.48, 36, 44, post_col=(108, 70, 44), beam_col=(122, 82, 52), n_beams=4, axis="x")
        _cactus(sp, 0.84, 0.82, 0.78)
        return sp

    # d == 4: Twin-pavilion adobe compound + wide front courtyard patio & pergola
    heights = {1: 68, 2: 88, 3: 114}
    sp = Sprite(1, 1, heights[lv])
    _desierto_lot(sp, sd)
    _cactus(sp, 0.50, 0.15, 0.82)
    p1 = (0.12, 0.22, 0.42, 0.62)
    br = (0.40, 0.26, 0.60, 0.52)
    p2 = (0.58, 0.22, 0.88, 0.62)
    _adobe_tier(sp, p1, 0, 19, door_x=0.45, win_xs=[0.80], r_xs=[0.50], seed=sd + 1)
    _adobe_tier(sp, br, 0, 16, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 4)
    _adobe_tier(sp, p2, 0, 19, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 7)
    if lv >= 2:
        _adobe_tier(sp, (0.15, 0.24, 0.39, 0.56), 19, 35, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 10)
        _adobe_tier(sp, (0.61, 0.24, 0.85, 0.56), 19, 35, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 13)
    if lv == 3:
        _adobe_tier(sp, (0.42, 0.28, 0.58, 0.48), 16, 30, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 16)
        _adobe_tier(sp, (0.18, 0.26, 0.36, 0.50), 35, 50, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 19)
        _adobe_tier(sp, (0.64, 0.26, 0.82, 0.50), 35, 50, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 22)
    sp.box(0.16, 0.62, 0.84, 0.84, 0, 2.2, top=paving((204, 146, 98), sd + 25, 4.5), left=(182, 128, 84), right=(158, 110, 72))
    _pergola(sp, 0.20, 0.64, 0.80, 0.82, 2.2, 13.5, post_col=(108, 70, 44), beam_col=(126, 84, 52), n_beams=6, axis="x")
    _terracotta_pot(sp, 0.22, 0.82, 2.2, sd + 26)
    _terracotta_pot(sp, 0.78, 0.82, 2.2, sd + 27)
    return sp


# ==============================================================================
# 4. BIOMA PLAYA — Costa Dorada (Palafitos y villas costeras)
#    Nota: todos los tejados usan tonos madera/cedro/palma (NUNCA rojo/terracota).
# ==============================================================================
def _playa_lot(sp, seed):
    sp.lot(sand_tex((234, 208, 152), seed), border=((196, 170, 118), 1.4))
    sp.path(0.34, 0.74, 0.52, 1.0, siding((178, 134, 88), 4.0, seed))


def _playa_box(sp, b, z0, z1, door_x=None, win_xs=None, r_xs=None, bands=None, seed=300, top=False):
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    L, R = _simple_facade(
        lambda s: stucco((248, 246, 240), seed + s), wx, wy, 1, floor_h=float(z1 - z0),
        door_x=door_x, win_xs=win_xs, r_xs=r_xs,
        win_opts={"frame": (250, 250, 248), "shutter": (50, 180, 186)},
        door_opts={"color": (50, 180, 186), "glass": (z1 - z0 >= 16.0)},
        bands=bands,
    )
    sp.box(*b, z0, z1, top=top, left=L, right=R, ao=(z0 == 0), shadow=(z0 == 0))


def _stilt_deck(sp, deck, z_bot, z_top, seed):
    d = ImageDraw.Draw(sp.img)
    for px in (deck[0] + 0.04, (deck[0] + deck[2]) * 0.5, deck[2] - 0.04):
        for py in (deck[1] + 0.04, deck[3] - 0.04):
            d.line([tuple(sp.P(px, py, 0)), tuple(sp.P(px, py, z_bot + 1))], fill=(126, 86, 52, 255), width=max(2, int(2.0 * K)))
    sp.add_shadow_box(*deck, 20)
    sp.box(*deck, z_bot, z_top, top=siding((186, 142, 92), 4.0, seed), left=(142, 100, 62), right=(118, 82, 50), ao=False, shadow=False)


def _build_playa(lv, d):
    sd = 4000 + lv * 100 + d * 17
    thatch_gold = lambda s: thatch_tex((198, 162, 92), s)
    thatch_brown = lambda s: thatch_tex((168, 126, 78), s)
    cedar_light = lambda s: shingle((154, 114, 72), 7, 5, s)
    cedar_dark = lambda s: shingle((136, 98, 60), 6, 4.5, s)

    if d == 1:
        if lv == 1:
            sp = Sprite(1, 1, 68)
            _playa_lot(sp, 301)
            _palm_tree(sp, 0.84, 0.22, 0.90, lean=(0.06, 0.04), seed=302)
            deck = (0.18, 0.24, 0.78, 0.78)
            _stilt_deck(sp, deck, 6, 8.5, 303)
            b = (0.22, 0.26, 0.74, 0.70)
            _playa_box(sp, b, 8.5, 23.5, door_x=0.32, win_xs=[0.68], r_xs=[0.30, 0.72], seed=304)
            sp.pyramid(*b, 23.5, 15, thatch_gold(306), ov=0.08)
            d_draw = ImageDraw.Draw(sp.img)
            d_draw.line([tuple(sp.P(0.72, 0.76, 8.5)), tuple(sp.P(0.75, 0.74, 21))], fill=(52, 186, 192, 255), width=max(3, int(2.4 * K)))
            return sp
        if lv == 2:
            sp = Sprite(1, 1, 88)
            _playa_lot(sp, 311)
            _palm_tree(sp, 0.86, 0.20, 0.95, lean=(0.05, 0.04), seed=312)
            b = (0.18, 0.22, 0.78, 0.74)
            _playa_box(sp, b, 0, 16.5, door_x=0.32, win_xs=[0.68], r_xs=[0.28, 0.72], bands=[(15.5, 16.5, (52, 182, 188))], seed=314)
            _playa_box(sp, b, 16.5, 33, door_x=None, win_xs=[0.26, 0.68], r_xs=[0.28, 0.72], seed=315)
            _balcony_rail(sp, b[0], b[1], b[2], b[3], 16.5, h=5.0, col=(240, 244, 246))
            sp.pyramid(*b, 33, 14, cedar_light(316), ov=0.07)
            _umbrella(sp, 0.22, 0.84, 0.0, col1=(52, 182, 188), col2=(252, 248, 240))
            return sp
        sp = Sprite(1, 1, 114)
        _playa_lot(sp, 321)
        _palm_tree(sp, 0.86, 0.20, 1.0, lean=(0.06, 0.03), seed=322)
        _palm_tree(sp, 0.14, 0.24, 0.85, lean=(-0.05, 0.04), seed=323)
        b1 = (0.14, 0.24, 0.82, 0.78)
        _playa_box(sp, b1, 0, 18, door_x=0.34, win_xs=[0.66, 0.84], r_xs=[0.28, 0.72], seed=324, top=flat_roof((228, 220, 204), 325))
        b2 = (0.18, 0.26, 0.70, 0.66)
        _playa_box(sp, b2, 18, 35, door_x=None, win_xs=[0.28, 0.70], r_xs=[0.32, 0.70], seed=326, top=flat_roof((232, 224, 208), 327))
        b3 = (0.22, 0.28, 0.56, 0.56)
        _playa_box(sp, b3, 35, 51, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=328)
        sp.pyramid(*b3, 51, 13, cedar_dark(329), ov=0.07)
        _water_pool(sp, 0.70, 0.72, 0.08, 0.08, z=18.2, rim_col=(244, 242, 236), water_col=(56, 206, 224))
        _balcony_rail(sp, b1[0], b1[1], b1[2], b1[3], 18, h=4.8, col=(240, 244, 246))
        _umbrella(sp, 0.24, 0.86, 0.0, col1=(48, 178, 188), col2=(252, 248, 240))
        return sp

    if d == 2:
        # L-shaped coastal villa + side timber terrace/porch
        heights = {1: 72, 2: 92, 3: 116}
        sp = Sprite(1, 1, heights[lv])
        _playa_lot(sp, sd)
        _palm_tree(sp, 0.88, 0.18, 0.90, lean=(0.05, 0.04), seed=sd + 1)
        bw = (0.16, 0.18, 0.80, 0.48)
        fw = (0.16, 0.46, 0.52, 0.76)
        porch = (0.52, 0.48, 0.82, 0.76)
        if lv == 1:
            _stilt_deck(sp, (0.14, 0.18, 0.84, 0.80), 5.5, 8.0, sd + 2)
            _playa_box(sp, bw, 8.0, 22.5, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 3)
            sp.gable(*bw, 22.5, 13, thatch_gold(sd + 4), stucco((248, 246, 240), sd + 5), ridge="x", ov=0.06)
            _playa_box(sp, fw, 8.0, 22.5, door_x=0.35, win_xs=[0.74], r_xs=[0.50], seed=sd + 6)
            sp.gable(*fw, 22.5, 12, thatch_brown(sd + 7), stucco((248, 246, 240), sd + 8), ridge="y", ov=0.06)
            _pergola(sp, 0.54, 0.50, 0.80, 0.74, 8.0, 20.0, post_col=(142, 100, 62), beam_col=(168, 126, 78), n_beams=4, axis="y")
            _umbrella(sp, 0.68, 0.64, 8.0, col1=(52, 182, 188), col2=(252, 248, 240))
        elif lv == 2:
            _playa_box(sp, bw, 0, 16, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 2)
            _playa_box(sp, bw, 16, 32, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 3)
            sp.gable(*bw, 32, 14, cedar_light(sd + 4), stucco((248, 246, 240), sd + 5), ridge="x", ov=0.06)
            _playa_box(sp, fw, 0, 16.5, door_x=0.34, win_xs=[0.74], r_xs=[0.50], seed=sd + 6)
            _playa_box(sp, fw, 16.5, 32.5, door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], seed=sd + 7)
            _balcony_rail(sp, *fw, 16.5, h=4.8, col=(240, 244, 246))
            sp.gable(*fw, 32.5, 13, cedar_light(sd + 8), stucco((248, 246, 240), sd + 9), ridge="y", ov=0.06)
            sp.box(*porch, 0, 3.0, top=siding((186, 142, 92), 4.0, sd + 10), left=(142, 100, 62), right=(118, 82, 50))
            _pergola(sp, 0.54, 0.50, 0.80, 0.74, 3.0, 16.0, post_col=(142, 100, 62), beam_col=(168, 126, 78), n_beams=4, axis="y")
            _umbrella(sp, 0.68, 0.66, 3.0, col1=(234, 184, 68), col2=(252, 248, 240))
        else:
            _playa_box(sp, bw, 0, 17, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 2)
            _playa_box(sp, bw, 17, 34, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 3)
            sp.gable(*bw, 34, 15, cedar_dark(sd + 4), stucco((248, 246, 240), sd + 5), ridge="x", ov=0.06)
            _playa_box(sp, fw, 0, 17, door_x=0.34, win_xs=[0.74], r_xs=[0.50], seed=sd + 6)
            _playa_box(sp, fw, 17, 33, door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], seed=sd + 7)
            _playa_box(sp, fw, 33, 49, door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], seed=sd + 8)
            _balcony_rail(sp, *fw, 17, h=4.8, col=(240, 244, 246))
            _balcony_rail(sp, *fw, 33, h=4.8, col=(240, 244, 246))
            sp.gable(*fw, 49, 14, cedar_dark(sd + 9), stucco((248, 246, 240), sd + 10), ridge="y", ov=0.06)
            sp.box(*porch, 0, 15.0, top=siding((186, 142, 92), 4.0, sd + 11),
                   left=stucco((248, 246, 240), sd + 12), right=stucco((240, 238, 232), sd + 13), ao=True, shadow=True)
            _balcony_rail(sp, *porch, 15.0, h=4.5, col=(240, 244, 246))
            _water_pool(sp, 0.68, 0.62, 0.08, 0.08, z=15.2, rim_col=(244, 242, 236), water_col=(56, 206, 224))
            _palm_tree(sp, 0.14, 0.84, 0.80, lean=(-0.05, 0.04), seed=sd + 14)
        return sp

    if d == 3:
        # Corner coastal lookout turret + dual-gable wing
        heights = {1: 80, 2: 98, 3: 124}
        sp = Sprite(1, 1, heights[lv])
        _playa_lot(sp, sd)
        _palm_tree(sp, 0.14, 0.22, 0.86, lean=(-0.05, 0.04), seed=sd + 1)
        tw = (0.58, 0.14, 0.84, 0.40)
        if lv == 1:
            _playa_box(sp, tw, 0, 28, door_x=None, win_xs=[0.50], r_xs=[0.50], bands=[(24, 26, (52, 182, 188))], seed=sd + 2)
            sp.pyramid(*tw, 28, 14, thatch_brown(sd + 3), ov=0.07)
            _stilt_deck(sp, (0.14, 0.26, 0.76, 0.80), 5.5, 8.0, sd + 4)
            b1 = (0.16, 0.28, 0.72, 0.56)
            b2 = (0.20, 0.48, 0.64, 0.76)
            _playa_box(sp, b1, 8.0, 22.0, door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], seed=sd + 5)
            sp.gable(*b1, 22.0, 12, thatch_gold(sd + 6), stucco((248, 246, 240), sd + 7), ridge="x", ov=0.06)
            _playa_box(sp, b2, 8.0, 22.0, door_x=0.35, win_xs=[0.74], r_xs=[0.50], seed=sd + 8)
            sp.gable(*b2, 22.0, 12, thatch_gold(sd + 9), stucco((248, 246, 240), sd + 10), ridge="y", ov=0.06)
        elif lv == 2:
            _playa_box(sp, tw, 0, 16, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 2)
            _playa_box(sp, tw, 16, 43, door_x=None, win_xs=[0.50], r_xs=[0.50], bands=[(39, 41, (52, 182, 188))], seed=sd + 3)
            sp.pyramid(*tw, 43, 15, cedar_light(sd + 4), ov=0.07)
            b1 = (0.16, 0.26, 0.72, 0.56)
            b2 = (0.20, 0.48, 0.64, 0.78)
            _playa_box(sp, b1, 0, 16, door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], seed=sd + 5)
            _playa_box(sp, b1, 16, 32, door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], seed=sd + 6)
            sp.gable(*b1, 32, 13, cedar_light(sd + 7), stucco((248, 246, 240), sd + 8), ridge="x", ov=0.06)
            _playa_box(sp, b2, 0, 16, door_x=0.34, win_xs=[0.74], r_xs=[0.50], seed=sd + 9)
            _playa_box(sp, b2, 16, 32, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 10)
            _balcony_rail(sp, *b2, 16, h=4.8, col=(240, 244, 246))
            sp.gable(*b2, 32, 13, cedar_light(sd + 11), stucco((248, 246, 240), sd + 12), ridge="y", ov=0.06)
            _umbrella(sp, 0.76, 0.80, 0.0, col1=(48, 178, 188), col2=(252, 248, 240))
        else:
            tw3 = (0.14, 0.14, 0.42, 0.42)
            _playa_box(sp, tw3, 0, 19, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 2)
            _playa_box(sp, tw3, 19, 38, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 3)
            _playa_box(sp, tw3, 38, 57, door_x=None, win_xs=[0.50], r_xs=[0.50], bands=[(52, 54, (52, 182, 188))], seed=sd + 4)
            sp.pyramid(*tw3, 57, 16, cedar_dark(sd + 5), ov=0.07)
            _palm_tree(sp, 0.86, 0.20, 0.92, lean=(0.05, 0.04), seed=sd + 6)
            b1 = (0.36, 0.22, 0.84, 0.56)
            b2 = (0.18, 0.48, 0.78, 0.80)
            _playa_box(sp, b1, 0, 17, door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], seed=sd + 7)
            _playa_box(sp, b1, 17, 34, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 8)
            sp.gable(*b1, 34, 14, cedar_dark(sd + 9), stucco((248, 246, 240), sd + 10), ridge="x", ov=0.06)
            _playa_box(sp, b2, 0, 17, door_x=0.34, win_xs=[0.72], r_xs=[0.50], seed=sd + 11)
            _playa_box(sp, b2, 17, 34, door_x=None, win_xs=[0.24, 0.56, 0.82], r_xs=[0.50], seed=sd + 12)
            _balcony_rail(sp, *b2, 17, h=4.8, col=(240, 244, 246))
            sp.gable(*b2, 34, 14, cedar_dark(sd + 13), stucco((248, 246, 240), sd + 14), ridge="y", ov=0.06)
            _palm_tree(sp, 0.86, 0.80, 0.82, lean=(0.05, -0.04), seed=sd + 15)
        return sp

    # d == 4: Twin-pavilion beach cabanas + wide boardwalk patio & pergola
    heights = {1: 72, 2: 92, 3: 116}
    sp = Sprite(1, 1, heights[lv])
    _playa_lot(sp, sd)
    _palm_tree(sp, 0.50, 0.16, 0.88, lean=(0.04, 0.04), seed=sd + 1)
    p1 = (0.12, 0.22, 0.42, 0.62)
    br = (0.40, 0.26, 0.60, 0.50)
    p2 = (0.58, 0.22, 0.88, 0.62)
    if lv == 1:
        _stilt_deck(sp, (0.10, 0.20, 0.90, 0.84), 5.0, 7.5, sd + 2)
        _playa_box(sp, p1, 7.5, 21.5, door_x=0.45, win_xs=[0.80], r_xs=[0.50], seed=sd + 3)
        sp.pyramid(*p1, 21.5, 13, thatch_gold(sd + 4), ov=0.06)
        _playa_box(sp, br, 7.5, 18.5, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 5)
        sp.gable(*br, 18.5, 8, thatch_brown(sd + 6), stucco((248, 246, 240), sd + 7), ridge="x", ov=0.04)
        _playa_box(sp, p2, 7.5, 21.5, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 8)
        sp.pyramid(*p2, 21.5, 13, thatch_gold(sd + 9), ov=0.06)
        _pergola(sp, 0.20, 0.64, 0.80, 0.82, 7.5, 18.5, post_col=(142, 100, 62), beam_col=(168, 126, 78), n_beams=6, axis="x")
        _umbrella(sp, 0.76, 0.76, 7.5, col1=(48, 178, 188), col2=(252, 248, 240))
    elif lv == 2:
        _playa_box(sp, p1, 0, 15.5, door_x=0.45, win_xs=[0.80], r_xs=[0.50], seed=sd + 2)
        _playa_box(sp, p1, 15.5, 31, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.50], seed=sd + 3)
        sp.pyramid(*p1, 31, 13, cedar_light(sd + 4), ov=0.06)
        _playa_box(sp, br, 0, 15.5, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 5)
        _playa_box(sp, br, 15.5, 27, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 6)
        sp.gable(*br, 27, 9, cedar_light(sd + 7), stucco((248, 246, 240), sd + 8), ridge="x", ov=0.04)
        _playa_box(sp, p2, 0, 15.5, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 9)
        _playa_box(sp, p2, 15.5, 31, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 10)
        sp.pyramid(*p2, 31, 13, cedar_light(sd + 11), ov=0.06)
        sp.box(0.16, 0.62, 0.84, 0.84, 0, 2.5, top=siding((186, 142, 92), 4.0, sd + 12), left=(142, 100, 62), right=(118, 82, 50))
        _pergola(sp, 0.20, 0.64, 0.80, 0.82, 2.5, 13.5, post_col=(142, 100, 62), beam_col=(168, 126, 78), n_beams=6, axis="x")
        _umbrella(sp, 0.76, 0.78, 2.5, col1=(234, 184, 68), col2=(252, 248, 240))
    else:
        _playa_box(sp, p1, 0, 16, door_x=0.45, win_xs=[0.80], r_xs=[0.50], seed=sd + 2)
        _playa_box(sp, p1, 16, 32, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.50], seed=sd + 3)
        _playa_box(sp, p1, 32, 47, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.50], seed=sd + 4)
        _balcony_rail(sp, *p1, 16, h=4.5, col=(240, 244, 246))
        sp.pyramid(*p1, 47, 14, cedar_dark(sd + 5), ov=0.06)
        _playa_box(sp, br, 0, 16, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 6)
        _playa_box(sp, br, 16, 33, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 7)
        sp.gable(*br, 33, 10, cedar_dark(sd + 8), stucco((248, 246, 240), sd + 9), ridge="x", ov=0.04)
        _playa_box(sp, p2, 0, 16, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 10)
        _playa_box(sp, p2, 16, 32, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 11)
        _playa_box(sp, p2, 32, 47, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], seed=sd + 12)
        _balcony_rail(sp, *p2, 16, h=4.5, col=(240, 244, 246))
        sp.pyramid(*p2, 47, 14, cedar_dark(sd + 13), ov=0.06)
        sp.box(0.16, 0.62, 0.84, 0.84, 0, 3.0, top=siding((186, 142, 92), 4.0, sd + 14), left=(142, 100, 62), right=(118, 82, 50))
        _pergola(sp, 0.20, 0.64, 0.56, 0.82, 3.0, 14.0, post_col=(142, 100, 62), beam_col=(168, 126, 78), n_beams=4, axis="x")
        _water_pool(sp, 0.70, 0.74, 0.10, 0.08, z=3.2, rim_col=(244, 242, 236), water_col=(56, 206, 224))
        _palm_tree(sp, 0.88, 0.84, 0.78, lean=(0.05, -0.04), seed=sd + 15)
    return sp


# ==============================================================================
# 5. BIOMA INDIGENA — Tierras Ancestrales (Malocas y templos dorados)
# ==============================================================================
def _indigena_lot(sp, seed):
    sp.lot(paving((208, 166, 102), seed, 6.0), border=((176, 66, 48), 1.6))
    sp.path(0.32, 0.74, 0.52, 1.0, paving((224, 184, 120), seed, 4.0))


def _tribal_trim_fn(width_px, z_band):
    def fn(img, w, h):
        d = ImageDraw.Draw(img)
        y0 = int(h - (z_band + 3.2) * K)
        y1 = int(h - z_band * K)
        d.rectangle([0, y0, w, y1], fill=(182, 62, 44, 255))
        step = max(6, int(5.0 * K))
        for x in range(0, w, step):
            d.polygon([(x, y1), (x + step // 2, y0), (x + step, y1)], fill=(54, 186, 174, 255))
    return ("fn", fn)


def _indigena_box(sp, b, z0, z1, door_x=None, win_xs=None, r_xs=None, trim_z=None, top=False, seed=400):
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    extra = None
    if trim_z is not None:
        extra = {"left": [_tribal_trim_fn(wx, trim_z)], "right": [_tribal_trim_fn(wy, trim_z)]}
    L, R = _simple_facade(
        lambda s: stucco((214, 170, 106), seed + s), wx, wy, 1, floor_h=float(z1 - z0),
        door_x=door_x, win_xs=win_xs, r_xs=r_xs,
        win_opts={"frame": (122, 72, 40), "warm": 0.60},
        door_opts={"color": (126, 70, 38), "frame": (54, 186, 174)},
        extra_items=extra,
    )
    sp.box(*b, z0, z1, top=top, left=L, right=R, ao=False, shadow=False)


def _build_indigena(lv, d):
    sd = 5000 + lv * 100 + d * 17
    greens = [(92, 152, 64), (112, 168, 72), (76, 134, 58), (126, 178, 80)]
    weave_red = lambda s: tribal_weave_tex((170, 122, 68), (182, 62, 46), s)
    weave_jade = lambda s: tribal_weave_tex((170, 122, 68), (54, 186, 174), s)

    if d == 1:
        if lv == 1:
            sp = Sprite(1, 1, 72)
            _indigena_lot(sp, 401)
            tree(sp, 0.84, 0.22, 0.82, 402, greens=greens)
            sp.box(0.16, 0.20, 0.80, 0.78, 0, 5, top=flat_roof((220, 184, 114), 403),
                   left=solid((196, 154, 86)), right=solid((166, 126, 68)))
            b = (0.20, 0.24, 0.76, 0.74)
            _indigena_box(sp, b, 5, 20, door_x=0.34, win_xs=[0.70], r_xs=[0.30, 0.70], trim_z=11.5, seed=404)
            for px, py in ((0.19, 0.75), (0.77, 0.75), (0.77, 0.23)):
                sp.cylinder(px, py, 5, 2.0, 15.5, (124, 72, 40), band=(5, 9, (54, 186, 174)), shadow=False)
            sp.pyramid(*b, 20, 21, weave_red(406), ov=0.08)
            sp.blob(0.48, 0.49, 44, 3.2, (248, 204, 74), 1.0, 407, shadow=False, specular=0.45)
            return sp
        if lv == 2:
            sp = Sprite(1, 1, 94)
            _indigena_lot(sp, 411)
            tree(sp, 0.85, 0.20, 0.85, 412, greens=greens)
            sp.box(0.14, 0.18, 0.84, 0.80, 0, 7, top=flat_roof((220, 184, 114), 413),
                   left=stone_masonry_tex((206, 166, 98), (156, 118, 66), seed=414),
                   right=stone_masonry_tex((182, 144, 82), (140, 104, 58), seed=415))
            b1 = (0.18, 0.22, 0.78, 0.74)
            _indigena_box(sp, b1, 7, 24, door_x=0.34, win_xs=[0.70], r_xs=[0.30, 0.70], trim_z=13.5, top=flat_roof((208, 166, 100), 417), seed=416)
            for px, py in ((0.18, 0.75), (0.78, 0.75), (0.78, 0.22)):
                sp.cylinder(px, py, 7, 2.0, 17.5, (124, 72, 40), band=(6, 10, (182, 62, 46)), shadow=False)
            b2 = (0.24, 0.26, 0.70, 0.66)
            _indigena_box(sp, b2, 24, 39, door_x=None, win_xs=[0.32, 0.70], r_xs=[0.32, 0.70], seed=418)
            sp.pyramid(*b2, 39, 22, weave_jade(419), ov=0.09)
            sp.blob(0.47, 0.46, 64, 3.6, (250, 206, 76), 1.0, 420, shadow=False, specular=0.5)
            return sp
        sp = Sprite(1, 1, 122)
        _indigena_lot(sp, 421)
        tree(sp, 0.86, 0.18, 0.86, 422, greens=greens)
        sp.box(0.10, 0.14, 0.88, 0.84, 0, 8, top=flat_roof((222, 186, 118), 423),
               left=stone_masonry_tex((206, 166, 98), (156, 118, 66), seed=424),
               right=stone_masonry_tex((182, 144, 82), (140, 104, 58), seed=425))
        sp.box(0.16, 0.20, 0.82, 0.78, 8, 15, top=flat_roof((222, 186, 118), 426),
               left=stone_masonry_tex((212, 172, 104), (156, 118, 66), seed=427),
               right=stone_masonry_tex((188, 150, 88), (140, 104, 58), seed=428), ao=False, shadow=False)
        b1 = (0.20, 0.24, 0.78, 0.74)
        _indigena_box(sp, b1, 15, 34, door_x=0.38, win_xs=[0.74], r_xs=[0.30, 0.70], trim_z=15.0, top=flat_roof((212, 170, 104), 430), seed=429)
        for px, py in ((0.20, 0.75), (0.50, 0.75), (0.78, 0.75), (0.78, 0.24)):
            sp.cylinder(px, py, 15, 2.2, 19.5, (124, 72, 40), band=(6, 11, (54, 186, 174)), shadow=False)
        b2 = (0.26, 0.28, 0.68, 0.64)
        _indigena_box(sp, b2, 34, 51, door_x=None, win_xs=[0.32, 0.70], r_xs=[0.32, 0.70], trim_z=13.0, seed=431)
        sp.pyramid(*b2, 51, 28, weave_red(432), ov=0.10)
        sp.cylinder(0.47, 0.46, 79, 1.5, 6.0, (244, 196, 68), shadow=False)
        sp.blob(0.47, 0.46, 87, 4.2, (252, 212, 82), 1.0, 433, shadow=False, specular=0.55)
        for bx, by in ((0.24, 0.86), (0.64, 0.86)):
            sp.cylinder(bx, by, 0, 2.6, 7.0, (176, 134, 72), top_color=(255, 166, 52), shadow=False)
        return sp

    if d == 2:
        # L-shaped ancestral hall + side colonnaded porch
        heights = {1: 76, 2: 96, 3: 122}
        sp = Sprite(1, 1, heights[lv])
        _indigena_lot(sp, sd)
        tree(sp, 0.88, 0.18, 0.80, sd + 1, greens=greens)
        plinth_h = {1: 5.0, 2: 7.0, 3: 11.0}[lv]
        sp.box(0.12, 0.14, 0.86, 0.82, 0, plinth_h, top=flat_roof((220, 184, 114), sd + 2),
               left=stone_masonry_tex((206, 166, 98), (156, 118, 66), seed=sd + 3),
               right=stone_masonry_tex((182, 144, 82), (140, 104, 58), seed=sd + 4))
        bw = (0.16, 0.16, 0.82, 0.48)
        fw = (0.16, 0.46, 0.54, 0.78)
        z0 = plinth_h
        if lv == 1:
            _indigena_box(sp, bw, z0, z0 + 15, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], trim_z=11.5, seed=sd + 5)
            sp.gable(*bw, z0 + 15, 17, weave_red(sd + 6), stucco((214, 170, 106), sd + 7), ridge="x", ov=0.06)
            _indigena_box(sp, fw, z0, z0 + 15, door_x=0.35, win_xs=[0.74], r_xs=[0.50], trim_z=11.5, seed=sd + 8)
            sp.gable(*fw, z0 + 15, 16, weave_jade(sd + 9), stucco((214, 170, 106), sd + 10), ridge="y", ov=0.06)
        elif lv == 2:
            _indigena_box(sp, bw, z0, z0 + 17, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], trim_z=13.0, top=flat_roof((208, 166, 100), sd + 5), seed=sd + 6)
            _indigena_box(sp, (0.20, 0.18, 0.78, 0.44), z0 + 17, z0 + 32, door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], seed=sd + 7)
            sp.gable(0.20, 0.18, 0.78, 0.44, z0 + 32, 18, weave_jade(sd + 8), stucco((214, 170, 106), sd + 9), ridge="x", ov=0.06)
            _indigena_box(sp, fw, z0, z0 + 17, door_x=0.35, win_xs=[0.74], r_xs=[0.50], trim_z=13.0, top=flat_roof((208, 166, 100), sd + 10), seed=sd + 11)
            _indigena_box(sp, (0.20, 0.48, 0.50, 0.74), z0 + 17, z0 + 32, door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 12)
            sp.pyramid(0.20, 0.48, 0.50, 0.74, z0 + 32, 18, weave_red(sd + 13), ov=0.07)
            sp.blob(0.35, 0.61, z0 + 53, 3.2, (250, 206, 76), 1.0, sd + 14, shadow=False, specular=0.5)
        else:
            _indigena_box(sp, bw, z0, z0 + 18, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], trim_z=14.0, top=flat_roof((208, 166, 100), sd + 5), seed=sd + 6)
            _indigena_box(sp, (0.20, 0.18, 0.78, 0.44), z0 + 18, z0 + 34, door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], trim_z=12.0, seed=sd + 7)
            sp.gable(0.20, 0.18, 0.78, 0.44, z0 + 34, 20, weave_red(sd + 8), stucco((214, 170, 106), sd + 9), ridge="x", ov=0.06)
            _indigena_box(sp, fw, z0, z0 + 18, door_x=0.35, win_xs=[0.74], r_xs=[0.50], trim_z=14.0, top=flat_roof((208, 166, 100), sd + 10), seed=sd + 11)
            _indigena_box(sp, (0.20, 0.48, 0.50, 0.74), z0 + 18, z0 + 35, door_x=None, win_xs=[0.50], r_xs=[0.50], trim_z=13.0, seed=sd + 12)
            sp.pyramid(0.20, 0.48, 0.50, 0.74, z0 + 35, 22, weave_jade(sd + 13), ov=0.08)
            sp.blob(0.35, 0.61, z0 + 60, 3.6, (252, 212, 82), 1.0, sd + 14, shadow=False, specular=0.55)
        # Porche ceremonial lateral con pilares tallados y pergola
        for px, py in ((0.56, 0.75), (0.80, 0.75), (0.80, 0.50)):
            sp.cylinder(px, py, z0, 2.0, 14.0, (124, 72, 40), band=(5, 9, (54, 186, 174)), shadow=False)
        _pergola(sp, 0.55, 0.50, 0.80, 0.75, z0 + 13.5, z0 + 14.5, post_col=(124, 72, 40), beam_col=(176, 124, 68), n_beams=4, axis="y")
        sp.cylinder(0.68, 0.86, 0, 2.4, 6.5, (176, 134, 72), top_color=(255, 166, 52), shadow=False)
        return sp

    if d == 3:
        # Corner ceremonial watchtower + dual-wing maloca
        heights = {1: 84, 2: 104, 3: 132}
        sp = Sprite(1, 1, heights[lv])
        _indigena_lot(sp, sd)
        tree(sp, 0.14, 0.20, 0.80, sd + 1, greens=greens)
        plinth_h = {1: 5.0, 2: 7.0, 3: 10.0}[lv]
        sp.box(0.12, 0.14, 0.88, 0.84, 0, plinth_h, top=flat_roof((220, 184, 114), sd + 2),
               left=stone_masonry_tex((206, 166, 98), (156, 118, 66), seed=sd + 3),
               right=stone_masonry_tex((182, 144, 82), (140, 104, 58), seed=sd + 4))
        z0 = plinth_h
        tw = (0.58, 0.16, 0.84, 0.42)
        th = {1: 28, 2: 44, 3: 60}[lv]
        _indigena_box(sp, tw, z0, z0 + th, door_x=None, win_xs=[0.50], r_xs=[0.50], trim_z=th - 4.0, seed=sd + 5)
        for px, py in ((0.58, 0.42), (0.84, 0.42), (0.84, 0.16)):
            sp.cylinder(px, py, z0, 1.8, th, (124, 72, 40), band=(th * 0.4, th * 0.55, (182, 62, 46)), shadow=False)
        sp.pyramid(*tw, z0 + th, 20, weave_red(sd + 6), ov=0.08)
        sp.blob(0.71, 0.29, z0 + th + 23, 3.4, (252, 210, 80), 1.0, sd + 7, shadow=False, specular=0.5)
        # Alas frontales
        b1 = (0.16, 0.28, 0.72, 0.56)
        b2 = (0.20, 0.48, 0.64, 0.78)
        h1 = {1: 15, 2: 26, 3: 32}[lv]
        _indigena_box(sp, b1, z0, z0 + h1, door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], trim_z=h1 - 3.5, seed=sd + 8)
        sp.gable(*b1, z0 + h1, 16, weave_jade(sd + 9), stucco((214, 170, 106), sd + 10), ridge="x", ov=0.06)
        _indigena_box(sp, b2, z0, z0 + h1, door_x=0.35, win_xs=[0.74], r_xs=[0.50], trim_z=h1 - 3.5, seed=sd + 11)
        sp.gable(*b2, z0 + h1, 15, weave_red(sd + 12), stucco((214, 170, 106), sd + 13), ridge="y", ov=0.06)
        for bx, by in ((0.22, 0.86), (0.62, 0.86)):
            sp.cylinder(bx, by, 0, 2.4, 6.5, (176, 134, 72), top_color=(255, 166, 52), shadow=False)
        return sp

    # d == 4: Twin-pavilion maloca compound + ceremonial courtyard & pergola
    heights = {1: 76, 2: 96, 3: 122}
    sp = Sprite(1, 1, heights[lv])
    _indigena_lot(sp, sd)
    tree(sp, 0.50, 0.16, 0.78, sd + 1, greens=greens)
    plinth_h = {1: 5.0, 2: 7.0, 3: 10.0}[lv]
    sp.box(0.10, 0.18, 0.90, 0.84, 0, plinth_h, top=flat_roof((220, 184, 114), sd + 2),
           left=stone_masonry_tex((206, 166, 98), (156, 118, 66), seed=sd + 3),
           right=stone_masonry_tex((182, 144, 82), (140, 104, 58), seed=sd + 4))
    z0 = plinth_h
    p1 = (0.14, 0.22, 0.42, 0.60)
    br = (0.40, 0.26, 0.60, 0.50)
    p2 = (0.58, 0.22, 0.86, 0.60)
    ph = {1: 15, 2: 26, 3: 36}[lv]
    _indigena_box(sp, p1, z0, z0 + ph, door_x=0.45, win_xs=[0.80], r_xs=[0.50], trim_z=ph - 3.5, seed=sd + 5)
    sp.pyramid(*p1, z0 + ph, 17, weave_red(sd + 6), ov=0.07)
    sp.blob(0.28, 0.41, z0 + ph + 19.5, 2.8, (250, 206, 76), 1.0, sd + 7, shadow=False, specular=0.5)
    _indigena_box(sp, br, z0, z0 + int(ph * 0.75), door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 8)
    sp.gable(*br, z0 + int(ph * 0.75), 9, weave_jade(sd + 9), stucco((214, 170, 106), sd + 10), ridge="x", ov=0.04)
    _indigena_box(sp, p2, z0, z0 + ph, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], trim_z=ph - 3.5, seed=sd + 11)
    sp.pyramid(*p2, z0 + ph, 17, weave_red(sd + 12), ov=0.07)
    sp.blob(0.72, 0.41, z0 + ph + 19.5, 2.8, (250, 206, 76), 1.0, sd + 13, shadow=False, specular=0.5)
    _pergola(sp, 0.20, 0.64, 0.80, 0.80, z0, z0 + 12.0, post_col=(124, 72, 40), beam_col=(176, 124, 68), n_beams=6, axis="x")
    for bx, by in ((0.22, 0.88), (0.78, 0.88)):
        sp.cylinder(bx, by, 0, 2.4, 6.5, (176, 134, 72), top_color=(255, 166, 52), shadow=False)
    return sp


# ==============================================================================
# 6. BIOMA GRIEGA — Olimpo Celestial (Marmol blanco, oro y cupulas cobalto)
# ==============================================================================
def _griega_lot(sp, seed):
    sp.lot(paving((240, 238, 232), seed, 6.5), border=((44, 96, 186), 1.6))
    sp.path(0.32, 0.74, 0.52, 1.0, paving((248, 246, 242), seed, 4.0))


def _ionic_columns(sp, coords, z0, h):
    for px, py in coords:
        sp.cylinder(px, py, z0, 2.1, h, (246, 244, 238), top_color=(238, 196, 78),
                    band=(h - 2.2, h, (238, 196, 78)), shadow=False)


def _griega_box(sp, b, z0, z1, door_x=None, win_xs=None, r_xs=None, top=False, seed=500):
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    h = float(z1 - z0)
    L, R = _simple_facade(
        lambda s: marble_tex((246, 244, 238), seed=seed + s), wx, wy, 1, floor_h=h,
        door_x=door_x, win_xs=win_xs, r_xs=r_xs,
        win_opts={"frame": (222, 186, 76), "glass": ((118, 188, 234), (58, 120, 188))},
        door_opts={"color": (46, 102, 192), "frame": (236, 198, 84), "glass": (h >= 18.0)},
        bands=[(h - 2.2, h, (232, 192, 74))],
    )
    sp.box(*b, z0, z1, top=top, left=L, right=R, ao=False, shadow=False)


def _build_griega(lv, d):
    sd = 6000 + lv * 100 + d * 17
    cobalt_roof = lambda s: clay_tile((42, 98, 194), 6.5, 4.5, s)

    if d == 1:
        if lv == 1:
            sp = Sprite(1, 1, 70)
            _griega_lot(sp, 501)
            _cypress_tree(sp, 0.86, 0.22, 0.85)
            sp.box(0.16, 0.20, 0.80, 0.76, 0, 4, top=flat_roof((244, 242, 236), 502),
                   left=solid((230, 228, 222)), right=solid((204, 202, 198)))
            b = (0.20, 0.24, 0.76, 0.72)
            _griega_box(sp, b, 4, 21, door_x=0.34, win_xs=[0.70], r_xs=[0.32, 0.70], seed=503)
            _ionic_columns(sp, [(0.21, 0.74), (0.48, 0.74), (0.75, 0.74)], 4, 17.0)
            sp.gable(*b, 21, 12, cobalt_roof(505), marble_tex((244, 242, 236), seed=506), ridge="x", ov=0.06)
            return sp
        if lv == 2:
            sp = Sprite(1, 1, 92)
            _griega_lot(sp, 511)
            _cypress_tree(sp, 0.86, 0.20, 0.92)
            _cypress_tree(sp, 0.14, 0.24, 0.78)
            sp.box(0.14, 0.18, 0.82, 0.78, 0, 4.5, top=flat_roof((244, 242, 236), 512),
                   left=solid((230, 228, 222)), right=solid((204, 202, 198)))
            b = (0.18, 0.22, 0.78, 0.74)
            wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
            L, R = _simple_facade(
                lambda s: marble_tex((246, 244, 238), seed=513 + s), wx, wy, 2, floor_h=17.0,
                door_x=0.32, win_xs=[0.26, 0.68], r_xs=[0.28, 0.72],
                win_opts={"frame": (222, 186, 76), "glass": ((118, 188, 234), (58, 120, 188))},
                door_opts={"color": (46, 102, 192), "frame": (236, 198, 84), "glass": True},
                bands=[(16.2, 18.0, (232, 192, 74)), (32.2, 34.0, (232, 192, 74))],
            )
            sp.box(*b, 4.5, 38.5, top=flat_roof((236, 234, 228), 515), left=L, right=R, ao=False, shadow=False)
            _ionic_columns(sp, [(0.20, 0.75), (0.48, 0.75), (0.76, 0.75)], 4.5, 17.0)
            sp.gable(0.18, 0.22, 0.78, 0.56, 38.5, 11, cobalt_roof(516), marble_tex((244, 242, 236), seed=517), ridge="x", ov=0.05)
            _dome(sp, 0.56, 0.56, 38.5, 12.5, 15.0, (44, 106, 208))
            return sp
        sp = Sprite(1, 1, 120)
        _griega_lot(sp, 521)
        _cypress_tree(sp, 0.88, 0.18, 0.95)
        _cypress_tree(sp, 0.12, 0.20, 0.90)
        sp.box(0.12, 0.16, 0.86, 0.82, 0, 6, top=flat_roof((244, 242, 236), 522),
               left=solid((230, 228, 222)), right=solid((204, 202, 198)))
        b1 = (0.16, 0.20, 0.82, 0.76)
        _griega_box(sp, b1, 6, 26, door_x=0.30, win_xs=[0.74], r_xs=[0.28, 0.72], top=flat_roof((238, 236, 230), 524), seed=523)
        _ionic_columns(sp, [(0.18, 0.78), (0.42, 0.78), (0.64, 0.78), (0.80, 0.78), (0.83, 0.50), (0.83, 0.22)], 6, 20.0)
        b2 = (0.22, 0.24, 0.74, 0.66)
        _griega_box(sp, b2, 26, 45, door_x=None, win_xs=[0.26, 0.56, 0.82], r_xs=[0.30, 0.70], top=flat_roof((240, 238, 232), 526), seed=525)
        _ionic_columns(sp, [(0.24, 0.67), (0.48, 0.67), (0.72, 0.67)], 26, 19.0)
        _dome(sp, 0.48, 0.45, 45, 16.5, 22.0, (42, 102, 206))
        _dome(sp, 0.26, 0.62, 26, 7.5, 10.0, (54, 118, 218))
        _dome(sp, 0.70, 0.30, 26, 7.5, 10.0, (54, 118, 218))
        return sp

    if d == 2:
        # L-shaped marble peristyle villa + side colonnaded loggia
        heights = {1: 72, 2: 92, 3: 118}
        sp = Sprite(1, 1, heights[lv])
        _griega_lot(sp, sd)
        _cypress_tree(sp, 0.88, 0.18, 0.88)
        st_h = {1: 4.0, 2: 4.5, 3: 6.0}[lv]
        sp.box(0.12, 0.14, 0.86, 0.82, 0, st_h, top=flat_roof((244, 242, 236), sd + 1),
               left=solid((230, 228, 222)), right=solid((204, 202, 198)))
        bw = (0.16, 0.16, 0.82, 0.48)
        fw = (0.16, 0.46, 0.54, 0.78)
        z0 = st_h
        if lv == 1:
            _griega_box(sp, bw, z0, z0 + 17, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 2)
            sp.gable(*bw, z0 + 17, 11, cobalt_roof(sd + 3), marble_tex((244, 242, 236), seed=sd + 4), ridge="x", ov=0.05)
            _griega_box(sp, fw, z0, z0 + 17, door_x=0.35, win_xs=[0.74], r_xs=[0.50], seed=sd + 5)
            _ionic_columns(sp, [(0.18, 0.79), (0.36, 0.79), (0.53, 0.79)], z0, 17.0)
            sp.gable(*fw, z0 + 17, 11, cobalt_roof(sd + 6), marble_tex((244, 242, 236), seed=sd + 7), ridge="y", ov=0.05)
        elif lv == 2:
            _griega_box(sp, bw, z0, z0 + 17, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 2)
            _griega_box(sp, bw, z0 + 17, z0 + 34, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 3)
            sp.gable(*bw, z0 + 34, 11, cobalt_roof(sd + 4), marble_tex((244, 242, 236), seed=sd + 5), ridge="x", ov=0.05)
            _griega_box(sp, fw, z0, z0 + 17, door_x=0.35, win_xs=[0.74], r_xs=[0.50], seed=sd + 6)
            _griega_box(sp, fw, z0 + 17, z0 + 34, door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], top=flat_roof((240, 238, 232), sd + 7), seed=sd + 8)
            _ionic_columns(sp, [(0.18, 0.79), (0.36, 0.79), (0.53, 0.79)], z0, 17.0)
            _dome(sp, 0.35, 0.62, z0 + 34, 11.0, 14.0, (44, 106, 208))
        else:
            _griega_box(sp, bw, z0, z0 + 18, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], seed=sd + 2)
            _griega_box(sp, bw, z0 + 18, z0 + 36, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], top=flat_roof((240, 238, 232), sd + 3), seed=sd + 4)
            sp.gable(*bw, z0 + 36, 11, cobalt_roof(sd + 5), marble_tex((244, 242, 236), seed=sd + 6), ridge="x", ov=0.05)
            _dome(sp, 0.68, 0.32, z0 + 36, 9.5, 12.0, (54, 118, 218))
            _griega_box(sp, fw, z0, z0 + 18, door_x=0.35, win_xs=[0.74], r_xs=[0.50], seed=sd + 7)
            _griega_box(sp, fw, z0 + 18, z0 + 34, door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], seed=sd + 8)
            _griega_box(sp, fw, z0 + 34, z0 + 48, door_x=None, win_xs=[0.30, 0.72], r_xs=[0.50], top=flat_roof((240, 238, 232), sd + 9), seed=sd + 10)
            _ionic_columns(sp, [(0.18, 0.79), (0.36, 0.79), (0.53, 0.79)], z0, 18.0)
            _dome(sp, 0.35, 0.62, z0 + 48, 11.5, 15.0, (42, 102, 206))
        # Logia lateral porticada con columnas jonicas
        _ionic_columns(sp, [(0.58, 0.78), (0.80, 0.78), (0.80, 0.54)], z0, 15.0)
        sp.box(0.54, 0.48, 0.83, 0.80, z0 + 15.0, z0 + 18.0, top=cobalt_roof(sd + 11),
               left=solid((236, 200, 82)), right=solid((204, 170, 68)), ao=False, shadow=False)
        _cypress_tree(sp, 0.14, 0.84, 0.76)
        return sp

    if d == 3:
        # Corner marble rotunda dome tower + dual-pediment temple wing
        heights = {1: 82, 2: 102, 3: 126}
        sp = Sprite(1, 1, heights[lv])
        _griega_lot(sp, sd)
        _cypress_tree(sp, 0.14, 0.20, 0.86)
        st_h = {1: 4.0, 2: 5.0, 3: 6.0}[lv]
        sp.box(0.12, 0.14, 0.86, 0.82, 0, st_h, top=flat_roof((244, 242, 236), sd + 1),
               left=solid((230, 228, 222)), right=solid((204, 202, 198)))
        z0 = st_h
        tw = (0.58, 0.16, 0.84, 0.42)
        th = {1: 28, 2: 44, 3: 58}[lv]
        _griega_box(sp, tw, z0, z0 + th, door_x=None, win_xs=[0.50], r_xs=[0.50], top=flat_roof((240, 238, 232), sd + 2), seed=sd + 3)
        _ionic_columns(sp, [(0.59, 0.43), (0.83, 0.43), (0.83, 0.17)], z0, th)
        _dome(sp, 0.71, 0.29, z0 + th, 11.5, 16.0, (42, 102, 206))
        b1 = (0.16, 0.26, 0.72, 0.56)
        b2 = (0.20, 0.48, 0.64, 0.78)
        h1 = {1: 16, 2: 30, 3: 36}[lv]
        _griega_box(sp, b1, z0, z0 + h1, door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], seed=sd + 4)
        sp.gable(*b1, z0 + h1, 11, cobalt_roof(sd + 5), marble_tex((244, 242, 236), seed=sd + 6), ridge="x", ov=0.05)
        _griega_box(sp, b2, z0, z0 + h1, door_x=0.35, win_xs=[0.74], r_xs=[0.50], seed=sd + 7)
        _ionic_columns(sp, [(0.22, 0.79), (0.42, 0.79), (0.62, 0.79)], z0, h1)
        sp.gable(*b2, z0 + h1, 11, cobalt_roof(sd + 8), marble_tex((244, 242, 236), seed=sd + 9), ridge="y", ov=0.05)
        _cypress_tree(sp, 0.86, 0.82, 0.80)
        return sp

    # d == 4: Twin-pavilion Hellenic sanctuary + courtyard & Ionic pergola
    heights = {1: 72, 2: 92, 3: 118}
    sp = Sprite(1, 1, heights[lv])
    _griega_lot(sp, sd)
    _cypress_tree(sp, 0.50, 0.15, 0.86)
    st_h = {1: 4.0, 2: 5.0, 3: 6.0}[lv]
    sp.box(0.10, 0.18, 0.90, 0.84, 0, st_h, top=flat_roof((244, 242, 236), sd + 1),
           left=solid((230, 228, 222)), right=solid((204, 202, 198)))
    z0 = st_h
    p1 = (0.14, 0.22, 0.42, 0.60)
    br = (0.40, 0.26, 0.60, 0.50)
    p2 = (0.58, 0.22, 0.86, 0.60)
    ph = {1: 16, 2: 30, 3: 42}[lv]
    _griega_box(sp, p1, z0, z0 + ph, door_x=0.45, win_xs=[0.80], r_xs=[0.50], top=flat_roof((240, 238, 232), sd + 2), seed=sd + 3)
    _ionic_columns(sp, [(0.16, 0.61), (0.28, 0.61), (0.40, 0.61)], z0, ph)
    _dome(sp, 0.28, 0.41, z0 + ph, 10.0, 13.0, (44, 106, 208))
    _griega_box(sp, br, z0, z0 + int(ph * 0.72), door_x=None, win_xs=[0.50], r_xs=[0.50], seed=sd + 4)
    sp.gable(*br, z0 + int(ph * 0.72), 8, cobalt_roof(sd + 5), marble_tex((244, 242, 236), seed=sd + 6), ridge="x", ov=0.04)
    _griega_box(sp, p2, z0, z0 + ph, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], top=flat_roof((240, 238, 232), sd + 7), seed=sd + 8)
    _ionic_columns(sp, [(0.60, 0.61), (0.72, 0.61), (0.84, 0.61)], z0, ph)
    _dome(sp, 0.72, 0.41, z0 + ph, 10.0, 13.0, (44, 106, 208))
    # Pergola jonica frontal de marmol y oro
    _ionic_columns(sp, [(0.20, 0.80), (0.40, 0.80), (0.60, 0.80), (0.80, 0.80)], z0, 13.0)
    _pergola(sp, 0.20, 0.64, 0.80, 0.80, z0 + 12.5, z0 + 13.5, post_col=(236, 198, 84), beam_col=(244, 242, 236), n_beams=6, axis="x")
    return sp


# ==============================================================================
# 7. BIOMA FANTASMA — Valle Espectral (Mansiones goticas de pizarra y luz teal)
# ==============================================================================
def _fantasma_lot(sp, seed):
    sp.lot(grass_top((52, 62, 70), seed), border=((34, 38, 48), 1.6))
    sp.path(0.32, 0.74, 0.52, 1.0, paving((72, 74, 86), seed, 4.5))


def _fantasma_box(sp, b, z0, z1, door_x=None, win_xs=None, r_xs=None, floors=1, seed=600):
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    h = z1 - z0
    fh = h / floors
    win_xs = win_xs or ([0.70] if door_x is not None else [0.30, 0.70])
    r_xs = r_xs or ([0.32, 0.72] if wy >= 24 else [0.50])
    li = []
    ri = []
    if door_x is not None:
        li.append(("door", wx * door_x, DOOR_W, DOOR_H, {"color": (42, 38, 48), "frame": (110, 114, 130)}))
    for f in range(floors):
        zc = f * fh + fh * 0.55
        xs = [x for x in win_xs if (f > 0 or door_x is None or abs(x - door_x) > 0.16)]
        if xs:
            li.append(_arch_windows_fn(xs, wx, zc, 6.8, 10.5, glow=(98, 248, 224), pointed=True))
        ri.append(_arch_windows_fn(r_xs, wy, zc, 6.8, 10.5, glow=(98, 248, 224), pointed=True))
    L = facade(gothic_slate_tex((70, 72, 88), seed), li)
    R = facade(gothic_slate_tex((58, 60, 76), seed + 1), ri)
    sp.box(*b, z0, z1, top=False, left=L, right=R, ao=(z0 == 0), shadow=(z0 == 0))


def _build_fantasma(lv, d):
    sd = 7000 + lv * 100 + d * 17
    roof_sh = lambda s: shingle((44, 46, 60), 7, 4.5, s)
    wall_g = lambda s: gothic_slate_tex((64, 66, 82), s)

    if d == 1:
        if lv == 1:
            sp = Sprite(1, 1, 74)
            _fantasma_lot(sp, 601)
            _twisted_tree(sp, 0.84, 0.22, 0.84)
            b = (0.20, 0.24, 0.76, 0.74)
            _fantasma_box(sp, b, 0, 19, door_x=0.32, win_xs=[0.70], r_xs=[0.32, 0.72], seed=602)
            sp.gable(*b, 19, 22, roof_sh(604), wall_g(605), ridge="x", ov=0.07)
            sp.cylinder(0.48, 0.49, 40, 1.2, 7.0, (44, 46, 58), shadow=False)
            _wrought_iron_fence(sp, (0.08, 0.94), (0.30, 0.94), 6.0)
            _wrought_iron_fence(sp, (0.54, 0.94), (0.90, 0.94), 6.0)
            _lantern(sp, 0.22, 0.86, 16, pole=(34, 36, 44), glow=(106, 250, 228))
            return sp
        if lv == 2:
            sp = Sprite(1, 1, 98)
            _fantasma_lot(sp, 611)
            _twisted_tree(sp, 0.14, 0.22, 0.84)
            sp.cylinder(0.76, 0.30, 0, 11.5, 44, (64, 66, 82), band=(20, 23, (46, 48, 62)), shadow=True)
            sp.cone(0.76, 0.30, 44, 12.5, 24, (42, 44, 58), shadow=False)
            b = (0.18, 0.26, 0.72, 0.74)
            _fantasma_box(sp, b, 0, 36, door_x=0.32, win_xs=[0.28, 0.70], r_xs=[0.30, 0.70], floors=2, seed=612)
            sp.gable(*b, 36, 22, roof_sh(614), wall_g(615), ridge="x", ov=0.07)
            _wrought_iron_fence(sp, (0.08, 0.94), (0.30, 0.94), 6.2)
            _wrought_iron_fence(sp, (0.54, 0.94), (0.90, 0.94), 6.2)
            _lantern(sp, 0.56, 0.86, 17, pole=(34, 36, 44), glow=(106, 250, 228))
            return sp
        sp = Sprite(1, 1, 130)
        _fantasma_lot(sp, 621)
        _twisted_tree(sp, 0.12, 0.22, 0.86)
        sp.cylinder(0.48, 0.34, 0, 12.5, 68, (60, 62, 78), band=(32, 36, (44, 46, 60)), shadow=True)
        sp.cone(0.48, 0.34, 68, 13.5, 30, (40, 42, 56), shadow=False)
        sp.cylinder(0.80, 0.36, 0, 9.5, 52, (64, 66, 82), shadow=True)
        sp.cone(0.80, 0.36, 52, 10.5, 22, (42, 44, 58), shadow=False)
        b = (0.16, 0.28, 0.74, 0.78)
        _fantasma_box(sp, b, 0, 52, door_x=0.36, win_xs=[0.24, 0.54, 0.82], r_xs=[0.30, 0.70], floors=3, seed=622)
        sp.gable(*b, 52, 23, roof_sh(624), wall_g(625), ridge="x", ov=0.07)
        _wrought_iron_fence(sp, (0.06, 0.94), (0.30, 0.94), 6.5)
        _wrought_iron_fence(sp, (0.56, 0.94), (0.92, 0.94), 6.5)
        _lantern(sp, 0.22, 0.88, 17, pole=(34, 36, 44), glow=(106, 250, 228))
        return sp

    if d == 2:
        # L-shaped gothic manor + iron-railed side stone porch
        heights = {1: 78, 2: 98, 3: 124}
        sp = Sprite(1, 1, heights[lv])
        _fantasma_lot(sp, sd)
        _twisted_tree(sp, 0.86, 0.18, 0.80)
        bw = (0.16, 0.16, 0.82, 0.48)
        fw = (0.16, 0.46, 0.54, 0.78)
        porch = (0.54, 0.48, 0.82, 0.76)
        bh = {1: 18, 2: 34, 3: 40}[lv]
        fh = {1: 18, 2: 34, 3: 50}[lv]
        _fantasma_box(sp, bw, 0, bh, door_x=None, win_xs=[0.28, 0.72], r_xs=[0.50], floors=min(2, lv), seed=sd + 1)
        sp.gable(*bw, bh, 20, roof_sh(sd + 3), wall_g(sd + 4), ridge="x", ov=0.06)
        _fantasma_box(sp, fw, 0, fh, door_x=0.35, win_xs=[0.30, 0.74], r_xs=[0.50], floors=lv, seed=sd + 5)
        sp.gable(*fw, fh, 20, roof_sh(sd + 7), wall_g(sd + 8), ridge="y", ov=0.06)
        # Porche gotico lateral con columnas de hierro y verja
        sp.box(*porch, 0, 3.0, top=paving((72, 74, 86), sd + 9, 4.5), left=(60, 62, 76), right=(48, 50, 62))
        _porch_posts(sp, [(0.80, 0.50), (0.56, 0.74), (0.80, 0.74)], 3.0, 15.0, col=(34, 36, 44))
        sp.box(porch[0], porch[1], porch[2] + 0.02, porch[3] + 0.02, 15.0, 18.0,
               top=roof_sh(sd + 10), left=(44, 46, 60), right=(36, 38, 50), ao=False, shadow=False)
        _wrought_iron_fence(sp, (0.08, 0.94), (0.30, 0.94), 6.0)
        _wrought_iron_fence(sp, (0.54, 0.94), (0.90, 0.94), 6.0)
        _lantern(sp, 0.74, 0.84, 16, pole=(34, 36, 44), glow=(106, 250, 228))
        return sp

    if d == 3:
        # Corner gothic square belfry tower + cross-gable manor
        heights = {1: 86, 2: 106, 3: 134}
        sp = Sprite(1, 1, heights[lv])
        _fantasma_lot(sp, sd)
        _twisted_tree(sp, 0.14, 0.20, 0.84)
        tw = (0.58, 0.14, 0.84, 0.40)
        th = {1: 32, 2: 48, 3: 66}[lv]
        _fantasma_box(sp, tw, 0, th, door_x=None, win_xs=[0.50], r_xs=[0.50], floors=lv, seed=sd + 1)
        sp.pyramid(*tw, th, 22, roof_sh(sd + 3), ov=0.07)
        sp.cylinder(0.71, 0.27, th + 20, 1.0, 8.0, (44, 46, 58), shadow=False)
        b1 = (0.16, 0.28, 0.72, 0.56)
        b2 = (0.20, 0.48, 0.64, 0.78)
        mh = {1: 18, 2: 33, 3: 48}[lv]
        _fantasma_box(sp, b1, 0, mh, door_x=None, win_xs=[0.30, 0.70], r_xs=[0.50], floors=lv, seed=sd + 4)
        sp.gable(*b1, mh, 19, roof_sh(sd + 6), wall_g(sd + 7), ridge="x", ov=0.06)
        _fantasma_box(sp, b2, 0, mh, door_x=0.35, win_xs=[0.30, 0.74], r_xs=[0.50], floors=lv, seed=sd + 8)
        sp.gable(*b2, mh, 18, roof_sh(sd + 10), wall_g(sd + 11), ridge="y", ov=0.06)
        _wrought_iron_fence(sp, (0.08, 0.94), (0.30, 0.94), 6.2)
        _wrought_iron_fence(sp, (0.54, 0.94), (0.90, 0.94), 6.2)
        _lantern(sp, 0.22, 0.86, 16, pole=(34, 36, 44), glow=(106, 250, 228))
        return sp

    # d == 4: Twin-pavilion haunted manor + iron-fenced courtyard & stone pergola
    heights = {1: 78, 2: 98, 3: 124}
    sp = Sprite(1, 1, heights[lv])
    _fantasma_lot(sp, sd)
    _twisted_tree(sp, 0.50, 0.16, 0.82)
    p1 = (0.12, 0.22, 0.42, 0.62)
    br = (0.40, 0.26, 0.60, 0.50)
    p2 = (0.58, 0.22, 0.88, 0.62)
    ph = {1: 18, 2: 34, 3: 48}[lv]
    bh = {1: 14, 2: 26, 3: 34}[lv]
    _fantasma_box(sp, p1, 0, ph, door_x=0.45, win_xs=[0.30, 0.78], r_xs=[0.50], floors=lv, seed=sd + 1)
    sp.gable(*p1, ph, 19, roof_sh(sd + 3), wall_g(sd + 4), ridge="y", ov=0.05)
    _fantasma_box(sp, br, 0, bh, door_x=None, win_xs=[0.50], r_xs=[0.50], floors=min(2, lv), seed=sd + 5)
    sp.gable(*br, bh, 11, roof_sh(sd + 7), wall_g(sd + 8), ridge="x", ov=0.04)
    _fantasma_box(sp, p2, 0, ph, door_x=None, win_xs=[0.32, 0.72], r_xs=[0.32, 0.70], floors=lv, seed=sd + 9)
    sp.gable(*p2, ph, 19, roof_sh(sd + 11), wall_g(sd + 12), ridge="y", ov=0.05)
    sp.box(0.16, 0.62, 0.84, 0.84, 0, 2.5, top=paving((72, 74, 86), sd + 13, 4.5), left=(58, 60, 74), right=(46, 48, 60))
    _pergola(sp, 0.22, 0.64, 0.78, 0.80, 2.5, 14.5, post_col=(34, 36, 44), beam_col=(66, 68, 82), n_beams=5, axis="x")
    _wrought_iron_fence(sp, (0.08, 0.94), (0.30, 0.94), 6.0)
    _wrought_iron_fence(sp, (0.54, 0.94), (0.92, 0.94), 6.0)
    _lantern(sp, 0.18, 0.88, 16, pole=(34, 36, 44), glow=(106, 250, 228))
    _lantern(sp, 0.82, 0.88, 16, pole=(34, 36, 44), glow=(106, 250, 228))
    return sp


# ==============================================================================
# 8. BIOMA CYBERPUNK — Distrito Neon 2099 (Torres capsula titanio + neon)
# ==============================================================================
def _cyber_lot(sp, seed):
    sp.lot(paving((34, 38, 48), seed, 6.0), border=((0, 220, 244), 1.6))
    sp.path(0.32, 0.74, 0.54, 1.0, paving((48, 54, 68), seed, 4.0))


def _cyber_facade(wall_fn, width_px, z_strips, win_zs, xs_fracs, door_x=None):
    items = []
    for nz, col in z_strips:
        items.append(("band", nz, nz + 2.2, col))
    for wz in win_zs:
        for xf in xs_fracs:
            items.append(("win", width_px * xf, wz, 10.0, 9.0, {
                "frame": (24, 28, 38), "glass": ((120, 244, 255), (30, 146, 186)),
                "mullion": False, "sill": False, "warm": 0.25,
            }))
    if door_x is not None:
        items.append(("door", width_px * door_x, 9.0, 14.5, {"color": (0, 196, 224), "frame": (26, 30, 40), "glass": True}))
    def draw_edges(img, w, h):
        d = ImageDraw.Draw(img)
        lw = max(2, int(1.3 * K))
        d.rectangle([int(2 * K), int(3 * K), int(2 * K) + lw, h - int(3 * K)], fill=(0, 228, 250, 230))
        d.rectangle([w - int(3.5 * K), int(3 * K), w - int(3.5 * K) + lw, h - int(3 * K)], fill=(255, 168, 48, 230))
    items.append(("fn", draw_edges))
    return facade(wall_fn, items)


def _cyber_box(sp, b, z0, z1, strips, win_zs, win_xs, r_xs, door_x=None, seed=700):
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    L = _cyber_facade(cyber_panel_tex((34, 38, 50), seed), wx, strips, win_zs, win_xs, door_x=door_x)
    R = _cyber_facade(cyber_panel_tex((28, 32, 42), seed + 1), wy, strips, win_zs, r_xs)
    sp.box(*b, z0, z1, top=flat_roof((46, 52, 66), seed + 2), left=L, right=R, ao=(z0 == 0), shadow=(z0 == 0))


def _build_cyberpunk(lv, d):
    sd = 8000 + lv * 100 + d * 17
    cyan = (0, 228, 250)
    amber = (255, 170, 52)

    if d == 1:
        if lv == 1:
            sp = Sprite(1, 1, 72)
            _cyber_lot(sp, 701)
            b = (0.20, 0.22, 0.78, 0.74)
            wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
            L = _cyber_facade(cyber_panel_tex((34, 38, 50), 702), wx, [(18.5, cyan)], [11.0], [0.68], door_x=0.32)
            R = _cyber_facade(cyber_panel_tex((28, 32, 42), 703), wy, [(18.5, amber)], [11.0], [0.32, 0.70])
            sp.box(*b, 0, 23, top=flat_roof((44, 50, 64), 704), left=L, right=R)
            sp.box(0.28, 0.30, 0.68, 0.62, 23, 32, top=flat_roof((52, 58, 72), 705),
                   left=_cyber_facade(cyber_panel_tex((40, 46, 60), 706), 0.40 * EDGE, [(6.0, cyan)], [], []),
                   right=solid((30, 34, 46)), ao=False, shadow=False)
            sp.cylinder(0.60, 0.36, 32, 1.0, 13.0, (140, 150, 166), top_color=(0, 236, 255), shadow=False)
            _lantern(sp, 0.20, 0.86, 15, pole=(34, 38, 48), glow=(0, 236, 255))
            return sp
        if lv == 2:
            sp = Sprite(1, 1, 96)
            _cyber_lot(sp, 711)
            b1 = (0.18, 0.22, 0.80, 0.74)
            _cyber_box(sp, b1, 0, 40, [(17.0, cyan), (35.0, amber)], [10.0, 27.0], [0.28, 0.68], [0.30, 0.70], door_x=0.32, seed=712)
            sp.box(0.30, 0.64, 0.72, 0.84, 21, 33, top=flat_roof((54, 60, 76), 715),
                   left=_cyber_facade(cyber_panel_tex((42, 48, 64), 716), 0.42 * EDGE, [(1.0, (0, 236, 255))], [6.5], [0.50]),
                   right=solid((32, 36, 48)), ao=False, shadow=False)
            sp.box(0.24, 0.26, 0.70, 0.64, 40, 50, top=flat_roof((50, 56, 70), 717),
                   left=solid((36, 40, 52)), right=solid((28, 32, 42)), ao=False, shadow=False)
            sp.cylinder(0.36, 0.34, 50, 1.1, 16.0, (144, 154, 172), top_color=(0, 236, 255), shadow=False)
            _lantern(sp, 0.20, 0.86, 16, pole=(34, 38, 48), glow=(255, 174, 52))
            return sp
        sp = Sprite(1, 1, 128)
        _cyber_lot(sp, 721)
        b1 = (0.14, 0.18, 0.84, 0.78)
        _cyber_box(sp, b1, 0, 40, [(18.0, cyan), (36.0, amber)], [10.0, 28.0], [0.24, 0.56, 0.82], [0.28, 0.72], door_x=0.34, seed=722)
        b2 = (0.20, 0.22, 0.76, 0.70)
        _cyber_box(sp, b2, 40, 74, [(14.0, cyan), (31.0, amber)], [8.0, 24.0], [0.28, 0.70], [0.30, 0.70], seed=725)
        sp.box(0.32, 0.66, 0.72, 0.84, 46, 58, top=flat_roof((56, 62, 78), 728),
               left=_cyber_facade(cyber_panel_tex((44, 50, 66), 729), 0.40 * EDGE, [(1.5, (0, 236, 255))], [6.5], [0.50]),
               right=solid((32, 36, 48)), ao=False, shadow=False)
        d_draw = ImageDraw.Draw(sp.img)
        for fx in (0.30, 0.62):
            pts = [tuple(sp.P(fx, 0.30, 74)), tuple(sp.P(fx, 0.60, 74)), tuple(sp.P(fx, 0.56, 90)), tuple(sp.P(fx, 0.34, 90))]
            d_draw.polygon(pts, fill=(0, 228, 250, 170), outline=(180, 252, 255, 255))
        sp.cylinder(0.48, 0.44, 74, 1.4, 24.0, (148, 158, 176), top_color=(0, 240, 255), shadow=False)
        _lantern(sp, 0.18, 0.88, 16, pole=(34, 38, 48), glow=(0, 236, 255))
        return sp

    if d == 2:
        # L-shaped neon apartment block + elevated sky-terrace & holo canopy
        heights = {1: 74, 2: 98, 3: 126}
        sp = Sprite(1, 1, heights[lv])
        _cyber_lot(sp, sd)
        bw = (0.16, 0.16, 0.82, 0.48)
        fw = (0.16, 0.46, 0.54, 0.78)
        porch = (0.54, 0.48, 0.82, 0.76)
        if lv == 1:
            _cyber_box(sp, bw, 0, 22, [(17.5, cyan)], [10.0], [0.28, 0.72], [0.50], seed=sd + 1)
            _cyber_box(sp, fw, 0, 25, [(20.0, amber)], [11.0], [0.74], [0.50], door_x=0.35, seed=sd + 4)
            sp.cylinder(0.35, 0.62, 25, 0.9, 11.0, (140, 150, 166), top_color=(0, 236, 255), shadow=False)
        elif lv == 2:
            _cyber_box(sp, bw, 0, 38, [(16.0, cyan), (34.0, amber)], [9.0, 26.0], [0.28, 0.72], [0.50], seed=sd + 1)
            _cyber_box(sp, fw, 0, 42, [(16.0, cyan), (36.0, amber)], [9.5, 28.0], [0.32, 0.74], [0.50], door_x=0.34, seed=sd + 4)
            sp.box(0.20, 0.20, 0.76, 0.44, 38, 46, top=flat_roof((54, 60, 76), sd + 7),
                   left=solid((36, 40, 52)), right=solid((28, 32, 42)), ao=False, shadow=False)
            sp.cylinder(0.66, 0.30, 46, 1.0, 15.0, (144, 154, 172), top_color=(0, 236, 255), shadow=False)
        else:
            _cyber_box(sp, bw, 0, 42, [(18.0, cyan), (37.0, amber)], [10.0, 29.0], [0.28, 0.72], [0.50], seed=sd + 1)
            _cyber_box(sp, (0.20, 0.18, 0.78, 0.44), 42, 66, [(18.0, cyan)], [10.0], [0.30, 0.70], [0.50], seed=sd + 4)
            _cyber_box(sp, fw, 0, 56, [(17.0, cyan), (36.0, amber), (51.0, cyan)], [9.5, 27.0, 44.0], [0.30, 0.74], [0.50], door_x=0.34, seed=sd + 7)
            sp.cylinder(0.35, 0.62, 56, 1.2, 18.0, (148, 158, 176), top_color=(0, 240, 255), shadow=False)
        # Terraza tecnologica lateral con marquesina holo
        sp.box(*porch, 0, 3.0, top=paving((46, 52, 66), sd + 10, 4.5), left=(34, 38, 50), right=(26, 30, 40))
        _pergola(sp, 0.56, 0.50, 0.80, 0.74, 3.0, 14.5, post_col=(42, 46, 60), beam_col=(0, 228, 250), n_beams=4, axis="y")
        _lantern(sp, 0.76, 0.84, 15, pole=(34, 38, 48), glow=(255, 174, 52))
        return sp

    if d == 3:
        # Corner comms spire tower + stepped twin-wing habitation block
        heights = {1: 82, 2: 104, 3: 132}
        sp = Sprite(1, 1, heights[lv])
        _cyber_lot(sp, sd)
        tw = (0.58, 0.14, 0.84, 0.40)
        if lv == 1:
            _cyber_box(sp, tw, 0, 34, [(16.0, cyan), (30.0, amber)], [9.0, 23.0], [0.50], [0.50], seed=sd + 1)
            sp.cylinder(0.71, 0.27, 34, 1.0, 15.0, (144, 154, 172), top_color=(0, 236, 255), shadow=False)
            b1 = (0.16, 0.28, 0.72, 0.56)
            b2 = (0.20, 0.48, 0.64, 0.78)
            _cyber_box(sp, b1, 0, 20, [(16.0, cyan)], [9.0], [0.30, 0.70], [0.50], seed=sd + 4)
            _cyber_box(sp, b2, 0, 22, [(18.0, amber)], [10.0], [0.74], [0.50], door_x=0.34, seed=sd + 7)
        elif lv == 2:
            _cyber_box(sp, tw, 0, 52, [(16.0, cyan), (32.0, amber), (47.0, cyan)], [9.0, 24.0, 40.0], [0.50], [0.50], seed=sd + 1)
            sp.cylinder(0.71, 0.27, 52, 1.1, 18.0, (144, 154, 172), top_color=(0, 236, 255), shadow=False)
            b1 = (0.16, 0.26, 0.72, 0.56)
            b2 = (0.20, 0.48, 0.64, 0.80)
            _cyber_box(sp, b1, 0, 36, [(16.0, cyan), (32.0, amber)], [9.0, 25.0], [0.30, 0.70], [0.50], seed=sd + 4)
            _cyber_box(sp, b2, 0, 34, [(16.0, cyan), (30.0, amber)], [9.0, 23.0], [0.32, 0.74], [0.50], door_x=0.34, seed=sd + 7)
        else:
            _cyber_box(sp, tw, 0, 74, [(18.0, cyan), (36.0, amber), (54.0, cyan), (69.0, amber)], [10.0, 28.0, 46.0, 62.0], [0.50], [0.50], seed=sd + 1)
            sp.cylinder(0.68, 0.26, 74, 1.2, 24.0, (148, 158, 176), top_color=(0, 240, 255), shadow=False)
            sp.cylinder(0.76, 0.28, 74, 0.9, 16.0, (148, 158, 176), top_color=(255, 174, 52), shadow=False)
            b1 = (0.16, 0.26, 0.72, 0.56)
            b2 = (0.20, 0.48, 0.64, 0.80)
            _cyber_box(sp, b1, 0, 48, [(17.0, cyan), (34.0, amber), (44.0, cyan)], [9.0, 26.0, 39.0], [0.30, 0.70], [0.50], seed=sd + 4)
            _cyber_box(sp, b2, 0, 42, [(17.0, cyan), (36.0, amber)], [9.5, 28.0], [0.32, 0.74], [0.50], door_x=0.34, seed=sd + 7)
        _lantern(sp, 0.20, 0.88, 16, pole=(34, 38, 48), glow=(0, 236, 255))
        return sp

    # d == 4: Twin-pavilion cyber-arcology + elevated skybridge & front holo-pergola
    heights = {1: 74, 2: 98, 3: 126}
    sp = Sprite(1, 1, heights[lv])
    _cyber_lot(sp, sd)
    p1 = (0.12, 0.22, 0.42, 0.62)
    br = (0.40, 0.26, 0.60, 0.50)
    p2 = (0.58, 0.22, 0.88, 0.62)
    if lv == 1:
        _cyber_box(sp, p1, 0, 23, [(18.0, cyan)], [10.0], [0.76], [0.50], door_x=0.45, seed=sd + 1)
        _cyber_box(sp, br, 10, 20, [(1.5, amber)], [], [0.50], [0.50], seed=sd + 4)
        _cyber_box(sp, p2, 0, 23, [(18.0, amber)], [10.0], [0.32, 0.72], [0.32, 0.70], seed=sd + 7)
        sp.cylinder(0.27, 0.42, 23, 0.9, 10.0, (140, 150, 166), top_color=(0, 236, 255), shadow=False)
        sp.cylinder(0.73, 0.42, 23, 0.9, 10.0, (140, 150, 166), top_color=(255, 174, 52), shadow=False)
    elif lv == 2:
        _cyber_box(sp, p1, 0, 40, [(17.0, cyan), (35.0, amber)], [9.5, 27.0], [0.32, 0.74], [0.50], door_x=0.45, seed=sd + 1)
        _cyber_box(sp, br, 20, 34, [(2.0, cyan), (10.5, amber)], [6.5], [0.50], [0.50], seed=sd + 4)
        _cyber_box(sp, p2, 0, 40, [(17.0, cyan), (35.0, amber)], [9.5, 27.0], [0.32, 0.72], [0.32, 0.70], seed=sd + 7)
        sp.cylinder(0.27, 0.42, 40, 1.0, 14.0, (144, 154, 172), top_color=(0, 236, 255), shadow=False)
        sp.cylinder(0.73, 0.42, 40, 1.0, 14.0, (144, 154, 172), top_color=(0, 236, 255), shadow=False)
    else:
        _cyber_box(sp, p1, 0, 58, [(18.0, cyan), (37.0, amber), (53.0, cyan)], [10.0, 28.0, 46.0], [0.32, 0.74], [0.50], door_x=0.45, seed=sd + 1)
        _cyber_box(sp, br, 30, 46, [(2.0, cyan), (12.5, amber)], [7.5], [0.50], [0.50], seed=sd + 4)
        _cyber_box(sp, p2, 0, 58, [(18.0, cyan), (37.0, amber), (53.0, cyan)], [10.0, 28.0, 46.0], [0.32, 0.72], [0.32, 0.70], seed=sd + 7)
        sp.cylinder(0.27, 0.42, 58, 1.2, 20.0, (148, 158, 176), top_color=(0, 240, 255), shadow=False)
        sp.cylinder(0.73, 0.42, 58, 1.2, 20.0, (148, 158, 176), top_color=(255, 174, 52), shadow=False)
    sp.box(0.16, 0.62, 0.84, 0.84, 0, 2.5, top=paving((44, 50, 64), sd + 10, 4.5), left=(34, 38, 50), right=(26, 30, 40))
    _pergola(sp, 0.22, 0.64, 0.78, 0.82, 2.5, 13.5, post_col=(42, 46, 60), beam_col=(0, 228, 250), n_beams=6, axis="x")
    _lantern(sp, 0.18, 0.88, 15, pole=(34, 38, 48), glow=(0, 236, 255))
    _lantern(sp, 0.82, 0.88, 15, pole=(34, 38, 48), glow=(255, 174, 52))
    return sp


# ==============================================================================
# PARQUES Y PLAZAS TEMATICAS (2x2 casillas)
# ==============================================================================
def plaza_hielo():
    sp = Sprite(2, 2, 84)
    sp.lot(snow_tex((232, 242, 252), 801), border=((186, 206, 226), 1.6))
    # Pista de patinaje central con borde de madera
    sp.path(0.34, 0.44, 1.62, 1.64, ice_tex((168, 224, 248), 802), border=((132, 92, 58), 2.2))
    # Pinos nevados traseros
    _snow_pine(sp, 0.22, 0.24, 0.95)
    _snow_pine(sp, 1.76, 0.26, 0.90)
    # Pabellon calido de madera en esquina norte
    pb = (0.62, 0.14, 1.24, 0.44)
    wx, wy = (pb[2] - pb[0]) * EDGE, (pb[3] - pb[1]) * EDGE
    L, R = _simple_facade(
        lambda s: timber_log_tex((138, 88, 52), 803 + s), wx, wy, 1, floor_h=14.0,
        door_x=0.34, win_xs=[0.72], r_xs=[0.50],
        win_opts={"frame": (240, 232, 218), "warm": 0.95},
        door_opts={"color": (104, 62, 36)},
    )
    sp.box(*pb, 0, 14, top=False, left=L, right=R)
    sp.gable(*pb, 14, 13, snow_tex((246, 250, 255), 805), timber_log_tex((128, 80, 48), 806), ridge="x", ov=0.06)
    chimney(sp, 1.08, 0.24, 21, 12, (124, 122, 130), size=0.05)
    # Bancos y faroles calidos alrededor de la pista
    bench(sp, 0.24, 1.05, "y", color=(136, 92, 56))
    bench(sp, 1.74, 1.05, "y", color=(136, 92, 56))
    bench(sp, 0.98, 1.76, "x", color=(136, 92, 56))
    _snow_pine(sp, 0.22, 1.76, 0.78)
    _snow_pine(sp, 1.76, 1.74, 0.80)
    for lx, ly in ((0.34, 0.44), (1.62, 0.44), (0.34, 1.64), (1.62, 1.64)):
        _lantern(sp, lx, ly, 18, glow=(255, 224, 134))
    return sp


def mirador_montana():
    sp = Sprite(2, 2, 90)
    sp.lot(grass_top((86, 138, 70), 811), border=((68, 114, 56), 1.6))
    sp.path(0.18, 0.18, 1.84, 1.84, paving((154, 150, 142), 812, 7.0), border=((116, 112, 106), 1.4))
    # Rosa de los vientos en el suelo
    d = ImageDraw.Draw(sp.ground)
    c = sp.P(1.12, 1.18, 0)
    for dx, dy in ((20 * K, 0), (0, 10 * K), (13 * K, 6.5 * K), (-13 * K, 6.5 * K)):
        d.line([(c[0] - dx, c[1] - dy), (c[0] + dx, c[1] + dy)], fill=(116, 96, 70, 210), width=max(2, int(1.0 * K)))
    # Arboleda de pinos traseros
    pine(sp, 0.22, 0.24, 1.0)
    pine(sp, 1.72, 0.24, 0.95)
    pine(sp, 0.24, 1.66, 0.85)
    # Mirador de madera y pizarra
    gb = (0.48, 0.34, 0.96, 0.82)
    sp.box(*gb, 0, 3, top=flat_roof((166, 162, 154), 813), left=solid((136, 132, 126)), right=solid((114, 110, 104)))
    for px, py in ((0.50, 0.36), (0.94, 0.36), (0.50, 0.80), (0.94, 0.80)):
        sp.cylinder(px, py, 3, 1.8, 18, (124, 82, 48), shadow=False)
    sp.pyramid(*gb, 21, 16, shingle((68, 76, 90), 7, 5, 814), ov=0.08)
    # Parapeto de piedra en el borde del mirador (+y y +x)
    sp.box(0.30, 1.80, 1.84, 1.88, 0, 6.5, top=flat_roof((168, 164, 156), 815),
           left=stone_masonry_tex((144, 140, 132), (96, 92, 86), seed=816), right=solid((116, 112, 106)))
    sp.box(1.80, 0.30, 1.88, 1.88, 0, 6.5, top=flat_roof((168, 164, 156), 817),
           left=solid((144, 140, 132)), right=stone_masonry_tex((126, 122, 116), (86, 82, 76), seed=818))
    # Telescopio de bronce
    sp.cylinder(1.52, 1.54, 0, 1.3, 12, (166, 124, 58), shadow=True)
    d = ImageDraw.Draw(sp.img)
    d.line([tuple(sp.P(1.48, 1.50, 12)), tuple(sp.P(1.62, 1.62, 15))], fill=(196, 146, 68, 255), width=max(3, int(2.0 * K)))
    bench(sp, 1.24, 0.56, "x", color=(126, 84, 50))
    flowers(sp, 0.36, 1.24, 8, seed=819)
    _lantern(sp, 1.76, 1.76, 19, glow=(255, 224, 134))
    return sp


def oasis_desierto():
    sp = Sprite(2, 2, 86)
    sp.lot(sand_tex((226, 184, 128), 821), border=((184, 134, 86), 1.6))
    # Manantial turquesa central sobre el suelo
    _water_pool(sp, 1.05, 1.08, 0.44, 0.44, rim_col=(182, 124, 86), water_col=(46, 188, 206), on_ground=True)
    # Palmeras datileras y rocas rojas
    _palm_tree(sp, 0.44, 0.46, 1.05, lean=(0.06, 0.04), seed=822)
    _palm_tree(sp, 1.62, 0.42, 0.95, lean=(-0.05, 0.05), seed=823)
    sp.blob(0.56, 1.48, 3.5, 7.5, (176, 102, 68), 0.72, 824)
    sp.blob(1.56, 1.42, 3.0, 6.5, (166, 94, 62), 0.75, 825)
    # Pergola de adobe sombreada
    for px, py in ((0.20, 0.18), (0.64, 0.18), (0.20, 0.54), (0.64, 0.54)):
        sp.box(px - 0.03, py - 0.03, px + 0.03, py + 0.03, 0, 17,
               top=(224, 168, 114), left=adobe_tex((216, 156, 102), 826), right=adobe_tex((196, 138, 88), 827))
    sp.box(0.18, 0.16, 0.66, 0.56, 17, 19.5, top=thatch_tex((196, 158, 92), 828),
           left=solid((124, 82, 50)), right=solid((102, 66, 40)), ao=False)
    _palm_tree(sp, 1.68, 1.66, 0.88, lean=(0.04, -0.05), seed=829)
    _cactus(sp, 0.24, 1.70, 0.88)
    bush(sp, 0.78, 0.74, 5.2, (74, 154, 72), 830)
    return sp


def paseo_playa():
    sp = Sprite(2, 2, 84)
    sp.lot(sand_tex((236, 210, 154), 831), border=((196, 170, 118), 1.6))
    # Orilla de mar turquesa en el frente (+y)
    sp.path(0.0, 1.50, 2.0, 2.0, solid((54, 188, 212), 0.05, 832))
    d = ImageDraw.Draw(sp.ground)
    d.line([tuple(sp.P(0.0, 1.50)), tuple(sp.P(2.0, 1.50))], fill=(248, 252, 255, 220), width=max(3, int(2.0 * K)))
    # Muelle / paseo de madera elevado sobre pilotes
    for px in (0.20, 0.72, 1.28, 1.80):
        sp.cylinder(px, 1.14, 0, 1.4, 3.0, (112, 76, 44), shadow=False)
    sp.box(0.16, 0.24, 1.84, 1.16, 2, 5.5, top=siding((184, 138, 90), 4.0, 833),
           left=solid((138, 96, 58)), right=solid((114, 78, 46)))
    _palm_tree(sp, 0.28, 0.34, 1.0, lean=(0.05, 0.04), z=5.5, seed=834)
    _palm_tree(sp, 1.70, 0.36, 0.92, lean=(-0.06, 0.04), z=5.5, seed=835)
    # Sombrillas rayadas y banco elevado sobre el muelle
    _umbrella(sp, 0.66, 0.72, 5.5, col1=(232, 86, 68), col2=(252, 248, 240))
    _umbrella(sp, 1.32, 0.74, 5.5, col1=(48, 178, 188), col2=(252, 248, 240))
    for lx in (0.87, 1.11):
        sp.box(lx - 0.02, 0.41, lx + 0.02, 0.47, 5.5, 7.5, top=(90, 94, 102), left=(70, 74, 82), right=(54, 58, 66), ao=False, shadow=False)
    sp.box(0.84, 0.40, 1.14, 0.48, 7.5, 9.2, top=(242, 244, 246), left=(222, 226, 230), right=(196, 200, 206), ao=False, shadow=False)
    sp.box(0.85, 0.39, 1.13, 0.41, 9.2, 13.5, top=(242, 244, 246), left=(222, 226, 230), right=(196, 200, 206), ao=False, shadow=False)
    # Tablas de surf en soporte
    d = ImageDraw.Draw(sp.img)
    for dx, col in ((0.0, (248, 126, 72)), (0.06, (54, 198, 206)), (0.12, (248, 212, 72))):
        d.line([tuple(sp.P(1.48 + dx, 1.06, 5.5)), tuple(sp.P(1.49 + dx, 1.04, 19.5))], fill=col + (255,), width=max(3, int(2.4 * K)))
    _lantern(sp, 0.20, 1.12, 16, pole=(122, 82, 48), glow=(255, 214, 120), z=5.5)
    _lantern(sp, 1.78, 1.12, 16, pole=(122, 82, 48), glow=(255, 214, 120), z=5.5)
    return sp


def plaza_totem():
    sp = Sprite(2, 2, 98)
    sp.lot(paving((210, 168, 104), 841, 7.0), border=((182, 62, 46), 1.6))
    sp.path(0.32, 0.32, 1.68, 1.68, paving((224, 184, 120), 842, 5.5), border=((54, 186, 174), 1.6))
    # Acacias planas traseras
    for ax, ay, sd in ((0.24, 0.28, 843), (1.72, 0.28, 844)):
        sp.cylinder(ax, ay, 0, 2.2, 18, (108, 72, 46), shadow=True)
        sp.blob(ax, ay, 21, 13.0, (98, 154, 64), 0.42, sd, shadow=False)
    # Gran totem ceremonial tallado (madera, jade y oro)
    tx, ty = 0.78, 0.66
    sp.box(tx - 0.14, ty - 0.14, tx + 0.14, ty + 0.14, 0, 6, top=(222, 184, 114),
           left=(196, 154, 86), right=(168, 128, 70))
    sp.cylinder(tx, ty, 6, 5.2, 16, (132, 74, 42), band=(6, 10, (54, 186, 174)), shadow=True)
    sp.cylinder(tx, ty, 22, 4.6, 15, (54, 166, 152), band=(5, 9, (182, 62, 46)), shadow=False)
    sp.cylinder(tx, ty, 37, 4.0, 14, (132, 74, 42), band=(5, 9, (244, 198, 72)), shadow=False)
    # Alas talladas del totem
    sp.box(tx - 0.22, ty - 0.03, tx + 0.22, ty + 0.03, 38, 43,
           top=(244, 198, 72), left=(182, 62, 46), right=(146, 48, 36), ao=False, shadow=False)
    sp.blob(tx, ty, 56, 4.4, (252, 210, 80), 1.0, 845, shadow=False, specular=0.5)
    # Fogata ceremonial en primer plano
    _campfire_pit(sp, 1.24, 1.24, 0.0)
    bench(sp, 0.54, 1.40, "x", color=(136, 84, 48))
    for bx, by in ((0.28, 1.72), (1.72, 1.72)):
        sp.cylinder(bx, by, 0, 2.5, 8.0, (176, 134, 72), top_color=(255, 164, 52), shadow=False)
    return sp


def agora_griega():
    sp = Sprite(2, 2, 92)
    sp.lot(paving((242, 240, 234), 851, 7.0), border=((44, 96, 186), 1.6))
    sp.path(0.24, 0.24, 1.76, 1.76, paving((248, 246, 242), 852, 5.0), border=((232, 192, 74), 1.4))
    # Estanque reflejante turquesa
    _water_pool(sp, 1.28, 1.28, 0.34, 0.34, rim_col=(244, 242, 236), water_col=(56, 194, 224), on_ground=True)
    # Columnata en escuadra trasera
    sp.box(0.18, 0.18, 1.42, 0.44, 0, 3.5, top=flat_roof((244, 242, 236), 853),
           left=solid((226, 224, 218)), right=solid((202, 200, 196)))
    _ionic_columns(sp, [(0.24 + i * 0.22, 0.31) for i in range(6)], 3.5, 21.0)
    sp.box(0.18, 0.18, 1.42, 0.44, 24.5, 29.0, top=clay_tile((42, 98, 194), 6, 4.5, 854),
           left=solid((236, 200, 82)), right=solid((204, 170, 68)), ao=False)
    # Cipreses clasicos
    _cypress_tree(sp, 1.72, 0.30, 0.96)
    _cypress_tree(sp, 0.24, 1.68, 0.90)
    # Estatua dorada de laurel sobre pedestal de marmol
    sp.box(0.56, 0.72, 0.84, 1.00, 0, 12, top=flat_roof((244, 242, 236), 855),
           left=marble_tex((240, 238, 232), seed=856), right=marble_tex((214, 212, 206), seed=857))
    sp.cylinder(0.70, 0.86, 12, 3.2, 13.0, (242, 200, 74), top_color=(255, 226, 118), shadow=False)
    sp.blob(0.70, 0.86, 28, 3.8, (252, 216, 92), 1.0, 858, shadow=False, specular=0.55)
    bench(sp, 0.56, 1.48, "x", color=(238, 236, 230))
    return sp


def jardin_espectral():
    sp = Sprite(2, 2, 90)
    sp.lot(grass_top((46, 62, 68), 861), border=((34, 38, 48), 1.6))
    sp.path(0.84, 0.0, 1.16, 2.0, paving((68, 72, 84), 862, 5.0))
    sp.path(0.0, 0.84, 2.0, 1.16, paving((68, 72, 84), 863, 5.0))
    # Arboles retorcidos
    _twisted_tree(sp, 0.32, 0.34, 1.0)
    _twisted_tree(sp, 1.68, 0.36, 0.92)
    # Arco gotico de piedra sobre el sendero norte
    sp.box(0.70, 0.42, 0.84, 0.54, 0, 26, top=solid((74, 76, 90)),
           left=gothic_slate_tex((68, 70, 84), 864), right=gothic_slate_tex((54, 56, 70), 865))
    sp.box(1.16, 0.42, 1.30, 0.54, 0, 26, top=solid((74, 76, 90)),
           left=gothic_slate_tex((68, 70, 84), 866), right=gothic_slate_tex((54, 56, 70), 867))
    sp.box(0.68, 0.40, 1.32, 0.56, 26, 33, top=flat_roof((56, 58, 72), 868),
           left=gothic_slate_tex((68, 70, 84), 869), right=solid((54, 56, 70)), ao=False)
    sp.cone(0.76, 0.48, 33, 4.5, 9, (44, 46, 60), shadow=False)
    sp.cone(1.24, 0.48, 33, 4.5, 9, (44, 46, 60), shadow=False)
    # Faroles espirituales turquesa-cian y arbol frontal
    for lx, ly in ((0.72, 0.72), (1.28, 0.72), (0.72, 1.28), (1.28, 1.28)):
        _lantern(sp, lx, ly, 19, pole=(34, 36, 44), glow=(98, 250, 226))
    _twisted_tree(sp, 0.34, 1.68, 0.86)
    _wrought_iron_fence(sp, (0.14, 1.88), (0.76, 1.88), 6.0)
    _wrought_iron_fence(sp, (1.24, 1.88), (1.86, 1.88), 6.0)
    return sp


def plaza_holo():
    sp = Sprite(2, 2, 100)
    sp.lot(paving((30, 34, 44), 871, 7.0), border=((0, 228, 250), 1.6))
    # Plataforma escalonada con ribete neon
    sp.box(0.28, 0.28, 1.72, 1.72, 0, 5, top=paving((40, 46, 60), 872, 6.0),
           left=facade(solid((34, 38, 50)), [("band", 2.8, 4.6, (0, 232, 255))]),
           right=facade(solid((28, 32, 42)), [("band", 2.8, 4.6, (255, 168, 52))]))
    # Pilonas neon traseras
    for px, py in ((0.40, 0.40), (1.60, 0.40)):
        sp.cylinder(px, py, 5, 2.2, 24.0, (42, 46, 60), band=(18, 22, (0, 232, 255)), top_color=(0, 244, 255), shadow=False)
    # Emisor holografico central y prisma flotante cian
    sp.cylinder(1.0, 1.0, 5, 14.0, 6.0, (44, 50, 66), band=(2.5, 4.5, (0, 232, 255)), top_color=(26, 30, 42), shadow=True)
    d = ImageDraw.Draw(sp.img)
    c_base = sp.P(1.0, 1.0, 11)
    c_mid = sp.P(1.0, 1.0, 36)
    c_top = sp.P(1.0, 1.0, 58)
    # Cono de luz y octaedro holografico translucido
    d.polygon([tuple(c_base), (c_mid[0] - 16 * K, c_mid[1]), (c_mid[0] + 16 * K, c_mid[1])], fill=(0, 232, 255, 48))
    p_l = (c_mid[0] - 13 * K, c_mid[1])
    p_r = (c_mid[0] + 13 * K, c_mid[1])
    p_f = (c_mid[0], c_mid[1] + 6.5 * K)
    p_b = sp.P(1.0, 1.0, 18)
    d.polygon([tuple(c_top), p_l, p_f], fill=(120, 248, 255, 195), outline=(220, 255, 255, 245))
    d.polygon([tuple(c_top), p_f, p_r], fill=(0, 198, 232, 195), outline=(220, 255, 255, 245))
    d.polygon([tuple(p_b), p_l, p_f], fill=(40, 226, 250, 175), outline=(200, 252, 255, 230))
    d.polygon([tuple(p_b), p_f, p_r], fill=(0, 156, 198, 175), outline=(200, 252, 255, 230))
    # Anillos orbitales neon
    d.arc([c_mid[0] - 18 * K, c_mid[1] - 7 * K, c_mid[0] + 18 * K, c_mid[1] + 7 * K], 0, 360,
          fill=(255, 176, 62, 220), width=max(2, int(1.2 * K)))
    # Bancos futuristas elevados sobre la plataforma (z=5) y pilonas frontales
    for bx in (0.54, 1.46):
        sp.box(bx - 0.03, 0.90, bx + 0.03, 1.10, 5.0, 7.5, top=(34, 38, 50), left=(30, 34, 46), right=(24, 28, 38), ao=False, shadow=False)
        sp.box(bx - 0.04, 0.86, bx + 0.04, 1.14, 7.5, 9.5, top=(64, 70, 88),
               left=facade(solid((46, 52, 68)), [("band", 0.2, 1.0, (0, 232, 255))]),
               right=solid((36, 40, 54)), ao=False, shadow=False)
    for px, py in ((0.40, 1.60), (1.60, 1.60)):
        sp.cylinder(px, py, 5, 2.2, 20.0, (42, 46, 60), band=(14, 18, (255, 170, 52)), top_color=(0, 244, 255), shadow=False)
    return sp


# ==============================================================================
# Registro exportado (104 sprites exactos: 96 viviendas + 8 parques)
# ==============================================================================
_BIOME_BUILDERS = {
    "nieve": _build_nieve,
    "montana": _build_montana,
    "desierto": _build_desierto,
    "playa": _build_playa,
    "indigena": _build_indigena,
    "griega": _build_griega,
    "fantasma": _build_fantasma,
    "cyberpunk": _build_cyberpunk,
}


def _make_house_builder(key: str, builder_fn, lv: int, design: int):
    def fn():
        return builder_fn(lv, design)
    fn.__name__ = key
    return fn


def all_biome_houses_and_parks() -> dict:
    """Devuelve el diccionario {sprite_name: builder_fn} con los 104 sprites tematicos."""
    out = {}
    for biome, builder_fn in _BIOME_BUILDERS.items():
        for lv in (1, 2, 3):
            for design in (1, 2, 3, 4):
                key = f"casa_{biome}_{lv}_{design}_1"
                out[key] = _make_house_builder(key, builder_fn, lv, design)
    out.update({
        # 8 parques / plazas tematicas (2x2)
        "plaza_hielo": plaza_hielo,
        "mirador_montana": mirador_montana,
        "oasis_desierto": oasis_desierto,
        "paseo_playa": paseo_playa,
        "plaza_totem": plaza_totem,
        "agora_griega": agora_griega,
        "jardin_espectral": jardin_espectral,
        "plaza_holo": plaza_holo,
    })
    return out
