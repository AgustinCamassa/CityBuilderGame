"""Mundo: cesped continuo, agua, acantilado, atlas de carreteras y adornos (arboles, rocas)."""
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw
from engine import Sprite, K, SS, S, TW, TH, EDGE, noise, to_img, to_arr, downsample, shade_color
from textures import solid, facade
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


def rail_tile(mask, seed=0):
    """Loseta isometrica de via ferrea (balasto de grava, traviesas de roble y rieles de acero) con fondo transparente."""
    W, H = TILE_W * ROAD_SS, TILE_H * ROAD_SS
    sx = (np.arange(W, dtype=np.float32) + 0.5) / W * 2 - 1
    sy = (np.arange(H, dtype=np.float32) + 0.5) / H * 2
    a, b = sx[None, :], sy[:, None]
    u = (a + b) / 2
    v = (b - a) / 2
    inside = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
    aa = ROAD_SS * 1.0 / (TILE_H * ROAD_SS) * 1.2

    halfw = 0.158
    rail_off = 0.056
    sleeper_hw = 0.106
    dist = np.full((H, W), 9.0, np.float32)

    corners = ((3, (1.0, 0.0)), (6, (1.0, 1.0)), (12, (0.0, 1.0)), (9, (0.0, 0.0)))
    straight_ns = (mask & 5) == 5
    straight_ew = (mask & 10) == 10
    arm_count = bin(mask).count("1")

    # Distancia al eje de via (balasto)
    if mask == 0:
        dist = np.hypot(u - 0.5, v - 0.5) * 0.85
    elif arm_count == 1:
        arms_end = {
            1: ((0.5, 0.58), (0.5, -0.6)),
            2: ((0.42, 0.5), (1.6, 0.5)),
            4: ((0.5, 0.42), (0.5, 1.6)),
            8: ((0.58, 0.5), (-0.6, 0.5)),
        }
        for bit, (p, q) in arms_end.items():
            if mask & bit:
                dist = np.minimum(dist, _seg_dist(u, v, p, q))
    elif mask in (3, 6, 9, 12):
        for cmask, (cx, cy) in corners:
            if mask == cmask:
                dist = np.abs(np.hypot(u - cx, v - cy) - 0.5)
    else:
        if straight_ns:
            dist = np.minimum(dist, np.abs(u - 0.5))
        if straight_ew:
            dist = np.minimum(dist, np.abs(v - 0.5))
        for cmask, (cx, cy) in corners:
            if (mask & cmask) == cmask:
                dist = np.minimum(dist, np.abs(np.hypot(u - cx, v - cy) - 0.5))

    # Textura de balasto triturado con hombro biselado
    n1 = ptile_noise(W, H, 4.5 * ROAD_SS, seed + 13)
    n2 = ptile_noise(W, H, 1.3 * ROAD_SS, seed + 29)
    n3 = ptile_noise(W, H, 0.7 * ROAD_SS, seed + 41)
    bed_base = np.array((128, 120, 110), np.float32) / 255
    col = bed_base[None, None, :] * (1 + 0.14 * (n1 - 0.5)[..., None] + 0.16 * (n2 - 0.5)[..., None] + 0.10 * (n3 - 0.5)[..., None])
    # Sombra en talud exterior del balasto y ligero brillo en la corona central
    shoulder = np.clip((dist - (halfw - 0.045)) / 0.045, 0, 1)
    col *= (1.06 - 0.30 * shoulder)[..., None]

    m_bed = np.clip(0.5 - (dist - halfw) / (aa * 0.8), 0, 1) * inside.astype(np.float32)

    sleeper_col = np.array((74, 54, 42), np.float32) / 255
    sleeper_hi = np.array((96, 72, 56), np.float32) / 255
    steel_dark = np.array((98, 106, 118), np.float32) / 255
    steel_hi = np.array((224, 232, 242), np.float32) / 255
    buf_red = np.array((206, 54, 48), np.float32) / 255
    buf_wht = np.array((240, 238, 230), np.float32) / 255
    frog_col = np.array((84, 88, 96), np.float32) / 255

    def paint(c, m, color, strength=0.95):
        m = np.clip(m, 0, 1)
        return c * (1 - strength * m[..., None]) + color[None, None, :] * strength * m[..., None]

    sleeper_mask = np.zeros((H, W), np.float32)
    rail_web = np.zeros((H, W), np.float32)
    rail_top = np.zeros((H, W), np.float32)

    def add_straight_track(along, lat, a0, a1):
        nonlocal sleeper_mask, rail_web, rail_top
        in_a = np.clip(0.5 - (np.maximum(a0 - along, along - a1)) / (aa * 0.6), 0, 1)
        # Traviesas perpendiculares alineadas a 8 por loseta (sin costuras en bordes)
        slp_rep = np.abs(((along + 0.0625) * 8.0) % 1 - 0.5) > 0.31
        slp_w = np.clip(0.5 - (np.abs(lat) - sleeper_hw) / (aa * 0.55), 0, 1)
        sleeper_mask = np.maximum(sleeper_mask, slp_rep.astype(np.float32) * slp_w * in_a)
        for sgn in (-1, 1):
            d_r = np.abs(lat - sgn * rail_off)
            rail_web = np.maximum(rail_web, np.clip(0.5 - (d_r - 0.011) / (aa * 0.45), 0, 1) * in_a)
            rail_top = np.maximum(rail_top, np.clip(0.5 - (d_r - 0.0055) / (aa * 0.40), 0, 1) * in_a)

    def add_curved_track(cx, cy):
        nonlocal sleeper_mask, rail_web, rail_top
        du, dv = np.abs(u - cx), np.abs(v - cy)
        r = np.hypot(du, dv)
        theta = np.arctan2(dv, du)
        d_c = np.abs(r - 0.5)
        slp_rep = np.abs(((theta / (math.pi / 2) * 6.0 + 0.5) % 1) - 0.5) > 0.315
        slp_w = np.clip(0.5 - (d_c - sleeper_hw) / (aa * 0.55), 0, 1)
        sleeper_mask = np.maximum(sleeper_mask, slp_rep.astype(np.float32) * slp_w)
        for sgn in (-1, 1):
            d_r = np.abs((r - 0.5) - sgn * rail_off)
            rail_web = np.maximum(rail_web, np.clip(0.5 - (d_r - 0.011) / (aa * 0.45), 0, 1))
            rail_top = np.maximum(rail_top, np.clip(0.5 - (d_r - 0.0055) / (aa * 0.40), 0, 1))

    geo = {1: (0.5 - v, u - 0.5), 2: (u - 0.5, v - 0.5), 4: (v - 0.5, u - 0.5), 8: (0.5 - u, v - 0.5)}
    if mask == 0:
        add_straight_track(u - 0.5, v - 0.5, -0.14, 0.14)
    elif arm_count == 1:
        for bit, (along, lat) in geo.items():
            if mask & bit:
                add_straight_track(along, lat, -0.05, 0.52)
    elif mask in (3, 6, 9, 12):
        for cmask, (cx, cy) in corners:
            if mask == cmask:
                add_curved_track(cx, cy)
    else:
        if straight_ns:
            add_straight_track(v - 0.5, u - 0.5, -0.52, 0.52)
        if straight_ew:
            add_straight_track(u - 0.5, v - 0.5, -0.52, 0.52)
        for cmask, (cx, cy) in corners:
            if (mask & cmask) == cmask:
                add_curved_track(cx, cy)

    # Pintar traviesas (con veta ligera), base de acero y brillo superior de rieles
    slp_tex = sleeper_col[None, None, :] * (1 + 0.14 * (n2 - 0.5)[..., None])
    slp_edge = sleeper_mask * np.clip(1.0 - (dist / sleeper_hw) * 0.25, 0.7, 1.0)
    col = col * (1 - 0.94 * sleeper_mask[..., None]) + slp_tex * (0.94 * sleeper_mask[..., None])
    col = paint(col, slp_edge * 0.25, sleeper_hi, 0.45)

    # Placa central en cruces de 4 vias
    if mask == 15:
        cross_plate = ((np.abs(u - 0.5) < 0.072) & (np.abs(v - 0.5) < 0.072)).astype(np.float32)
        col = paint(col, cross_plate, frog_col, 0.75)

    col = paint(col, rail_web, steel_dark, 0.96)
    col = paint(col, rail_top, steel_hi, 0.98)

    # Tope de fin de via en extremos muertos (arm_count == 1)
    if arm_count == 1:
        for bit, (along, lat) in geo.items():
            if mask & bit:
                in_lat = np.abs(lat) < 0.088
                beam = ((along >= -0.095) & (along <= -0.045) & in_lat).astype(np.float32)
                stripe = ((np.abs(lat) > 0.025) & (np.abs(lat) < 0.062)).astype(np.float32)
                col = paint(col, beam, buf_red, 0.98)
                col = paint(col, beam * stripe, buf_wht, 0.98)

    out = np.zeros((H, W, 4), np.float32)
    out[..., :3] = np.clip(col, 0, 1)
    out[..., 3] = m_bed
    return downsample(to_img(out), ROAD_SS)


