"""Edificios de Oficinas (niveles 1-3: 3, 6 y 12 plantas) con estetica corporativa
de muro cortina, acero y cristal (totalmente distinta a las viviendas residenciales).
- Nivel 1 (3 plantas):  2 disenos x 2 colores = 4 variantes
- Nivel 2 (6 plantas):  3 disenos x 3 colores = 9 variantes
- Nivel 3 (12 plantas): 4 disenos x 4 colores = 16 variantes
"""
from PIL import ImageDraw
from engine import Sprite, K, EDGE, shade_color
from textures import *
from props import *

DOOR_W = 9.0
DOOR_H = 14.5
FLOOR_H = 17.0


def _plaza_lot(sp, seed=0):
    sp.lot(paving((184, 190, 198), seed, 10.0), border=((132, 140, 152), 1.3))


def _curtain_wall(frame_col, glass_top, glass_bot, floors, accent_col, lobby=True, vertical_fins=False, diagrid=False, seed=0, door_x=0.50):
    """Textura de muro cortina corporativo: franjas continuas de cristal reflectante,
    parteluces metalicos y lobby acristalado de entrada."""
    def fn(w, h):
        img = solid(frame_col, 0.03, seed)(w, h)
        d = ImageDraw.Draw(img)
        fh_px = FLOOR_H * K
        for f in range(floors):
            y_bot = int(h - (2.0 + f * FLOOR_H) * K)
            y_top = int(h - (2.0 + (f + 1) * FLOOR_H) * K)
            # Franja continua de vidrio (mas alta en el lobby de planta baja)
            if f == 0 and lobby:
                gy0 = y_top + max(2, int(2.0 * K))
                gy1 = h - 1
            else:
                gy0 = y_top + max(2, int(3.0 * K))
                gy1 = y_bot - max(2, int(2.5 * K))
            if gy1 <= gy0:
                continue
            # Degradado de cristal espejo
            steps = max(2, min(14, gy1 - gy0))
            for s in range(steps):
                t = s / float(steps - 1)
                col = tuple(int(glass_top[i] * (1.0 - t) + glass_bot[i] * t) for i in range(3)) + (255,)
                sy0 = gy0 + int((gy1 - gy0) * s / steps)
                sy1 = gy0 + int((gy1 - gy0) * (s + 1) / steps)
                d.rectangle([int(2.0 * K), sy0, w - int(2.0 * K), sy1], fill=col)
            # Reflejo diagonal sutil sobre el cristal
            rx = int(w * (0.20 + 0.13 * (f % 4)))
            d.polygon([
                (rx, gy1), (rx + int(7 * K), gy1),
                (rx + int(12 * K), gy0), (rx + int(5 * K), gy0)
            ], fill=(240, 250, 255, 65))
            # Parteluces verticales de aluminio
            cols = max(3, int(w / (8.5 * K)))
            mw = max(1, int((1.4 if vertical_fins else 0.7) * K))
            mcol = tuple(shade_color(frame_col, 0.78 if not vertical_fins else 1.15)) + (255,)
            for c in range(1, cols):
                mx = int(w * c / cols)
                d.line([mx, gy0, mx, gy1], fill=mcol, width=mw)
        # Banda luminosa corporativa en la coronacion
        d.rectangle([0, 0, w, max(3, int(2.6 * K))], fill=tuple(accent_col) + (255,))
        # Exoesqueleto en celosia diagonal para torres nivel 3 diseno 2
        if diagrid:
            ec = tuple(shade_color(frame_col, 1.15)) + (255,)
            ew = max(2, int(1.2 * K))
            step_y = int(3 * FLOOR_H * K)
            for y0 in range(0, h, step_y):
                y1 = min(h, y0 + step_y)
                d.line([0, y0, w, y1], fill=ec, width=ew)
                d.line([w, y0, 0, y1], fill=ec, width=ew)
        # Puerta giratoria / doble acristalada corporativa en el lobby
        if lobby:
            cx = int(w * door_x)
            dw = int(DOOR_W * K)
            dh = int(DOOR_H * K)
            d.rectangle([cx - dw // 2 - 2, h - dh - 2, cx + dw // 2 + 2, h], fill=tuple(accent_col) + (255,))
            d.rectangle([cx - dw // 2, h - dh, cx + dw // 2, h], fill=(38, 62, 88, 255))
            d.line([cx, h - dh, cx, h], fill=(220, 238, 250, 255), width=max(1, int(0.8 * K)))
        return img
    return fn


def _office_box(sp, b, floors, pal, seed=0, lobby=True, fins=False, diagrid=False, z0=0.0, door_x=0.50):
    x0, y0, x1, y1 = b
    h = floors * FLOOR_H + 3.0
    L = _curtain_wall(pal["frame"], pal["g1"], pal["g2"], floors, pal["accent"], lobby=lobby, vertical_fins=fins, diagrid=diagrid, seed=seed, door_x=door_x)
    R = _curtain_wall(shade_color(pal["frame"], 0.90), pal["g1"], pal["g2"], floors, pal["accent"], lobby=False, vertical_fins=fins, diagrid=diagrid, seed=seed + 1)
    sp.box(x0, y0, x1, y1, z0, z0 + h, top=flat_roof(pal["roof"], seed), left=L, right=R, ao=(z0 <= 0.01))
    return z0 + h


def _glass_cylinder(sp, x, y, rpx, floors, pal):
    """Torre cilindrica acristalada integrada con anillos de forjado para cada planta."""
    h_total = floors * FLOOR_H + 4.0
    # Base estructural continua
    sp.cylinder(x, y, 0.0, rpx, h_total, pal["g1"], top_color=pal["roof"], shadow=True)
    # Anillos metalicos entre plantas para integrarse con el muro cortina
    for f in range(floors + 1):
        zf = 2.0 + f * FLOOR_H
        col = pal["accent"] if f == floors else pal["frame"]
        sp.cylinder(x, y, zf - 1.2, rpx + 0.35, 2.4, col, top_color=pal["roof"] if f == floors else col, shadow=False)
    return h_total


def _hvac_unit(sp, x, y, z, col=(178, 186, 196)):
    sp.box(x - 0.10, y - 0.08, x + 0.10, y + 0.08, z, z + 5.5,
           top=solid(shade_color(col, 1.08)), left=solid(col), right=solid(shade_color(col, 0.78)), ao=False, shadow=False)


# ==============================================================================
# NIVEL 1 (3 plantas): 2 disenos x 2 colores = 4 variantes
# ==============================================================================
OPAL_1 = [
    # c=1: Aluminio plata + cristal azul cobalto + acento cian
    {"frame": (196, 206, 218), "g1": (122, 188, 236), "g2": (52, 104, 168), "accent": (64, 196, 236), "roof": (118, 128, 140)},
    # c=2: Grafito oscuro + cristal ambar/bronce + acento dorado
    {"frame": (84, 92, 104), "g1": (218, 186, 122), "g2": (132, 98, 54), "accent": (244, 182, 58), "roof": (74, 80, 90)},
]


def make_oficina_1(d_idx, c_idx):
    p = OPAL_1[c_idx]
    sp = Sprite(1, 1, 88)
    seed = 300 + d_idx * 11 + c_idx * 3
    _plaza_lot(sp, seed)
    if d_idx == 0:
        # Diseno 1: Edificio corporativo de 3 plantas con muro cortina horizontal, marquesina y HVAC
        b = (0.14, 0.14, 0.86, 0.76)
        top = _office_box(sp, b, 3, p, seed=seed, lobby=True, fins=False)
        # Marquesina metalica de entrada
        sp.box(0.34, 0.76, 0.66, 0.86, 13.5, 16.0, top=solid(p["accent"]), left=solid(p["frame"]), right=solid(shade_color(p["frame"], 0.8)), ao=False)
        _hvac_unit(sp, 0.36, 0.36, top)
        _hvac_unit(sp, 0.62, 0.42, top)
    else:
        # Diseno 2: Sede escalonada (cuerpo principal 3 plantas + ala derecha 2 plantas) con puerta libre
        top = _office_box(sp, (0.14, 0.14, 0.62, 0.78), 3, p, seed=seed, lobby=True, fins=True, door_x=0.50)
        _office_box(sp, (0.58, 0.22, 0.88, 0.78), 2, p, seed=seed + 2, lobby=False, fins=True)
        # Marquesina sobre la puerta de entrada sin taparla
        sp.box(0.28, 0.78, 0.48, 0.86, 14.0, 16.5, top=solid(p["accent"]), left=solid(p["frame"]), right=solid(shade_color(p["frame"], 0.8)), ao=False)
        _hvac_unit(sp, 0.73, 0.48, 2 * FLOOR_H + 3.0)
        sp.cylinder(0.38, 0.40, top, 1.0, 14, (206, 212, 220), shadow=False)
    lamp(sp, 0.12, 0.92, 19)
    return sp


# ==============================================================================
# NIVEL 2 (6 plantas): 3 disenos x 3 colores = 9 variantes
# ==============================================================================
OPAL_2 = [
    # c=1: Acero azulado + cristal espejo cobalto
    {"frame": (150, 168, 192), "g1": (136, 204, 246), "g2": (56, 114, 180), "accent": (72, 188, 246), "roof": (96, 108, 124)},
    # c=2: Blanco cuarzo + cristal turquesa/esmeralda
    {"frame": (228, 234, 238), "g1": (124, 214, 206), "g2": (52, 136, 132), "accent": (56, 204, 178), "roof": (124, 138, 142)},
    # c=3: Bronce oscuro + cristal champan/dorado
    {"frame": (108, 96, 86), "g1": (232, 206, 146), "g2": (146, 114, 68), "accent": (244, 192, 76), "roof": (88, 80, 74)},
]


def make_oficina_2(d_idx, c_idx):
    p = OPAL_2[c_idx]
    sp = Sprite(1, 1, 146)
    seed = 400 + d_idx * 13 + c_idx * 3
    _plaza_lot(sp, seed)
    if d_idx == 0:
        # Diseno 1: Torre corporativa de 6 plantas con costillas verticales y marquesina
        b = (0.12, 0.14, 0.88, 0.80)
        top = _office_box(sp, b, 6, p, seed=seed, lobby=True, fins=True)
        sp.box(0.32, 0.80, 0.68, 0.88, 14.0, 16.5, top=solid(p["accent"]), left=solid(p["frame"]), right=solid(shade_color(p["frame"], 0.8)), ao=False)
        _hvac_unit(sp, 0.38, 0.38, top)
        sp.box(0.54, 0.30, 0.78, 0.56, top, top + 9, top=solid(p["accent"]), left=solid(p["frame"]), right=solid(shade_color(p["frame"], 0.8)), ao=False)
    elif d_idx == 1:
        # Diseno 2: Edificio en voladizo (podio estrecho de 2 plantas + cuerpo superior ancho de 4 plantas)
        z_mid = _office_box(sp, (0.22, 0.22, 0.78, 0.76), 2, p, seed=seed, lobby=True, fins=False)
        top = _office_box(sp, (0.10, 0.12, 0.90, 0.82), 4, p, seed=seed + 2, lobby=False, fins=True, z0=z_mid)
        _hvac_unit(sp, 0.45, 0.45, top)
    else:
        # Diseno 3: Sede de 6 plantas con ala cilindrica acristalada integrada en el flanco derecho (puerta libre al frente)
        top_c = _glass_cylinder(sp, 0.72, 0.44, 15.0, 6, p)
        top = _office_box(sp, (0.12, 0.20, 0.70, 0.80), 6, p, seed=seed, lobby=True, fins=False, door_x=0.50)
        sp.box(0.28, 0.80, 0.54, 0.88, 14.0, 16.5, top=solid(p["accent"]), left=solid(p["frame"]), right=solid(shade_color(p["frame"], 0.8)), ao=False)
        _hvac_unit(sp, 0.38, 0.46, top)
        sp.cylinder(0.72, 0.44, top_c, 0.9, 16, (210, 214, 222), shadow=False)
    lamp(sp, 0.08, 0.92, 19)
    return sp


# ==============================================================================
# NIVEL 3 (12 plantas): 4 disenos x 4 colores = 16 variantes
# ==============================================================================
OPAL_3 = [
    # c=1: Cristal zafiro + acero plata
    {"frame": (172, 188, 208), "g1": (126, 198, 248), "g2": (44, 102, 178), "accent": (72, 206, 252), "roof": (92, 104, 120)},
    # c=2: Cristal esmeralda + aluminio blanco
    {"frame": (222, 232, 234), "g1": (118, 214, 196), "g2": (44, 134, 122), "accent": (74, 226, 186), "roof": (108, 126, 128)},
    # c=3: Cristal bronce/oro + acero negro grafito
    {"frame": (74, 78, 86), "g1": (236, 204, 132), "g2": (144, 108, 54), "accent": (250, 198, 72), "roof": (68, 72, 80)},
    # c=4: Cristal indigo/purpura nocturno + titanio
    {"frame": (144, 146, 168), "g1": (166, 152, 234), "g2": (82, 68, 152), "accent": (210, 142, 250), "roof": (86, 84, 106)},
]


def make_oficina_3(d_idx, c_idx):
    p = OPAL_3[c_idx]
    sp = Sprite(1, 1, 256)
    seed = 500 + d_idx * 19 + c_idx * 5
    _plaza_lot(sp, seed)
    if d_idx == 0:
        # Diseno 1: Supertorre financiera de 12 plantas con doble mastil luminoso
        b = (0.12, 0.12, 0.88, 0.84)
        top = _office_box(sp, b, 12, p, seed=seed, lobby=True, fins=True)
        sp.box(0.24, 0.24, 0.76, 0.72, top, top + 12, top=solid(p["accent"]), left=solid(p["frame"]), right=solid(shade_color(p["frame"], 0.8)), ao=False)
        sp.cylinder(0.38, 0.44, top + 12, 0.9, 30, (220, 226, 234), shadow=False)
        sp.cylinder(0.62, 0.44, top + 12, 0.9, 24, (220, 226, 234), shadow=False)
    elif d_idx == 1:
        # Diseno 2: Rascacielos con exoesqueleto diagrid (celosia estructural) y atico ejecutivo
        b = (0.12, 0.12, 0.88, 0.84)
        top = _office_box(sp, b, 12, p, seed=seed, lobby=True, diagrid=True)
        sp.box(0.20, 0.20, 0.80, 0.76, top, top + 11, top=flat_roof(p["roof"], seed + 1),
               left=solid(p["g1"], 0.03), right=solid(p["g2"], 0.03), ao=False)
        sp.box(0.18, 0.18, 0.82, 0.78, top + 11, top + 14, top=solid(p["accent"]), left=solid(p["accent"]), right=solid(shade_color(p["accent"], 0.8)), ao=False, shadow=False)
    elif d_idx == 2:
        # Diseno 3: Torre corporativa asimetrica en 3 volumenes (12, 9 y 6 plantas) con helipuerto
        t12 = _office_box(sp, (0.12, 0.12, 0.62, 0.68), 12, p, seed=seed, lobby=True, fins=False)
        _office_box(sp, (0.58, 0.14, 0.88, 0.76), 9, p, seed=seed + 2, lobby=False, fins=True)
        _office_box(sp, (0.16, 0.64, 0.66, 0.86), 6, p, seed=seed + 4, lobby=False, fins=False)
        sp.cylinder(0.37, 0.40, t12, 13, 3, p["accent"], top_color=(84, 92, 104), shadow=False)
    else:
        # Diseno 4: Catedral de cristal (fuste central de 12 plantas + contrafuertes de 9 + corona piramidal)
        _office_box(sp, (0.10, 0.22, 0.90, 0.76), 9, p, seed=seed + 1, lobby=True, fins=True)
        t12 = _office_box(sp, (0.22, 0.12, 0.78, 0.84), 12, p, seed=seed, lobby=False, fins=True)
        sp.pyramid(0.24, 0.14, 0.76, 0.82, t12, 22, standing_seam(p["g1"], 6, seed), ov=0.01)
        sp.cylinder(0.50, 0.48, t12 + 20, 0.9, 22, (236, 240, 246), shadow=False)
    lamp(sp, 0.06, 0.94, 19)
    return sp


def oficina_1():
    return make_oficina_1(0, 0)


def oficina_2():
    return make_oficina_2(0, 0)


def oficina_3():
    return make_oficina_3(0, 0)


def all_office_variants():
    """Devuelve las 29 variantes (4 + 9 + 16) mas los 3 alias base oficina_1..3."""
    out = {"oficina_1": oficina_1, "oficina_2": oficina_2, "oficina_3": oficina_3}
    specs = [
        (1, 2, 2, make_oficina_1),
        (2, 3, 3, make_oficina_2),
        (3, 4, 4, make_oficina_3),
    ]
    for lv, nd, nc, fn in specs:
        for d in range(nd):
            for c in range(nc):
                out[f"oficina_{lv}_{d + 1}_{c + 1}"] = (lambda f=fn, di=d, ci=c: f(di, ci))
    return out
