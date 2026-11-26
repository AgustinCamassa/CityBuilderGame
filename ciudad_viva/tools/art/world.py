"""Mundo: cesped continuo, agua, acantilado, atlas de carreteras y adornos (arboles, rocas)."""
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw
from engine import Sprite, K, SS, S, TW, TH, noise, to_img, to_arr, downsample, shade_color
from props import tree, pine, bush, flowers

RNG = np.random.default_rng


def ptile_noise(size_w, size_h, cell, seed):
    """Ruido de valores periodico (se puede repetir sin costuras)."""
    rng = RNG(seed)
    gw, gh = max(2, int(size_w / cell)), max(2, int(size_h / cell))
    g = rng.random((gh, gw)).astype(np.float32)
    t = np.tile(g, (3, 3))
    big = cv2.resize(t, (gw * 3 * max(1, int(cell)), gh * 3 * max(1, int(cell))), interpolation=cv2.INTER_CUBIC)
    cw, ch = big.shape[1] // 3, big.shape[0] // 3
    out = big[ch:2 * ch, cw:2 * cw]
    return cv2.resize(out, (size_w, size_h), interpolation=cv2.INTER_AREA)


def _fbm(w, h, cells, weights, seed):
    out = np.zeros((h, w), np.float32)
    tot = 0.0
    for i, (c, wt) in enumerate(zip(cells, weights)):
        out += wt * (ptile_noise(w, h, c, seed + i * 17) - 0.5) * 2
        tot += wt
    return out / tot


