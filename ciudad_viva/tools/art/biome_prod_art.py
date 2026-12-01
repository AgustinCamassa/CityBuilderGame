"""Edificios tematicos de produccion y comercio por bioma (2x2):
12 de biomas regulares (nieve, montana, desierto, playa) + 4 industrias raras especiales.
"""
import math
import numpy as np
from PIL import Image, ImageDraw
from engine import Sprite, K, EDGE, shade_color, to_img
from textures import (
    solid, stucco, brick, siding, concrete, corrugated, shingle,
    clay_tile, standing_seam, flat_roof, paving, facade, window_row,
)
from props import tree, pine, bush, chimney, lamp, crate, barrel, bench, smoke

DOOR_W = 9.5
DOOR_H = 15.0


def _lot(sp, color, seed=0, tile=12.0):
    sp.lot(paving(color, seed, tile), border=(shade_color(color, 0.78), 1.4))


def _line3d(sp, p0, p1, color, wpx=1.2, alpha=255):
    d = ImageDraw.Draw(sp.img)
    a = sp.P(*p0)
    b = sp.P(*p1)
    d.line([tuple(a), tuple(b)], fill=tuple(color[:3]) + (alpha,), width=max(2, int(wpx * K)))


def _glow_orb(sp, x, y, z, r_core, core_col, halo_col, halo_mult=2.2):
    """Esfera luminosa con halo suave en el lienzo."""
    c = sp.P(x, y, z)
    rh = r_core * halo_mult * K
    x0, x1 = int(c[0] - rh - 2), int(c[0] + rh + 2)
    y0, y1 = int(c[1] - rh - 2), int(c[1] + rh + 2)
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dist = np.hypot(xx + x0 - c[0], yy + y0 - c[1]) / max(rh, 1.0)
    halo = np.clip(1.0 - dist, 0.0, 1.0) ** 2.1
    core = np.clip(1.0 - dist * halo_mult, 0.0, 1.0) ** 0.7
    out = np.zeros((h, w, 4), dtype=np.float32)
    hc = np.array(halo_col[:3], dtype=np.float32) / 255.0
    cc = np.array(core_col[:3], dtype=np.float32) / 255.0
    out[..., :3] = np.clip(hc[None, None, :] * 0.85 + cc[None, None, :] * core[..., None] * 0.75, 0, 1)
    out[..., 3] = np.clip(halo * 0.58 + core * 0.92, 0, 1)
    px0, py0 = max(0, x0), max(0, y0)
    out = out[py0 - y0: py0 - y0 + min(h, sp.H - py0), px0 - x0: px0 - x0 + min(w, sp.W - px0)]
    if out.shape[0] <= 0 or out.shape[1] <= 0:
        return
    region = sp.img.crop((px0, py0, px0 + out.shape[1], py0 + out.shape[0]))
    sp.img.paste(Image.alpha_composite(region, to_img(out)), (px0, py0))


def _crystal(sp, x, y, z, r, h, color, seed=0):
    """Prisma cristalino facetado (hielo o jade)."""
    c = sp.P(x, y, z)
    R, H = r * K, h * K
    d = ImageDraw.Draw(sp.img)
    apex = (c[0], c[1] - H)
    mid_y = c[1] - H * 0.35
    lit = shade_color(color, 1.24)
    mid = shade_color(color, 1.0)
    dark = shade_color(color, 0.72)
    rim = shade_color(color, 1.38)
    p_l = (c[0] - R, c[1] - R * 0.2)
    p_f = (c[0] - R * 0.15, c[1] + R * 0.52)
    p_r = (c[0] + R, c[1] - R * 0.15)
    p_ml = (c[0] - R * 0.75, mid_y)
    p_mf = (c[0] - R * 0.10, mid_y + R * 0.38)
    p_mr = (c[0] + R * 0.75, mid_y)
    d.polygon([p_l, p_f, p_mf, p_ml], fill=lit + (242,))
    d.polygon([p_f, p_r, p_mr, p_mf], fill=dark + (242,))
    d.polygon([apex, p_ml, p_mf], fill=rim + (248,))
    d.polygon([apex, p_mf, p_mr], fill=mid + (245,))
    d.line([apex, p_mf, p_f], fill=(255, 255, 255, 160), width=max(1, int(0.8 * K)))
    sp.add_shadow_ellipse(c[0], c[1], R * 0.9, R * 0.45, h * 0.75)


def _palm(sp, x, y, s=1.0, lean=0.08):
    """Palmera tropical curva con racimo de cocos y hojas en abanico."""
    d = ImageDraw.Draw(sp.img)
    segs = 7
    pts = []
    for i in range(segs + 1):
        t = i / segs
        px = x + lean * (t ** 1.6)
        py = y + lean * 0.35 * (t ** 1.4)
        pz = 34 * s * t
        pts.append((px, py, pz))
    for i in range(segs):
        a = sp.P(*pts[i])
        b = sp.P(*pts[i + 1])
        w = max(2, int((2.8 - 1.2 * (i / segs)) * s * K))
        col = (146, 102, 66) if i % 2 == 0 else (126, 86, 54)
        d.line([tuple(a), tuple(b)], fill=col + (255,), width=w)
    tx, ty, tz = pts[-1]
    sp.add_shadow_ellipse(sp.P(x, y, 0)[0], sp.P(x, y, 0)[1], 12 * s * K, 6 * s * K, 30 * s)
    top_p = sp.P(tx, ty, tz)
    for ox, oy in ((-0.02, 0.01), (0.02, 0.02), (0.0, -0.02)):
        sp.blob(tx + ox, ty + oy, tz - 1.5 * s, 2.2 * s, (108, 72, 42), 0.9, 4, shadow=False)
    fronds = [
        (-18, -6, (72, 166, 72)), (-14, 7, (84, 178, 78)),
        (17, -7, (62, 146, 66)), (15, 7, (76, 164, 72)),
        (-2, -13, (96, 190, 84)), (1, 11, (68, 152, 68)),
    ]
    for dx, dy, fcol in fronds:
        p0 = top_p
        pm = (top_p[0] + dx * 0.55 * s * K, top_p[1] + (dy * 0.4 - 4.5) * s * K)
        p1 = (top_p[0] + dx * s * K, top_p[1] + (dy + 4.5) * s * K)
        d.line([tuple(p0), pm, p1], fill=fcol + (255,), width=max(3, int(3.0 * s * K)))
        d.line([tuple(p0), pm], fill=shade_color(fcol, 1.15) + (255,), width=max(2, int(1.6 * s * K)))


def _cactus(sp, x, y, s=1.0, z=0.0):
    """Cactus saguaro del desierto."""
    col = (74, 146, 74)
    sp.cylinder(x, y, z, 2.6 * s, 22 * s, col, top_color=shade_color(col, 1.16), shadow=True)
    sp.cylinder(x - 0.07 * s, y, z + 9 * s, 1.8 * s, 9 * s, shade_color(col, 1.05), shadow=False)
    _line3d(sp, (x - 0.07 * s, y, z + 9.5 * s), (x, y, z + 10.5 * s), col, 2.8 * s)
    sp.cylinder(x + 0.07 * s, y + 0.01 * s, z + 11 * s, 1.7 * s, 8 * s, shade_color(col, 0.92), shadow=False)
    _line3d(sp, (x + 0.07 * s, y + 0.01 * s, z + 11.5 * s), (x, y, z + 12.5 * s), shade_color(col, 0.92), 2.6 * s)


