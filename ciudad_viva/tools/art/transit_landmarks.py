"""Edificios emblematicos de transporte: Estacion Central de Tren, Apeaderos (2x3 y 3x2), Puerto y Aeropuerto."""
import math
import numpy as np
from PIL import Image, ImageDraw
from engine import Sprite, K, EDGE, shade_color, to_img
from textures import solid, brick, concrete, corrugated, standing_seam, shingle, flat_roof, paving, grass_top, facade, window_row
from props import tree, bush, lamp, bench, crate, car


# ---------------------------------------------------------------------------
# Helpers compartidos (vias, trenes estacionados, bovedas, agua, barcos, aviones)
# ---------------------------------------------------------------------------
def _lot(sp, color=(184, 180, 172), seed=0, tile=12.0):
    sp.lot(paving(color, seed, tile), border=(shade_color(color, 0.78), 1.4))


def _rail_tex(length_tiles, seed=0):
    """Textura procedural de balasto + traviesas + rieles paralelos a lo largo de U."""
    def fn(w, h):
        a = np.ones((h, w, 4), np.float32)
        rng = np.random.default_rng(seed + 7)
        n = rng.normal(0.0, 0.055, (h, w)).astype(np.float32)
        bed = np.array((124, 116, 106), np.float32) / 255.0
        a[..., :3] = np.clip(bed[None, None, :] * (1.0 + n[..., None]), 0, 1)
        # Talud oscuro arriba/abajo
        b = max(2, int(h * 0.14))
        a[:b, :, :3] *= 0.78
        a[-b:, :, :3] *= 0.78
        # Traviesas de roble perpendiculares
        step = max(6, int(w / max(4.0, length_tiles * 8.0)))
        sw = max(2, int(step * 0.36))
        y0, y1 = int(h * 0.17), int(h * 0.83)
        slp = np.array((76, 56, 44), np.float32) / 255.0
        for x in range(0, w, step):
            a[y0:y1, x:min(w, x + sw), :3] = slp
        # Rieles de acero con brillo superior
        for ry in (int(h * 0.31), int(h * 0.69)):
            rw = max(2, int(h * 0.065))
            a[max(0, ry - rw):min(h, ry + rw), :, :3] = np.array((96, 104, 116), np.float32) / 255.0
            a[max(0, ry - max(1, rw // 2)):min(h, ry + max(1, rw // 2)), :, :3] = np.array((222, 230, 240), np.float32) / 255.0
        return to_img(a)
    return fn


def _draw_track_strip(sp, x0, y0, x1, y1, axis="x", seed=0):
    """Pinta una franja de via ferrea sobre el suelo (sp.ground)."""
    if axis == "x":
        A = sp.P(x0, y0)
        U = sp.P(x1, y0) - A
        V = sp.P(x0, y1) - A
        tex = sp._tex(_rail_tex(x1 - x0, seed), (x1 - x0) * EDGE, (y1 - y0) * EDGE)
    else:
        A = sp.P(x0, y0)
        U = sp.P(x0, y1) - A
        V = sp.P(x1, y0) - A
        tex = sp._tex(_rail_tex(y1 - y0, seed), (y1 - y0) * EDGE, (x1 - x0) * EDGE)
    sp.quad(A, U, V, tex, (1, 1, 1), 0.0, grad=0.0, target=sp.ground)


def _draw_parked_train(sp, x0, y0, length_tiles=2.5, axis="x", loco_front=True):
    """Dibuja un tren de pasajeros estacionado (locomotora + vagones) sobre la via."""
    navy = (28, 52, 98)
    crimson = (196, 44, 52)
    silver = (214, 222, 232)
    roof = (198, 206, 218)
    bogie = (38, 40, 48)
    n_cars = max(2, int(round(length_tiles / 0.72)))
    gap = 0.04
    car_len = (length_tiles - gap * (n_cars - 1)) / n_cars
    half_w = 0.085

    for idx in range(n_cars):
        is_loco = (idx == n_cars - 1) if loco_front else (idx == 0)
        t0 = idx * (car_len + gap)
        t1 = t0 + car_len
        if axis == "x":
            cx0, cy0, cx1, cy1 = x0 + t0, y0 - half_w, x0 + t1, y0 + half_w
        else:
            cx0, cy0, cx1, cy1 = x0 - half_w, y0 + t0, x0 + half_w, y0 + t1
        sp.box(cx0 + 0.02, cy0 + 0.015, cx1 - 0.02, cy1 - 0.015, 0.0, 2.0,
               top=bogie, left=bogie, right=shade_color(bogie, 0.8), ao=False)
        sp.box(cx0, cy0, cx1, cy1, 1.8, 5.2,
               top=navy, left=navy, right=shade_color(navy, 0.8), ao=False, shadow=False)
        if is_loco:
            sp.box(cx0, cy0, cx1, cy1, 5.2, 11.4,
                   top=roof, left=crimson, right=shade_color(crimson, 0.8), ao=False, shadow=False)
            sp.box(cx0 + 0.03, cy0 + 0.02, cx1 - 0.03, cy1 - 0.02, 11.4, 13.6,
                   top=roof, left=(150, 158, 170), right=(120, 128, 140), ao=False, shadow=False)
            # Faro delantero o piloto
            if axis == "x":
                hx = cx1 if loco_front else cx0
                sp.box(hx - 0.015, cy0 + 0.025, hx + 0.015, cy1 - 0.025, 3.2, 5.0,
                       top=(255, 240, 148), left=(255, 240, 148), right=(230, 210, 120), ao=False, shadow=False)
            else:
                hy = cy1 if loco_front else cy0
                sp.box(cx0 + 0.025, hy - 0.015, cx1 - 0.025, hy + 0.015, 3.2, 5.0,
                       top=(255, 240, 148), left=(255, 240, 148), right=(230, 210, 120), ao=False, shadow=False)
        else:
            wx, wy = (cx1 - cx0) * EDGE, (cy1 - cy0) * EDGE
            w_opts = {"glass": ((246, 224, 148), (186, 152, 86)), "frame": (232, 238, 246), "mullion": False, "sill": False}
            il = [("win", wx * f, 3.0, wx * 0.14, 3.2, w_opts) for f in (0.18, 0.39, 0.61, 0.82)] if axis == "x" else []
            ir = [("win", wy * f, 3.0, wy * 0.14, 3.2, w_opts) for f in (0.18, 0.39, 0.61, 0.82)] if axis == "y" else []
            sp.box(cx0, cy0, cx1, cy1, 5.2, 11.2,
                   top=roof,
                   left=facade(solid(silver, 0.02, 1 + idx), [("band", 0, 1.1, crimson)] + il),
                   right=facade(solid(shade_color(silver, 0.82), 0.02, 2 + idx), [("band", 0, 1.1, shade_color(crimson, 0.82))] + ir),
                   ao=False, shadow=False)
            sp.box(cx0 + 0.04, cy0 + 0.02, cx1 - 0.04, cy1 - 0.02, 11.2, 12.6,
                   top=roof, left=roof, right=shade_color(roof, 0.85), ao=False, shadow=False)


def _draw_vault_canopy(sp, x0, x1, y0, y1, z_eave, z_peak, ribs=7, segs=6):
    """Dibuja una boveda acristalada con cerchas de hierro sobre los andenes."""
    ym = (y0 + y1) * 0.5
    ry = (y1 - y0) * 0.5
    rise = z_peak - z_eave

    # Capa semitransparente de vidrio abovedado
    glass_layer = Image.new("RGBA", (sp.W, sp.H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glass_layer)
    for i in range(segs):
        t0 = i / float(segs)
        t1 = (i + 1) / float(segs)
        a0 = math.pi * (1.0 - t0)
        a1 = math.pi * (1.0 - t1)
        ya, za = ym + math.cos(a0) * ry, z_eave + math.sin(a0) * rise
        yb, zb = ym + math.cos(a1) * ry, z_eave + math.sin(a1) * rise
        pts = [tuple(sp.P(x0, ya, za)), tuple(sp.P(x1, ya, za)), tuple(sp.P(x1, yb, zb)), tuple(sp.P(x0, yb, zb))]
        # Tono azul cielo traslucido con brillo en la cumbrera
        bright = 0.85 + 0.25 * math.sin((t0 + t1) * 0.5 * math.pi)
        col = (int(154 * bright), int(206 * bright), min(255, int(236 * bright)), 112)
        gd.polygon(pts, fill=col)
    # Tímpano acristalado en el extremo +x
    tymp_pts = []
    for i in range(segs + 1):
        a = math.pi * (1.0 - i / float(segs))
        tymp_pts.append(tuple(sp.P(x1, ym + math.cos(a) * ry, z_eave + math.sin(a) * rise)))
    gd.polygon(tymp_pts, fill=(140, 194, 224, 96))
    sp.img = Image.alpha_composite(sp.img, glass_layer)

    # Cerchas de hierro y largueros longitudinales
    d = ImageDraw.Draw(sp.img)
    iron = (48, 54, 66, 255)
    iron_hi = (98, 108, 124, 255)
    for i in range(segs + 1):
        a = math.pi * (1.0 - i / float(segs))
        yy = ym + math.cos(a) * ry
        zz = z_eave + math.sin(a) * rise
        w = max(2, int((1.5 if i in (0, segs // 2, segs) else 0.9) * K))
        d.line([tuple(sp.P(x0, yy, zz)), tuple(sp.P(x1, yy, zz))], fill=iron_hi if i == segs // 2 else iron, width=w)
    for r in range(ribs):
        rx = x0 + (x1 - x0) * (r / float(max(1, ribs - 1)))
        pts = []
        for i in range(segs + 1):
            a = math.pi * (1.0 - i / float(segs))
            pts.append(tuple(sp.P(rx, ym + math.cos(a) * ry, z_eave + math.sin(a) * rise)))
        d.line(pts, fill=iron, width=max(2, int(1.6 * K)))


def _draw_signal_gantry(sp, x, y0, y1, z=19.0):
    """Portico de senalizacion ferroviaria con luces verde/ambar."""
    iron = (62, 68, 78)
    for yy in (y0, y1):
        sp.box(x - 0.04, yy - 0.04, x + 0.04, yy + 0.04, 0, z, top=iron, left=iron, right=shade_color(iron, 0.78), ao=False)
    sp.box(x - 0.03, y0, x + 0.03, y1, z - 2.2, z, top=(86, 92, 104), left=iron, right=shade_color(iron, 0.8), ao=False, shadow=False)
    d = ImageDraw.Draw(sp.img)
    for sy, col in ((y0 + (y1 - y0) * 0.25, (64, 232, 118)), (y0 + (y1 - y0) * 0.55, (255, 198, 64)), (y0 + (y1 - y0) * 0.82, (64, 232, 118))):
        c = sp.P(x + 0.03, sy, z - 1.0)
        r = 1.8 * K
        d.ellipse([c[0] - r * 1.6, c[1] - r * 1.6, c[0] + r * 1.6, c[1] + r * 1.6], fill=col + (55,))
        d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=col + (255,))


def _draw_clock_face(img, w, h, cx_frac=0.5, cy_frac=0.5, r_px=7.5):
    """Esfera de reloj clasico para la torre de la estacion."""
    d = ImageDraw.Draw(img)
    cx, cy = int(w * cx_frac), int(h * cy_frac)
    r = int(r_px * K)
    d.ellipse([cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2], fill=(184, 152, 76, 255))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(250, 246, 232, 255), outline=(56, 52, 48, 255), width=max(2, int(0.8 * K)))
    d.line([(cx, cy), (cx, cy - int(r * 0.65))], fill=(36, 36, 42, 255), width=max(2, int(0.9 * K)))
    d.line([(cx, cy), (cx + int(r * 0.52), cy + int(r * 0.15))], fill=(36, 36, 42, 255), width=max(2, int(0.8 * K)))


# ---------------------------------------------------------------------------
# 1. Estacion Central de Tren (6x4)
# ---------------------------------------------------------------------------
def estacion_central_tren():
    """Gran estacion terminal 6x4: edificio monumental con torre del reloj + bovedas acristaladas sobre 3 vias."""
    sp = Sprite(6, 4, 88, padx=44, pad_bottom=36, top_extra=32)
    _lot(sp, (196, 190, 180), 61, 14)

    # Pavimento de andenes y plaza civica sobre el suelo
    sp.path(0.10, 0.10, 5.90, 1.50, paving((214, 208, 196), 62, 10))
    sp.path(0.08, 3.62, 5.92, 3.94, paving((210, 204, 194), 63, 10))

    # Tres vias paralelas a lo largo del eje X (y = 1.88, 2.58, 3.28)
    for idx, ty in enumerate((1.88, 2.58, 3.28)):
        _draw_track_strip(sp, 0.0, ty - 0.16, 6.0, ty + 0.16, axis="x", seed=70 + idx)

    # Andenes elevados de hormigon con borde de seguridad amarillo
    plat_col = solid((188, 184, 176), 0.04, 12)
    for (py0, py1) in ((1.48, 1.70), (2.14, 2.38), (2.84, 3.08), (3.50, 3.70)):
        sp.box(0.28, py0, 5.72, py1, 0.0, 4.2, top=paving((196, 192, 184), 65, 8),
               left=plat_col, right=solid((164, 160, 152), 0.04, 13), ao=False)
        sp.box(0.28, py1 - 0.03, 5.72, py1, 4.2, 4.5, top=(236, 196, 64), left=(214, 176, 54), right=(184, 150, 46), ao=False, shadow=False)

    # 1) Gran edificio terminal monumental (y = 0.28..1.38, x = 0.45..4.75)
    stone_l = lambda s: concrete((234, 224, 206), s, 14)
    stone_r = lambda s: concrete((208, 198, 180), s, 14)
    bx0, by0, bx1, by1 = 0.45, 0.28, 4.75, 1.38
    wx, wy = (bx1 - bx0) * EDGE, (by1 - by0) * EDGE
    left_m = facade(stone_l(1), [
        ("band", 0, 5, (186, 176, 160)),
        ("band", 20, 23, (244, 238, 224)),
        ("band", 36, 40, (246, 240, 226)),
        ("door", wx * 0.50, 28, 26, {"glass": True, "frame": (244, 238, 224)}),
        ("door", wx * 0.34, 16, 22, {"glass": True, "frame": (244, 238, 224)}),
        ("door", wx * 0.66, 16, 22, {"glass": True, "frame": (244, 238, 224)}),
        *window_row([wx * f for f in (0.10, 0.18, 0.26, 0.74, 0.82, 0.90)], 14, 10, 14, arch=True,
                    glass=((148, 198, 228), (94, 148, 192)), warm=0.25),
        *window_row([wx * f for f in (0.10, 0.18, 0.26, 0.36, 0.50, 0.64, 0.74, 0.82, 0.90)], 30, 10, 11,
                    glass=((148, 198, 228), (94, 148, 192)), warm=0.35),
    ])
    right_m = facade(stone_r(2), [
        ("band", 0, 5, (166, 156, 142)),
        ("band", 20, 23, (224, 218, 206)),
        ("band", 36, 40, (226, 220, 208)),
        ("door", wy * 0.50, 18, 22, {"glass": True, "frame": (226, 220, 208)}),
        *window_row([wy * 0.24, wy * 0.76], 29, 10, 11, glass=((136, 184, 216), (82, 134, 178)), warm=0.25),
    ])
    sp.box(bx0, by0, bx1, by1, 0.0, 40.0,
           top=flat_roof((136, 146, 156), 6), left=left_m, right=right_m)
    # Fronton clasico central sobre el portico + cubierta abuhardillada de pizarra
    sp.gable(1.85, 0.30, 3.35, 1.44, 40.0, 12.0,
             solid((96, 112, 132), 0.03, 5), solid((232, 224, 208), 0.03, 6), ridge="y", ov=0.03)
    # Marquesina de entrada en la fachada sur/este
    sp.box(1.90, 1.38, 3.30, 1.56, 20.0, 23.0, top=(86, 102, 122), left=(64, 78, 96), right=(52, 64, 80), ao=False, shadow=False)

    # Torre del reloj monumental (z hasta 76) en esquina derecha del vestibulo (x=4.20..4.82, y=0.36..0.98)
    tx0, ty0, tx1, ty1 = 4.20, 0.36, 4.82, 0.98
    clock_l = facade(stone_l(3), [
        ("band", 0, 4, (244, 238, 224)),
        ("band", 24, 28, (244, 238, 224)),
        ("fn", lambda im, w, h: _draw_clock_face(im, w, h, 0.5, 0.45, 7.2)),
    ])
    clock_r = facade(stone_r(4), [
        ("band", 0, 4, (224, 218, 206)),
        ("band", 24, 28, (224, 218, 206)),
        ("fn", lambda im, w, h: _draw_clock_face(im, w, h, 0.5, 0.45, 7.2)),
    ])
    sp.box(tx0, ty0, tx1, ty1, 40.0, 68.0, top=solid((176, 172, 166)), left=clock_l, right=clock_r, ao=False, shadow=False)
    sp.pyramid(tx0 - 0.02, ty0 - 0.02, tx1 + 0.02, ty1 + 0.02, 68.0, 11.0, solid((74, 126, 122), 0.04, 8))
    sp.cylinder(4.51, 0.67, 79.0, 1.2, 6.0, (222, 186, 84), shadow=False)

    # 2) Plaza civica y darsena de taxis al este del vestibulo (x=4.85..5.90, y=0.18..1.42)
    sp.cylinder(5.42, 0.64, 0.0, 14.0, 3.5, (214, 208, 196), top_color=(84, 178, 214), shadow=True)
    sp.cylinder(5.42, 0.64, 3.5, 3.5, 7.5, (228, 222, 208), shadow=False)
    car(sp, 5.38, 1.22, "x", (236, 192, 46), length=0.42, width=0.18)
    tree(sp, 5.72, 0.34, 0.85, 61)
    lamp(sp, 4.98, 1.38, 22)

    # 3) Trenes esperando en las vias, faroles ambar y porticos de senalizacion
    # Dibujamos en orden de profundidad (y creciente)
    _draw_signal_gantry(sp, 0.32, 1.62, 3.56, z=21.0)
    for lx in (1.10, 2.30, 3.50, 4.70):
        lamp(sp, lx, 1.58, 13, glow=(255, 204, 108))
    _draw_parked_train(sp, 1.05, 1.88, length_tiles=2.95, axis="x", loco_front=True)

    for lx in (1.05, 2.55, 4.05, 5.20):
        lamp(sp, lx, 2.26, 13, glow=(255, 204, 108))
        bench(sp, lx + 0.32, 2.26, "x")

    for lx in (1.05, 2.55, 4.05, 5.20):
        lamp(sp, lx, 2.96, 13, glow=(255, 204, 108))
    _draw_parked_train(sp, 2.10, 3.28, length_tiles=3.15, axis="x", loco_front=False)

    # 4) Dos bovedas paralelas de vidrio y hierro cubriendo las 3 vias (z_eave=16, z_peak=25)
    for (vy0, vy1) in ((1.54, 2.52), (2.60, 3.58)):
        for rx in (0.72, 1.48, 2.24, 3.00, 3.76, 4.52, 5.28):
            sp.box(rx - 0.03, vy0, rx + 0.03, vy0 + 0.05, 4.2, 16.0, top=(60, 68, 80), left=(50, 56, 66), right=(40, 46, 56), ao=False, shadow=False)
            sp.box(rx - 0.03, vy1 - 0.05, rx + 0.03, vy1, 4.2, 16.0, top=(60, 68, 80), left=(50, 56, 66), right=(40, 46, 56), ao=False, shadow=False)
        _draw_vault_canopy(sp, 0.72, 5.28, vy0, vy1, z_eave=16.0, z_peak=25.0, ribs=7, segs=6)

    _draw_signal_gantry(sp, 5.66, 1.62, 3.56, z=21.0)

    # Paseo frontal sur con marquesina de taxis y jardineras (y = 3.66..3.94)
    sp.box(2.25, 3.60, 3.75, 3.82, 12.0, 14.2, top=(92, 114, 142), left=(72, 90, 116), right=(56, 72, 94), ao=False, shadow=False)
    car(sp, 1.42, 3.82, "x", (236, 192, 46), length=0.40, width=0.17)
    car(sp, 4.55, 3.82, "x", (236, 192, 46), length=0.40, width=0.17)
    tree(sp, 0.42, 3.82, 0.75, 62)
    tree(sp, 5.58, 3.82, 0.75, 63)
    lamp(sp, 2.10, 3.84, 18)
    lamp(sp, 3.90, 3.84, 18)
    return sp


# ---------------------------------------------------------------------------
# 2. Apeadero / Estacion Local 2x3 (via en eje Y)
# ---------------------------------------------------------------------------
def estacion_tren_2x3():
    """Estacion de tren local 2x3 con pabellon de ladrillo, marquesina curva y via a lo largo de Y."""
    sp = Sprite(2, 3, 52, padx=26, pad_bottom=22, top_extra=20)
    _lot(sp, (186, 182, 174), 71, 10)
    _draw_track_strip(sp, 1.30, 0.0, 1.78, 3.0, axis="y", seed=74)

    # Anden de hormigon/madera a lo largo de las 3 casillas (x = 0.82..1.26)
    sp.box(0.82, 0.10, 1.26, 2.90, 0.0, 4.0,
           top=paving((198, 192, 180), 72, 8),
           left=solid((176, 170, 160), 0.04, 1),
           right=solid((150, 144, 136), 0.04, 2), ao=False)
    sp.box(1.22, 0.10, 1.26, 2.90, 4.0, 4.3, top=(236, 196, 64), left=(214, 176, 54), right=(184, 150, 46), ao=False, shadow=False)

    # Pabellon de taquilla de ladrillo (x = 0.16..0.84, y = 0.55..2.05)
    b = (0.16, 0.55, 0.84, 2.05)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    wall_l = lambda s: brick((178, 92, 68), (228, 220, 206), 11, 5.5, s)
    wall_r = lambda s: brick((154, 78, 58), (212, 204, 192), 11, 5.5, s)
    left = facade(wall_l(1), [
        ("band", 0, 4, (140, 136, 128)),
        ("band", 20, 23, (234, 228, 216)),
        ("door", wx * 0.50, 12, 16, {"color": (86, 58, 42), "frame": (234, 228, 216)}),
        ("win", wx * 0.22, 13, 8, 10, {"arch": True, "warm": 0.3}),
        ("win", wx * 0.78, 13, 8, 10, {"arch": True, "warm": 0.3}),
    ])
    right = facade(wall_r(2), [
        ("band", 0, 4, (124, 120, 114)),
        ("band", 20, 23, (216, 210, 198)),
        ("door", wy * 0.50, 13, 16, {"glass": True, "frame": (224, 218, 208)}),
        *window_row([wy * 0.22, wy * 0.78], 13, 9, 10, arch=True, warm=0.35),
    ])
    sp.box(*b, 0.0, 23.0, top=flat_roof((148, 152, 160), 2), left=left, right=right)
    sp.gable(b[0], b[1], b[2], b[3], 23.0, 11.0,
             shingle((68, 84, 104), 7, 4.5, 4), solid((178, 92, 68), 0.04, 5), ridge="y", ov=0.05)

    # Bancos, faroles y pilares de la marquesina en el anden
    for py in (0.45, 1.30, 2.15, 2.65):
        sp.cylinder(1.06, py, 4.0, 1.1, 11.5, (52, 58, 68), shadow=False)
    bench(sp, 0.98, 0.85, "y")
    bench(sp, 0.98, 2.38, "y")
    lamp(sp, 1.06, 0.26, 17, glow=(255, 214, 124))
    lamp(sp, 1.06, 2.78, 17, glow=(255, 214, 124))

    # Marquesina metalica curva a lo largo de Y (x = 0.82..1.32, y = 0.25..2.75)
    sp.box(0.82, 0.25, 1.32, 2.75, 15.0, 17.5,
           top=standing_seam((74, 114, 156), 8, 3),
           left=solid((58, 90, 126), 0.03),
           right=solid((46, 72, 104), 0.03), ao=False)
    sp.box(0.84, 0.27, 1.12, 2.73, 17.5, 19.2,
           top=standing_seam((92, 134, 178), 8, 4),
           left=solid((68, 102, 140), 0.03),
           right=solid((54, 82, 116), 0.03), ao=False, shadow=False)

    bush(sp, 0.30, 0.28, 6.0, (74, 154, 76), 1)
    bush(sp, 0.36, 2.58, 6.5, (82, 162, 80), 2)
    return sp


# ---------------------------------------------------------------------------
# 3. Apeadero / Estacion Local 3x2 (via en eje X)
# ---------------------------------------------------------------------------
def estacion_tren_3x2():
    """Estacion de tren local 3x2 con pabellon de ladrillo, marquesina longitudinal y via a lo largo de X."""
    sp = Sprite(3, 2, 52, padx=26, pad_bottom=22, top_extra=20)
    _lot(sp, (186, 182, 174), 75, 10)
    _draw_track_strip(sp, 0.0, 1.30, 3.0, 1.78, axis="x", seed=78)

    # Anden a lo largo de X (y = 0.82..1.26)
    sp.box(0.10, 0.82, 2.90, 1.26, 0.0, 4.0,
           top=paving((198, 192, 180), 76, 8),
           left=solid((176, 170, 160), 0.04, 1),
           right=solid((150, 144, 136), 0.04, 2), ao=False)
    sp.box(0.10, 1.22, 2.90, 1.26, 4.0, 4.3, top=(236, 196, 64), left=(214, 176, 54), right=(184, 150, 46), ao=False, shadow=False)

    # Pabellon de ladrillo (x = 0.55..2.05, y = 0.16..0.84)
    b = (0.55, 0.16, 2.05, 0.84)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    wall_l = lambda s: brick((178, 92, 68), (228, 220, 206), 11, 5.5, s)
    wall_r = lambda s: brick((154, 78, 58), (212, 204, 192), 11, 5.5, s)
    left = facade(wall_l(1), [
        ("band", 0, 4, (140, 136, 128)),
        ("band", 20, 23, (234, 228, 216)),
        ("door", wx * 0.50, 13, 16, {"glass": True, "frame": (234, 228, 216)}),
        *window_row([wx * 0.22, wx * 0.78], 13, 9, 10, arch=True, warm=0.35),
    ])
    right = facade(wall_r(2), [
        ("band", 0, 4, (124, 120, 114)),
        ("band", 20, 23, (216, 210, 198)),
        ("door", wy * 0.50, 12, 16, {"color": (86, 58, 42), "frame": (224, 218, 208)}),
        ("win", wy * 0.22, 13, 8, 10, {"arch": True, "warm": 0.3}),
        ("win", wy * 0.78, 13, 8, 10, {"arch": True, "warm": 0.3}),
    ])
    sp.box(*b, 0.0, 23.0, top=flat_roof((148, 152, 160), 2), left=left, right=right)
    sp.gable(b[0], b[1], b[2], b[3], 23.0, 11.0,
             shingle((68, 84, 104), 7, 4.5, 4), solid((154, 78, 58), 0.04, 5), ridge="x", ov=0.05)

    for px in (0.45, 1.30, 2.15, 2.65):
        sp.cylinder(px, 1.06, 4.0, 1.1, 11.5, (52, 58, 68), shadow=False)
    bench(sp, 0.85, 0.98, "x")
    bench(sp, 2.38, 0.98, "x")
    lamp(sp, 0.26, 1.06, 17, glow=(255, 214, 124))
    lamp(sp, 2.78, 1.06, 17, glow=(255, 214, 124))

    # Marquesina metalica a lo largo de X
    sp.box(0.25, 0.82, 2.75, 1.32, 15.0, 17.5,
           top=standing_seam((74, 114, 156), 8, 3),
           left=solid((58, 90, 126), 0.03),
           right=solid((46, 72, 104), 0.03), ao=False)
    sp.box(0.27, 0.84, 2.73, 1.12, 17.5, 19.2,
           top=standing_seam((92, 134, 178), 8, 4),
           left=solid((68, 102, 140), 0.03),
           right=solid((54, 82, 116), 0.03), ao=False, shadow=False)

    bush(sp, 0.28, 0.34, 6.0, (74, 154, 76), 1)
    bush(sp, 2.58, 0.36, 6.5, (82, 162, 80), 2)
    return sp


# ---------------------------------------------------------------------------
# 4. Puerto Costero (4x6 con muelles sobre el mar y buque atracado)
# ---------------------------------------------------------------------------
def _ocean_tex(w, h):
    """Textura de mar turquesa con oleaje suave y degradado transparente en el borde exterior."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = xx / max(1, w - 1)   # 0 = muelle (x=4.0), 1 = mar abierto (x=5.75)
    v = yy / max(1, h - 1)
    wave = 0.5 + 0.5 * np.sin(u * 26.0 + np.sin(v * 18.0) * 1.4)
    base = np.array((44, 148, 194), np.float32) / 255.0
    crest = np.array((110, 210, 232), np.float32) / 255.0
    col = base[None, None, :] * (1.0 - 0.22 * wave[..., None]) + crest[None, None, :] * (0.22 * wave[..., None])
    # Espuma costera junto al muro del muelle (u cerca de 0)
    foam = np.exp(-u * 18.0) * (0.65 + 0.35 * np.sin(v * 42.0))
    col = col * (1.0 - foam[..., None]) + np.array((238, 248, 252), np.float32) / 255.0 * foam[..., None]
    # Fundido suave hacia el agua del mapa en los bordes exteriores
    alpha_x = np.clip((1.0 - u) * 3.2, 0.0, 1.0)
    alpha_y = np.clip(np.minimum(v, 1.0 - v) * 8.0, 0.0, 1.0)
    alpha = np.clip(alpha_x * alpha_y * 0.92, 0.0, 1.0)
    out = np.concatenate([np.clip(col, 0, 1), alpha[..., None]], axis=2)
    return to_img(out)


def _draw_container(sp, x0, y0, x1, y1, z0, z1, col, shadow=False):
    sp.box(x0, y0, x1, y1, z0, z1,
           top=corrugated(shade_color(col, 1.12), 3.0, 1),
           left=corrugated(col, 3.0, 2),
           right=corrugated(shade_color(col, 0.78), 3.0, 3),
           ao=(z0 <= 0.01), shadow=shadow)


def _draw_pier(sp, x0, x1, y0, y1):
    """Dibuja un espigon sobre pilotes de madera entrando sobre la arena y hasta el mar."""
    # Pilotes cada ~0.85 casillas con aro de espuma solo en el tramo acuatico (x >= 6.4)
    d_g = ImageDraw.Draw(sp.ground)
    px = x0 + 0.30
    while px <= x1 - 0.12:
        for py in (y0 + 0.08, y1 - 0.08):
            if px >= 6.2:
                c = sp.P(px, py, 0.0)
                rx, ry = 4.4 * K, 2.3 * K
                d_g.ellipse([c[0] - rx, c[1] - ry, c[0] + rx, c[1] + ry], outline=(232, 246, 255, 175), width=max(2, int(1.0 * K)))
            sp.cylinder(px, py, -2.0, 1.8, 7.2, (92, 68, 46), shadow=False)
        px += 0.92
    # Tablero de madera/hormigon del espigon
    sp.box(x0, y0, x1, y1, 4.6, 7.2,
           top=paving((168, 134, 96), 82, 5.5),
           left=solid((138, 108, 74), 0.04, 1),
           right=solid((114, 88, 60), 0.04, 2), ao=False, shadow=True)
    # Norays de amarre
    bx = x0 + 0.45
    while bx <= x1 - 0.15:
        sp.cylinder(bx, y0 + 0.08, 7.2, 1.3, 2.5, (44, 48, 56), top_color=(236, 188, 56), shadow=False)
        bx += 1.25


def _draw_ship(sp, x0, x1, y0, y1):
    """Dibuja un buque portacontenedores detallado atracado en el agua."""
    # Estela de espuma alrededor del casco sobre el agua
    d_g = ImageDraw.Draw(sp.ground)
    wake = [tuple(sp.P(x0 - 0.08, (y0 + y1) * 0.5)), tuple(sp.P((x0 + x1) * 0.5, y0 - 0.12)),
            tuple(sp.P(x1 + 0.08, (y0 + y1) * 0.5)), tuple(sp.P(x1 + 0.06, y1 + 0.08)),
            tuple(sp.P(x0 - 0.06, y1 + 0.08))]
    d_g.polygon(wake, fill=(224, 246, 255, 110))

    # Casco principal (obra muerta azul marino + linea de flotacion roja)
    hull_y0 = y0 + 0.34
    sp.box(x0, hull_y0, x1, y1, 0.0, 3.2, top=(176, 46, 44), left=(168, 42, 40), right=(134, 34, 34), ao=False)
    sp.box(x0, hull_y0, x1, y1, 3.2, 11.5, top=(74, 82, 94), left=(34, 54, 88), right=(24, 40, 68), ao=False, shadow=False)

    # Proa afilada apuntando hacia -Y (y0)
    xm = (x0 + x1) * 0.5
    bow_pts_top = [sp.P(x0, hull_y0, 11.5), sp.P(x1, hull_y0, 11.5), sp.P(xm, y0, 13.0)]
    bow_pts_l = [sp.P(x0, hull_y0, 0.0), sp.P(xm, y0, 0.0), sp.P(xm, y0, 13.0), sp.P(x0, hull_y0, 11.5)]
    bow_pts_r = [sp.P(x1, hull_y0, 0.0), sp.P(xm, y0, 0.0), sp.P(xm, y0, 13.0), sp.P(x1, hull_y0, 11.5)]
    sp.poly(bow_pts_l, (34, 54, 88, 255))
    sp.poly(bow_pts_r, (24, 40, 68, 255))
    sp.poly(bow_pts_top, (86, 94, 106, 255))

    # Contenedores en cubierta (2 columnas x 2 alturas)
    cols = ((214, 92, 48), (44, 128, 186), (44, 160, 146), (194, 54, 62))
    for i, cy in enumerate((hull_y0 + 0.10, hull_y0 + 0.56, hull_y0 + 1.02)):
        _draw_container(sp, x0 + 0.10, cy, xm - 0.03, cy + 0.40, 11.5, 17.5, cols[i % 4])
        _draw_container(sp, xm + 0.03, cy, x1 - 0.10, cy + 0.40, 11.5, 17.5, cols[(i + 1) % 4])
        _draw_container(sp, x0 + 0.12, cy + 0.02, xm - 0.05, cy + 0.38, 17.5, 23.0, cols[(i + 2) % 4])

    # Puente de mando blanco en popa (y1 - 0.56 .. y1 - 0.08)
    by0, by1 = y1 - 0.56, y1 - 0.08
    sp.box(x0 + 0.08, by0, x1 - 0.08, by1, 11.5, 26.0,
           top=(240, 244, 248),
           left=facade(solid((236, 240, 244), 0.02), window_row([10, 22, 34], 7, 6, 4.5)),
           right=facade(solid((206, 212, 220), 0.02), window_row([8, 18], 7, 5, 4.5)), ao=False, shadow=False)
    # Aleron del puente + mastil de radar + chimenea
    sp.box(x0 + 0.02, by0 + 0.04, x1 - 0.02, by0 + 0.28, 26.0, 31.5,
           top=(246, 248, 252), left=(72, 118, 156), right=(54, 92, 124), ao=False, shadow=False)
    sp.cylinder(xm - 0.16, by1 - 0.12, 26.0, 3.6, 9.5, (208, 52, 48), band=(6.5, 9.5, (34, 42, 58)), shadow=False)
    sp.cylinder(xm + 0.14, by0 + 0.16, 31.5, 1.1, 10.0, (226, 230, 236), shadow=False)


def _draw_gantry_crane(sp, x, y, boom_x1=4.95):
    """Grua portico portuaria de gran altura con pluma sobresaliendo sobre el buque."""
    red = (212, 68, 48)
    red_d = (168, 52, 38)
    wht = (238, 240, 244)
    # 4 patas del portico
    for px in (x - 0.22, x + 0.22):
        for py in (y - 0.24, y + 0.24):
            sp.box(px - 0.04, py - 0.04, px + 0.04, py + 0.04, 0.0, 48.0, top=wht, left=red, right=red_d, ao=False)
    # Vigas transversales y cabina del operador
    sp.box(x - 0.26, y - 0.28, x + 0.26, y + 0.28, 46.0, 51.0, top=wht, left=red, right=red_d, ao=False, shadow=False)
    sp.box(x - 0.12, y - 0.12, x + 0.12, y + 0.12, 51.0, 62.0, top=wht, left=wht, right=(196, 200, 208), ao=False, shadow=False)
    # Pluma horizontal hacia el mar (+x) y contrapeso hacia tierra (-x)
    sp.box(x - 0.55, y - 0.08, boom_x1, y + 0.08, 50.0, 53.5, top=(244, 244, 246), left=red, right=red_d, ao=False, shadow=False)
    # Tirantes inclinados desde el mastil superior
    d = ImageDraw.Draw(sp.img)
    top_p = tuple(sp.P(x, y, 62.0))
    for bx in (x - 0.48, boom_x1 - 0.12):
        d.line([top_p, tuple(sp.P(bx, y, 53.5))], fill=(62, 66, 74, 255), width=max(2, int(1.1 * K)))
    # Cables y spreader colgando sobre el barco
    tx = (x + 0.30 + boom_x1) * 0.5
    d.line([tuple(sp.P(tx, y, 50.0)), tuple(sp.P(tx, y, 30.0))], fill=(46, 50, 58, 255), width=max(2, int(1.0 * K)))
    sp.box(tx - 0.10, y - 0.16, tx + 0.10, y + 0.16, 28.0, 30.5, top=(242, 186, 48), left=(222, 166, 40), right=(184, 136, 32), ao=False, shadow=False)


def puerto():
    """Puerto costero 4x6: franja de playa oeste, muelle, pasarelas sobre el arenal y buque atracado en el oceano."""
    sp = Sprite(4, 6, 92, padx=320, pad_bottom=250, top_extra=40)

    # Suelo base en los 4x6 construibles: playa arenosa oeste (0..0.38) y hormigon portuario (0.35..4.0)
    sp.lot(paving((164, 168, 174), 81, 12), x0=0.35, y0=0.0, x1=4.0, y1=6.0)
    sp.path(0.0, 0.0, 0.38, 6.0, grass_top((230, 206, 138), 83))
    # Borde amarillo de seguridad del muelle (x=3.92..4.0)
    sp.path(3.92, 0.0, 4.0, 6.0, solid((232, 190, 60), 0.02))

    # Muro de canto del muelle en tierra (x=4.0) - el oceano real de Godot queda visible bajo los espigones
    sp.box(3.86, 0.02, 4.00, 5.98, 0.0, 4.5,
           top=paving((176, 178, 182), 84, 8),
           left=solid((138, 140, 146), 0.04),
           right=solid((114, 118, 124), 0.04), ao=False, shadow=False)

    # 1) Edificio de aduanas y autoridad portuaria (x=0.52..1.62, y=0.45..1.85)
    c_b = (0.52, 0.45, 1.62, 1.85)
    cwx, cwy = (c_b[2] - c_b[0]) * EDGE, (c_b[3] - c_b[1]) * EDGE
    sp.box(*c_b, 0.0, 28.0,
           top=flat_roof((48, 108, 168), 4),
           left=facade(concrete((236, 240, 244), 1, 12), [
               ("band", 0, 4, (36, 86, 140)),
               ("band", 24, 28, (36, 86, 140)),
               ("door", cwx * 0.50, 14, 18, {"glass": True}),
               *window_row([cwx * 0.20, cwx * 0.80], 14, 11, 12),
           ]),
           right=facade(concrete((208, 214, 222), 2, 12), [
               ("band", 0, 4, (28, 70, 116)),
               ("band", 24, 28, (28, 70, 116)),
               *window_row([cwy * 0.28, cwy * 0.72], 14, 11, 12),
           ]))
    # Torreta de control portuario
    sp.box(0.82, 0.85, 1.32, 1.35, 28.0, 40.0,
           top=flat_roof((56, 120, 182), 5),
           left=facade(solid((98, 164, 206)), [("band", 0, 3, (238, 242, 246))]),
           right=facade(solid((74, 134, 176)), [("band", 0, 3, (212, 218, 226))]), ao=False, shadow=False)

    # Pila de contenedores norte (x=2.15..3.05, y=0.48..1.68)
    _draw_container(sp, 2.15, 0.48, 2.60, 1.05, 0.0, 7.5, (44, 126, 188), shadow=True)
    _draw_container(sp, 2.64, 0.48, 3.08, 1.05, 0.0, 7.5, (216, 102, 46), shadow=True)
    _draw_container(sp, 2.15, 1.10, 2.60, 1.66, 0.0, 7.5, (42, 158, 142), shadow=True)
    _draw_container(sp, 2.15, 0.48, 2.60, 1.05, 7.5, 15.0, (216, 102, 46))
    _draw_container(sp, 2.64, 0.48, 3.08, 1.05, 7.5, 15.0, (44, 126, 188))

    # Espigon Norte sobre arena y mar (y=0.95..1.65, x=4.0..10.35)
    _draw_pier(sp, 4.00, 10.35, 0.95, 1.65)

    # 2) Almacen logistico de carga (x=0.52..1.72, y=2.35..4.35)
    wh = (0.52, 2.35, 1.72, 4.35)
    wwx, wwy = (wh[2] - wh[0]) * EDGE, (wh[3] - wh[1]) * EDGE
    sp.box(*wh, 0.0, 20.0,
           top=flat_roof((136, 146, 158), 8),
           left=facade(corrugated((196, 202, 210), 4.0, 1), [
               ("band", 0, 3, (52, 92, 140)),
               ("door", wwx * 0.50, 22, 14, {"color": (72, 82, 96), "frame": (222, 226, 232)}),
           ]),
           right=facade(corrugated((166, 174, 184), 4.0, 2), [
               ("band", 0, 3, (42, 76, 118)),
               ("door", wwy * 0.28, 24, 14, {"color": (72, 82, 96), "frame": (210, 214, 220)}),
               ("door", wwy * 0.72, 24, 14, {"color": (72, 82, 96), "frame": (210, 214, 220)}),
           ]))
    sp.gable(wh[0], wh[1], wh[2], wh[3], 20.0, 9.0,
             corrugated((112, 134, 160), 4.5, 3), solid((184, 190, 198)), ridge="y", ov=0.04)

    # Plataforma maritima de atraque sobre el agua (x=7.25..8.15, y=1.55..4.45) + pilotes
    _draw_pier(sp, 7.25, 8.15, 1.55, 4.45)

    # Buque portacontenedores flotando en el oceano real junto al muelle exterior (x=8.38..9.62, y=1.78..4.28)
    _draw_ship(sp, 8.38, 9.62, 1.78, 4.28)

    # Pila de contenedores sur y cajas (x=2.12..3.10, y=4.35..5.50)
    _draw_container(sp, 2.12, 4.35, 2.58, 4.92, 0.0, 7.5, (42, 158, 142), shadow=True)
    _draw_container(sp, 2.62, 4.35, 3.08, 4.92, 0.0, 7.5, (194, 54, 62), shadow=True)
    _draw_container(sp, 2.12, 4.96, 2.58, 5.52, 0.0, 7.5, (44, 126, 188), shadow=True)
    _draw_container(sp, 2.12, 4.35, 2.58, 4.92, 7.5, 15.0, (216, 102, 46))
    _draw_container(sp, 2.12, 4.35, 2.58, 4.92, 15.0, 22.0, (44, 126, 188))
    crate(sp, 1.32, 4.95, s=0.14, h=7, seed=4)
    crate(sp, 1.66, 5.15, s=0.12, h=6, seed=5)

    # Espigon Sur sobre arena y mar (y=4.35..5.05, x=4.0..10.35)
    _draw_pier(sp, 4.00, 10.35, 4.35, 5.05)

    # Faro / baliza portuaria en esquina SO del muelle (x=0.88, y=5.32)
    sp.box(0.62, 5.06, 1.14, 5.58, 0.0, 6.0, top=(214, 210, 202), left=(194, 190, 182), right=(168, 164, 156))
    sp.frustum(0.88, 5.32, 6.0, 11.0, 7.2, 44.0, (242, 242, 246), band=(18, 30, (210, 56, 48)), shadow=True)
    sp.cylinder(0.88, 5.32, 50.0, 6.2, 6.5, (255, 232, 136), top_color=(214, 58, 48), shadow=False)
    sp.cone(0.88, 5.32, 56.5, 7.5, 7.0, (194, 52, 46), shadow=False)

    # Dos gruas portico altas sobre el atraque maritimo cuyas plumas cubren el barco en el oceano
    _draw_gantry_crane(sp, 7.65, 2.22, boom_x1=9.25)
    _draw_gantry_crane(sp, 7.65, 3.72, boom_x1=9.25)

    for ly in (0.45, 2.05, 4.05, 5.65):
        lamp(sp, 3.76, ly, 20)
    return sp


# ---------------------------------------------------------------------------
# 5. Aeropuerto Internacional (8x6)
# ---------------------------------------------------------------------------
def _draw_jetliner(sp, cx, cy, z=0.0, tail_col=(36, 98, 184)):
    """Dibuja un avion comercial blanco con alas en flecha, motores y estabilizador vertical."""
    # Sombra suave en la pista
    sp.add_shadow_ellipse(sp.P(cx, cy, 0)[0], sp.P(cx, cy, 0)[1], 36 * K, 18 * K, 18.0)

    # Tren de aterrizaje
    for gx in (cx - 0.14, cx + 0.32):
        sp.box(gx - 0.03, cy - 0.03, gx + 0.03, cy + 0.03, z, z + 3.2, top=(50, 54, 60), left=(40, 44, 50), right=(30, 34, 40), ao=False, shadow=False)

    # Ala trasera (-y, mas lejana al espectador)
    sp.poly([sp.P(cx - 0.08, cy - 0.08, z + 5.5), sp.P(cx + 0.14, cy - 0.08, z + 5.5),
             sp.P(cx - 0.14, cy - 0.66, z + 7.0), sp.P(cx - 0.24, cy - 0.66, z + 7.0)], (216, 222, 232, 255))
    # Estabilizadores horizontales de cola
    sp.poly([sp.P(cx - 0.44, cy, z + 7.5), sp.P(cx - 0.34, cy, z + 7.5),
             sp.P(cx - 0.48, cy - 0.24, z + 8.0), sp.P(cx - 0.54, cy - 0.24, z + 8.0)], (214, 220, 230, 255))

    # Fuselaje principal blanco con franja azul de aerolinea
    fx0, fx1, fy0, fy1 = cx - 0.46, cx + 0.44, cy - 0.085, cy + 0.085
    wx = (fx1 - fx0) * EDGE
    w_opts = {"glass": ((78, 128, 174), (48, 86, 128)), "frame": (238, 242, 248), "mullion": False, "sill": False}
    wins = [("win", wx * (0.20 + i * 0.075), 3.6, 2.2, 2.0, w_opts) for i in range(9)]
    sp.box(fx0, fy0, fx1, fy1, z + 3.0, z + 10.6,
           top=(246, 248, 252),
           left=facade(solid((242, 246, 250), 0.01), [("band", 0, 1.4, tail_col)] + wins),
           right=facade(solid((212, 218, 226), 0.01), [("band", 0, 1.4, shade_color(tail_col, 0.8))]),
           ao=False, shadow=False)

    # Morrito / cabina con parabrisas en +x
    sp.poly([sp.P(fx1, fy0, z + 3.0), sp.P(fx1 + 0.14, cy, z + 4.4),
             sp.P(fx1, fy1, z + 3.0)], (196, 204, 214, 255))
    sp.poly([sp.P(fx1, fy0, z + 10.6), sp.P(fx1 + 0.14, cy, z + 5.6),
             sp.P(fx1, fy1, z + 10.6)], (240, 244, 250, 255))
    sp.poly([sp.P(fx1, fy1, z + 3.0), sp.P(fx1 + 0.14, cy, z + 4.4),
             sp.P(fx1 + 0.14, cy, z + 5.6), sp.P(fx1, fy1, z + 10.6)], (228, 234, 242, 255))
    sp.poly([sp.P(fx1 + 0.02, cy + 0.01, z + 7.2), sp.P(fx1 + 0.10, cy + 0.01, z + 5.9),
             sp.P(fx1 + 0.02, fy1 - 0.01, z + 7.2)], (44, 76, 114, 255))

    # Estabilizador vertical (aleta de cola azul)
    sp.poly([sp.P(cx - 0.45, cy, z + 10.5), sp.P(cx - 0.28, cy, z + 10.5),
             sp.P(cx - 0.44, cy, z + 21.0), sp.P(cx - 0.52, cy, z + 21.0)], tail_col + (255,))
    sp.poly([sp.P(cx - 0.44, cy, z + 7.5), sp.P(cx - 0.34, cy, z + 7.5),
             sp.P(cx - 0.48, cy + 0.24, z + 8.0), sp.P(cx - 0.54, cy + 0.24, z + 8.0)], (228, 234, 242, 255))

    # Ala delantera (+y) y motor bajo el ala
    sp.poly([sp.P(cx - 0.08, cy + 0.08, z + 5.5), sp.P(cx + 0.14, cy + 0.08, z + 5.5),
             sp.P(cx - 0.14, cy + 0.66, z + 7.0), sp.P(cx - 0.24, cy + 0.66, z + 7.0)], (236, 240, 248, 255))
    sp.box(cx - 0.08, cy + 0.26, cx + 0.06, cy + 0.36, z + 2.8, z + 6.2,
           top=(212, 218, 228), left=(184, 190, 200), right=(54, 62, 74), ao=False, shadow=False)


def _runway_tex(w, h):
    """Textura completa de pista de aterrizaje: asfalto, teclas de umbral, linea central discontinua y lineas de rodaje."""
    a = np.ones((h, w, 4), np.float32)
    rng = np.random.default_rng(901)
    n = rng.normal(0.0, 0.035, (h, w)).astype(np.float32)
    asph = np.array((52, 56, 64), np.float32) / 255.0
    a[..., :3] = np.clip(asph[None, None, :] * (1.0 + n[..., None]), 0, 1)
    wht = np.array((242, 244, 246), np.float32) / 255.0
    yel = np.array((238, 196, 56), np.float32) / 255.0

    # Bandas blancas laterales
    ew = max(2, int(h * 0.04))
    a[ew:ew * 2, int(w * 0.02):int(w * 0.98), :3] = wht
    a[h - ew * 2:h - ew, int(w * 0.02):int(w * 0.98), :3] = wht

    # Teclas de piano (umbrales de pista en ambos extremos)
    for tx0, tx1 in ((int(w * 0.035), int(w * 0.085)), (int(w * 0.915), int(w * 0.965))):
        for k in range(5):
            ky0 = int(h * (0.16 + k * 0.145))
            ky1 = int(h * (0.24 + k * 0.145))
            a[ky0:ky1, tx0:tx1, :3] = wht

    # Linea central discontinua
    cy0, cy1 = int(h * 0.475), int(h * 0.525)
    for dx in range(int(w * 0.12), int(w * 0.88), max(16, int(w * 0.075))):
        a[cy0:cy1, dx:min(int(w * 0.88), dx + int(w * 0.042)), :3] = wht

    # Marcas de salida de rodaje amarillas en el borde norte (y=0)
    for rx in (int(w * 0.24), int(w * 0.62)):
        a[:int(h * 0.16), rx:rx + max(3, int(w * 0.008)), :3] = yel
    return to_img(a)


def aeropuerto():
    """Aeropuerto internacional 8x6: terminal de cristal curva, fingers, torre de control, hangar y pista con aviones."""
    sp = Sprite(8, 6, 96, padx=48, pad_bottom=40, top_extra=36)
    sp.lot(grass_top((104, 158, 74), 91), border=((80, 128, 58), 1.4))

    # Plataforma asfaltada principal (x=0.20..7.80, y=0.22..5.78)
    sp.path(0.20, 0.22, 7.80, 5.78, paving((72, 78, 88), 92, 16))
    # Acceso de autobuses al oeste/sur de la torre y terminal
    sp.path(0.24, 1.72, 1.38, 3.25, paving((186, 184, 178), 93, 10))

    # Lineas amarillas de rodaje desde plataforma hacia la pista
    d_g = ImageDraw.Draw(sp.ground)
    for tx in (2.05, 5.05):
        d_g.line([tuple(sp.P(tx, 2.45)), tuple(sp.P(tx, 3.85))], fill=(238, 196, 56, 255), width=max(2, int(1.6 * K)))

    # Pista de aterrizaje principal a todo lo largo de las 8 casillas (x=0.25..7.75, y=3.75..5.45)
    rx0, ry0, rx1, ry1 = 0.25, 3.75, 7.75, 5.45
    A = sp.P(rx0, ry0)
    sp.quad(A, sp.P(rx1, ry0) - A, sp.P(rx0, ry1) - A,
            sp._tex(_runway_tex, (rx1 - rx0) * EDGE, (ry1 - ry0) * EDGE),
            (1, 1, 1), 0.0, grad=0.0, target=sp.ground)

    # Luces de borde de pista (ambar/blanco/rojo) sobre sp.ground
    for i in range(11):
        lx = 0.45 + i * 0.71
        col = (240, 72, 64, 255) if i in (0, 10) else (255, 224, 118, 255)
        for ly in (3.72, 5.48):
            c = sp.P(lx, ly)
            r = 1.6 * K
            d_g.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=col)

    # 1) Torre de control (ATC) esbelta en esquina NO (x=0.78, y=1.22, z hasta ~88)
    sp.box(0.46, 0.90, 1.10, 1.54, 0.0, 16.0,
           top=flat_roof((184, 190, 198), 1),
           left=concrete((222, 226, 232), 1, 10),
           right=concrete((192, 198, 206), 2, 10))
    sp.frustum(0.78, 1.22, 16.0, 12.0, 7.5, 48.0, (226, 232, 238), band=(36, 42, (46, 116, 186)), shadow=True)
    sp.frustum(0.78, 1.22, 64.0, 7.8, 15.0, 12.0, (58, 114, 156), top_color=(236, 240, 246), shadow=False)
    sp.cylinder(0.78, 1.22, 76.0, 6.5, 5.0, (242, 244, 248), shadow=False)
    sp.blob(0.78, 1.22, 83.5, 5.2, (246, 248, 252), 0.9, 3, shadow=False, specular=0.35)
    sp.cylinder(0.78, 1.22, 86.0, 0.8, 5.5, (218, 54, 48), shadow=False)

    # 2) Gran terminal internacional de cristal y acero curvo (x=1.45..6.15, y=0.55..2.00)
    tb = (1.45, 0.55, 6.15, 2.00)
    twx, twy = (tb[2] - tb[0]) * EDGE, (tb[3] - tb[1]) * EDGE
    glass_l = facade(concrete((232, 238, 244), 1, 18), [
        ("band", 0, 4, (56, 70, 92)),
        ("band", 22, 26, (242, 246, 250)),
        *window_row([twx * (0.08 + i * 0.092) for i in range(10)], 13, 18, 15,
                    glass=((124, 188, 224), (66, 124, 174)), mullion=False),
    ])
    glass_r = facade(concrete((202, 210, 220), 2, 18), [
        ("band", 0, 4, (44, 56, 74)),
        ("band", 22, 26, (216, 222, 230)),
        *window_row([twy * f for f in (0.24, 0.50, 0.76)], 13, 15, 15,
                    glass=((104, 166, 204), (56, 108, 154)), mullion=False),
    ])
    sp.box(*tb, 0.0, 26.0, top=flat_roof((208, 216, 226), 7), left=glass_l, right=glass_r)
    # Techo abovedado modular del vestibulo central
    sp.gable(1.48, 0.58, 6.12, 1.97, 26.0, 9.5,
             standing_seam((218, 226, 236), 11, 5), solid((196, 206, 218)), ridge="x", ov=0.04)
    # Marquesina de acceso terrestre y lanzaderas en la darsena oeste (100% visible)
    sp.box(1.18, 1.78, 1.45, 2.75, 13.0, 16.0, top=(72, 134, 196), left=(56, 112, 172), right=(44, 92, 144), ao=False, shadow=False)
    car(sp, 0.68, 2.15, "y", (54, 136, 214), roof=(242, 246, 250), length=0.52, width=0.20)
    car(sp, 0.68, 2.88, "y", (236, 174, 48), roof=(244, 246, 250), length=0.52, width=0.20)

    # 3) Hangar de mantenimiento y depositos de combustible al este (x=6.45..7.65)
    sp.box(6.48, 0.55, 7.62, 1.75, 0.0, 20.0,
           top=flat_roof((166, 174, 184), 8),
           left=facade(corrugated((204, 210, 218), 4.0, 4), [("door", 34, 34, 15, {"color": (64, 78, 98)})]),
           right=corrugated((174, 182, 192), 4.0, 5))
    sp.gable(6.48, 0.55, 7.62, 1.75, 20.0, 7.5, corrugated((146, 160, 178), 4.5, 6), solid((190, 196, 206)), ridge="x", ov=0.03)
    for fx in (6.74, 7.36):
        sp.cylinder(fx, 2.38, 0.0, 11.5, 17.0, (236, 240, 246), band=(10, 13, (226, 122, 46)), shadow=True)

    # 4) Tres pasarelas de embarque (jetbridges) conectando la terminal con plataforma
    for jx in (2.25, 3.80, 5.35):
        sp.box(jx - 0.11, 1.98, jx + 0.11, 2.66, 10.5, 16.5,
               top=(228, 234, 242), left=(188, 196, 208), right=(158, 166, 178), ao=False)
        sp.cylinder(jx, 2.60, 0.0, 2.0, 10.5, (72, 78, 88), shadow=False)

    # 5) Dos aviones comerciales blancos (uno en puerta de embarque, otro en pista/rodaje)
    _draw_jetliner(sp, 3.25, 3.05, z=0.0, tail_col=(36, 98, 184))
    _draw_jetliner(sp, 5.55, 4.60, z=0.0, tail_col=(204, 56, 56))

    for lx in (1.20, 3.80, 6.25):
        lamp(sp, lx, 2.15, 20)
    return sp


TRANSIT_LANDMARKS = [
    estacion_central_tren,
    estacion_tren_2x3,
    estacion_tren_3x2,
    puerto,
    aeropuerto,
]