def rail_atlas():
    atlas = Image.new("RGBA", (TILE_W * 4, TILE_H * 4), (0, 0, 0, 0))
    for m in range(16):
        t = rail_tile(m, seed=100 + m * 5)
        atlas.alpha_composite(t, ((m % 4) * TILE_W, (m // 4) * TILE_H))
    return atlas


def rail_crossing_tile(variant, seed=0):
    """Loseta isometrica de paso a nivel con plataforma de hormigon gris neutro, rieles empotrados y senalizacion.
    variant: 0 = via N-S (v) / carretera E-W (u), 1 = via E-W (u) / carretera N-S (v), 2 = cruce 4 vias.
    """
    W, H = TILE_W * ROAD_SS, TILE_H * ROAD_SS
    sx = (np.arange(W, dtype=np.float32) + 0.5) / W * 2 - 1
    sy = (np.arange(H, dtype=np.float32) + 0.5) / H * 2
    a, b = sx[None, :], sy[:, None]
    u = (a + b) / 2
    v = (b - a) / 2
    inside = (u >= 0) & (u <= 1) & (v >= 0) & (v <= 1)
    aa = ROAD_SS * 1.0 / (TILE_H * ROAD_SS) * 1.2

    # Base de hormigon gris neutro (124, 128, 134) compatible con carreteras niveles 1-5 y autopista
    deck_base = np.array((124, 128, 134), np.float32) / 255
    n1 = ptile_noise(W, H, 6 * ROAD_SS, seed + 11)
    n2 = ptile_noise(W, H, 1.6 * ROAD_SS, seed + 23)
    n3 = ptile_noise(W, H, 0.8 * ROAD_SS, seed + 37)
    col = deck_base[None, None, :] * (
        1.0 + 0.08 * (n1 - 0.5)[..., None] + 0.09 * (n2 - 0.5)[..., None] + 0.06 * (n3 - 0.5)[..., None]
    )

    # Juntas sutiles de losas prefabricadas y variacion tonal entre paneles
    pu = np.floor(np.clip(u, 0.0, 0.999) * 4.0)
    pv = np.floor(np.clip(v, 0.0, 0.999) * 4.0)
    panel_tint = (((pu * 7.0 + pv * 13.0) % 5.0) - 2.0) * 0.012
    col *= (1.0 + panel_tint)[..., None]
    seam_u = np.abs(((u * 4.0) % 1.0) - 0.5) > 0.482
    seam_v = np.abs(((v * 4.0) % 1.0) - 0.5) > 0.482
    seam = (seam_u | seam_v).astype(np.float32)
    col *= (1.0 - 0.14 * seam[..., None])

    # Biseles claros/oscuros en los bordes de la loseta para encajar limpio sobre cualquier nivel de via
    bev_hi = np.maximum(np.clip(1.0 - v / 0.022, 0, 1), np.clip(1.0 - u / 0.022, 0, 1))
    bev_lo = np.maximum(np.clip(1.0 - (1.0 - v) / 0.022, 0, 1), np.clip(1.0 - (1.0 - u) / 0.022, 0, 1))
    col *= (1.0 + 0.10 * bev_hi[..., None] - 0.14 * bev_lo[..., None])
    border_m = np.maximum(
        np.clip(0.5 - np.abs(np.minimum(u, 1.0 - u) - 0.026) / (aa * 0.6), 0, 1),
        np.clip(0.5 - np.abs(np.minimum(v, 1.0 - v) - 0.026) / (aa * 0.6), 0, 1),
    )
    col *= (1.0 - 0.10 * border_m[..., None])

    def paint(c, m, color, strength=0.95):
        m = np.clip(m, 0, 1)
        return c * (1.0 - strength * m[..., None]) + color[None, None, :] * (strength * m[..., None])

    # Franjas de advertencia amarillo/negro en diagonal flanqueando la via por los accesos de carretera
    haz_yellow = np.array((238, 196, 46), np.float32) / 255
    haz_black = np.array((38, 40, 46), np.float32) / 255
    haz_band = np.zeros((H, W), np.float32)
    if variant == 0:
        lat_b = np.clip(0.5 - (np.abs(np.abs(u - 0.5) - 0.128) - 0.024) / (aa * 0.5), 0, 1)
        aln_b = np.clip(0.5 - (np.abs(v - 0.5) - 0.28) / (aa * 0.5), 0, 1)
        haz_band = lat_b * aln_b
    elif variant == 1:
        lat_b = np.clip(0.5 - (np.abs(np.abs(v - 0.5) - 0.128) - 0.024) / (aa * 0.5), 0, 1)
        aln_b = np.clip(0.5 - (np.abs(u - 0.5) - 0.28) / (aa * 0.5), 0, 1)
        haz_band = lat_b * aln_b
    else:
        for lat_ax, aln_ax in ((u - 0.5, v - 0.5), (v - 0.5, u - 0.5)):
            lat_b = np.clip(0.5 - (np.abs(np.abs(lat_ax) - 0.128) - 0.022) / (aa * 0.5), 0, 1)
            aln_b = np.clip(0.5 - (np.abs(np.abs(aln_ax) - 0.26) - 0.095) / (aa * 0.5), 0, 1)
            haz_band = np.maximum(haz_band, lat_b * aln_b)

    stripe = (((u * 14.0 + v * 14.0) % 1.0) < 0.5).astype(np.float32)
    col = paint(col, haz_band, haz_black, 0.94)
    col = paint(col, haz_band * stripe, haz_yellow, 0.95)

    # Rieles de acero empotrados al mismo ancho exacto que rail_tile (rail_off = 0.056)
    rail_off = 0.056
    groove_col = np.array((58, 62, 68), np.float32) / 255
    steel_col = np.array((204, 212, 222), np.float32) / 255
    steel_hi = np.array((226, 232, 240), np.float32) / 255
    frog_col = np.array((92, 96, 104), np.float32) / 255

    groove_m = np.zeros((H, W), np.float32)
    rail_m = np.zeros((H, W), np.float32)
    rail_spec = np.zeros((H, W), np.float32)

    axes = []
    if variant in (0, 2):
        axes.append(u - 0.5)
    if variant in (1, 2):
        axes.append(v - 0.5)
    for lat_ax in axes:
        for sgn in (-1, 1):
            d_r = np.abs(lat_ax - sgn * rail_off)
            groove_m = np.maximum(groove_m, np.clip(0.5 - (d_r - 0.015) / (aa * 0.45), 0, 1))
            rail_m = np.maximum(rail_m, np.clip(0.5 - (d_r - 0.0060) / (aa * 0.40), 0, 1))
            rail_spec = np.maximum(rail_spec, np.clip(0.5 - (d_r - 0.0025) / (aa * 0.35), 0, 1))

    if variant == 2:
        frog_m = ((np.abs(u - 0.5) < 0.075) & (np.abs(v - 0.5) < 0.075)).astype(np.float32)
        col = paint(col, frog_m, frog_col, 0.72)

    col = paint(col, groove_m, groove_col, 0.96)
    col = paint(col, rail_m, steel_col, 0.98)
    col = paint(col, rail_spec, steel_hi, 0.96)

    # Mascara de plataforma gris dejando transparentes las aceras laterales de la carretera subyacente
    # (se conserva un paso estrecho de hormigon bajo los rieles al cruzar la acera para empalmar con rails.png)
    road_half = 0.335
    rail_slot_half = 0.115
    if variant == 0:
        # Via N-S (v), carretera E-W (u): aceras visibles en v < 0.165 y v > 0.835
        d_road_pad = np.abs(v - 0.5) - road_half
        d_rail_slot = np.abs(u - 0.5) - rail_slot_half
        deck_sd = np.minimum(d_road_pad, d_rail_slot)
    elif variant == 1:
        # Via E-W (u), carretera N-S (v): aceras visibles en u < 0.165 y u > 0.835
        d_road_pad = np.abs(u - 0.5) - road_half
        d_rail_slot = np.abs(v - 0.5) - rail_slot_half
        deck_sd = np.minimum(d_road_pad, d_rail_slot)
    else:
        # Cruce 4 vias: las 4 esquinas de acera quedan transparentes
        deck_sd = np.minimum(np.abs(u - 0.5) - road_half, np.abs(v - 0.5) - road_half)

    deck_alpha = np.clip(0.5 - deck_sd / (aa * 0.7), 0.0, 1.0)
    # Bordillo sutil donde la plataforma gris toca la acera
    curb_edge = np.clip(0.5 - np.abs(deck_sd + 0.012) / (aa * 0.6), 0.0, 1.0) * deck_alpha
    col = paint(col, curb_edge, np.array((168, 170, 174), np.float32) / 255, 0.65)

    out = np.zeros((H, W, 4), np.float32)
    out[..., :3] = np.clip(col, 0, 1)
    out[..., 3] = inside.astype(np.float32) * deck_alpha
    img = to_img(out)

    # Postes de barrera rojo/blanco y balizas en dos esquinas opuestas (siempre dentro del rombo)
    d = ImageDraw.Draw(img)

    def uv_px(u0, v0):
        sx0 = u0 - v0
        sy0 = u0 + v0
        return ((sx0 + 1.0) * 0.5 * W, sy0 * 0.5 * H)

    def draw_gate_post(u0, v0, arm_dx):
        bx, by = uv_px(u0, v0)
        # Sombra proyectada sobre el hormigon
        d.line([(bx, by), (bx + 15, by + 6)], fill=(26, 30, 36, 110), width=6)
        # Plinto base
        d.ellipse([bx - 8, by - 4, bx + 8, by + 5], fill=(66, 70, 78, 255), outline=(42, 46, 52, 255))
        d.ellipse([bx - 5, by - 3, bx + 5, by + 2], fill=(154, 158, 166, 255))
        # Mastil vertical rojo/blanco
        post_h = 34
        seg_n = 4
        for idx in range(seg_n):
            y0 = by - (idx + 1) * (post_h / seg_n)
            y1 = by - idx * (post_h / seg_n)
            scol = (214, 46, 44, 255) if (idx % 2 == 0) else (246, 244, 240, 255)
            d.rectangle([bx - 3, y0, bx + 3, y1], fill=scol)
        # Brazo de barrera inclinado rojo/blanco
        piv_y = by - 17
        arm_len = 34
        arm_dy = -19
        arm_segs = 5
        for idx in range(arm_segs):
            t0 = idx / arm_segs
            t1 = (idx + 1) / arm_segs
            p0 = (bx + arm_dx * arm_len * t0, piv_y + arm_dy * t0)
            p1 = (bx + arm_dx * arm_len * t1, piv_y + arm_dy * t1)
            scol = (218, 46, 44, 255) if (idx % 2 == 0) else (248, 246, 242, 255)
            d.line([p0, p1], fill=scol, width=5)
        # Contrapeso en pivote
        d.ellipse([bx - 5, piv_y - 4, bx + 5, piv_y + 4], fill=(44, 48, 54, 255))
        # Cabezal luminoso rojo en lo alto del poste
        hy = by - post_h - 4
        d.rounded_rectangle([bx - 8, hy - 5, bx + 8, hy + 5], radius=2, fill=(36, 40, 46, 255))
        for lx in (bx - 4, bx + 4):
            d.ellipse([lx - 2.5, hy - 2.5, lx + 2.5, hy + 2.5], fill=(242, 56, 48, 255))
            d.ellipse([lx - 1.0, hy - 1.0, lx + 1.0, hy + 1.0], fill=(255, 196, 180, 255))

    if variant == 1:
        corners_posts = ((0.11, 0.24, 1.0), (0.89, 0.76, -1.0))
    elif variant == 0:
        corners_posts = ((0.24, 0.89, 1.0), (0.76, 0.11, -1.0))
    else:
        corners_posts = ((0.12, 0.88, 1.0), (0.88, 0.12, -1.0))

    # Ordenar por py para respetar oclusion isometrica
    for u0, v0, adx in sorted(corners_posts, key=lambda p: p[0] + p[1]):
        draw_gate_post(u0, v0, adx)

    # Garantizar alfa=0 estricto fuera del rombo isometrico
    arr = np.asarray(img, dtype=np.float32) / 255.0
    arr[..., 3] *= inside.astype(np.float32)
    return downsample(to_img(arr), ROAD_SS)


def rail_crossing_atlas():
    atlas = Image.new("RGBA", (TILE_W * 3, TILE_H), (0, 0, 0, 0))
    for var in range(3):
        t = rail_crossing_tile(var, seed=200 + var * 7)
        atlas.alpha_composite(t, (var * TILE_W, 0))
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


# --- Adornos por bioma ---
def deco_snow_pine():
    def f(sp):
        sp.cylinder(0.5, 0.5, 0, 3.2, 16, (92, 68, 52), shadow=False)
        for r, h, dz, col in ((24, 24, 10, (74, 128, 134)), (19, 22, 26, (186, 226, 242)), (13, 20, 42, (238, 248, 255))):
            sp.cone(0.5, 0.5, dz, r, h, col, shadow=False)
    return _deco(f, 106)


def deco_ice_crystal():
    def f(sp):
        sp.cone(0.45, 0.52, 0, 11, 44, (132, 212, 244), shadow=True)
        sp.cone(0.66, 0.58, 0, 8, 30, (172, 232, 252), shadow=False)
        sp.cone(0.32, 0.66, 0, 7, 24, (112, 194, 234), shadow=False)
    return _deco(f, 64)


def deco_mtn_rock():
    def f(sp):
        sp.cone(0.44, 0.48, 0, 22, 34, (134, 112, 92), shadow=True)
        sp.cone(0.68, 0.62, 0, 14, 22, (152, 126, 104), shadow=False)
        sp.blob(0.30, 0.68, 5, 9, (116, 98, 82), 0.78, 12, variation=0.2, specular=0.1)
    return _deco(f, 56)


def deco_cactus():
    def f(sp):
        c = (68, 148, 72)
        sp.cylinder(0.50, 0.52, 0, 5.2, 40, c, top_color=(86, 170, 88), shadow=True)
        sp.cylinder(0.34, 0.52, 16, 3.6, 16, c, top_color=(86, 170, 88), shadow=False)
        sp.cylinder(0.66, 0.50, 22, 3.4, 14, shade_color(c, 0.92), top_color=(86, 170, 88), shadow=False)
    return _deco(f, 58)


def deco_red_rock():
    def f(sp):
        sp.cone(0.46, 0.48, 0, 22, 36, (186, 86, 56), shadow=True)
        sp.cone(0.66, 0.62, 0, 14, 22, (208, 106, 68), shadow=False)
        sp.blob(0.28, 0.68, 4, 8, (158, 72, 46), 0.75, 19, variation=0.2, specular=0.1)
    return _deco(f, 56)


def deco_palm():
    def f(sp):
        # Tronco curvo + penacho tropical
        for i in range(6):
            sp.cylinder(0.48 + i * 0.015, 0.54 - i * 0.01, i * 8.0, 2.8 - i * 0.18, 9.0, (148, 112, 74), shadow=(i == 0))
        top_x, top_y, top_z = 0.555, 0.49, 48.0
        for dx, dy in ((-0.16, -0.06), (0.16, 0.06), (-0.06, 0.16), (0.08, -0.14), (0.0, 0.0)):
            sp.blob(top_x + dx, top_y + dy, top_z + 2, 10.5, (64, 166, 68), 0.42, 71, shadow=False)
        sp.blob(top_x, top_y, top_z + 6, 8.0, (86, 188, 78), 0.55, 72, shadow=False)
    return _deco(f, 84)


def deco_coral_rock():
    def f(sp):
        sp.blob(0.42, 0.48, 7, 13, (214, 194, 148), 0.72, 22, variation=0.2, specular=0.12)
        sp.blob(0.66, 0.60, 5, 9, (232, 210, 166), 0.72, 23, variation=0.2, specular=0.12)
    return _deco(f, 40)


def deco_dead_tree():
    def f(sp):
        tr = (58, 62, 72)
        sp.cylinder(0.50, 0.52, 0, 4.2, 34, tr, shadow=True)
        sp.cylinder(0.36, 0.48, 22, 2.2, 16, tr, shadow=False)
        sp.cylinder(0.64, 0.54, 24, 2.0, 14, shade_color(tr, 0.9), shadow=False)
        sp.blob(0.50, 0.52, 42, 10.0, (98, 138, 148), 0.65, 91, shadow=False, specular=0.25)
    return _deco(f, 76)


def deco_spirit_wisp():
    def f(sp):
        sp.box(0.38, 0.42, 0.62, 0.58, 0, 22, top=(114, 126, 138), left=(88, 98, 112), right=(68, 76, 90))
        sp.blob(0.50, 0.50, 29, 7.5, (112, 232, 214), 0.9, 55, shadow=False, specular=0.5)
    return _deco(f, 52)


def deco_cyber_pylon():
    def f(sp):
        sp.box(0.34, 0.34, 0.66, 0.66, 0, 6, top=(54, 64, 78), left=(44, 52, 64), right=(34, 40, 50))
        sp.cylinder(0.50, 0.50, 6, 4.4, 42, (48, 58, 72), band=(26, 34, (44, 226, 248)), top_color=(242, 184, 72), shadow=True)
    return _deco(f, 68)


def deco_acacia():
    def f(sp):
        sp.cylinder(0.50, 0.54, 0, 3.2, 28, (118, 82, 48), shadow=True)
        sp.blob(0.46, 0.48, 32, 22, (116, 152, 58), 0.36, 61, shadow=False)
        sp.blob(0.60, 0.56, 30, 16, (134, 168, 66), 0.36, 62, shadow=False)
    return _deco(f, 68)


def deco_totem():
    def f(sp):
        sp.cylinder(0.50, 0.52, 0, 5.5, 42, (148, 92, 54), band=(18, 26, (214, 72, 54)), top_color=(236, 194, 78), shadow=True)
        sp.box(0.26, 0.48, 0.74, 0.54, 28, 33, top=(214, 72, 54), left=(186, 60, 46), right=(146, 48, 38), ao=False, shadow=False)
    return _deco(f, 62)


def deco_cypress():
    def f(sp):
        sp.cylinder(0.50, 0.52, 0, 2.8, 12, (124, 96, 66), shadow=True)
        sp.cone(0.50, 0.52, 10, 11, 50, (98, 156, 98), shadow=False)
    return _deco(f, 78)


def deco_marble_pillar():
    def f(sp):
        sp.box(0.32, 0.32, 0.68, 0.68, 0, 5, top=(234, 228, 212), left=(212, 206, 190), right=(184, 178, 162))
        sp.cylinder(0.50, 0.50, 5, 6.2, 34, (242, 236, 222), band=(28, 34, (222, 186, 84)), top_color=(248, 244, 232), shadow=True)
    return _deco(f, 58)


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


def _draw_train_part_dir(sp, dtag, is_loco):
    """Dibuja locomotora o vagon de pasajeros moderno (carmesi/azul marino/plata) alineado a la via."""
    axis_x = dtag in ("px", "nx")
    fwd = 1 if dtag in ("px", "py") else -1
    length = 0.58 if is_loco else 0.56
    width = 0.132
    lx, ly = (length, width) if axis_x else (width, length)
    x0, y0, x1, y1 = 0.5 - lx * 0.5, 0.5 - ly * 0.5, 0.5 + lx * 0.5, 0.5 + ly * 0.5

    bogie = (36, 38, 46)
    navy = (28, 52, 98)
    crimson = (196, 44, 52)
    silver = (214, 222, 232)
    roof_c = (198, 206, 218)

    # Bogies y chasis inferior sobre los rieles
    for wf in (-0.28, 0.28):
        bx = 0.5 + (wf * length if axis_x else 0.0)
        by = 0.5 + (wf * length if not axis_x else 0.0)
        blx, bly = (0.14, width * 0.86) if axis_x else (width * 0.86, 0.14)
        sp.box(bx - blx * 0.5, by - bly * 0.5, bx + blx * 0.5, by + bly * 0.5, 0.0, 2.0,
               top=bogie, left=bogie, right=shade_color(bogie, 0.78), ao=False)

    # Faldon inferior azul marino + franja plata/carmesi
    sp.box(x0, y0, x1, y1, 1.6, 4.8,
           top=navy, left=navy, right=shade_color(navy, 0.78), ao=False, shadow=False)
    stripe_c = silver if is_loco else crimson
    sp.box(x0, y0, x1, y1, 4.6, 5.8,
           top=stripe_c, left=stripe_c, right=shade_color(stripe_c, 0.82), ao=False, shadow=False)

    wx, wy = (x1 - x0) * EDGE, (y1 - y0) * EDGE
    if is_loco:
        # Cuerpo principal carmesi + cabina aerodinamica en el frente real
        sp.box(x0, y0, x1, y1, 5.6, 11.2,
               top=roof_c, left=crimson, right=shade_color(crimson, 0.78), ao=False, shadow=False)
        # Franja oscura de rejillas y ventanillas laterales de la locomotora
        if axis_x:
            cx0 = x1 - 0.16 if fwd > 0 else x0
            cx1 = x1 if fwd > 0 else x0 + 0.16
            sp.box(cx0, y0 - 0.002, cx1, y1 + 0.002, 6.4, 10.4,
                   top=navy, left=(72, 118, 158), right=(54, 90, 124), ao=False, shadow=False)
            # Morrito/cabina escalonada frontal
            nx0 = x1 - 0.04 if fwd > 0 else x0 - 0.03
            nx1 = x1 + 0.03 if fwd > 0 else x0 + 0.04
            sp.box(nx0, y0 + 0.008, nx1, y1 - 0.008, 2.4, 7.6,
                   top=silver, left=crimson, right=shade_color(crimson, 0.8), ao=False, shadow=False)
        else:
            cy0 = y1 - 0.16 if fwd > 0 else y0
            cy1 = y1 if fwd > 0 else y0 + 0.16
            sp.box(x0 - 0.002, cy0, x1 + 0.002, cy1, 6.4, 10.4,
                   top=navy, left=(72, 118, 158), right=(54, 90, 124), ao=False, shadow=False)
            ny0 = y1 - 0.04 if fwd > 0 else y0 - 0.03
            ny1 = y1 + 0.03 if fwd > 0 else y0 + 0.04
            sp.box(x0 + 0.008, ny0, x1 - 0.008, ny1, 2.4, 7.6,
                   top=silver, left=crimson, right=shade_color(crimson, 0.8), ao=False, shadow=False)
        # Techo plateado con modulos de refrigeracion
        sp.box(x0 + 0.02, y0 + 0.008, x1 - 0.02, y1 - 0.008, 11.2, 12.8,
               top=roof_c, left=roof_c, right=shade_color(roof_c, 0.84), ao=False, shadow=False)
        for rf in (-0.16, 0.08):
            rx = 0.5 + (rf * length if axis_x else 0.0)
            ry = 0.5 + (rf * length if not axis_x else 0.0)
            rlx, rly = (0.11, width * 0.58) if axis_x else (width * 0.58, 0.11)
            sp.box(rx - rlx * 0.5, ry - rly * 0.5, rx + rlx * 0.5, ry + rly * 0.5, 12.8, 14.6,
                   top=(176, 184, 196), left=(144, 152, 166), right=(114, 122, 134), ao=False, shadow=False)
    else:
        # Coche de pasajeros plata/azul marino con tira de ventanillas iluminadas
        win_col = ((246, 224, 148), (186, 152, 86))
        win_opts = {"glass": win_col, "frame": (232, 238, 246), "mullion": False, "sill": False}
        il, ir = [], []
        if axis_x:
            for f in (0.14, 0.28, 0.42, 0.58, 0.72, 0.86):
                il.append(("win", wx * f, 3.0, wx * 0.10, 3.2, win_opts))
            ir.append(("win", wy * 0.50, 3.0, wy * 0.68, 3.2, win_opts))
        else:
            for f in (0.14, 0.28, 0.42, 0.58, 0.72, 0.86):
                ir.append(("win", wy * f, 3.0, wy * 0.10, 3.2, win_opts))
            il.append(("win", wx * 0.50, 3.0, wx * 0.68, 3.2, win_opts))
        sp.box(x0, y0, x1, y1, 5.6, 11.2,
               top=roof_c,
               left=facade(solid(silver, 0.02, 1), il),
               right=facade(solid(shade_color(silver, 0.82), 0.02, 2), ir),
               ao=False, shadow=False)
        sp.box(x0 + 0.01, y0 + 0.008, x1 - 0.01, y1 - 0.008, 11.2, 12.6,
               top=roof_c, left=roof_c, right=shade_color(roof_c, 0.85), ao=False, shadow=False)
        # Unidad central de climatizacion en el techo
        clx, cly = (0.16, width * 0.52) if axis_x else (width * 0.52, 0.16)
        sp.box(0.5 - clx * 0.5, 0.5 - cly * 0.5, 0.5 + clx * 0.5, 0.5 + cly * 0.5, 12.6, 13.8,
               top=(184, 192, 204), left=(152, 160, 174), right=(124, 132, 146), ao=False, shadow=False)

    # Faro delantero amarillo brillante (px/py) o pilotos traseros rojos (nx/ny)
    fcol = (255, 242, 152) if fwd > 0 else (238, 52, 48)
    if is_loco or fwd < 0:
        bx0, by0 = (x1 + 0.018 if (is_loco and fwd > 0) else x1 - 0.014, y0 + 0.022) if axis_x else (x0 + 0.022, y1 + 0.018 if (is_loco and fwd > 0) else y1 - 0.014)
        bx1, by1 = (x1 + 0.034 if (is_loco and fwd > 0) else x1 + 0.006, y1 - 0.022) if axis_x else (x1 - 0.022, y1 + 0.034 if (is_loco and fwd > 0) else y1 + 0.006)
        sp.box(bx0, by0, bx1, by1, 3.0, 4.8, top=fcol, left=fcol, right=shade_color(fcol, 0.82), ao=False, shadow=False)


def _make_train(is_loco, dtag):
    def f():
        sp = Sprite(1, 1, 26, padx=16, pad_bottom=14, top_extra=8)
        _draw_train_part_dir(sp, dtag, is_loco)
        return sp
    f.__name__ = ("train_loco_%s" if is_loco else "train_car_%s") % dtag
    return f


DIRS4 = ("px", "nx", "py", "ny")
CARS = [_make_car(c, d) for c in CAR_COLORS for d in DIRS4]
BUSES = [_make_bus(i, d) for i in range(len(BUS_STYLES)) for d in DIRS4]
TRAMS = [_make_tram(d) for d in DIRS4]
TRAINS = [_make_train(True, d) for d in DIRS4] + [_make_train(False, d) for d in DIRS4]

# --- Relieves 2.5D para margenes no construibles (montanas, mesetas, colinas, riscos) ---
def _relief(fn, tiles=2, height=120):
    sp = Sprite(tiles, tiles, height, padx=36, pad_bottom=30, top_extra=26)
    fn(sp)
    return sp


def deco_peak_alpine():
    def f(sp):
        # Cordillera rocosa multi-pico con cumbres nevadas y pinos en la falda
        sp.cone(1.50, 1.48, 0, 92, 112, (118, 100, 84), shadow=True)
        sp.cone(1.50, 1.48, 72, 34, 42, (238, 244, 250), shadow=False)
        sp.cone(0.86, 1.62, 0, 64, 76, (104, 88, 74), shadow=True)
        sp.cone(0.86, 1.62, 50, 22, 27, (230, 238, 246), shadow=False)
        sp.cone(2.10, 1.24, 0, 58, 66, (132, 112, 92), shadow=True)
        sp.blob(1.40, 2.25, 10, 24, (98, 86, 76), 0.65, 101, variation=0.22, specular=0.08)
        pine(sp, 0.55, 2.15, 1.5, color=(48, 96, 62))
        pine(sp, 2.38, 1.88, 1.6, color=(42, 86, 56))
    return _relief(f, tiles=3, height=136)


def deco_peak_snow():
    def f(sp):
        # Picos glaciares con hielo azulado y crestas de nieve luminosa
        sp.cone(1.48, 1.46, 0, 88, 116, (176, 214, 236), shadow=True)
        sp.cone(1.48, 1.46, 54, 48, 64, (242, 250, 255), shadow=False)
        sp.cone(0.90, 1.72, 0, 56, 72, (148, 196, 224), shadow=True)
        sp.cone(2.08, 1.32, 0, 52, 68, (194, 226, 244), shadow=True)
        sp.cone(1.22, 2.18, 0, 24, 44, (124, 206, 240), shadow=False)
    return _relief(f, tiles=3, height=140)


def deco_mesa_red():
    def f(sp):
        # Meseta escalonada tipo Canon Colorado con estratos horizontales
        sp.box(0.42, 0.48, 2.58, 2.42, 0, 22, top=(194, 104, 62), left=(168, 76, 46), right=(134, 58, 36))
        sp.box(0.68, 0.72, 2.30, 2.14, 22, 46, top=(212, 128, 74), left=(184, 88, 52), right=(146, 66, 40), ao=False, shadow=False)
        sp.box(0.96, 0.96, 1.98, 1.86, 46, 66, top=(224, 150, 92), left=(196, 102, 58), right=(158, 76, 46), ao=False, shadow=False)
        sp.cone(2.22, 2.10, 0, 32, 42, (176, 82, 50), shadow=True)
        sp.blob(0.72, 2.38, 8, 18, (162, 74, 46), 0.72, 112, variation=0.22, specular=0.08)
    return _relief(f, tiles=3, height=96)


def deco_hill_green():
    def f(sp):
        # Colina verde ondulada con afloramientos de piedra caliza y arbustos
        sp.blob(1.00, 1.02, 14, 54, (92, 152, 68), 0.46, 201, variation=0.14, specular=0.05)
        sp.blob(1.28, 0.88, 22, 36, (108, 168, 76), 0.48, 202, variation=0.14, specular=0.05, shadow=False)
        sp.blob(0.66, 1.24, 10, 22, (144, 142, 134), 0.68, 203, variation=0.22, specular=0.10)
        bush(sp, 1.46, 1.38, 12, (66, 138, 66), 204)
        tree(sp, 0.82, 0.82, 1.45, 205)
    return _relief(f, tiles=2, height=92)


def deco_dune_rock():
    def f(sp):
        # Duna dorada con promontorio calizo costero
        sp.blob(1.02, 1.04, 10, 50, (232, 204, 126), 0.36, 211, variation=0.12, specular=0.06)
        sp.blob(0.74, 1.18, 12, 26, (206, 188, 144), 0.62, 212, variation=0.20, specular=0.10)
        sp.blob(1.36, 0.92, 10, 20, (220, 202, 156), 0.64, 213, variation=0.18, specular=0.10, shadow=False)
    return _relief(f, tiles=2, height=68)


def deco_mesa_tribal():
    def f(sp):
        # Risco escalonado ocre-terracota con vegetacion de sabana
        sp.box(0.36, 0.42, 1.66, 1.62, 0, 20, top=(196, 144, 72), left=(166, 112, 54), right=(134, 88, 44))
        sp.box(0.58, 0.62, 1.42, 1.38, 20, 38, top=(214, 164, 88), left=(180, 126, 62), right=(146, 98, 48), ao=False, shadow=False)
        sp.blob(0.46, 1.56, 8, 16, (152, 104, 52), 0.72, 221, variation=0.20)
        bush(sp, 1.52, 1.48, 10, (118, 148, 56), 222)
    return _relief(f, tiles=2, height=74)


def deco_cliff_marble():
    def f(sp):
        # Acropolis caliza/marmol esculpida con ruina clasica y cipres
        sp.box(0.34, 0.38, 1.68, 1.62, 0, 18, top=(236, 228, 208), left=(210, 202, 184), right=(178, 170, 154))
        sp.box(0.56, 0.58, 1.44, 1.40, 18, 34, top=(244, 238, 222), left=(222, 214, 198), right=(192, 184, 168), ao=False, shadow=False)
        sp.cylinder(0.84, 0.88, 34, 5.2, 26, (246, 242, 230), band=(20, 25, (218, 184, 86)), shadow=False)
        sp.cylinder(1.18, 0.88, 34, 5.2, 18, (242, 238, 224), shadow=False)
        sp.cone(1.48, 1.42, 0, 10, 44, (92, 146, 90), shadow=True)
    return _relief(f, tiles=2, height=86)


def deco_crag_ghost():
    def f(sp):
        # Risco sombrio de pizarra con monolito y bruma espectral turquesa
        sp.cone(0.96, 1.02, 0, 56, 78, (58, 68, 82), shadow=True)
        sp.cone(1.38, 1.24, 0, 38, 52, (48, 58, 72), shadow=True)
        sp.blob(0.66, 1.40, 8, 18, (64, 76, 90), 0.70, 231, variation=0.22)
        sp.blob(1.02, 1.44, 14, 14, (112, 216, 204), 0.55, 232, shadow=False, specular=0.35)
    return _relief(f, tiles=2, height=98)


def deco_terrace_cyber():
    def f(sp):
        # Talud brutalista escalonado de basalto con franja luminosa cian sutil
        sp.box(0.32, 0.34, 1.68, 1.66, 0, 18, top=(52, 62, 76), left=(40, 48, 60), right=(30, 36, 46))
        sp.box(0.52, 0.54, 1.48, 1.46, 18, 36, top=(62, 74, 90), left=(46, 56, 70), right=(36, 44, 56), ao=False, shadow=False)
        sp.box(0.52, 0.54, 1.48, 1.46, 24, 27, top=(46, 214, 238), left=(42, 204, 228), right=(34, 168, 192), ao=False, shadow=False)
        sp.cylinder(1.00, 1.00, 36, 5.0, 26, (54, 64, 80), band=(14, 19, (46, 224, 246)), top_color=(238, 184, 72), shadow=False)
    return _relief(f, tiles=2, height=84)


DECOS = [
    deco_tree_a, deco_tree_b, deco_tree_c, deco_pine_a, deco_pine_b, deco_rock, deco_bushes,
    deco_snow_pine, deco_ice_crystal, deco_mtn_rock, deco_cactus, deco_red_rock,
    deco_palm, deco_coral_rock, deco_dead_tree, deco_spirit_wisp, deco_cyber_pylon,
    deco_acacia, deco_totem, deco_cypress, deco_marble_pillar,
    deco_peak_alpine, deco_peak_snow, deco_mesa_red, deco_hill_green, deco_dune_rock,
    deco_mesa_tribal, deco_cliff_marble, deco_crag_ghost, deco_terrace_cyber,
]