# --------------------------------------------------------------------------------------
# NIEVE (nieve)
# --------------------------------------------------------------------------------------
def extractor_hielo():
    sp = Sprite(2, 2, 76)
    _lot(sp, (206, 220, 234), 11, 14.0)
    sp.path(0.18, 1.15, 1.82, 1.88, paving((176, 196, 214), 12, 10.0))
    # Nave industrial helada al fondo
    wall = lambda s: corrugated((118, 156, 194), 4.5, s)
    b = (0.20, 0.22, 1.38, 1.08)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [
        ("band", 0, 4, (78, 106, 138)),
        ("band", 27, 30, (220, 236, 248)),
        ("door", wx * 0.24, 10, 15, {"color": (72, 104, 138)}),
        ("door", wx * 0.64, 16, 17, {"color": (160, 214, 240), "frame": (70, 96, 128)}),
        *window_row([wx * 0.20, wx * 0.45, wx * 0.84], 21, 10, 7, warm=0.85),
    ])
    right = facade(wall(2), [
        ("band", 0, 4, (64, 90, 118)),
        ("band", 27, 30, (196, 216, 234)),
        *window_row([wy * 0.30, wy * 0.72], 21, 9, 7, warm=0.85),
    ])
    sp.box(*b, 0, 31, top=False, left=left, right=right)
    sp.gable(*b, 31, 10, standing_seam((232, 242, 252), 8, 2), solid((214, 228, 242)), ridge="x", ov=0.05)
    # Silo criogenico lateral
    sp.frustum(1.62, 0.56, 0, 10, 10, 42, (164, 198, 224), band=(28, 33, (74, 148, 206)), top_color=(236, 244, 252))
    sp.cone(1.62, 0.56, 42, 10.5, 8, (238, 246, 254))
    # Bloques de hielo cristalino apilados sobre palets
    for (cx, cy, r, h, s) in ((0.44, 1.48, 8.5, 16, 1), (0.64, 1.56, 7.5, 13, 2), (0.50, 1.68, 7.0, 11, 3)):
        _crystal(sp, cx, cy, 0, r, h, (118, 216, 246), seed=s)
    # Grua portico de acero azul-escarcha sobre el patio frontal (orden pintor: patas traseras -> bloque -> patas delanteras -> puente)
    steel = (88, 136, 182)
    steel_d = (62, 100, 140)
    for px in (0.94, 1.66):
        sp.box(px - 0.04, 1.18, px + 0.04, 1.26, 0, 44, top=steel, left=steel, right=steel_d, ao=False)
    _line3d(sp, (1.32, 1.49, 44), (1.32, 1.49, 27), (50, 62, 78), 1.4)
    _crystal(sp, 1.32, 1.49, 14, 7.5, 13, (132, 226, 252), seed=5)
    for px in (0.94, 1.66):
        sp.box(px - 0.04, 1.72, px + 0.04, 1.80, 0, 44, top=steel, left=steel, right=steel_d, ao=False)
        sp.box(px - 0.04, 1.16, px + 0.04, 1.82, 42, 46, top=shade_color(steel, 1.15), left=steel, right=steel_d, ao=False, shadow=False)
    sp.box(0.90, 1.44, 1.72, 1.54, 44, 49, top=solid((236, 244, 252)), left=steel, right=steel_d, ao=False, shadow=False)
    # Focos de trabajo calidos
    lamp(sp, 0.24, 1.78, 20, color=(70, 96, 124), glow=(255, 224, 140))
    lamp(sp, 1.78, 1.14, 20, color=(70, 96, 124), glow=(255, 224, 140))
    pine(sp, 1.74, 0.28, 0.85, color=(56, 120, 98))
    return sp


def taller_esqui():
    sp = Sprite(2, 2, 74)
    _lot(sp, (226, 236, 246), 13, 12.0)
    sp.path(0.32, 1.24, 1.40, 1.92, paving((164, 152, 140), 14, 7.0))
    # Cabana alpina de madera calida
    b = (0.26, 0.26, 1.44, 1.20)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    wall = lambda s: siding((148, 96, 56), 5.0, s)
    left = facade(wall(1), [
        ("band", 0, 6, (124, 120, 118)),
        ("door", wx * 0.28, DOOR_W, DOOR_H, {"color": (106, 60, 36)}),
        ("win", wx * 0.62, 11, 13, 10, {"warm": 0.90, "shutter": (186, 54, 48)}),
        ("win", wx * 0.86, 11, 10, 10, {"warm": 0.90}),
        ("sign", wx * 0.60, 22, 34, 6, {"bg": (244, 232, 204), "fg": (176, 52, 46)}),
    ])
    right = facade(wall(2), [
        ("band", 0, 6, (106, 102, 100)),
        *window_row([wy * 0.30, wy * 0.70], 11, 10, 10, warm=0.90, shutter=(186, 54, 48)),
    ])
    sp.box(*b, 0, 25, top=False, left=left, right=right)
    # Tejado muy empinado cubierto de nieve
    sp.gable(*b, 25, 22, shingle((234, 242, 252), 8, 5, 4), wall(3), ridge="x", ov=0.07)
    chimney(sp, 1.18, 0.44, 34, 18, color=(128, 120, 116), size=0.06, cap=(70, 66, 68), smoking=True)
    # Pino nevado al lateral
    pine(sp, 1.70, 0.56, 1.0, color=(48, 110, 84))
    sp.blob(1.70, 0.56, 36, 4.5, (242, 248, 255), 0.7, 7, shadow=False)
    # Estante de madera con esquis de colores y trineo fuera
    rack_wood = (132, 86, 48)
    sp.box(0.42, 1.48, 0.98, 1.56, 0, 2.5, top=rack_wood, left=rack_wood, right=shade_color(rack_wood, 0.8))
    _line3d(sp, (0.44, 1.52, 2), (0.44, 1.52, 16), rack_wood, 1.4)
    _line3d(sp, (0.96, 1.52, 2), (0.96, 1.52, 16), rack_wood, 1.4)
    _line3d(sp, (0.42, 1.52, 14), (0.98, 1.52, 14), rack_wood, 1.6)
    ski_cols = [(214, 58, 52), (54, 164, 214), (242, 194, 52), (62, 178, 116), (226, 98, 56)]
    for i, scol in enumerate(ski_cols):
        sx = 0.48 + i * 0.11
        _line3d(sp, (sx, 1.56, 2.5), (sx, 1.50, 18.5), scol, 2.0)
    # Trineo rojo de madera
    sp.box(1.18, 1.46, 1.52, 1.66, 2.5, 4.5, top=(196, 56, 52), left=(172, 48, 44), right=(140, 38, 36))
    _line3d(sp, (1.16, 1.66, 0.8), (1.54, 1.66, 0.8), (190, 198, 208), 1.4)
    _line3d(sp, (1.16, 1.46, 0.8), (1.54, 1.46, 0.8), (190, 198, 208), 1.4)
    lamp(sp, 0.22, 1.72, 18, glow=(255, 224, 146))
    return sp


def _arc_quad(sp, cx, cy, t0, t1, r0, z0, r1, z1, fill, outline=None):
    """Dibuja una franja curva entre radios/alturas (r0,z0)-(r1,z1) sobre un cilindro."""
    c = sp.P(cx, cy, 0)
    steps = 8
    ts = [t0 + (t1 - t0) * i / steps for i in range(steps + 1)]
    top_pts = [(c[0] + r0 * K * math.sin(t), c[1] - z0 * K + r0 * K * 0.5 * math.cos(t)) for t in ts]
    bot_pts = [(c[0] + r1 * K * math.sin(t), c[1] - z1 * K + r1 * K * 0.5 * math.cos(t)) for t in reversed(ts)]
    d = ImageDraw.Draw(sp.img)
    d.polygon(top_pts + bot_pts, fill=fill, outline=outline)


def _rotunda_patisserie(sp, cx, cy, z0, rpx, hpx):
    """Torreon cilindrico de pasteleria suiza con vitrinas curvas y marquesina rayada."""
    cocoa = (106, 62, 38)
    cream = (244, 232, 208)
    # Zocalo de piedra-cacao y cuerpo crema con cornisas curvas completas
    sp.cylinder(cx, cy, z0, rpx + 1.2, 6.0, cocoa, top_color=shade_color(cocoa, 1.12), shadow=True)
    sp.cylinder(cx, cy, z0 + 6.0, rpx, hpx - 9.0, cream, top_color=shade_color(cream, 1.06), shadow=False)
    sp.cylinder(cx, cy, z0 + hpx - 3.0, rpx + 0.8, 3.0, cocoa, top_color=shade_color(cocoa, 1.12), shadow=False)
    # Cornisa intermedia sobre la planta baja
    sp.cylinder(cx, cy, z0 + 20.5, rpx + 0.9, 2.2, cocoa, top_color=(232, 218, 194), shadow=False)
    # Vitrinas calidas curvas + puerta acristalada central en planta baja
    for t0, t1 in ((-0.94, -0.34), (-0.22, 0.22), (0.34, 0.94)):
        za = z0 + (1.5 if abs(t0) < 0.3 else 5.2)
        zb = z0 + 16.0
        _arc_quad(sp, cx, cy, t0 - 0.03, t1 + 0.03, rpx + 0.1, zb + 0.6, rpx + 0.1, za - 0.6, cocoa + (255,))
        _arc_quad(sp, cx, cy, t0, t1, rpx + 0.2, zb, rpx + 0.2, za, (255, 216, 122, 255))
        _arc_quad(sp, cx, cy, t0, (t0 + t1) * 0.5, rpx + 0.25, zb, rpx + 0.25, za + 2.0, (255, 242, 188, 160))
        tm = (t0 + t1) * 0.5
        _arc_quad(sp, cx, cy, tm - 0.02, tm + 0.02, rpx + 0.3, zb, rpx + 0.3, za, cocoa + (255,))
    # Ventanas altas de la rotonda
    for t0, t1 in ((-0.82, -0.44), (-0.19, 0.19), (0.44, 0.82)):
        _arc_quad(sp, cx, cy, t0 - 0.03, t1 + 0.03, rpx + 0.1, z0 + 32.5, rpx + 0.1, z0 + 24.0, cocoa + (255,))
        _arc_quad(sp, cx, cy, t0, t1, rpx + 0.2, z0 + 31.8, rpx + 0.2, z0 + 24.6, (255, 222, 138, 255))
    # Marquesina semicircular rayada crema y cacao
    stripes = 10
    t_a, t_b = -1.10, 1.10
    awn_cols = ((124, 68, 42), (250, 240, 220))
    for i in range(stripes):
        sa = t_a + (t_b - t_a) * i / stripes
        sb = t_a + (t_b - t_a) * (i + 1) / stripes
        col = shade_color(awn_cols[i % 2], 1.0 - 0.16 * max(0.0, sa))
        _arc_quad(sp, cx, cy, sa, sb, rpx + 0.3, z0 + 20.0, rpx + 4.8, z0 + 15.2, col + (255,))
        _arc_quad(sp, cx, cy, sa, sb, rpx + 4.8, z0 + 15.2, rpx + 4.9, z0 + 13.8, shade_color(col, 0.86) + (255,))