def grass_texture(size=1024, seed=3):
    base = np.array((100, 164, 72), np.float32) / 255
    f = _fbm(size, size, [256, 96, 40, 14, 5], [1.0, 0.8, 0.6, 0.5, 0.35], seed)
    a = np.ones((size, size, 4), np.float32)
    # variacion de tono hacia amarillo/azul para que no se vea monotono
    hue = _fbm(size, size, [200, 80], [1.0, 0.6], seed + 50)
    col = base[None, None, :] * (1 + 0.15 * f[..., None])
    col[..., 0] += 0.035 * hue
    col[..., 2] -= 0.02 * hue
    a[..., :3] = np.clip(col, 0, 1)
    img = to_img(a)
    # briznas y flores (dibujadas con envoltura para que sea periodico)
    rng = RNG(seed + 99)
    big = Image.new("RGBA", (size * 3, size * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    for _ in range(int(size * size / 520)):
        x, y = rng.random() * size, rng.random() * size
        l = 3 + rng.random() * 6
        lean = (rng.random() - 0.5) * 4
        dark = rng.random() < 0.5
        c = (60, 120, 52, 120) if dark else (150, 204, 96, 120)
        for ox in (0, size):
            for oy in (0, size):
                px, py = x + ox, y + oy
                d.line([(px, py), (px + lean, py - l)], fill=c, width=1)
    for _ in range(int(size * size / 9000)):
        x, y = rng.random() * size, rng.random() * size
        c = [(255, 255, 255, 230), (255, 224, 90, 230), (255, 255, 255, 230)][rng.integers(0, 3)]
        r = 1.2 + rng.random() * 0.8
        for ox in (0, size):
            for oy in (0, size):
                d.ellipse([x + ox - r, y + oy - r, x + ox + r, y + oy + r], fill=c)
    # recorte periodico: sumar las copias desplazadas
    layer = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    for ox in (-size, 0, size):
        for oy in (-size, 0, size):
            layer.alpha_composite(big.crop((size + ox, size + oy, size * 2 + ox, size * 2 + oy)))
    img.alpha_composite(layer)
    return img


def water_texture(size=512, seed=5):
    f1 = _fbm(size, size, [128, 48, 20], [1.0, 0.7, 0.4], seed)
    f2 = _fbm(size, size, [96, 32], [1.0, 0.6], seed + 9)
    ridge = 1 - np.abs(f2)
    ridge = np.clip((ridge - 0.78) / 0.22, 0, 1) ** 1.6
    base = np.array((52, 134, 190), np.float32) / 255
    a = np.ones((size, size, 4), np.float32)
    col = base[None, None, :] * (1 + 0.10 * f1[..., None])
    col += ridge[..., None] * np.array((0.30, 0.34, 0.30), np.float32)[None, None, :] * 0.26
    a[..., :3] = np.clip(col, 0, 1)
    return to_img(a)


def cliff_texture(w=256, h=128, seed=7):
    """Cara del acantilado: tierra con vetas horizontales, piedras y borde de cesped arriba (v=0)."""
    f = _fbm(w, h, [64, 24, 8], [1.0, 0.7, 0.5], seed)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    strata = 0.5 * np.sin(yy * 38 + 1.7 * ptile_noise(w, h, 40, seed + 3)) + 0.5
    base = np.array((142, 104, 70), np.float32) / 255
    a = np.ones((h, w, 4), np.float32)
    col = base[None, None, :] * (1 + 0.16 * f[..., None] + 0.10 * (strata[..., None] - 0.5))
    col *= (1.0 - 0.45 * yy)[..., None]                    # mas oscuro hacia abajo
    a[..., :3] = np.clip(col, 0, 1)
    img = to_img(a)
    d = ImageDraw.Draw(img)
    rng = RNG(seed + 4)
    for _ in range(26):
        x, y = rng.random() * w, 14 + rng.random() * (h - 20)
        rx, ry = 4 + rng.random() * 7, 2.5 + rng.random() * 4
        sh = int(110 + rng.random() * 40)
        for ox in (-w, 0, w):
            d.ellipse([x + ox - rx, y - ry, x + ox + rx, y + ry], fill=(sh, sh - 12, sh - 28, 255), outline=(60, 44, 32, 255))
    # labio de cesped
    lip = ptile_noise(w, 1, 6, seed + 11)[0] * 4
    for x in range(w):
        yy2 = int(8 + lip[x])
        d.line([(x, 0), (x, yy2)], fill=(92, 156, 66, 255))
        d.line([(x, yy2), (x, yy2 + 2)], fill=(60, 110, 48, 255))
    return img


# ------------------------------------------------------------------------------------------------
# Carreteras: atlas 4x4 de losetas de 256x128 (indices por mascara N=1,E=2,S=4,W=8)
# N = (x, y-1) arriba-derecha, E = (x+1, y) abajo-derecha, S = (x, y+1) abajo-izquierda, W = (x-1, y) arriba-izquierda.
# ------------------------------------------------------------------------------------------------
TILE_W, TILE_H = 256, 128
ROAD_SS = 3


def _seg_dist(u, v, p, q):
    px, py = q[0] - p[0], q[1] - p[1]
    t = ((u - p[0]) * px + (v - p[1]) * py) / (px * px + py * py)
    t = np.clip(t, 0, 1)
    return np.hypot(u - (p[0] + t * px), v - (p[1] + t * py))


LEVEL_HALFW = {1: 0.124, 2: 0.220, 3: 0.272, 4: 0.318, 5: 0.382}
HIGHWAY_HALFW = 0.330


def road_tile(mask, seed=0, level=1, highway=False):
    W, H = TILE_W * ROAD_SS, TILE_H * ROAD_SS
    sx = (np.arange(W, dtype=np.float32) + 0.5) / W * 2 - 1
    sy = (np.arange(H, dtype=np.float32) + 0.5) / H * 2
    a, b = sx[None, :], sy[:, None]
    u = (a + b) / 2
    v = (b - a) / 2
    inside = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
    arms = {1: ((0.5, 0.5), (0.5, -0.6)), 2: ((0.5, 0.5), (1.6, 0.5)), 4: ((0.5, 0.5), (0.5, 1.6)), 8: ((0.5, 0.5), (-0.6, 0.5))}
    halfw = HIGHWAY_HALFW if highway else LEVEL_HALFW[level]
    dist = np.full((H, W), 9.0, np.float32)
    med_dist = np.full((H, W), 9.0, np.float32)
    for bit, (p, q) in arms.items():
        if mask & bit:
            d_seg = _seg_dist(u, v, p, q)
            dist = np.minimum(dist, d_seg)
            med_dist = np.minimum(med_dist, d_seg)
    if mask == 0:
        dist = np.hypot(u - 0.5, v - 0.5) * 0.9
    sd = dist - halfw                                         # <0 = carretera + bordillo
    n1 = ptile_noise(W, H, 6 * ROAD_SS, seed + 1)
    n2 = ptile_noise(W, H, 1.6 * ROAD_SS, seed + 2)
    asphalt = np.array((72, 76, 86), np.float32) / 255
    # Nivel 4 tiene aceras claras un poco mas anchas y cuidadas
    walk = np.array((214, 210, 198) if level == 4 else (196, 192, 184), np.float32) / 255
    curb = np.array((228, 226, 220), np.float32) / 255
    walk_c = walk[None, None, :] * (1 + 0.06 * (n1 - 0.5)[..., None] + 0.05 * (n2 - 0.5)[..., None])
    tile_step = 7 if level == 4 else 6
    tile_lines = (np.abs(((u * tile_step) % 1) - 0.5) > 0.47) | (np.abs(((v * tile_step) % 1) - 0.5) > 0.47)
    walk_c = np.where(tile_lines[..., None], walk_c * 0.90, walk_c)
    asph_c = asphalt[None, None, :] * (1 + 0.10 * (n1 - 0.5)[..., None] + 0.12 * (n2 - 0.5)[..., None])
    aa = ROAD_SS * 1.0 / (TILE_H * ROAD_SS) * 1.2
    curb_w = 0.024
    m_curb = np.clip(0.5 - sd / (aa * 0.7), 0, 1) * np.clip(0.5 + (sd + curb_w) / (aa * 0.7), 0, 1)
    col = walk_c
    col = col * (1 - m_curb[..., None]) + curb[None, None, :] * m_curb[..., None]
    m_a2 = np.clip(0.5 - (sd + curb_w) / (aa * 0.7), 0, 1)
    col = col * (1 - m_a2[..., None]) + asph_c * m_a2[..., None]
    shadow = np.clip(1 - (-(sd + curb_w)) / 0.055, 0, 1) * m_a2
    col *= (1 - 0.18 * shadow[..., None])

    yellow = np.array((240, 208, 84), np.float32) / 255
    white = np.array((244, 244, 240), np.float32) / 255
    green = np.array((92, 156, 72), np.float32) / 255
    green_dark = np.array((64, 118, 52), np.float32) / 255
    rail_bed = np.array((124, 118, 108), np.float32) / 255
    sleeper = np.array((82, 64, 52), np.float32) / 255
    steel = np.array((206, 214, 224), np.float32) / 255
    barrier = np.array((204, 202, 196), np.float32) / 255
    geo = {1: (0.5 - v, u - 0.5), 2: (u - 0.5, v - 0.5), 4: (v - 0.5, u - 0.5), 8: (0.5 - u, v - 0.5)}
    lw = 0.008
    arm_count = bin(mask).count('1')

    def paint(col, line_mask, color, strength=0.92):
        return col * (1 - strength * line_mask[..., None]) + color[None, None, :] * strength * line_mask[..., None]

    for bit, (along, lat) in geo.items():
        if not mask & bit:
            continue
        start = halfw + 0.02
        if mask in (5, 10) or arm_count == 1:
            start = 0.0
        arm = ((along > start) & (along <= 0.5)).astype(np.float32) * m_a2
        dash = (((along * 8) % 1) < 0.52).astype(np.float32)

        def ln(off, width=lw):
            return np.clip(0.5 - (np.abs(lat - off) - width) / (aa * 0.5), 0, 1)

        if highway:
            col = paint(col, ln(0.0, 0.018) * arm, barrier, 1.0)
            for sgn in (-1, 1):
                col = paint(col, ln(sgn * (halfw - 0.036), 0.009) * arm, white)
                for k in (1, 2):
                    col = paint(col, ln(sgn * (0.02 + k * 0.098), lw) * arm * dash, white)
        elif level == 1:
            # 1 carril ida + 1 vuelta: linea central amarilla discontinua
            col = paint(col, ln(0.0, 0.009) * arm * dash, yellow)
        elif level == 2:
            # 2 carriles ida + 2 vuelta: doble linea amarilla + 1 discontinua blanca por lado
            for sgn in (-1, 1):
                col = paint(col, ln(sgn * 0.009, 0.006) * arm, yellow)
                col = paint(col, ln(sgn * 0.098, lw) * arm * dash, white)
        elif level == 3:
            # 2+2 con bulevar verde central (divisores de carril blancos a +/- 0.150)
            for sgn in (-1, 1):
                col = paint(col, ln(sgn * 0.150, lw) * arm * dash, white)
        elif level == 4:
            # 3 carriles ida + 3 vuelta sin bulevar central + aceras mas anchas
            for sgn in (-1, 1):
                col = paint(col, ln(sgn * 0.010, 0.006) * arm, yellow)
                col = paint(col, ln(sgn * 0.098, lw) * arm * dash, white)
                col = paint(col, ln(sgn * 0.196, lw) * arm * dash, white)
                col = paint(col, ln(sgn * 0.284, 0.007) * arm, white, 0.75)
        elif level == 5:
            # 3+3 carriles exteriores ensanchados con tranvia central (divisores a +/-0.162 y +/-0.260)
            for sgn in (-1, 1):
                col = paint(col, ln(sgn * 0.162, lw) * arm * dash, white)
                col = paint(col, ln(sgn * 0.260, lw) * arm * dash, white)
                col = paint(col, ln(sgn * 0.348, 0.007) * arm, white, 0.75)

    # Bulevar verde continuo (nivel 3) en rectas y esquinas (deja paso abierto en cruces de 3/4 vias)
    if not highway and level == 3 and mask != 0 and arm_count <= 2:
        med_m = np.clip(0.5 - (med_dist - 0.048) / (aa * 0.7), 0, 1) * m_a2
        med_curb = np.clip(0.5 - np.abs(med_dist - 0.044) / (aa * 0.6), 0, 1) * m_a2
        turf = green[None, None, :] * (1 + 0.14 * (n2 - 0.5)[..., None])
        col = col * (1 - med_m[..., None]) + turf * med_m[..., None]
        col = paint(col, med_curb, curb, 0.92)
        # Puntos de seto verde oscuro a lo largo del bulevar
        if mask in (5, 10):
            along_c = v if mask == 5 else u
            shrub = ((med_dist < 0.022) & (((along_c * 3.0) % 1) < 0.35)).astype(np.float32) * med_m
            col = paint(col, shrub, green_dark, 0.85)

    # Vias de tranvia en el centro (nivel 5): continuo en rectas/esquinas y rieles empotrados en cruces
    if not highway and level == 5 and mask != 0:
        if arm_count <= 2:
            bed_m = np.clip(0.5 - (med_dist - 0.064) / (aa * 0.7), 0, 1) * m_a2
            col = col * (1 - bed_m[..., None]) + rail_bed[None, None, :] * bed_m[..., None]
        for bit, (along, lat) in geo.items():
            if not mask & bit:
                continue
            start_r = 0.0 if (arm_count <= 2 or mask in (5, 10)) else 0.0
            arm_r = ((along >= start_r) & (along <= 0.5)).astype(np.float32) * m_a2
            if arm_count <= 2:
                slp = ((np.abs(lat) < 0.042) & (((along * 12) % 1) < 0.36)).astype(np.float32) * arm_r
                col = paint(col, slp, sleeper, 0.85)
            for sgn in (-1, 1):
                rail_m = np.clip(0.5 - (np.abs(lat - sgn * 0.028) - 0.005) / (aa * 0.45), 0, 1) * arm_r
                col = paint(col, rail_m, steel, 0.95)
        if arm_count >= 2:
            # Cruz central de rieles para esquinas / intersecciones
            cross_u = ((np.abs(u - 0.5) < 0.036) & (np.abs(v - 0.5) < 0.036)).astype(np.float32) * m_a2
            col = paint(col, cross_u, rail_bed if arm_count <= 2 else asphalt, 0.45)

    # borde de la loseta donde no hay carretera vecina (linea oscura de acera)
    edge_col = np.array((150, 146, 138), np.float32) / 255
    for bit, dd in ((1, v), (2, 1 - u), (4, 1 - v), (8, u)):
        if not mask & bit:
            m = np.clip(1 - dd / 0.018, 0, 1) * 0.55
            col = col * (1 - m[..., None]) + edge_col[None, None, :] * m[..., None]
    out = np.zeros((H, W, 4), np.float32)
    out[..., :3] = np.clip(col, 0, 1)
    out[..., 3] = inside.astype(np.float32)
    if highway:
        gravel = np.array((148, 146, 136), np.float32) / 255
        sh = np.clip(0.5 - (dist - (halfw + 0.045)) / (aa * 0.7), 0, 1)
        out[..., :3] = np.clip(col * m_a2[..., None] + gravel[None, None, :] * (1 - m_a2[..., None]), 0, 1)
        out[..., 3] = inside.astype(np.float32) * sh
    return downsample(to_img(out), ROAD_SS)


def highway_tile():
    return road_tile(5, seed=77, level=4, highway=True)


def road_atlas(level=1):
    atlas = Image.new("RGBA", (TILE_W * 4, TILE_H * 4), (0, 0, 0, 0))
    for m in range(16):
        t = road_tile(m, seed=m * 3, level=level)
        atlas.alpha_composite(t, ((m % 4) * TILE_W, (m // 4) * TILE_H))
    return atlas


# ------------------------------------------------------------------------------------------------
# Adornos 1x1 (arboles, rocas, arbustos)
# ------------------------------------------------------------------------------------------------
def _deco(fn, height=60):
    sp = Sprite(1, 1, height, padx=24, pad_bottom=26, top_extra=18)
    fn(sp)
    return sp


def deco_tree_a():
    return _deco(lambda sp: tree(sp, 0.5, 0.5, 2.0, 21), 96)


def deco_tree_b():
    g = [(92, 160, 70), (110, 176, 78), (80, 148, 70), (128, 186, 86)]
    return _deco(lambda sp: tree(sp, 0.5, 0.5, 1.8, 33, greens=g), 96)


def deco_tree_c():
    g = [(150, 160, 70), (176, 170, 70), (130, 150, 62), (196, 176, 80)]
    return _deco(lambda sp: tree(sp, 0.5, 0.5, 1.9, 44, greens=g), 96)


def deco_pine_a():
    return _deco(lambda sp: pine(sp, 0.5, 0.5, 2.1), 110)


def deco_pine_b():
    def f(sp):
        pine(sp, 0.30, 0.34, 1.7)
        pine(sp, 0.68, 0.62, 1.9, color=(46, 108, 70))
    return _deco(f, 110)


def deco_rock():
    def f(sp):
        sp.blob(0.40, 0.46, 9, 16, (150, 148, 142), 0.78, 2, variation=0.2, specular=0.1)
        sp.blob(0.64, 0.62, 7, 11.5, (168, 164, 156), 0.78, 3, variation=0.2, specular=0.1)
        sp.blob(0.28, 0.68, 5, 8, (138, 136, 130), 0.78, 4, variation=0.2, specular=0.1)
        bush(sp, 0.72, 0.30, 6.5, (70, 148, 70), 5)
    return _deco(f, 44)


def deco_bushes():
    def f(sp):
        bush(sp, 0.38, 0.44, 11, (62, 142, 70), 6)
        bush(sp, 0.66, 0.58, 9.5, (78, 158, 74), 7)
        bush(sp, 0.30, 0.70, 7, (92, 168, 78), 8)
        flowers(sp, 0.62, 0.70, 8, spread=0.14, seed=9, z=2)
    return _deco(f, 44)


CAR_COLORS = [(214, 62, 54), (60, 110, 200), (236, 200, 60), (240, 240, 244), (70, 74, 84), (70, 160, 100)]
BUS_STYLES = [
    ((52, 134, 214), (244, 248, 252), (240, 152, 46)),
    ((234, 168, 42), (248, 248, 250), (44, 114, 196)),
]


def _draw_car_dir(sp, dtag, color):
    # Tamano realista y proporcional respecto a las casas (0.185 x 0.078 casillas; cabe en todos los carriles 0.098)
    axis_x = dtag in ("px", "nx")
    fwd = 1 if dtag in ("px", "py") else -1
    length, width = 0.185, 0.078
    lx, ly = (length, width) if axis_x else (width, length)
    x0, y0, x1, y1 = 0.5 - lx * 0.5, 0.5 - ly * 0.5, 0.5 + lx * 0.5, 0.5 + ly * 0.5
    dark = shade_color(color, 0.72)
    roof_c = shade_color(color, 1.08)
    # Ruedas en el suelo
    sp.box(x0 + 0.01, y0 + 0.01, x1 - 0.01, y1 - 0.01, 0.0, 1.2,
           top=(40, 42, 48), left=(34, 36, 42), right=(26, 28, 34), ao=False)
    # Carroceria inferior
    sp.box(x0, y0, x1, y1, 1.0, 4.2,
           top=roof_c, left=color, right=dark, ao=False, shadow=False)
    # Cabina + cristales oscuros
    cx0, cy0, cx1, cy1 = (0.5 - length * 0.24, y0 + 0.008, 0.5 + length * 0.20, y1 - 0.008) if axis_x \
        else (x0 + 0.008, 0.5 - length * 0.24, x1 - 0.008, 0.5 + length * 0.20)
    if fwd < 0:
        if axis_x:
            cx0, cx1 = 0.5 - length * 0.20, 0.5 + length * 0.24
        else:
            cy0, cy1 = 0.5 - length * 0.20, 0.5 + length * 0.24
    sp.box(cx0, cy0, cx1, cy1, 4.2, 6.4,
           top=roof_c, left=(84, 122, 152), right=(62, 92, 118), ao=False, shadow=False)
    # Faros delanteros (blanco/amarillo) en sentido de marcha y pilotos traseros rojos
    hx = (x1 - 0.015 if fwd > 0 else x0) if axis_x else 0.5
    hy = 0.5 if axis_x else (y1 - 0.015 if fwd > 0 else y0)
    if (axis_x and fwd > 0) or (not axis_x and fwd > 0):
        # Delantera visible al espectador
        bx0, by0 = (x1 - 0.012, y0 + 0.01) if axis_x else (x0 + 0.01, y1 - 0.012)
        bx1, by1 = (x1 + 0.004, y1 - 0.01) if axis_x else (x1 - 0.01, y1 + 0.004)
        sp.box(bx0, by0, bx1, by1, 1.6, 3.0, top=(255, 246, 176), left=(255, 244, 160), right=(255, 244, 160), ao=False, shadow=False)
    else:
        # Trasera visible al espectador (pilotos rojos)
        bx0, by0 = (x1 - 0.012, y0 + 0.01) if axis_x else (x0 + 0.01, y1 - 0.012)
        bx1, by1 = (x1 + 0.004, y1 - 0.01) if axis_x else (x1 - 0.01, y1 + 0.004)
        sp.box(bx0, by0, bx1, by1, 1.6, 3.0, top=(232, 52, 46), left=(226, 48, 42), right=(200, 40, 36), ao=False, shadow=False)


def _draw_bus_dir(sp, dtag, body, roof_c, stripe):
    axis_x = dtag in ("px", "nx")
    fwd = 1 if dtag in ("px", "py") else -1
    length, width = 0.34, 0.084
    lx, ly = (length, width) if axis_x else (width, length)
    x0, y0, x1, y1 = 0.5 - lx * 0.5, 0.5 - ly * 0.5, 0.5 + lx * 0.5, 0.5 + ly * 0.5
    sp.box(x0 + 0.01, y0 + 0.01, x1 - 0.01, y1 - 0.01, 0.0, 1.4,
           top=(36, 38, 44), left=(30, 32, 38), right=(24, 26, 32), ao=False)
    # Faldon inferior + franja
    sp.box(x0, y0, x1, y1, 1.2, 4.6,
           top=body, left=body, right=shade_color(body, 0.78), ao=False, shadow=False)
    sp.box(x0, y0, x1, y1, 3.0, 4.2,
           top=stripe, left=stripe, right=shade_color(stripe, 0.80), ao=False, shadow=False)
    # Bandas de ventanillas continuas + techo blanco
    sp.box(x0, y0, x1, y1, 4.6, 8.6,
           top=roof_c, left=(78, 120, 156), right=(56, 88, 118), ao=False, shadow=False)
    sp.box(x0, y0, x1, y1, 8.6, 10.2,
           top=roof_c, left=roof_c, right=shade_color(roof_c, 0.84), ao=False, shadow=False)
    # Luz de destino o pilotos segun sentido
    fcol = (255, 242, 160) if fwd > 0 else (228, 52, 46)
    bx0, by0 = (x1 - 0.014, y0 + 0.01) if axis_x else (x0 + 0.01, y1 - 0.014)
    bx1, by1 = (x1 + 0.005, y1 - 0.01) if axis_x else (x1 - 0.01, y1 + 0.005)
    sp.box(bx0, by0, bx1, by1, 2.0, 3.6, top=fcol, left=fcol, right=shade_color(fcol, 0.8), ao=False, shadow=False)


def _draw_tram_dir(sp, dtag):
    axis_x = dtag in ("px", "nx")
    fwd = 1 if dtag in ("px", "py") else -1
    length, width = 0.42, 0.082
    lx, ly = (length, width) if axis_x else (width, length)
    x0, y0, x1, y1 = 0.5 - lx * 0.5, 0.5 - ly * 0.5, 0.5 + lx * 0.5, 0.5 + ly * 0.5
    body = (206, 54, 52)
    cream = (244, 238, 222)
    sp.box(x0 + 0.01, y0 + 0.01, x1 - 0.01, y1 - 0.01, 0.0, 1.4,
           top=(46, 48, 54), left=(38, 40, 46), right=(30, 32, 38), ao=False)
    sp.box(x0, y0, x1, y1, 1.2, 4.8, top=body, left=body, right=shade_color(body, 0.78), ao=False, shadow=False)
    sp.box(x0, y0, x1, y1, 4.8, 9.0, top=cream, left=(84, 128, 164), right=(60, 94, 124), ao=False, shadow=False)
    sp.box(x0, y0, x1, y1, 9.0, 10.6, top=cream, left=cream, right=shade_color(cream, 0.85), ao=False, shadow=False)
    # Pantografo electrico sobre el techo
    sp.box(0.45, 0.47, 0.55, 0.53, 10.6, 13.8, top=(120, 128, 140), left=(100, 108, 118), right=(80, 86, 96), ao=False, shadow=False)
    fcol = (255, 244, 172) if fwd > 0 else (232, 54, 48)
    bx0, by0 = (x1 - 0.014, y0 + 0.01) if axis_x else (x0 + 0.01, y1 - 0.014)
    bx1, by1 = (x1 + 0.005, y1 - 0.01) if axis_x else (x1 - 0.01, y1 + 0.005)
    sp.box(bx0, by0, bx1, by1, 2.0, 3.6, top=fcol, left=fcol, right=shade_color(fcol, 0.8), ao=False, shadow=False)


def _make_car(color, dtag):
    def f():
        sp = Sprite(1, 1, 16, padx=6, pad_bottom=6, top_extra=4)
        _draw_car_dir(sp, dtag, color)
        return sp
    f.__name__ = "car_%d_%s" % (CAR_COLORS.index(color), dtag)
    return f


def _make_bus(idx, dtag):
    body, roof_c, stripe = BUS_STYLES[idx]
    def f():
        sp = Sprite(1, 1, 18, padx=8, pad_bottom=8, top_extra=5)
        _draw_bus_dir(sp, dtag, body, roof_c, stripe)
        return sp
    f.__name__ = "bus_%d_%s" % (idx, dtag)
    return f


def _make_tram(dtag):
    def f():
        sp = Sprite(1, 1, 20, padx=10, pad_bottom=8, top_extra=6)
        _draw_tram_dir(sp, dtag)
        return sp
    f.__name__ = "tram_0_%s" % dtag
    return f


DIRS4 = ("px", "nx", "py", "ny")
CARS = [_make_car(c, d) for c in CAR_COLORS for d in DIRS4]
BUSES = [_make_bus(i, d) for i in range(len(BUS_STYLES)) for d in DIRS4]
TRAMS = [_make_tram(d) for d in DIRS4]

DECOS = [deco_tree_a, deco_tree_b, deco_tree_c, deco_pine_a, deco_pine_b, deco_rock, deco_bushes]