def chocolateria_nieve():
    sp = Sprite(2, 2, 86)
    _lot(sp, (226, 236, 246), 15, 10.0)
    # Patio exterior nevado con losas calidas
    sp.path(0.20, 0.96, 1.78, 1.88, paving((198, 174, 148), 16, 6.5), border=((238, 244, 252), 1.6))

    cocoa = (106, 62, 38)
    cream = lambda s: stucco((242, 230, 206), s)
    roof_cocoa = shingle((116, 68, 44), 8, 5, 6)
    snow_cap = solid((238, 246, 254), 0.04)

    # Ala derecha (N-E) en L: vitrina pastelera + toldo rayado + tejado a 4 aguas nevado
    b_r = (0.78, 0.22, 1.66, 0.84)
    wx_r, wy_r = (b_r[2] - b_r[0]) * EDGE, (b_r[3] - b_r[1]) * EDGE
    left_r = facade(cream(1), [
        ("band", 0, 5.5, cocoa),
        ("band", 22, 24.5, cocoa),
        ("win", wx_r * 0.68, 12.0, 17, 11.5, {"warm": 0.96, "frame": cocoa, "mullion": True}),
        ("awn", wx_r * 0.68, 19.5, 23, 4.8, {"colors": ((124, 68, 42), (250, 240, 220)), "stripes": 7}),
    ])
    right_r = facade(cream(2), [
        ("band", 0, 5.5, shade_color(cocoa, 0.88)),
        ("band", 22, 24.5, shade_color(cocoa, 0.88)),
        *window_row([wy_r * 0.30, wy_r * 0.70], 12.0, 10, 10, warm=0.94, frame=cocoa),
    ])
    sp.box(*b_r, 0, 25, top=False, left=left_r, right=right_r)
    sp.pyramid(*b_r, 25, 10, roof_cocoa, ov=0.05)
    sp.pyramid(0.84, 0.28, 1.60, 0.78, 28.5, 7.5, snow_cap, ov=0.0)

    # Ala izquierda (N-O) en L: vitrina frontal + toldo
    b_l = (0.22, 0.26, 0.86, 1.16)
    wx_l, wy_l = (b_l[2] - b_l[0]) * EDGE, (b_l[3] - b_l[1]) * EDGE
    left_l = facade(cream(3), [
        ("band", 0, 5.5, cocoa),
        ("band", 21, 23.5, cocoa),
        ("win", wx_l * 0.38, 11.5, 16, 11.0, {"warm": 0.96, "frame": cocoa, "mullion": True}),
        ("awn", wx_l * 0.38, 19.0, 21, 4.6, {"colors": ((124, 68, 42), (250, 240, 220)), "stripes": 7}),
    ])
    right_l = facade(cream(4), [
        ("band", 0, 5.5, shade_color(cocoa, 0.88)),
        ("band", 21, 23.5, shade_color(cocoa, 0.88)),
        ("win", wy_l * 0.80, 11.5, 9, 10, {"warm": 0.94, "frame": cocoa}),
    ])
    sp.box(*b_l, 0, 24, top=False, left=left_l, right=right_l)
    sp.pyramid(*b_l, 24, 9.5, roof_cocoa, ov=0.05)
    sp.pyramid(0.28, 0.32, 0.80, 1.10, 27.5, 7.0, snow_cap, ov=0.0)

    # Torreon esquinero cilindrico central de la patisserie
    tx, ty = 0.84, 0.88
    _rotunda_patisserie(sp, tx, ty, 0.0, 20.5, 39.0)
    # Tejado conico/acampanado de cacao espolvoreado con nieve
    sp.frustum(tx, ty, 39.0, 22.5, 3.5, 19.0, (112, 64, 40),
               profile=lambda t: math.cos(t * math.pi * 0.44) ** 0.72,
               band=(9.5, 19.0, (238, 246, 254)), top_color=(244, 250, 255), shadow=False)
    # Remate de taza dorada humeante sobre la cupula
    sp.cylinder(tx, ty, 58.0, 9.2, 2.2, (236, 186, 62), top_color=(250, 212, 92), shadow=False)
    sp.frustum(tx, ty, 60.0, 5.2, 7.6, 8.8, (246, 198, 68),
               band=(2.4, 4.4, (214, 150, 42)), top_color=(92, 46, 26), shadow=False)
    _line3d(sp, (tx + 0.10, ty, 67.0), (tx + 0.16, ty, 64.0), (246, 198, 68), 2.2)
    _line3d(sp, (tx + 0.16, ty, 64.0), (tx + 0.10, ty, 61.5), (246, 198, 68), 2.2)
    sp.blob(tx, ty, 69.2, 4.6, (252, 246, 238), 0.62, 8, shadow=False)
    _glow_orb(sp, tx, ty, 68.5, 5.5, (255, 232, 148), (255, 186, 68), halo_mult=2.2)
    smoke(sp, tx, ty, 74.0)

    # Terraza exterior con mesitas redondas de cafe, tazas y faroles calidos
    for mx, my in ((0.56, 1.54), (1.36, 1.44)):
        sp.cylinder(mx - 0.08, my - 0.02, 0, 1.8, 3.0, (124, 78, 46), shadow=False)
        sp.cylinder(mx, my, 0, 1.1, 5.4, (74, 56, 46), shadow=True)
        sp.cylinder(mx, my, 5.4, 4.8, 1.3, (246, 236, 216), top_color=(252, 244, 228), shadow=False)
        sp.cylinder(mx + 0.02, my + 0.01, 6.7, 1.0, 1.6, (186, 76, 54), top_color=(104, 54, 34), shadow=False)
        sp.cylinder(mx + 0.08, my + 0.03, 0, 1.8, 3.0, (124, 78, 46), shadow=False)

    lamp(sp, 0.28, 1.66, 17, color=(82, 58, 44), glow=(255, 216, 128))
    lamp(sp, 1.64, 1.24, 17, color=(82, 58, 44), glow=(255, 216, 128))
    pine(sp, 1.72, 1.66, 0.68, color=(56, 116, 88))
    sp.blob(1.72, 1.66, 24, 3.6, (240, 248, 255), 0.7, 9, shadow=False)
    return sp


# --------------------------------------------------------------------------------------
# MONTAÑA (montana)
# --------------------------------------------------------------------------------------
def mina_montana():
    sp = Sprite(2, 2, 86)
    _lot(sp, (132, 128, 122), 21, 14.0)
    # Monticulo rocoso escalonado en el fondo
    rock = lambda s: concrete((112, 116, 124), s, 0)
    sp.box(0.14, 0.14, 1.24, 1.06, 0, 26, top=rock(1), left=rock(2), right=rock(3))
    sp.box(0.24, 0.22, 1.08, 0.90, 26, 42, top=rock(4), left=rock(5), right=rock(6))
    sp.blob(0.56, 0.48, 44, 18, (118, 122, 130), 0.72, 3, variation=0.18, shadow=False)
    sp.blob(0.84, 0.62, 38, 15, (104, 108, 116), 0.75, 4, variation=0.18, shadow=False)
    # Bocamina con marco de vigas de madera en la cara +y
    timber = (128, 84, 48)
    sp.box(0.42, 1.02, 0.96, 1.12, 0, 21, top=timber, left=solid((28, 26, 30)), right=shade_color(timber, 0.75), ao=False, shadow=False)
    sp.box(0.40, 1.04, 0.48, 1.14, 0, 22, top=timber, left=timber, right=shade_color(timber, 0.8), ao=False, shadow=False)
    sp.box(0.90, 1.04, 0.98, 1.14, 0, 22, top=timber, left=timber, right=shade_color(timber, 0.8), ao=False, shadow=False)
    sp.box(0.38, 1.04, 1.00, 1.15, 20, 24, top=shade_color(timber, 1.1), left=timber, right=shade_color(timber, 0.8), ao=False, shadow=False)
    # Castillete minero de madera (headframe) a la derecha
    hf_x, hf_y = 1.48, 0.68
    for dx in (-0.14, 0.14):
        for dy in (-0.14, 0.14):
            _line3d(sp, (hf_x + dx, hf_y + dy, 0), (hf_x + dx * 0.45, hf_y + dy * 0.45, 58), timber, 2.2)
    sp.box(hf_x - 0.12, hf_y - 0.12, hf_x + 0.12, hf_y + 0.12, 54, 58, top=timber, left=timber, right=shade_color(timber, 0.8), ao=False, shadow=False)
    sp.cylinder(hf_x, hf_y, 58, 6.5, 2.5, (76, 82, 92), top_color=(104, 112, 124), shadow=False)
    _line3d(sp, (hf_x, hf_y, 59), (0.70, 1.08, 18), (64, 68, 76), 1.0)
    # Vias de vagoneta saliendo de la mina
    for rx in (0.60, 0.78):
        _line3d(sp, (rx, 1.08, 0.5), (rx, 1.88, 0.5), (96, 102, 112), 1.4)
    for ty in (1.20, 1.34, 1.48, 1.62, 1.76):
        _line3d(sp, (0.55, ty, 0.3), (0.83, ty, 0.3), (112, 76, 46), 1.6)
    # Vagoneta cargada con mineral de cobre
    sp.box(0.57, 1.42, 0.81, 1.66, 2, 10, top=(196, 112, 66), left=(92, 96, 106), right=(70, 74, 84))
    sp.blob(0.69, 1.54, 11, 5.5, (206, 118, 68), 0.75, 5, shadow=False)
    # Pilas de roca con vetas de cobre y cardenillo
    sp.blob(1.44, 1.46, 7, 10, (132, 116, 108), 0.8, 7, variation=0.22)
    sp.blob(1.56, 1.56, 5, 7, (194, 108, 66), 0.8, 8, variation=0.22)
    sp.blob(1.34, 1.58, 5, 6, (88, 162, 142), 0.8, 9, variation=0.20)
    lamp(sp, 0.34, 1.18, 18, glow=(255, 212, 120))
    return sp


def forja_alpina():
    sp = Sprite(2, 2, 82)
    _lot(sp, (148, 144, 138), 23, 12.0)
    sp.path(0.28, 1.24, 1.72, 1.90, paving((122, 118, 114), 24, 8.0))
    stone = lambda s: brick((134, 130, 124), (92, 90, 86), 10, 5.5, s)
    b = (0.24, 0.24, 1.42, 1.18)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(stone(1), [
        ("band", 0, 4, (84, 82, 80)),
        ("door", wx * 0.26, DOOR_W, DOOR_H, {"color": (92, 62, 42)}),
        ("win", wx * 0.84, 14, 10, 10, {"warm": 0.92}),
    ])
    right = facade(stone(2), [
        ("band", 0, 4, (72, 70, 68)),
        *window_row([wy * 0.32, wy * 0.72], 14, 10, 10, warm=0.92),
    ])
    sp.box(*b, 0, 28, top=False, left=left, right=right)
    sp.gable(*b, 28, 13, shingle((76, 82, 92), 8, 5, 2), stone(3), ridge="x", ov=0.05)
    # Gran chimenea de horno de piedra con humo
    sp.box(1.12, 0.28, 1.40, 0.56, 28, 58, top=(74, 72, 72), left=stone(4), right=stone(5), ao=False, shadow=False)
    sp.frustum(1.26, 0.42, 58, 7, 5, 10, (92, 90, 88), top_color=(54, 52, 54), shadow=False)
    smoke(sp, 1.26, 0.42, 70)
    # Hogar de fragua abierto con resplandor naranja brillante
    sp.box(0.68, 1.14, 1.06, 1.32, 0, 16, top=(86, 84, 84), left=stone(6), right=(70, 68, 68), ao=False, shadow=False)
    sp.box(0.74, 1.30, 1.00, 1.33, 3, 12, top=(255, 180, 60), left=(255, 136, 36), right=(230, 96, 24), ao=False, shadow=False)
    _glow_orb(sp, 0.87, 1.34, 7.5, 5.5, (255, 228, 120), (255, 118, 24), halo_mult=2.4)
    # Yunque y barril de temple
    sp.box(0.56, 1.54, 0.72, 1.64, 0, 6, top=(68, 72, 82), left=(58, 62, 70), right=(44, 48, 56))
    barrel(sp, 0.36, 1.58, (118, 78, 46), 8, 3.0)
    # Exhibidor de campana de bronce colgada en portico de madera
    timber = (126, 82, 46)
    sp.box(1.38, 1.36, 1.44, 1.42, 0, 26, top=timber, left=timber, right=shade_color(timber, 0.8))
    sp.box(1.70, 1.36, 1.76, 1.42, 0, 26, top=timber, left=timber, right=shade_color(timber, 0.8))
    sp.box(1.34, 1.34, 1.80, 1.44, 25, 29, top=shade_color(timber, 1.1), left=timber, right=shade_color(timber, 0.8), ao=False, shadow=False)
    sp.frustum(1.57, 1.39, 10, 7.5, 4.2, 13, (212, 156, 66), top_color=(238, 192, 96), shadow=True)
    _line3d(sp, (1.57, 1.39, 23), (1.57, 1.39, 26), (92, 84, 76), 1.5)
    return sp


def _arched_cellar_door(cx_px, w_px, h_px):
    """Dibuja una puerta arqueada de madera oscura para cava de maduracion."""
    def fn(img, w, h):
        d = ImageDraw.Draw(img)
        cx = int(cx_px * K)
        dw = int(w_px * K)
        dh = int(h_px * K)
        x0, x1 = cx - dw // 2, cx + dw // 2
        y1 = h
        y0 = y1 - dh
        arch_r = dw // 2
        yc = y0 + arch_r
        # Arco de piedra gris caliza
        pad = max(3, int(1.6 * K))
        d.pieslice([x0 - pad, y0 - pad, x1 + pad, y0 + dw + pad], 180, 360, fill=(116, 110, 102, 255))
        d.rectangle([x0 - pad, yc, x1 + pad, y1], fill=(116, 110, 102, 255))
        # Puerta doble de roble oscuro
        d.pieslice([x0, y0, x1, y0 + dw], 180, 360, fill=(76, 46, 28, 255))
        d.rectangle([x0, yc, x1, y1], fill=(76, 46, 28, 255))
        # Tablones verticales y herrajes de hierro
        for frac in (0.25, 0.50, 0.75):
            lx = int(x0 + dw * frac)
            lw = max(2, int(0.6 * K)) if frac == 0.50 else max(1, int(0.4 * K))
            d.line([lx, y0 + int(arch_r * 0.35), lx, y1], fill=(42, 26, 18, 220), width=lw)
        for hy in (y1 - int(dh * 0.25), y1 - int(dh * 0.55)):
            d.rectangle([x0 + 1, hy, x0 + int(dw * 0.36), hy + max(2, int(0.8 * K))], fill=(46, 48, 54, 255))
            d.rectangle([x1 - int(dw * 0.36), hy, x1 - 1, hy + max(2, int(0.8 * K))], fill=(46, 48, 54, 255))
    return ("fn", fn)


def queseria_sierra():
    sp = Sprite(2, 2, 86)
    _lot(sp, (168, 174, 146), 25, 12.0)
    # Patio empedrado soleado
    sp.path(0.24, 1.12, 1.80, 1.88, paving((188, 180, 164), 26, 7.0), border=((136, 128, 114), 1.4))

    stone = lambda s: brick((142, 136, 126), (104, 100, 94), 10, 5.5, s)
    whitewash = lambda s: stucco((244, 238, 224), s)
    timber = (132, 84, 48)
    roof_cedar = shingle((146, 86, 56), 8, 5, 5)

    # Ala trasera (N-E) del granero lechero alpino
    b_back = (0.64, 0.24, 1.40, 0.82)
    wx_b, wy_b = (b_back[2] - b_back[0]) * EDGE, (b_back[3] - b_back[1]) * EDGE
    sp.box(*b_back, 0, 14, top=False,
           left=facade(stone(1), window_row([wx_b * 0.62], 7.5, 9, 8, warm=0.72)),
           right=facade(stone(2), window_row([wy_b * 0.50], 7.5, 9, 8, warm=0.72)))
    sp.box(*b_back, 14, 28, top=False,
           left=facade(whitewash(3), [
               ("band", 0, 2.0, timber),
               ("band", 11.5, 13.8, timber),
               *window_row([wx_b * 0.45, wx_b * 0.78], 7.0, 9.5, 8.5, shutter=(164, 72, 52)),
           ]),
           right=facade(whitewash(4), [
               ("band", 0, 2.0, shade_color(timber, 0.88)),
               ("band", 11.5, 13.8, shade_color(timber, 0.88)),
               *window_row([wy_b * 0.34, wy_b * 0.72], 7.0, 9.0, 8.5, shutter=(164, 72, 52)),
           ]))
    sp.gable(*b_back, 28, 12, roof_cedar, whitewash(5), ridge="x", ov=0.05)

    # Torre silo circular de piedra y cobre (tina de leche) en la esquina derecha
    sx, sy = 1.52, 0.44
    sp.cylinder(sx, sy, 0, 16.5, 16.0, (144, 138, 128), top_color=(168, 162, 152))
    sp.cylinder(sx, sy, 16.0, 16.8, 2.2, (186, 108, 60), top_color=(214, 136, 78), shadow=False)
    sp.cylinder(sx, sy, 18.2, 15.0, 29.8, (162, 154, 142), top_color=(188, 108, 60), shadow=False)
    sp.cylinder(sx, sy, 28.0, 15.6, 2.2, (196, 116, 66), top_color=(218, 140, 82), shadow=False)
    sp.cylinder(sx, sy, 38.0, 15.6, 2.4, (196, 116, 66), top_color=(218, 140, 82), shadow=False)
    sp.cylinder(sx, sy, 48.0, 16.6, 3.0, (188, 108, 60), top_color=(224, 144, 84), shadow=False)
    # Cupula de cobre rematando la torre silo
    sp.frustum(sx, sy, 51.0, 16.4, 2.4, 13.0, (206, 122, 68),
               profile=lambda t: math.cos(t * math.pi * 0.46) ** 0.55,
               band=(0.0, 2.0, (164, 90, 48)), top_color=(232, 152, 88), shadow=False)
    sp.cylinder(sx, sy, 64.0, 2.2, 5.0, (218, 140, 78), top_color=(244, 176, 106), shadow=False)

    # Ala delantera izquierda (N-O) formando la L + puerta arqueada de bodega de maduracion
    b_front = (0.24, 0.30, 0.84, 1.24)
    wx_f, wy_f = (b_front[2] - b_front[0]) * EDGE, (b_front[3] - b_front[1]) * EDGE
    sp.box(*b_front, 0, 15.5, top=False,
           left=facade(stone(6), [_arched_cellar_door(wx_f * 0.52, 12.5, 14.0)]),
           right=facade(stone(7), window_row([wy_f * 0.72], 8.0, 9.5, 8.5, warm=0.75)))
    sp.box(*b_front, 15.5, 30.0, top=False,
           left=facade(whitewash(8), [
               ("band", 0, 2.0, timber),
               ("band", 12.0, 14.5, timber),
               *window_row([wx_f * 0.28, wx_f * 0.72], 7.5, 9.5, 8.5, shutter=(164, 72, 52)),
           ]),
           right=facade(whitewash(9), [
               ("band", 0, 2.0, shade_color(timber, 0.88)),
               ("band", 12.0, 14.5, shade_color(timber, 0.88)),
               *window_row([wy_f * 0.68, wy_f * 0.88], 7.5, 8.5, 8.0, shutter=(164, 72, 52)),
           ]))
    sp.gable(*b_front, 30.0, 13.0, roof_cedar, whitewash(10), ridge="y", ov=0.05)

    tree(sp, 1.78, 0.94, 0.72, seed=19)

    # Pergola abierta de vigas de madera en el costado soleado con estantes de quesos dorados
    px0, px1 = 0.90, 1.64
    py0, py1 = 0.98, 1.40
    # Postes traseros
    for px in (px0, 1.27, px1):
        sp.box(px - 0.02, py0 - 0.02, px + 0.02, py0 + 0.02, 0, 17.5,
               top=timber, left=timber, right=shade_color(timber, 0.8), ao=False)
    # Estantes con hileras de ruedas de queso dorado madurando
    for z_shelf in (4.5, 10.0):
        sp.box(px0 + 0.02, py0 + 0.12, px1 - 0.02, py1 - 0.12, z_shelf - 1.2, z_shelf,
               top=shade_color(timber, 1.12), left=timber, right=shade_color(timber, 0.82), ao=False, shadow=False)
        for qx in (0.98, 1.17, 1.36, 1.55):
            sp.cylinder(qx, (py0 + py1) * 0.5, z_shelf, 3.8, 3.0, (242, 188, 54),
                        band=(0.0, 0.7, (206, 146, 40)), top_color=(252, 214, 88), shadow=False)
    # Postes delanteros
    for px in (px0, 1.27, px1):
        sp.box(px - 0.02, py1 - 0.02, px + 0.02, py1 + 0.02, 0, 17.5,
               top=timber, left=timber, right=shade_color(timber, 0.8), ao=False)
    # Vigas y cabrios abiertos de la pergola
    sp.box(px0 - 0.04, py0 - 0.02, px1 + 0.04, py0 + 0.02, 17.2, 19.2,
           top=shade_color(timber, 1.12), left=timber, right=shade_color(timber, 0.8), ao=False, shadow=False)
    sp.box(px0 - 0.04, py1 - 0.02, px1 + 0.04, py1 + 0.02, 17.2, 19.2,
           top=shade_color(timber, 1.12), left=timber, right=shade_color(timber, 0.8), ao=False, shadow=False)
    for rx in (0.92, 1.09, 1.27, 1.45, 1.62):
        sp.box(rx - 0.015, py0 - 0.05, rx + 0.015, py1 + 0.05, 18.8, 20.4,
               top=shade_color(timber, 1.15), left=timber, right=shade_color(timber, 0.8), ao=False, shadow=False)

    # Patio delantero: barriles de maduracion, caja con queso y cantaras plateadas de leche
    barrel(sp, 0.42, 1.56, (148, 98, 54), 10, 3.6)
    barrel(sp, 0.58, 1.64, (134, 88, 48), 10, 3.6)
    crate(sp, 0.82, 1.60, 0.12, 6.0, (186, 142, 84), seed=6)
    sp.cylinder(0.82, 1.60, 6.0, 4.2, 2.8, (244, 194, 56), top_color=(252, 218, 92), shadow=False)
    for cx, cy in ((1.38, 1.60), (1.50, 1.66), (1.60, 1.58)):
        sp.cylinder(cx, cy, 0, 3.0, 6.4, (206, 214, 224), top_color=(232, 238, 246))
        sp.cylinder(cx, cy, 6.4, 3.1, 1.4, (148, 158, 170), top_color=(238, 244, 250), shadow=False)
        sp.cylinder(cx, cy, 7.8, 1.9, 2.0, (226, 232, 240), top_color=(244, 248, 252), shadow=False)
    lamp(sp, 0.24, 1.56, 17, glow=(255, 220, 136))
    return sp


# --------------------------------------------------------------------------------------
# DESIERTO (desierto)
# --------------------------------------------------------------------------------------
def cantera_arenisca():
    sp = Sprite(2, 2, 84)
    _lot(sp, (218, 174, 128), 31, 14.0)
    sp.path(0.24, 1.12, 1.84, 1.88, paving((196, 146, 102), 32, 10.0))
    # Terrazas escalonadas de roca roja / arenisca al fondo
    sand1 = lambda s: brick((204, 116, 72), (174, 94, 58), 16, 7, s)
    sand2 = lambda s: brick((222, 140, 86), (186, 112, 68), 14, 6, s)
    sp.box(0.16, 0.16, 1.38, 1.06, 0, 18, top=solid((226, 152, 98), 0.06), left=sand1(1), right=sand1(2))
    sp.box(0.20, 0.18, 1.08, 0.80, 18, 34, top=solid((232, 164, 110), 0.06), left=sand2(3), right=sand2(4))
    sp.box(0.26, 0.22, 0.78, 0.56, 34, 48, top=solid((238, 176, 122), 0.06), left=sand1(5), right=sand1(6))
    # Bloques de arenisca recien cortados en el patio
    for (bx, by, z, col) in ((0.44, 1.46, 0, (216, 134, 82)), (0.72, 1.54, 0, (202, 118, 72)), (0.58, 1.50, 8, (226, 148, 94))):
        sp.box(bx - 0.12, by - 0.09, bx + 0.12, by + 0.09, z, z + 8,
               top=solid(shade_color(col, 1.1), 0.05), left=solid(col, 0.05), right=solid(shade_color(col, 0.8), 0.05))
    # Grua derrick de madera con pluma inclinada y cable
    timber = (138, 92, 50)
    sp.box(1.38, 0.62, 1.54, 0.78, 0, 8, top=(164, 118, 76), left=(148, 102, 64), right=(120, 82, 52))
    _line3d(sp, (1.46, 0.70, 8), (1.46, 0.70, 54), timber, 3.0)
    _line3d(sp, (1.46, 0.70, 12), (1.02, 1.38, 46), timber, 2.4)
    _line3d(sp, (1.46, 0.70, 54), (1.02, 1.38, 46), (72, 68, 66), 1.1)
    _line3d(sp, (1.02, 1.38, 46), (1.02, 1.38, 22), (72, 68, 66), 1.2)
    sp.box(0.92, 1.30, 1.12, 1.46, 14, 22, top=(228, 152, 98), left=(206, 124, 76), right=(174, 100, 62), ao=False, shadow=False)
    # Cactus en los bordes del desierto
    _cactus(sp, 1.74, 1.56, 0.95)
    _cactus(sp, 0.22, 1.72, 0.75)
    return sp


def alfareria_canon():
    sp = Sprite(2, 2, 70)
    _lot(sp, (226, 186, 142), 33, 12.0)
    sp.path(0.24, 1.20, 1.76, 1.88, paving((208, 162, 120), 34, 8.0))
    adobe = lambda s: stucco((218, 164, 122), s)
    b = (0.22, 0.24, 1.26, 1.16)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(adobe(1), [
        ("band", 0, 4, (176, 118, 82)),
        ("door", wx * 0.30, 11, 16, {"color": (122, 74, 46), "frame": (176, 122, 86)}),
        ("win", wx * 0.72, 13, 12, 10, {"frame": (132, 84, 52), "warm": 0.6}),
    ])
    right = facade(adobe(2), [
        ("band", 0, 4, (154, 102, 70)),
        *window_row([wy * 0.32, wy * 0.70], 13, 10, 9.5, frame=(132, 84, 52), warm=0.6),
    ])
    sp.box(*b, 0, 26, top=flat_roof((198, 146, 106), 3, parapet=True), left=left, right=right)
    # Vigas salientes tipicas de adobe bajo el pretil
    viga = (120, 78, 46)
    for vx in (0.34, 0.56, 0.78, 1.00, 1.18):
        sp.box(vx - 0.02, 1.14, vx + 0.02, 1.24, 21.5, 23.5, top=viga, left=viga, right=shade_color(viga, 0.8), ao=False, shadow=False)
    # Horno abovedado de barro (kiln) al lado derecho
    sp.cylinder(1.56, 0.74, 0, 17, 13, (194, 116, 74), top_color=(206, 128, 84), shadow=True)
    sp.blob(1.56, 0.74, 13, 16.5, (202, 122, 78), 0.78, 4, variation=0.10, shadow=False)
    sp.cylinder(1.56, 0.74, 24, 4.2, 6, (176, 98, 62), top_color=(64, 44, 36), shadow=False)
    smoke(sp, 1.56, 0.74, 32)
    _glow_orb(sp, 1.48, 0.94, 5.5, 3.8, (255, 204, 90), (242, 108, 36), halo_mult=2.0)
    # Terraza de exposicion con anforas y vasijas pintadas
    sp.box(0.36, 1.38, 1.16, 1.72, 0, 3, top=(196, 144, 104), left=(178, 124, 86), right=(152, 104, 70))
    for (vx, vy, col, band_col) in (
        (0.50, 1.54, (196, 96, 62), (244, 230, 198)),
        (0.74, 1.58, (204, 112, 72), (66, 164, 176)),
        (0.98, 1.52, (186, 86, 56), (242, 198, 86)),
    ):
        sp.frustum(vx, vy, 3, 4.5, 6.2, 8, col, top_color=col, shadow=False)
        sp.frustum(vx, vy, 11, 6.2, 3.0, 5, col, band=(1, 3, band_col), top_color=shade_color(col, 0.65), shadow=False)
    _cactus(sp, 1.74, 1.58, 0.85)
    return sp


def destileria_agave():
    sp = Sprite(2, 2, 76)
    _lot(sp, (222, 184, 138), 35, 12.0)
    sp.path(0.24, 1.18, 1.78, 1.88, paving((204, 158, 112), 36, 8.0))
    wall = lambda s: stucco((226, 184, 144), s)
    b = (0.22, 0.22, 1.18, 1.12)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [
        ("band", 0, 4, (168, 96, 60)),
        ("door", wx * 0.28, 11, 16, {"color": (118, 72, 42)}),
        ("win", wx * 0.72, 14, 12, 10, {"warm": 0.7}),
    ])
    right = facade(wall(2), [
        ("band", 0, 4, (148, 84, 52)),
        *window_row([wy * 0.30, wy * 0.72], 14, 10, 9.5, warm=0.7),
    ])
    sp.box(*b, 0, 27, top=False, left=left, right=right)
    sp.gable(*b, 27, 11, clay_tile((178, 88, 56), 7, 5, 3), wall(3), ridge="x", ov=0.05)
    # Alambiques gemelos de cobre bruñido en el patio derecho
    copper = (214, 122, 62)
    for (ax, ay) in ((1.46, 0.56), (1.68, 0.92)):
        sp.frustum(ax, ay, 0, 10.5, 9.0, 16, copper, band=(4, 7, (172, 90, 44)), top_color=(236, 154, 92))
        sp.blob(ax, ay, 18, 9.5, (224, 136, 74), 0.78, 4, specular=0.45, shadow=False)
        sp.cone(ax, ay, 24, 4.5, 11, (232, 148, 84), shadow=False)
        _line3d(sp, (ax, ay, 34), (ax - 0.18, ay + 0.12, 24), (218, 134, 72), 2.0)
    smoke(sp, 1.46, 0.56, 36)
    # Barriles de roble apilados y plantas de agave azul
    barrel(sp, 0.42, 1.54, (146, 94, 52), 9, 3.4)
    barrel(sp, 0.58, 1.58, (132, 84, 46), 9, 3.4)
    barrel(sp, 0.74, 1.54, (152, 98, 56), 9, 3.4)
    for (gx, gy) in ((1.22, 1.58), (1.52, 1.60)):
        sp.blob(gx, gy, 5, 6.5, (68, 152, 136), 0.72, 8, variation=0.22)
        sp.blob(gx, gy, 9, 4.5, (88, 176, 156), 0.75, 9, variation=0.20, shadow=False)
    return sp


# --------------------------------------------------------------------------------------
# PLAYA (playa)
# --------------------------------------------------------------------------------------
def salina_costa():
    sp = Sprite(2, 2, 64)
    _lot(sp, (232, 220, 192), 41, 12.0)
    # Estanques de evaporacion de sal turquesa y blancos
    sp.path(0.16, 1.12, 0.96, 1.84, solid((116, 212, 222), 0.04, 1), border=((198, 186, 160), 1.6))
    sp.path(1.06, 1.12, 1.84, 1.84, solid((238, 246, 248), 0.04, 2), border=((198, 186, 160), 1.6))
    # Pasarelas de madera entre los estanques
    plank = (176, 138, 92)
    sp.box(0.94, 1.08, 1.08, 1.88, 0, 2.5, top=siding(plank, 3.5, 3), left=plank, right=shade_color(plank, 0.8), ao=False)
    sp.box(0.14, 1.04, 1.86, 1.14, 0, 2.5, top=siding(plank, 3.5, 4), left=plank, right=shade_color(plank, 0.8), ao=False)
    # Monticulos conicos de sal blanca en las eras
    for (sx, sy, r, h) in ((1.30, 1.48, 7.5, 9), (1.60, 1.58, 8.5, 11), (1.44, 1.70, 6.5, 8)):
        sp.cone(sx, sy, 0.5, r, h, (244, 248, 252))
    # Caseta encalada costera con tejado azul marino
    b = (0.24, 0.20, 1.38, 0.98)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    wall = lambda s: stucco((246, 246, 242), s)
    left = facade(wall(1), [
        ("band", 0, 4, (74, 156, 184)),
        ("door", wx * 0.26, DOOR_W, DOOR_H, {"color": (68, 146, 176)}),
        ("win", wx * 0.62, 12, 12, 9.5, {"shutter": (68, 146, 176)}),
        ("win", wx * 0.86, 12, 10, 9.5, {"shutter": (68, 146, 176)}),
    ])
    right = facade(wall(2), [
        ("band", 0, 4, (62, 134, 158)),
        *window_row([wy * 0.30, wy * 0.70], 12, 9.5, 9.5, shutter=(68, 146, 176)),
    ])
    sp.box(*b, 0, 22, top=False, left=left, right=right)
    sp.gable(*b, 22, 10, standing_seam((68, 146, 178), 7, 2), wall(3), ridge="x", ov=0.05)
    # Cestas de perlas y barriles en el embarcadero
    crate(sp, 1.56, 0.58, 0.12, 6, (182, 140, 88), seed=7)
    barrel(sp, 1.68, 0.80, (74, 156, 184), 8, 3.0)
    _palm(sp, 1.74, 0.34, 0.82, lean=-0.06)
    return sp


def astillero_playa():
    sp = Sprite(2, 2, 72)
    _lot(sp, (236, 218, 178), 43, 12.0)
    # Cubierta de madera elevada sobre la arena
    deck = (182, 144, 98)
    sp.box(0.16, 0.16, 1.84, 1.84, 0, 3.5, top=siding(deck, 4.0, 5), left=deck, right=shade_color(deck, 0.82))
    # Taller nautico de tablas blancas y turquesa con techo abovedado en arco
    b = (0.24, 0.24, 1.48, 1.16)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    wall = lambda s: siding((236, 240, 242), 5.0, s)
    left = facade(wall(1), [
        ("band", 0, 5, (52, 162, 176)),
        ("door", wx * 0.28, 14, 17, {"color": (122, 82, 48)}),
        *window_row([wx * 0.62, wx * 0.86], 13, 11, 9.5, frame=(52, 162, 176)),
    ])
    right = facade(wall(2), [
        ("band", 0, 5, (44, 138, 150)),
        *window_row([wy * 0.30, wy * 0.72], 13, 10, 9.5, frame=(52, 162, 176)),
    ])
    sp.box(*b, 3.5, 24, top=False, left=left, right=right)
    # Techo curvo escalonado estilo hangar nautico de madera
    sp.box(0.20, 0.22, 1.52, 1.18, 24, 28, top=standing_seam((156, 108, 66), 7, 1),
           left=solid((144, 96, 56)), right=solid((116, 76, 44)), ao=False, shadow=False)
    sp.box(0.28, 0.32, 1.44, 1.08, 28, 32, top=standing_seam((168, 118, 72), 7, 2),
           left=solid((156, 106, 64)), right=solid((126, 84, 50)), ao=False, shadow=False)
    sp.box(0.38, 0.44, 1.34, 0.96, 32, 35, top=standing_seam((180, 128, 80), 7, 3),
           left=solid((166, 116, 72)), right=solid((136, 92, 56)), ao=False, shadow=False)
    # Estante exterior con tablas de surf coloridas
    rack = (134, 94, 54)
    sp.box(0.36, 1.46, 0.96, 1.54, 3.5, 6, top=rack, left=rack, right=shade_color(rack, 0.8), ao=False)
    _line3d(sp, (0.38, 1.50, 5), (0.94, 1.50, 5), rack, 1.4)
    boards = [(242, 92, 86), (62, 198, 212), (248, 206, 62), (76, 162, 228)]
    for i, bcol in enumerate(boards):
        bx = 0.44 + i * 0.14
        _line3d(sp, (bx, 1.54, 4), (bx - 0.02, 1.46, 22), bcol, 3.2)
        _line3d(sp, (bx, 1.54, 9), (bx - 0.01, 1.48, 17), (252, 250, 244), 1.6)
    # Embarcacion en construccion y rollo de cuerda
    sp.box(1.16, 1.38, 1.66, 1.64, 3.5, 9, top=(242, 244, 246), left=(194, 126, 72), right=(158, 100, 56))
    sp.cylinder(1.66, 0.60, 3.5, 4.5, 4, (212, 184, 124), top_color=(186, 156, 98))
    _palm(sp, 1.72, 0.30, 0.78, lean=-0.06)
    return sp


def chiringuito_playa():
    sp = Sprite(2, 2, 74)
    _lot(sp, (240, 222, 176), 45, 14.0)
    # Tarima de bambu y barra tiki
    deck = (188, 148, 96)
    sp.box(0.24, 0.24, 1.58, 1.46, 0, 3.5, top=siding(deck, 4.0, 2), left=deck, right=shade_color(deck, 0.82))
    bamboo = lambda s: corrugated((194, 152, 86), 3.0, s)
    b = (0.34, 0.30, 1.40, 1.18)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(bamboo(1), [
        ("band", 14, 18, (242, 108, 68)),
        ("awn", wx * 0.50, 20, wx * 0.90, 6.5, {"colors": ((244, 110, 68), (252, 224, 92)), "stripes": 8}),
        ("door", wx * 0.22, 9, 14, {"color": (122, 82, 46)}),
    ])
    right = facade(bamboo(2), [
        ("band", 14, 18, (214, 92, 56)),
        *window_row([wy * 0.35, wy * 0.72], 12, 10, 8, warm=0.9),
    ])
    sp.box(*b, 3.5, 22, top=False, left=left, right=right)
    # Techo piramidal de paja de palma
    sp.pyramid(*b, 22, 18, clay_tile((202, 164, 84), 6.0, 4.0, 3), ov=0.10)
    # Coco gigante decorativo en la cumbrera
    sp.blob(0.87, 0.74, 42, 6.5, (124, 82, 48), 0.92, 4, shadow=False)
    _line3d(sp, (0.90, 0.74, 46), (0.98, 0.70, 54), (242, 76, 98), 2.0)
    # Barra frontal de bambu y taburetes
    sp.box(0.46, 1.24, 1.28, 1.38, 3.5, 11.5, top=(216, 174, 106), left=bamboo(3), right=shade_color((194, 152, 86), 0.8), ao=False)
    for sx in (0.56, 0.80, 1.04, 1.22):
        sp.cylinder(sx, 1.52, 3.5, 2.8, 6, (238, 118, 72), top_color=(250, 194, 84), shadow=False)
    # Palmera inclinada y antorcha tiki
    _palm(sp, 1.72, 1.48, 1.05, lean=-0.10)
    lamp(sp, 0.22, 1.66, 20, color=(136, 94, 52), glow=(255, 212, 112))
    return sp


# --------------------------------------------------------------------------------------
# 4 INDUSTRIAS RARAS ESPECIALES
# --------------------------------------------------------------------------------------
def altar_ancestral():
    """Indigena: piramide escalonada dorado-ocre con nucleo cristalino de jade esmeralda."""
    sp = Sprite(2, 2, 86)
    _lot(sp, (148, 152, 118), 51, 14.0)
    sp.path(0.18, 0.18, 1.82, 1.82, paving((178, 154, 110), 52, 12.0))
    gold_stone = lambda s: brick((204, 162, 88), (164, 126, 66), 14, 6, s)
    red_band = (176, 54, 48)
    gold_trim = (238, 196, 74)
    # 3 terrazas piramidales escalonadas
    tiers = [
        ((0.24, 0.24, 1.76, 1.76), 0, 12),
        ((0.44, 0.44, 1.56, 1.56), 12, 23),
        ((0.64, 0.64, 1.36, 1.36), 23, 33),
    ]
    for i, ((x0, y0, x1, y1), z0, z1) in enumerate(tiers):
        left = facade(gold_stone(i + 1), [("band", z1 - z0 - 2.5, z1 - z0, red_band if i % 2 == 0 else gold_trim)])
        right = facade(gold_stone(i + 4), [("band", z1 - z0 - 2.5, z1 - z0, shade_color(red_band if i % 2 == 0 else gold_trim, 0.85))])
        sp.box(x0, y0, x1, y1, z0, z1, top=flat_roof((218, 178, 102), i, parapet=True), left=left, right=right)
    # Escalinata ceremonial al frente (+y)
    for s_i in range(4):
        sz0, sz1 = s_i * 3.0, (s_i + 1) * 3.0
        sy1 = 1.86 - s_i * 0.04
        sp.box(0.84, 1.54, 1.16, sy1, sz0, sz1, top=(216, 176, 102), left=(194, 152, 84), right=(164, 126, 68), ao=False, shadow=False)
    # Pilares totem rojo y dorado flanqueando el altar superior
    for (px, py) in ((0.70, 1.24), (1.30, 0.70)):
        sp.box(px - 0.06, py - 0.06, px + 0.06, py + 0.06, 33, 52, top=gold_trim,
               left=facade(solid(red_band), [("band", 4, 7, gold_trim), ("band", 12, 15, (48, 206, 126))]),
               right=facade(solid(shade_color(red_band, 0.82)), [("band", 4, 7, shade_color(gold_trim, 0.85))]), ao=False, shadow=False)
    # Pedestal central y gran nucleo de jade esmeralda luminoso
    sp.box(0.86, 0.86, 1.14, 1.14, 33, 39, top=(232, 192, 76), left=(188, 146, 74), right=(154, 118, 58), ao=False, shadow=False)
    _glow_orb(sp, 1.00, 1.00, 50, 11.5, (118, 255, 186), (34, 214, 122), halo_mult=2.4)
    _crystal(sp, 1.00, 1.00, 39, 10.5, 22, (48, 224, 136), seed=9)
    # Braseros ceremoniales con llama e incienso
    for (bx, by) in ((0.36, 1.64), (1.64, 1.64)):
        sp.frustum(bx, by, 0, 5.5, 7.0, 9, (168, 134, 74), top_color=(72, 48, 36))
        _glow_orb(sp, bx, by, 10.5, 3.8, (255, 232, 130), (244, 124, 42), halo_mult=2.0)
        smoke(sp, bx, by, 14)
    bush(sp, 0.24, 0.34, 6.5, (58, 138, 68), seed=1)
    bush(sp, 1.74, 0.32, 6.5, (68, 148, 72), seed=2)
    return sp


def santuario_ambrosia():
    """Griego: templo circular tholos de marmol blanco, cupula dorada y caldero de ambrosia."""
    sp = Sprite(2, 2, 86)
    _lot(sp, (226, 220, 206), 53, 14.0)
    sp.path(0.22, 0.22, 1.78, 1.78, paving((238, 234, 224), 54, 10.0), border=((202, 182, 128), 1.6))
    # Estilobato circular de 2 peldanos de marmol blanco
    marble = (244, 242, 238)
    gold = (242, 194, 64)
    sp.cylinder(1.00, 1.00, 0, 44, 5, marble, top_color=(250, 248, 244), band=(0, 1.5, (212, 196, 152)))
    sp.cylinder(1.00, 1.00, 5, 39, 5, marble, top_color=(248, 246, 242))
    # Nucleo interior oscuro / santuario y caldero brillante de ambrosia
    sp.cylinder(1.00, 1.00, 10, 18, 24, (226, 218, 204), band=(18, 22, gold), top_color=(244, 238, 228), shadow=False)
    # Anillo de 8 columnas estriadas alrededor
    n_cols = 8
    rad_tile = 0.50
    col_pts = []
    for i in range(n_cols):
        ang = -math.pi * 0.75 + i * (2 * math.pi / n_cols)
        cx = 1.00 + math.cos(ang) * rad_tile
        cy = 1.00 + math.sin(ang) * rad_tile
        col_pts.append((cx + cy, cx, cy))
    col_pts.sort()
    for _, cx, cy in col_pts:
        sp.cylinder(cx, cy, 10, 3.8, 26, marble, top_color=gold, band=(23, 26, gold), shadow=False)
    # Entablamento circular y cupula dorada
    sp.cylinder(1.00, 1.00, 36, 38, 6, marble, band=(1.5, 4.5, gold), top_color=gold, shadow=False)
    sp.blob(1.00, 1.00, 44, 28, gold, 0.62, 6, variation=0.05, shadow=False, specular=0.45)
    sp.cone(1.00, 1.00, 58, 5, 11, (250, 214, 96), shadow=False)
    # Caldero / anfora dorada de ambrosia sobre la escalinata frontal
    sp.frustum(1.00, 1.56, 5, 6.5, 9.0, 11, gold, band=(4, 7, (216, 158, 42)), top_color=(255, 236, 120), shadow=True)
    _glow_orb(sp, 1.00, 1.56, 17, 6.5, (255, 248, 178), (248, 188, 48), halo_mult=2.2)
    smoke(sp, 1.00, 1.56, 21)
    # Cipreses o arbustos mediterraneos en las esquinas
    bush(sp, 0.24, 1.66, 6.5, (64, 134, 76), seed=10)
    bush(sp, 1.74, 0.26, 6.5, (64, 134, 76), seed=11)
    return sp


def cripta_almas():
    """Fantasma: cripta gotica de pizarra oscura con anillos de energia y vortice espectral."""
    sp = Sprite(2, 2, 96)
    _lot(sp, (64, 68, 82), 55, 14.0)
    sp.path(0.24, 0.24, 1.76, 1.76, paving((78, 82, 98), 56, 12.0), border=((52, 168, 164), 1.4))
    slate = lambda s: brick((76, 80, 96), (52, 56, 70), 11, 5.5, s)
    brass = (176, 142, 78)
    cyan = (72, 244, 232)
    # Base gotica con nichos arqueados iluminados en turquesa espectral
    b = (0.34, 0.34, 1.66, 1.66)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(slate(1), [
        ("band", 0, 5, (52, 54, 68)),
        ("band", 24, 27, brass),
        ("door", wx * 0.50, 13, 18, {"color": (38, 42, 56), "frame": brass}),
        *window_row([wx * 0.20, wx * 0.80], 14, 8.5, 13, frame=(102, 108, 126), glass=((96, 242, 232), (38, 136, 144))),
    ])
    right = facade(slate(2), [
        ("band", 0, 5, (44, 46, 58)),
        ("band", 24, 27, shade_color(brass, 0.82)),
        *window_row([wy * 0.25, wy * 0.50, wy * 0.75], 14, 8.5, 13, frame=(92, 98, 114), glass=((96, 242, 232), (38, 136, 144))),
    ])
    sp.box(*b, 0, 28, top=flat_roof((64, 68, 82), 3, parapet=True), left=left, right=right)
    # Contrafuertes de esquina
    for (cx, cy) in ((0.34, 1.66), (1.66, 1.66), (1.66, 0.34)):
        sp.box(cx - 0.08, cy - 0.08, cx + 0.08, cy + 0.08, 0, 34, top=brass, left=(64, 68, 84), right=(52, 56, 70), ao=False, shadow=False)
    # Torre gotica central
    sp.box(0.62, 0.62, 1.38, 1.38, 28, 48, top=flat_roof((58, 62, 76), 4),
           left=facade(slate(3), [("win", 0.38 * EDGE, 10, 9, 13, {"frame": brass, "glass": ((110, 248, 238), (44, 148, 156))})]),
           right=facade(slate(4), [("win", 0.38 * EDGE, 10, 9, 13, {"frame": brass, "glass": ((110, 248, 238), (44, 148, 156))})]),
           ao=False, shadow=False)
    # Aguja piramidal y anillos condensadores de laton/hierro
    sp.pyramid(0.62, 0.62, 1.38, 1.38, 48, 18, shingle((52, 56, 72), 6, 4, 5), ov=0.04)
    sp.cylinder(1.00, 1.00, 56, 14, 3, brass, top_color=(210, 174, 98), shadow=False)
    sp.cylinder(1.00, 1.00, 62, 10, 2.5, (92, 98, 114), top_color=brass, shadow=False)
    # Orbe vortice de alma espectral flotando en la cima
    _glow_orb(sp, 1.00, 1.00, 77, 13.5, (188, 255, 248), cyan, halo_mult=2.5)
    sp.blob(1.00, 1.00, 77, 7.5, cyan, 1.0, 7, shadow=False, specular=0.55)
    # Faroles espectrales en el patio
    lamp(sp, 0.24, 1.74, 18, color=(54, 58, 70), glow=cyan)
    lamp(sp, 1.74, 1.74, 18, color=(54, 58, 70), glow=cyan)
    return sp


def reactor_cuantico():
    """Cyberpunk: fabrica de microchips cuanticos de basalto oscuro, titanio y plasma cian."""
    sp = Sprite(2, 2, 86)
    _lot(sp, (48, 54, 66), 57, 14.0)
    sp.path(0.20, 0.20, 1.80, 1.80, paving((58, 66, 80), 58, 10.0), border=((44, 224, 248), 1.5))
    basalt = lambda s: concrete((62, 68, 84), s, 10)
    titan = (128, 140, 158)
    cyan = (46, 236, 255)
    amber = (255, 176, 44)
    # Zocalo tecnologico con aletas de refrigeracion laterales
    sp.box(0.26, 0.26, 1.74, 1.74, 0, 10, top=flat_roof((76, 84, 102), 1, parapet=False),
           left=facade(basalt(1), [("band", 3, 5, cyan), ("band", 7, 9, (46, 52, 66))]),
           right=facade(basalt(2), [("band", 3, 5, shade_color(cyan, 0.8)), ("band", 7, 9, (38, 44, 56))]))
    # Modulos laterales de titanio con aletas verticales
    for (x0, y0, x1, y1, h) in ((0.30, 0.30, 0.80, 1.48, 30), (1.18, 0.30, 1.66, 0.88, 34)):
        sp.box(x0, y0, x1, y1, 10, h, top=flat_roof((96, 106, 124), 2, parapet=True),
               left=facade(solid(titan, 0.03), [("band", 2, 4.5, cyan), ("door", (x1 - x0) * EDGE * 0.45, 10, 14, {"color": (46, 54, 68), "frame": cyan})]),
               right=facade(solid(shade_color(titan, 0.85), 0.03), [("band", 2, 4.5, shade_color(cyan, 0.8))]))
    # Aletas de refrigeracion metalicas en la fachada frontal
    for fx in (0.38, 0.48, 0.58, 0.68):
        sp.box(fx - 0.02, 1.46, fx + 0.02, 1.56, 12, 28, top=titan, left=titan, right=shade_color(titan, 0.75), ao=False, shadow=False)
    # Camara central hexagonal/cilindrica del reactor con anillos de plasma cian
    cx, cy = 1.18, 1.24
    sp.cylinder(cx, cy, 10, 22, 10, (54, 60, 74), band=(4, 7, cyan), top_color=(84, 92, 110))
    _glow_orb(sp, cx, cy, 34, 14.0, (186, 252, 255), cyan, halo_mult=2.2)
    sp.cylinder(cx, cy, 22, 13, 3.5, (146, 158, 176), top_color=cyan, shadow=False)
    sp.blob(cx, cy, 32, 7.5, (140, 248, 255), 0.9, 5, shadow=False, specular=0.6)
    sp.cylinder(cx, cy, 30, 15, 3.0, cyan, top_color=(186, 252, 255), shadow=False)
    sp.cylinder(cx, cy, 38, 13, 3.5, (146, 158, 176), top_color=cyan, shadow=False)
    sp.cylinder(cx, cy, 46, 17, 4.0, (66, 74, 90), band=(1, 2.5, amber), top_color=(122, 134, 152), shadow=False)
    _glow_orb(sp, cx, cy, 55, 6.5, (200, 255, 255), cyan, halo_mult=2.0)
    # Balizas ambar de estado en las esquinas
    for (bx, by, bz) in ((0.34, 1.44, 31), (1.62, 0.34, 35), (1.64, 1.64, 11)):
        _glow_orb(sp, bx, by, bz + 2, 3.2, (255, 236, 156), amber, halo_mult=2.1)
    return sp


ALL_BIOME_PROD_BUILDINGS = [
    extractor_hielo,
    taller_esqui,
    chocolateria_nieve,
    mina_montana,
    forja_alpina,
    queseria_sierra,
    cantera_arenisca,
    alfareria_canon,
    destileria_agave,
    salina_costa,
    astillero_playa,
    chiringuito_playa,
    altar_ancestral,
    santuario_ambrosia,
    cripta_almas,
    reactor_cuantico,
]


def all_biome_prod_buildings() -> dict:
    """Devuelve {building_id: builder_fn} para los 16 edificios tematicos de bioma."""
    return {fn.__name__: fn for fn in ALL_BIOME_PROD_BUILDINGS}
