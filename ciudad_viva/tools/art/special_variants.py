"""Variantes isometricas para los 3 nuevos tipos de vivienda y 2 nuevos tipos de oficina:

Viviendas (Lv.1: 2x2=4, Lv.2: 3x3=9, Lv.3: 4x4=16 -> 29 cada tipo):
  - casa_turismo: disenos atrevidos y con neon
  - casa_green: minimalistas con vegetacion integrada
  - casa_clasica: epoca colonial, estilo vasco (caserio con entramado y teja)

Oficinas (Lv.1: 3x3=9, Lv.2: 4x4=16 -> 25 cada tipo):
  - oficina_futurista: torres redondas esbeltas y futuristas (Lv.1 = 9 plantas, Lv.2 = 15 plantas)
  - oficina_admin: estetica institucional administrativa (Lv.1 = 2 plantas, Lv.2 = 4 plantas)
"""
import math
import numpy as np
from PIL import Image, ImageDraw
from engine import Sprite, K, EDGE, LIGHT_PX, LIGHT_PY, shade_color, to_img
from textures import (
    brick, stucco, concrete, solid, flat_roof, paving, grass_top, clay_tile,
    shingle, facade, draw_window, draw_door,
)
from props import tree, pine, bush, flowers, chimney, lamp, fence_line, bush as prop_bush
from buildings_a import _lawn, _urban_lot, _house_box, FLOOR_H, DOOR_W, DOOR_H, WIN_W, WIN_H
from offices import _plaza_lot


# ------------------------------------------------------------------------------
# Utiles comunes
# ------------------------------------------------------------------------------
def _neon_face(base_fn, neon_col, neon_zs, win_zs, xs_fracs, width_px, glass_col,
               frame_col=(224, 228, 234), door_x=None, glow_strips=True):
    """Fachada moderna atrevida con tiras de neon horizontal/vertical y ventanas panoramicas."""
    items = []
    # Base tiras de neon horizontales
    for nz in neon_zs:
        items.append(("band", nz, nz + 2.6, neon_col))
    # Ventanas panoramicas amplias
    for wz in win_zs:
        for xf in xs_fracs:
            items.append(("win", width_px * xf, wz, 10.5, 10.5, {
                "frame": frame_col, "glass": glass_col, "mullion": False, "sill": False, "warm": 0.45,
            }))
    if door_x is not None:
        items.append(("door", width_px * door_x, 9.5, 15.0, {
            "color": shade_color(neon_col, 0.7), "frame": frame_col, "glass": True,
        }))

    if glow_strips:
        def draw_neon(img, w, h):
            d = ImageDraw.Draw(img)
            # Dos tiras verticales de acento neon en los bordes
            lw = max(2, int(1.4 * K))
            for xp in (int(2.2 * K), w - int(3.6 * K)):
                d.rectangle([xp, int(4 * K), xp + lw, h - int(3 * K)], fill=tuple(neon_col) + (235,))
            for nz in neon_zs:
                zy = int(h - (nz + 1.3) * K)
                d.line([0, zy, w, zy], fill=(255, 255, 255, 180), width=max(1, int(0.8 * K)))
        items.append(("fn", draw_neon))
    return facade(base_fn, items)


def _green_face(base_fn, wood_col, plant_col, win_zs, xs_fracs, width_px, door_x=None, ivy=True):
    """Fachada minimalista con amplios ventanales, lamas de madera y muros vegetales."""
    items = []
    for wz in win_zs:
        for xf in xs_fracs:
            items.append(("win", width_px * xf, wz, 11.5, 11.5, {
                "frame": (244, 246, 242), "glass": ((168, 222, 232), (96, 158, 178)),
                "mullion": False, "sill": False, "warm": 0.18,
            }))
    if door_x is not None:
        items.append(("door", width_px * door_x, 9.0, 15.0, {
            "color": wood_col, "frame": (242, 244, 240), "glass": True,
        }))

    def draw_bio(img, w, h):
        d = ImageDraw.Draw(img)
        # Lamas verticales de madera en esquina izquierda
        lam_x0 = int(1.8 * K)
        for i in range(3):
            lx = lam_x0 + i * int(2.6 * K)
            d.rectangle([lx, int(3 * K), lx + int(1.3 * K), h - int(2 * K)], fill=tuple(wood_col) + (245,))
        # Jardin vertical / macetero verde bajo ventanas o lateral
        if ivy:
            gx0 = w - int(11.0 * K)
            gx1 = w - int(2.2 * K)
            d.rectangle([gx0, int(6 * K), gx1, h - int(4 * K)], fill=tuple(plant_col) + (235,))
            light_p = tuple(min(255, c + 28) for c in plant_col) + (210,)
            for yy in range(int(8 * K), h - int(6 * K), max(4, int(3.8 * K))):
                d.ellipse([gx0 + 2, yy, gx1 - 2, yy + int(3.2 * K)], fill=light_p)
    items.append(("fn", draw_bio))
    return facade(base_fn, items)


def _basque_face(wall_fn, timber_col, shutter_col, floors, width_px, xs_fracs, door_x=None, stone_plinth=True):
    """Fachada colonial vasca (zocalo de piedra, pared encalada y entramado de madera visto)."""
    items = []
    if stone_plinth:
        items.append(("band", 0, 5.5, (148, 142, 134)))

    def draw_timber(img, w, h):
        d = ImageDraw.Draw(img)
        bw = max(2, int(1.6 * K))
        # Vigas horizontales por planta
        for fl in range(1, floors + 1):
            y = int(h - fl * FLOOR_H * K)
            d.rectangle([0, y - bw // 2, w, y + bw // 2], fill=tuple(timber_col) + (255,))
        # Postes verticales y aspas tradicionales vascas
        n_bays = max(2, int(width_px / 18.0))
        for i in range(n_bays + 1):
            px = int((w - bw) * i / n_bays)
            d.rectangle([px, 0, px + bw, h - int(5.5 * K)], fill=tuple(timber_col) + (255,))
        # Diagonal en la planta superior
        y_top = int(h - floors * FLOOR_H * K)
        y_bot = int(h - max(0, floors - 1) * FLOOR_H * K)
        d.line([0, y_bot, w // 3, y_top], fill=tuple(timber_col) + (255,), width=bw)
        d.line([w, y_bot, (2 * w) // 3, y_top], fill=tuple(timber_col) + (255,), width=bw)
    items.append(("fn", draw_timber))

    for fl in range(floors):
        zc = fl * FLOOR_H + 9.2
        for xf in xs_fracs:
            if fl == 0 and door_x is not None and abs(xf - door_x) < 0.16:
                continue
            items.append(("win", width_px * xf, zc, 7.2, 9.4, {
                "frame": (244, 240, 232), "shutter": shutter_col, "warm": 0.25,
            }))
    if door_x is not None:
        items.append(("door", width_px * door_x, 8.6, 14.5, {
            "color": timber_col, "frame": (176, 168, 156), "glass": False,
        }))
    return facade(wall_fn, items)


def _admin_face(wall_fn, trim_col, accent_col, glass_col, floors, width_px, xs_fracs, door_x=None, ribbon=True):
    """Fachada institucional administrativa: bandas corridas de cristal cívico, zócalo de granito y friso oficial."""
    items = [
        ("band", 0, 5.0, shade_color(trim_col, 0.72)),
        ("band", floors * FLOOR_H - 2.2, floors * FLOOR_H + 1.2, accent_col),
    ]

    def draw_civic(img, w, h):
        d = ImageDraw.Draw(img)
        if ribbon:
            # Franjas corridas institucionales por planta (distintas de ventanas residenciales)
            col_g0, col_g1 = glass_col
            for fl in range(floors):
                yb = int(h - (fl * FLOOR_H + 4.8) * K)
                yt = int(h - (fl * FLOOR_H + 13.4) * K)
                margin = int(3.2 * K)
                d.rectangle([margin, yt, w - margin, yb], fill=tuple(trim_col) + (255,))
                d.rectangle([margin + 2, yt + 2, w - margin - 2, yb - 2], fill=tuple(col_g1) + (255,))
                d.rectangle([margin + 2, yt + 2, w - margin - 2, (yt + yb) // 2], fill=tuple(col_g0) + (240,))
                # Parteluces verticales pesados de piedra/aluminio cada tramo
                n_mull = max(3, int(width_px / 11.0))
                mw = max(2, int(1.5 * K))
                for i in range(1, n_mull):
                    mx = margin + int((w - 2 * margin) * i / n_mull)
                    d.rectangle([mx - mw // 2, yt, mx + mw // 2, yb], fill=tuple(trim_col) + (255,))
        else:
            pw = max(2, int(1.8 * K))
            n = len(xs_fracs) + 1
            for i in range(n):
                px = int((w - pw) * i / max(1, n - 1))
                d.rectangle([px, int(2 * K), px + pw, h - int(5.0 * K)], fill=tuple(trim_col) + (235,))
    items.append(("fn", draw_civic))

    if not ribbon:
        for fl in range(floors):
            zc = fl * FLOOR_H + 9.2
            for xf in xs_fracs:
                if fl == 0 and door_x is not None and abs(xf - door_x) < 0.17:
                    continue
                items.append(("win", width_px * xf, zc, 7.6, 10.2, {
                    "frame": trim_col, "glass": glass_col, "mullion": True, "sill": True, "warm": 0.12,
                }))
    if door_x is not None:
        items.append(("door", width_px * door_x, 12.0, 14.5, {
            "color": (56, 66, 78), "frame": accent_col, "glass": True,
        }))
    return facade(wall_fn, items)


def _neon_bar(sp, x0, y0, x1, y1, z0, z1, col):
    sp.box(x0, y0, x1, y1, z0, z1, top=solid(col, 0.01),
           left=solid(col, 0.01), right=solid(shade_color(col, 0.88), 0.01), ao=False, shadow=False)


# ==============================================================================
# 1. VIVIENDA DE TURISMO (MIAMI BEACH ART DECO): Lv1 (2x2), Lv2 (3x3), Lv3 (4x4)
# ==============================================================================
TUR_PAL = [
    {"wall": (246, 242, 232), "neon": (40, 232, 255),  "roof": (232, 226, 214), "frame": (224, 228, 234), "glass": ((140, 236, 255), (42, 130, 186))},
    {"wall": (242, 232, 214), "neon": (255, 76, 186),  "roof": (228, 216, 198), "frame": (232, 222, 204), "glass": ((255, 178, 228), (156, 56, 138))},
    {"wall": (244, 240, 228), "neon": (66, 255, 172),  "roof": (226, 224, 212), "frame": (220, 226, 226), "glass": ((166, 255, 220), (42, 154, 120))},
    {"wall": (236, 222, 198), "neon": (255, 184, 54),  "roof": (222, 208, 184), "frame": (218, 202, 172), "glass": ((255, 224, 146), (176, 102, 42))},
]


def _tur_box(sp, box, floors, p, seed, door_x=0.50, z0=0.0):
    x0, y0, x1, y1 = box
    fh = z0 + floors * FLOOR_H + 3.0
    fw_l, fw_r = (x1 - x0) * EDGE, (y1 - y0) * EDGE
    xs = [0.24, 0.50, 0.76]
    nzs = [fl * FLOOR_H + 15.5 for fl in range(floors)]
    wzs = [fl * FLOOR_H + 9.0 for fl in range(floors)]
    fcol = p.get("frame", (224, 228, 234))
    lf = _neon_face(concrete(p["wall"], seed, 12), p["neon"], nzs, wzs, xs, fw_l, p["glass"], frame_col=fcol, door_x=door_x if z0 == 0 else None)
    rf = _neon_face(concrete(shade_color(p["wall"], 0.94), seed + 1, 12), p["neon"], nzs, wzs, [0.28, 0.72], fw_r, p["glass"], frame_col=fcol)
    sp.box(x0, y0, x1, y1, z0, fh, top=flat_roof(p["roof"], seed), left=lf, right=rf)
    # Corona neon en bordes de terraza + losa luminosa interior
    _neon_bar(sp, x0 - 0.01, y0 - 0.01, x1 + 0.01, y1 + 0.01, fh, fh + 2.2, p["neon"])
    sp.box(x0 + 0.05, y0 + 0.05, x1 - 0.05, y1 - 0.05, fh, fh + 2.4,
           top=flat_roof(p["roof"], seed + 9), left=p["roof"], right=shade_color(p["roof"], 0.88), ao=False, shadow=False)
    return fh + 2.4


def make_casa_turismo(lv, d_idx, c_idx):
    p = TUR_PAL[c_idx % len(TUR_PAL)]
    h_cap = [66, 92, 126][lv - 1]
    sp = Sprite(1, 1, h_cap)
    seed = 7100 + lv * 97 + d_idx * 19 + c_idx * 7
    _urban_lot(sp, (222, 214, 198), seed)
    # Terraza de piedra caliza clara + piscina turquesa luminosa delantera
    sp.path(0.10, 0.76, 0.90, 0.96, paving((236, 228, 212), seed, 5.0))
    sp.path(0.60, 0.83, 0.86, 0.94, solid((54, 214, 232), 0.04, seed + 5), border=((244, 240, 230), 1.2))
    if lv == 1:
        if d_idx == 0:
            fh = _tur_box(sp, (0.16, 0.16, 0.84, 0.76), 1, p, seed, door_x=0.50)
            # Marquesina luminosa inclinada + cartel neon en azotea
            _neon_bar(sp, 0.30, 0.76, 0.70, 0.88, 14.5, 17.5, p["neon"])
            sp.box(0.28, 0.28, 0.72, 0.44, fh, fh + 9.0, top=p["neon"], left=p["neon"], right=shade_color(p["neon"], 0.8), ao=False, shadow=False)
        else:
            fh = _tur_box(sp, (0.14, 0.18, 0.68, 0.76), 1, p, seed, door_x=0.45)
            fh2 = _tur_box(sp, (0.52, 0.22, 0.88, 0.72), 1, p, seed + 3, door_x=None, z0=4.0)
            _neon_bar(sp, 0.60, 0.36, 0.80, 0.56, fh2, fh2 + 6.0, p["neon"])
        bush(sp, 0.14, 0.84, 4.2, (58, 172, 106), seed)
    elif lv == 2:
        if d_idx == 0:
            fh = _tur_box(sp, (0.14, 0.14, 0.86, 0.78), 2, p, seed, door_x=0.50)
            _neon_bar(sp, 0.26, 0.78, 0.74, 0.90, 14.5, 17.0, p["neon"])
            sp.box(0.24, 0.26, 0.76, 0.58, fh, fh + 7.5, top=flat_roof(p["wall"], seed + 2), left=p["neon"], right=shade_color(p["neon"], 0.85), ao=False, shadow=False)
        elif d_idx == 1:
            z1 = _tur_box(sp, (0.22, 0.22, 0.78, 0.78), 1, p, seed, door_x=0.50)
            fh = _tur_box(sp, (0.10, 0.12, 0.90, 0.80), 1, p, seed + 4, door_x=None, z0=z1)
            sp.cylinder(0.50, 0.46, fh, 10.0, 5.0, p["neon"], shadow=False)
        else:
            _tur_box(sp, (0.12, 0.14, 0.56, 0.78), 2, p, seed, door_x=0.50)
            fh2 = _tur_box(sp, (0.50, 0.24, 0.88, 0.78), 1, p, seed + 5, door_x=0.50)
            _neon_bar(sp, 0.54, 0.36, 0.84, 0.66, fh2, fh2 + 5.0, p["neon"])
        lamp(sp, 0.10, 0.92, 18, glow=p["neon"])
    else:
        if d_idx == 0:
            fh = _tur_box(sp, (0.14, 0.14, 0.86, 0.80), 3, p, seed, door_x=0.50)
            sp.box(0.26, 0.26, 0.74, 0.66, fh, fh + 11.0, top=p["neon"], left=p["wall"], right=shade_color(p["wall"], 0.85), ao=False, shadow=False)
            sp.cylinder(0.50, 0.46, fh + 11.0, 1.4, 16.0, p["neon"], shadow=False)
        elif d_idx == 1:
            z1 = _tur_box(sp, (0.12, 0.14, 0.88, 0.80), 2, p, seed, door_x=0.50)
            fh = _tur_box(sp, (0.20, 0.18, 0.84, 0.74), 1, p, seed + 3, door_x=None, z0=z1)
            _neon_bar(sp, 0.24, 0.28, 0.78, 0.54, fh, fh + 6.0, p["neon"])
        elif d_idx == 2:
            t3 = _tur_box(sp, (0.12, 0.14, 0.58, 0.80), 3, p, seed, door_x=0.50)
            _tur_box(sp, (0.54, 0.20, 0.88, 0.80), 2, p, seed + 2, door_x=0.50)
            _neon_bar(sp, 0.18, 0.24, 0.52, 0.64, t3, t3 + 8.0, p["neon"])
        else:
            fh = _tur_box(sp, (0.12, 0.12, 0.88, 0.82), 3, p, seed, door_x=0.50)
            sp.cylinder(0.50, 0.46, fh, 14.0, 6.0, p["wall"], band=(2.0, 4.5, p["neon"]), top_color=p["neon"], shadow=False)
        lamp(sp, 0.08, 0.92, 19, glow=p["neon"])
        lamp(sp, 0.92, 0.92, 19, glow=p["neon"])
    return sp


# ==============================================================================
# 2. VIVIENDA GREEN (ECOLOGICA): Lv1 (2x2), Lv2 (3x3), Lv3 (4x4)
# ==============================================================================
GREEN_PAL = [
    {"wall": (244, 246, 242), "wood": (168, 122, 74), "plant": (72, 162, 78), "roof": (92, 168, 84)},
    {"wall": (228, 224, 212), "wood": (146, 114, 78), "plant": (62, 148, 88), "roof": (84, 152, 78)},
    {"wall": (218, 228, 214), "wood": (134, 108, 72), "plant": (56, 138, 70), "roof": (78, 146, 92)},
    {"wall": (196, 206, 200), "wood": (158, 118, 68), "plant": (82, 174, 86), "roof": (98, 172, 82)},
]


def _eco_box(sp, box, floors, p, seed, door_x=0.50, z0=0.0):
    x0, y0, x1, y1 = box
    fh = z0 + floors * FLOOR_H + 2.0
    fw_l, fw_r = (x1 - x0) * EDGE, (y1 - y0) * EDGE
    xs = [0.26, 0.54]
    wzs = [fl * FLOOR_H + 9.2 for fl in range(floors)]
    lf = _green_face(stucco(p["wall"], seed), p["wood"], p["plant"], wzs, xs, fw_l, door_x=door_x if z0 == 0 else None)
    rf = _green_face(stucco(shade_color(p["wall"], 0.94), seed + 1), p["wood"], p["plant"], wzs, [0.30, 0.68], fw_r, ivy=True)
    sp.box(x0, y0, x1, y1, z0, fh, top=grass_top(p["roof"], seed), left=lf, right=rf)
    # Paneles solares inclinados sobre un lado del techo verde
    sp.box(x0 + 0.06, y0 + 0.06, x0 + (x1 - x0) * 0.45, y0 + (y1 - y0) * 0.40, fh, fh + 3.0,
           top=solid((42, 82, 136), 0.03), left=solid((60, 70, 82)), right=solid((46, 56, 68)), ao=False, shadow=False)
    return fh


def make_casa_green(lv, d_idx, c_idx):
    p = GREEN_PAL[c_idx % len(GREEN_PAL)]
    h_cap = [56, 80, 108][lv - 1]
    sp = Sprite(1, 1, h_cap)
    seed = 7300 + lv * 97 + d_idx * 19 + c_idx * 7
    _lawn(sp, seed)
    sp.path(0.38, 0.72, 0.56, 1.0, paving((212, 208, 196), seed, 4.0))
    if lv == 1:
        if d_idx == 0:
            fh = _eco_box(sp, (0.18, 0.18, 0.82, 0.74), 1, p, seed, door_x=0.45)
            bush(sp, 0.68, 0.48, 5.2, p["plant"], seed, z=fh, shadow=False)
            tree(sp, 0.86, 0.24, 0.78, seed + 1)
        else:
            # Diseno 2: Refugio ecologico en L con lucernario elevado de madera, pergola abierta y pino
            # Volumen alto trasero con ventanales tipo invernadero
            fh_hi = _eco_box(sp, (0.14, 0.14, 0.64, 0.68), 1, p, seed + 10, door_x=None)
            sp.box(0.18, 0.18, 0.60, 0.62, fh_hi, fh_hi + 8.5,
                   top=grass_top(p["roof"], seed + 11),
                   left=solid((132, 198, 214)), right=solid((86, 148, 168)), ao=False, shadow=False)
            # Ala baja delantera derecha + terraza de madera
            _eco_box(sp, (0.56, 0.24, 0.88, 0.74), 1, p, seed + 12, door_x=0.50)
            # Pergola abierta de madera sobre deck frontal izquierdo
            sp.box(0.16, 0.68, 0.56, 0.88, 0, 2.2, top=solid(p["wood"]), left=solid(shade_color(p["wood"], 0.85)), right=solid(shade_color(p["wood"], 0.75)), ao=False)
            for px in (0.20, 0.52):
                sp.cylinder(px, 0.84, 2.2, 1.3, 12.0, p["wood"], shadow=False)
            for py in (0.72, 0.78, 0.84):
                sp.box(0.18, py - 0.015, 0.54, py + 0.015, 13.5, 15.2, top=p["wood"], left=p["wood"], right=shade_color(p["wood"], 0.8), ao=False, shadow=False)
            bush(sp, 0.34, 0.80, 4.4, p["plant"], seed + 13, z=2.2, shadow=False)
            pine(sp, 0.88, 0.84, 0.62)
            flowers(sp, 0.66, 0.84, 6, seed=seed)
    elif lv == 2:
        if d_idx == 0:
            z1 = _eco_box(sp, (0.14, 0.16, 0.86, 0.78), 1, p, seed, door_x=0.45)
            fh = _eco_box(sp, (0.16, 0.16, 0.68, 0.66), 1, p, seed + 3, door_x=None, z0=z1)
            bush(sp, 0.78, 0.62, 5.4, p["plant"], seed + 4, z=z1, shadow=False)
            bush(sp, 0.52, 0.44, 5.0, p["plant"], seed + 5, z=fh, shadow=False)
        elif d_idx == 1:
            fh = _eco_box(sp, (0.14, 0.16, 0.64, 0.78), 2, p, seed, door_x=0.50)
            _eco_box(sp, (0.58, 0.26, 0.88, 0.78), 1, p, seed + 2, door_x=None)
            tree(sp, 0.74, 0.54, 0.65, seed + 5, z=FLOOR_H + 2.0)
        else:
            fh = _eco_box(sp, (0.14, 0.16, 0.86, 0.76), 2, p, seed, door_x=0.50)
            for bx, by in ((0.64, 0.34), (0.72, 0.56), (0.54, 0.60)):
                bush(sp, bx, by, 4.4, p["plant"], seed + int(bx * 20), z=fh, shadow=False)
        tree(sp, 0.12, 0.86, 0.68, seed + 8)
    else:
        if d_idx == 0:
            z1 = _eco_box(sp, (0.12, 0.14, 0.88, 0.82), 1, p, seed, door_x=0.45)
            z2 = _eco_box(sp, (0.16, 0.16, 0.78, 0.74), 1, p, seed + 2, door_x=None, z0=z1)
            fh = _eco_box(sp, (0.22, 0.18, 0.66, 0.62), 1, p, seed + 4, door_x=None, z0=z2)
            bush(sp, 0.80, 0.66, 5.2, p["plant"], seed + 5, z=z1, shadow=False)
            bush(sp, 0.70, 0.58, 4.8, p["plant"], seed + 6, z=z2, shadow=False)
            bush(sp, 0.50, 0.44, 5.0, p["plant"], seed + 7, z=fh, shadow=False)
        elif d_idx == 1:
            fh = _eco_box(sp, (0.12, 0.14, 0.60, 0.80), 3, p, seed, door_x=0.50)
            fh2 = _eco_box(sp, (0.54, 0.22, 0.88, 0.80), 2, p, seed + 3, door_x=0.50)
            tree(sp, 0.72, 0.50, 0.65, seed + 6, z=fh2)
            bush(sp, 0.42, 0.50, 5.0, p["plant"], seed + 7, z=fh, shadow=False)
        elif d_idx == 2:
            z1 = _eco_box(sp, (0.18, 0.18, 0.82, 0.78), 2, p, seed, door_x=0.45)
            fh = _eco_box(sp, (0.10, 0.12, 0.88, 0.82), 1, p, seed + 2, door_x=None, z0=z1)
            tree(sp, 0.68, 0.54, 0.70, seed + 5, z=fh)
        else:
            fh = _eco_box(sp, (0.12, 0.14, 0.88, 0.80), 3, p, seed, door_x=0.50)
            sp.box(0.46, 0.30, 0.82, 0.72, fh, fh + 6.5, top=grass_top(p["roof"], seed + 9),
                   left=solid(p["wood"]), right=solid(shade_color(p["wood"], 0.85)), ao=False, shadow=False)
            bush(sp, 0.64, 0.52, 4.8, p["plant"], seed + 9, z=fh + 6.5, shadow=False)
        tree(sp, 0.88, 0.88, 0.65, seed + 12)
    return sp


# ==============================================================================
# 3. VIVIENDA CLASICA (COLONIAL VASCA): Lv1 (2x2), Lv2 (3x3), Lv3 (4x4)
# ==============================================================================
VASCA_PAL = [
    {"wall": (246, 240, 228), "timber": (132, 42, 34), "shutter": (146, 46, 38), "roof": (166, 72, 50)},
    {"wall": (242, 238, 224), "timber": (44, 92, 56),  "shutter": (48, 102, 62), "roof": (152, 66, 46)},
    {"wall": (244, 240, 230), "timber": (44, 68, 108), "shutter": (52, 78, 122), "roof": (176, 86, 56)},
    {"wall": (236, 222, 198), "timber": (108, 66, 40), "shutter": (124, 72, 42), "roof": (142, 58, 42)},
]


def _basque_box(sp, box, floors, p, seed, door_x=0.50, ridge="x", rise=15.0):
    x0, y0, x1, y1 = box
    fh = floors * FLOOR_H + 3.0
    fw_l, fw_r = (x1 - x0) * EDGE, (y1 - y0) * EDGE
    xs = [0.22, 0.50, 0.78]
    wfn = lambda s: stucco(p["wall"], s)
    lf = _basque_face(wfn(seed), p["timber"], p["shutter"], floors, fw_l, xs, door_x=door_x)
    rf = _basque_face(wfn(seed + 1), p["timber"], p["shutter"], floors, fw_r, [0.26, 0.74], door_x=None)
    sp.box(x0, y0, x1, y1, 0, fh, top=False, left=lf, right=rf)
    sp.gable(x0, y0, x1, y1, fh, rise, clay_tile(p["roof"], 7, 5, seed), wfn(seed + 2), ridge=ridge, ov=0.08)
    return fh + rise


def make_casa_clasica(lv, d_idx, c_idx):
    p = VASCA_PAL[c_idx % len(VASCA_PAL)]
    h_cap = [64, 86, 118][lv - 1]
    sp = Sprite(1, 1, h_cap)
    seed = 7500 + lv * 97 + d_idx * 19 + c_idx * 7
    _lawn(sp, seed)
    sp.path(0.36, 0.74, 0.56, 1.0, paving((196, 188, 174), seed, 4.0))
    if lv == 1:
        if d_idx == 0:
            # Diseno 1: Caserio vasco tradicional (soportal delantero porticado + fronton triangular entramado + jardineras)
            fh = _basque_box(sp, (0.14, 0.16, 0.86, 0.72), 1, p, seed, door_x=0.50, ridge="y", rise=18.5)
            # Soportal delantero de piedra y madera con 3 postes tradicionales
            sp.box(0.20, 0.72, 0.80, 0.86, 0, 2.0, top=solid((164, 156, 144)), left=solid((138, 130, 120)), right=solid((120, 114, 104)), ao=False)
            for px in (0.24, 0.50, 0.76):
                sp.box(px - 0.025, 0.81, px + 0.025, 0.85, 2.0, 13.5, top=p["timber"], left=p["timber"], right=shade_color(p["timber"], 0.8), ao=False)
            # Tejadillo inclinado / balcon sobre el soportal
            sp.box(0.18, 0.72, 0.82, 0.87, 13.0, 15.2, top=clay_tile(p["roof"], 7, 5, seed + 1), left=p["timber"], right=shade_color(p["timber"], 0.85), ao=False)
            # Jardinera corrida con flores vascas
            flowers(sp, 0.36, 0.86, 5, colors=((218, 52, 52), (248, 244, 236)), spread=0.08, seed=seed, z=11.0)
            flowers(sp, 0.64, 0.86, 5, colors=((218, 52, 52), (248, 244, 236)), spread=0.08, seed=seed + 2, z=11.0)
            chimney(sp, 0.68, 0.32, fh - 4, 12, (162, 90, 68))
        else:
            # Diseno 2: Casona colonial indiana en L con torreon esquinero a cuatro aguas y galeria porticada
            # Cuerpo principal colonial horizontal con teja
            _basque_box(sp, (0.16, 0.24, 0.88, 0.76), 1, p, seed + 5, door_x=0.62, ridge="x", rise=12.0)
            # Torreon esquinero elevado a cuatro aguas (estilo palacete colonial vasco)
            wfn = lambda s: stucco(p["wall"], s)
            tw_l = _basque_face(wfn(seed + 7), p["timber"], p["shutter"], 2, 0.42 * EDGE, [0.30, 0.70])
            tw_r = _basque_face(wfn(seed + 8), p["timber"], p["shutter"], 2, 0.42 * EDGE, [0.30, 0.70])
            t_top = 28.0
            sp.box(0.14, 0.14, 0.56, 0.56, 0, t_top, top=False, left=tw_l, right=tw_r)
            sp.pyramid(0.14, 0.14, 0.56, 0.56, t_top, 14.0, clay_tile(p["roof"], 6, 4, seed + 9), ov=0.08)
            sp.cylinder(0.35, 0.35, t_top + 13.5, 1.2, 7.0, p["timber"], top_color=(230, 198, 96), shadow=False)
            # Galeria / veranda colonial delantera en L
            sp.box(0.20, 0.76, 0.86, 0.87, 0, 1.8, top=solid((186, 174, 156)), left=solid((152, 142, 126)), right=solid((132, 122, 108)), ao=False)
            for px in (0.24, 0.44, 0.64, 0.82):
                sp.box(px - 0.02, 0.82, px + 0.02, 0.86, 1.8, 12.0, top=p["timber"], left=p["timber"], right=shade_color(p["timber"], 0.8), ao=False)
            sp.box(0.18, 0.76, 0.87, 0.87, 11.8, 13.8, top=clay_tile(p["roof"], 7, 5, seed + 6), left=p["timber"], right=shade_color(p["timber"], 0.85), ao=False)
            tree(sp, 0.88, 0.18, 0.62, seed + 12)
        bush(sp, 0.12, 0.82, 4.2, (64, 146, 72), seed)
    elif lv == 2:
        if d_idx == 0:
            fh = _basque_box(sp, (0.14, 0.18, 0.86, 0.74), 2, p, seed, door_x=0.50, ridge="x", rise=16.0)
            # Galeria madera en planta alta
            sp.box(0.22, 0.74, 0.76, 0.82, FLOOR_H + 1, FLOOR_H + 5, top=solid(p["timber"]), left=solid(p["timber"]), right=solid(shade_color(p["timber"], 0.85)), ao=False)
            chimney(sp, 0.68, 0.34, fh - 5, 12, (162, 90, 68))
        elif d_idx == 1:
            fh = _basque_box(sp, (0.14, 0.18, 0.62, 0.76), 2, p, seed, door_x=0.50, ridge="y", rise=15.0)
            _basque_box(sp, (0.54, 0.26, 0.88, 0.76), 1, p, seed + 3, door_x=None, ridge="x", rise=12.0)
            chimney(sp, 0.36, 0.34, fh - 5, 12, (162, 90, 68))
        else:
            fh = _basque_box(sp, (0.14, 0.16, 0.86, 0.76), 2, p, seed, door_x=0.45, ridge="y", rise=16.0)
            chimney(sp, 0.34, 0.34, fh - 5, 12, (162, 90, 68))
            flowers(sp, 0.70, 0.86, 8, seed=seed)
        tree(sp, 0.88, 0.20, 0.72, seed + 4)
    else:
        if d_idx == 0:
            fh = _basque_box(sp, (0.12, 0.16, 0.88, 0.76), 3, p, seed, door_x=0.50, ridge="x", rise=18.0)
            sp.box(0.22, 0.76, 0.78, 0.84, FLOOR_H * 2, FLOOR_H * 2 + 5, top=solid(p["timber"]), left=solid(p["timber"]), right=solid(shade_color(p["timber"], 0.85)), ao=False)
            chimney(sp, 0.34, 0.34, fh - 5, 13, (162, 90, 68))
            chimney(sp, 0.68, 0.34, fh - 5, 13, (162, 90, 68))
        elif d_idx == 1:
            _basque_box(sp, (0.12, 0.16, 0.88, 0.78), 2, p, seed, door_x=0.50, ridge="x", rise=14.0)
            # Torreon central 3 plantas
            fh = _basque_box(sp, (0.30, 0.24, 0.70, 0.68), 3, p, seed + 4, door_x=None, ridge="y", rise=14.0)
            chimney(sp, 0.50, 0.40, fh - 4, 12, (162, 90, 68))
        elif d_idx == 2:
            fh = _basque_box(sp, (0.12, 0.14, 0.60, 0.80), 3, p, seed, door_x=0.50, ridge="y", rise=16.0)
            _basque_box(sp, (0.52, 0.22, 0.88, 0.78), 2, p, seed + 3, door_x=0.50, ridge="x", rise=14.0)
            chimney(sp, 0.34, 0.32, fh - 5, 12, (162, 90, 68))
        else:
            fh = _basque_box(sp, (0.12, 0.16, 0.88, 0.76), 3, p, seed, door_x=0.50, ridge="y", rise=17.0)
            sp.box(0.20, 0.76, 0.80, 0.83, FLOOR_H + 1, FLOOR_H + 4.5, top=solid(p["timber"]), left=solid(p["timber"]), right=solid(shade_color(p["timber"], 0.85)), ao=False)
            sp.box(0.20, 0.76, 0.80, 0.83, FLOOR_H * 2 + 1, FLOOR_H * 2 + 4.5, top=solid(p["timber"]), left=solid(p["timber"]), right=solid(shade_color(p["timber"], 0.85)), ao=False)
            chimney(sp, 0.68, 0.36, fh - 5, 13, (162, 90, 68))
        fence_line(sp, (0.08, 0.94), (0.32, 0.94), 5.0, color=p["timber"])
    return sp


# ==============================================================================
# 4. OFICINA FUTURISTA (TELECOMUNICACIONES): Lv1 = 9 plantas, Lv2 = 15 plantas
#    Disenos redondos esbeltos y futuristas
# ==============================================================================
FUT_PAL = [
    {"body": (176, 198, 218), "glass": (86, 176, 224),  "ring": (68, 232, 255), "top": (212, 226, 238)},
    {"body": (182, 174, 214), "glass": (118, 92, 186),  "ring": (214, 122, 255), "top": (218, 210, 236)},
    {"body": (172, 206, 196), "glass": (66, 158, 138),  "ring": (78, 242, 188), "top": (210, 232, 224)},
    {"body": (84, 92, 108),   "glass": (162, 148, 104), "ring": (255, 206, 78),  "top": (122, 130, 146)},
]


def _cyl_curtain_drum(sp, cx, cy, z, rpx, hpx, p, fl=0, shadow=False):
    """Dibuja un tambor acristalado con parteluces oscuros y paneles curvos contrastados."""
    c = sp.P(cx, cy, z)
    rx, ry, H = rpx * K, rpx * K * 0.5, hpx * K
    x0, x1 = int(c[0] - rx - 2), int(c[0] + rx + 2)
    y0, y1 = int(c[1] - H - ry - 2), int(c[1] + ry + 2)
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = np.clip((xx + x0 - c[0]) / rx, -1.0, 1.0)
    ang = np.arcsin(u)
    lam = np.clip(np.cos(ang + 0.55), 0.0, 1.0)
    sh = 0.54 + 0.58 * lam

    y_bot = c[1] + ry * np.sqrt(np.clip(1.0 - u * u, 0.0, 1.0))
    z_cyl = (y_bot - (yy + y0)) / K

    n_panes = max(6, int(round(rpx * 0.40)))
    pane_pos = ((ang + math.pi * 0.5) / math.pi) * n_panes
    pane_idx = np.floor(pane_pos)
    pane_u = pane_pos - pane_idx
    cos_a = np.maximum(0.32, np.cos(ang))
    mullion_w = np.clip(0.16 + 0.35 / np.maximum(6.0, rpx * cos_a), 0.18, 0.38)
    is_mullion = (pane_u < mullion_w * 0.5) | (pane_u > 1.0 - mullion_w * 0.5)
    is_spandrel = (z_cyl < 1.8) | (z_cyl > hpx - 1.3)
    is_frame = is_mullion | is_spandrel

    g_base = np.array(p["glass"][:3], dtype=np.float32) / 255.0
    g_lit = np.clip(g_base * 1.38 + 0.12, 0.0, 1.0)
    g_bot = np.clip(g_base * 0.84, 0.0, 1.0)
    vt = np.clip((z_cyl - 1.8) / max(1.0, hpx - 3.1), 0.0, 1.0)
    glass_rgb = g_bot[None, None, :] * (1.0 - vt[..., None]) + g_lit[None, None, :] * vt[..., None]
    glint = ((pane_u > 0.22) & (pane_u < 0.52) & (vt > 0.35)).astype(np.float32)
    pane_alt = (((pane_idx.astype(np.int32) + fl * 3) % 3) == 0).astype(np.float32)
    glass_rgb = np.clip(glass_rgb * (1.0 + 0.10 * pane_alt[..., None]) + 0.16 * glint[..., None], 0.0, 1.0)

    mull_rgb = np.array(shade_color(p["body"], 0.42)[:3], dtype=np.float32) / 255.0
    under_rgb = np.array(shade_color(p["body"], 0.28)[:3], dtype=np.float32) / 255.0
    frame_rgb = np.where((z_cyl > hpx - 1.3)[..., None], under_rgb[None, None, :], mull_rgb[None, None, :])
    rgb = np.where(is_frame[..., None], frame_rgb, glass_rgb) * sh[..., None]

    body = np.zeros((h, w, 4), dtype=np.float32)
    body[..., :3] = np.clip(rgb, 0.0, 1.0)
    dy = (yy + y0) - c[1]
    in_x = np.abs(xx + x0 - c[0]) <= rx
    bottom = (dy / ry) ** 2 + ((xx + x0 - c[0]) / rx) ** 2 <= 1.0
    mid = (dy <= 0.0) & (dy >= -H)
    body[..., 3] = (in_x & (mid | ((dy > 0.0) & bottom))).astype(np.float32)

    tc = c + np.array([0.0, -H])
    top = ((((yy + y0) - tc[1]) / ry) ** 2 + ((xx + x0 - tc[0]) / rx) ** 2) <= 1.0
    tcol = np.array(p["top"][:3], dtype=np.float32) / 255.0
    body[top, :3] = tcol[None, :]
    body[top, 3] = 1.0

    px0, py0 = max(0, x0), max(0, y0)
    body = body[py0 - y0:, px0 - x0:][:max(0, sp.H - py0), :max(0, sp.W - px0)]
    if body.shape[0] <= 0 or body.shape[1] <= 0:
        return
    region = sp.img.crop((px0, py0, px0 + body.shape[1], py0 + body.shape[0]))
    sp.img.paste(Image.alpha_composite(region, to_img(body)), (px0, py0))
    if shadow:
        sp.add_shadow_ellipse(c[0], c[1], rx, ry, hpx)


def _cyl_cornice_ring(sp, cx, cy, z, rpx, hpx, edge_col, top_col, accent_col=None):
    """Dibuja un anillo de cornisa metalico saliente siguiendo la curvatura 3D exacta del cilindro."""
    c = sp.P(cx, cy, z)
    rx, ry, H = rpx * K, rpx * K * 0.5, hpx * K
    x0, x1 = int(c[0] - rx - 2), int(c[0] + rx + 2)
    y0, y1 = int(c[1] - H - ry - 2), int(c[1] + ry + 2)
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    u = np.clip((xx + x0 - c[0]) / rx, -1.0, 1.0)
    lam = np.clip(np.cos(np.arcsin(u) + 0.55), 0.0, 1.0)
    sh = 0.52 + 0.60 * lam

    y_bot = c[1] + ry * np.sqrt(np.clip(1.0 - u * u, 0.0, 1.0))
    z_cyl = (y_bot - (yy + y0)) / K

    ec = np.array(edge_col[:3], dtype=np.float32) / 255.0
    dark_ec = np.array(shade_color(edge_col, 0.62)[:3], dtype=np.float32) / 255.0
    rgb = np.where((z_cyl < 0.85)[..., None], dark_ec[None, None, :], ec[None, None, :])
    if accent_col is not None:
        ac = np.array(accent_col[:3], dtype=np.float32) / 255.0
        mid = (z_cyl >= 0.85) & (z_cyl <= hpx - 0.85)
        rgb = np.where(mid[..., None], ac[None, None, :], rgb) * np.where(mid[..., None], 0.78 + 0.30 * lam[..., None], sh[..., None])
    else:
        hi_ec = np.array(shade_color(top_col, 1.06)[:3], dtype=np.float32) / 255.0
        mid = (z_cyl >= 0.9) & (z_cyl <= hpx - 0.8)
        rgb = np.where(mid[..., None], hi_ec[None, None, :], rgb) * sh[..., None]

    body = np.zeros((h, w, 4), dtype=np.float32)
    body[..., :3] = np.clip(rgb, 0.0, 1.0)
    dy = (yy + y0) - c[1]
    in_x = np.abs(xx + x0 - c[0]) <= rx
    bottom = (dy / ry) ** 2 + ((xx + x0 - c[0]) / rx) ** 2 <= 1.0
    mid_y = (dy <= 0.0) & (dy >= -H)
    body[..., 3] = (in_x & (mid_y | ((dy > 0.0) & bottom))).astype(np.float32)

    tc = c + np.array([0.0, -H])
    top = ((((yy + y0) - tc[1]) / ry) ** 2 + ((xx + x0 - tc[0]) / rx) ** 2) <= 1.0
    tcol = np.array(top_col[:3], dtype=np.float32) / 255.0
    grad = 0.92 + 0.14 * (1.0 - np.clip(((xx + x0 - tc[0]) / rx + 1.0) * 0.5, 0.0, 1.0))
    body[top, :3] = np.clip(tcol[None, :] * grad[top][:, None], 0.0, 1.0)
    body[top, 3] = 1.0

    px0, py0 = max(0, x0), max(0, y0)
    body = body[py0 - y0:, px0 - x0:][:max(0, sp.H - py0), :max(0, sp.W - px0)]
    if body.shape[0] <= 0 or body.shape[1] <= 0:
        return
    region = sp.img.crop((px0, py0, px0 + body.shape[1], py0 + body.shape[0]))
    sp.img.paste(Image.alpha_composite(region, to_img(body)), (px0, py0))


def _cyl_floor_stack(sp, cx, cy, z0, rpx, n_floors, p, taper=0.0, ring_every=1):
    """Dibuja un fuste cilindrico esbelto con ventanales curvos y cornisa metalica saliente en CADA planta."""
    z = z0
    h_slab = 3.2
    h_glass = FLOOR_H - h_slab
    ring_top = shade_color(p["top"], 1.14)
    ring_edge = shade_color(p["top"], 1.02)
    for fl in range(n_floors):
        r_now = rpx * (1.0 - taper * (fl / max(1, n_floors)))
        _cyl_curtain_drum(sp, cx, cy, z, r_now, h_glass, p, fl=fl, shadow=(fl == 0 and z <= 0.01))
        accent = p["ring"] if (fl % ring_every == 0) else None
        _cyl_cornice_ring(sp, cx, cy, z + h_glass, r_now + 1.15, h_slab, ring_edge, ring_top, accent_col=accent)
        z += FLOOR_H
    return z


def make_oficina_futurista(lv, d_idx, c_idx):
    p = FUT_PAL[c_idx % len(FUT_PAL)]
    floors = 9 if lv == 1 else 15
    canvas_h = 225 if lv == 1 else 345
    sp = Sprite(1, 1, canvas_h)
    seed = 7700 + lv * 97 + d_idx * 19 + c_idx * 7
    _plaza_lot(sp, seed)

    if lv == 1:
        # 9 plantas (aprox 153 px + antena)
        if d_idx == 0:
            # Diseno 1: Torre cilindrica esbelta ahusada de 9 plantas + anillo de enlace + aguja
            _cyl_curtain_drum(sp, 0.50, 0.50, 0.0, 25.0, 9.0, p, fl=0, shadow=True)
            _cyl_cornice_ring(sp, 0.50, 0.50, 9.0, 26.2, 3.0, shade_color(p["top"], 1.02), shade_color(p["top"], 1.14), accent_col=p["ring"])
            top = _cyl_floor_stack(sp, 0.50, 0.50, 12.0, 21.0, 8, p, taper=0.22, ring_every=2)
            sp.cylinder(0.50, 0.50, top, 19.0, 6.0, p["body"], top_color=p["ring"], shadow=False)
            sp.cylinder(0.50, 0.50, top + 6.0, 1.4, 24.0, (228, 236, 244), top_color=p["ring"], shadow=False)
        elif d_idx == 1:
            # Diseno 2: Torre doble cilindrica asimetrica (fuste 9 plantas + capsula anexa 5 plantas)
            top2 = _cyl_floor_stack(sp, 0.68, 0.44, 0.0, 14.5, 5, p, taper=0.05, ring_every=2)
            top = _cyl_floor_stack(sp, 0.42, 0.54, 0.0, 20.0, 9, p, taper=0.14, ring_every=1)
            sp.cylinder(0.68, 0.44, top2, 6.0, 5.0, p["ring"], shadow=False)
            sp.cylinder(0.42, 0.54, top, 1.3, 22.0, (228, 236, 244), top_color=p["ring"], shadow=False)
        else:
            # Diseno 3: Torre reloj de arena / cintura luminosa de 9 plantas
            z1 = _cyl_floor_stack(sp, 0.50, 0.50, 0.0, 23.0, 4, p, taper=0.26, ring_every=1)
            z2 = _cyl_floor_stack(sp, 0.50, 0.50, z1, 15.5, 2, p, taper=-0.12, ring_every=1)
            top = _cyl_floor_stack(sp, 0.50, 0.50, z2, 20.5, 3, p, taper=0.18, ring_every=1)
            sp.cylinder(0.50, 0.50, top, 10.0, 7.0, p["body"], top_color=p["ring"], shadow=False)
            sp.cylinder(0.50, 0.50, top + 7.0, 1.4, 22.0, (228, 236, 244), top_color=p["ring"], shadow=False)
    else:
        # 15 plantas (aprox 255 px + antena)
        if d_idx == 0:
            # Diseno 1: Gran aguja cilindrica ahusada de 15 plantas con anillos de telecom
            _cyl_curtain_drum(sp, 0.50, 0.50, 0.0, 26.0, 12.8, p, fl=0, shadow=True)
            _cyl_cornice_ring(sp, 0.50, 0.50, 12.8, 27.2, 3.2, shade_color(p["top"], 1.02), shade_color(p["top"], 1.14), accent_col=p["ring"])
            top = _cyl_floor_stack(sp, 0.50, 0.50, 16.0, 22.5, 14, p, taper=0.34, ring_every=2)
            sp.cylinder(0.50, 0.50, top, 21.0, 7.0, p["body"], band=(2.0, 5.0, p["ring"]), top_color=p["top"], shadow=False)
            sp.cylinder(0.50, 0.50, top + 7.0, 1.6, 32.0, (232, 240, 248), top_color=p["ring"], shadow=False)
        elif d_idx == 1:
            # Diseno 2: Tambores cilindricos escalonados (5 + 5 + 5 = 15 plantas) + domo cristal
            z1 = _cyl_floor_stack(sp, 0.50, 0.50, 0.0, 25.0, 5, p, taper=0.05, ring_every=2)
            z2 = _cyl_floor_stack(sp, 0.50, 0.50, z1, 20.5, 5, p, taper=0.05, ring_every=2)
            top = _cyl_floor_stack(sp, 0.50, 0.50, z2, 16.0, 5, p, taper=0.08, ring_every=1)
            sp.blob(0.50, 0.50, top + 1.0, 14.0, p["glass"], 0.72, seed, shadow=False, specular=0.45)
            sp.cylinder(0.50, 0.50, top + 12.0, 1.5, 28.0, (232, 240, 248), top_color=p["ring"], shadow=False)
        elif d_idx == 2:
            # Diseno 3: Haz tricilindrico futurista (central 15p + 10p + 7p)
            _cyl_floor_stack(sp, 0.70, 0.36, 0.0, 12.5, 7, p, taper=0.08, ring_every=2)
            _cyl_floor_stack(sp, 0.32, 0.66, 0.0, 13.5, 10, p, taper=0.10, ring_every=2)
            top = _cyl_floor_stack(sp, 0.50, 0.50, 0.0, 19.5, 15, p, taper=0.20, ring_every=2)
            sp.cylinder(0.50, 0.50, top, 1.5, 30.0, (232, 240, 248), top_color=p["ring"], shadow=False)
        else:
            # Diseno 4: Torre de observacion orbital (disco amplio en planta 13 de 15 plantas)
            z1 = _cyl_floor_stack(sp, 0.50, 0.50, 0.0, 19.5, 12, p, taper=0.15, ring_every=2)
            # Disco observatorio volado con ventanal panoramico y cornisa luminosa
            _cyl_curtain_drum(sp, 0.50, 0.50, z1, 27.0, 8.8, p, fl=12, shadow=False)
            _cyl_cornice_ring(sp, 0.50, 0.50, z1 + 8.8, 28.2, 3.2, shade_color(p["top"], 1.02), shade_color(p["top"], 1.14), accent_col=p["ring"])
            top = _cyl_floor_stack(sp, 0.50, 0.50, z1 + 12.0, 14.0, 3, p, taper=0.18, ring_every=1)
            sp.cylinder(0.50, 0.50, top, 1.6, 30.0, (232, 240, 248), top_color=p["ring"], shadow=False)
    lamp(sp, 0.08, 0.92, 19, glow=p["ring"])
    return sp


# ==============================================================================
# 5. OFICINA ADMINISTRATIVA: Lv1 = 2 plantas, Lv2 = 4 plantas
#    Estetica institucional administrativa (mas bajas que una oficina normal)
# ==============================================================================
ADM_PAL = [
    # c=1: Travertino marfil + acero azul institucional
    {"wall": (236, 232, 218), "trim": (212, 206, 190), "accent": (58, 104, 168), "glass": ((150, 198, 224), (72, 118, 156)), "roof": (122, 128, 136), "flag": (68, 122, 196)},
    # c=2: Granito perla + verde cobre institucional
    {"wall": (204, 212, 218), "trim": (236, 240, 244), "accent": (54, 132, 114), "glass": ((156, 212, 206), (72, 134, 130)), "roof": (106, 114, 122), "flag": (64, 166, 124)},
    # c=3: Piedra caliza dorada + granate oficial
    {"wall": (228, 210, 174), "trim": (244, 236, 218), "accent": (146, 52, 60),  "glass": ((168, 204, 224), (82, 120, 154)), "roof": (104, 98, 96),   "flag": (196, 68, 64)},
    # c=4: Hormigon arquitectonico gris + laton dorado
    {"wall": (166, 174, 184), "trim": (222, 226, 232), "accent": (196, 152, 56), "glass": ((158, 202, 228), (68, 104, 142)), "roof": (84, 90, 100),   "flag": (228, 180, 60)},
]


def _adm_box(sp, box, floors, p, seed, door_x=0.50, z0=0.0):
    x0, y0, x1, y1 = box
    fh = z0 + floors * FLOOR_H + 2.0
    fw_l, fw_r = (x1 - x0) * EDGE, (y1 - y0) * EDGE
    xs = [0.22, 0.50, 0.78]
    wfn = lambda s: concrete(p["wall"], s, 14)
    lf = _admin_face(wfn(seed), p["trim"], p["accent"], p["glass"], floors, fw_l, xs, door_x=door_x if z0 == 0 else None, ribbon=True)
    rf = _admin_face(wfn(seed + 1), p["trim"], p["accent"], p["glass"], floors, fw_r, [0.28, 0.72], door_x=None, ribbon=True)
    sp.box(x0, y0, x1, y1, z0, fh, top=flat_roof(p["roof"], seed), left=lf, right=rf)
    # Friso/cornisa institucional con banda de acento
    sp.box(x0 - 0.015, y0 - 0.015, x1 + 0.015, y1 + 0.015, fh, fh + 2.6,
           top=flat_roof(p["roof"], seed + 2), left=solid(p["trim"]), right=solid(shade_color(p["trim"], 0.85)), ao=False, shadow=False)
    return fh + 2.6


def _flagpole(sp, x, y, z, flag_col):
    sp.cylinder(x, y, z, 0.9, 15.0, (220, 224, 230), shadow=False)
    sp.box(x, y, x + 0.14, y + 0.03, z + 9.0, z + 14.5, top=flag_col, left=flag_col, right=shade_color(flag_col, 0.8), ao=False, shadow=False)


def make_oficina_admin(lv, d_idx, c_idx):
    p = ADM_PAL[c_idx % len(ADM_PAL)]
    floors = 2 if lv == 1 else 4
    canvas_h = 72 if lv == 1 else 112
    sp = Sprite(1, 1, canvas_h)
    seed = 7900 + lv * 97 + d_idx * 19 + c_idx * 7
    _plaza_lot(sp, seed)

    if lv == 1:
        # 2 plantas: 3 disenos institucionales unicos (patio U, voladizo porticado, cruz con boveda)
        if d_idx == 0:
            # Diseno 1: Sede en U con patio civico central abierto, pasarela de acento y mastil central
            t_back = _adm_box(sp, (0.12, 0.12, 0.88, 0.48), 2, p, seed, door_x=None)
            _adm_box(sp, (0.12, 0.44, 0.38, 0.82), 2, p, seed + 2, door_x=None)
            _adm_box(sp, (0.62, 0.44, 0.88, 0.82), 2, p, seed + 4, door_x=None)
            # Podio/plaza central elevada + marquesina acristalada de acceso en el patio
            sp.box(0.38, 0.48, 0.62, 0.84, 0, 2.5, top=solid(p["trim"]), left=solid(p["accent"]), right=solid(shade_color(p["accent"], 0.82)), ao=False)
            sp.box(0.40, 0.48, 0.60, 0.68, 12.0, 15.0, top=solid(p["accent"]), left=solid(p["accent"]), right=shade_color(p["accent"], 0.82), ao=False, shadow=False)
            _flagpole(sp, 0.50, 0.28, t_back, p["flag"])
        elif d_idx == 1:
            # Diseno 2: Ministerio horizontal en voladizo (planta baja retranqueada + cuerpo superior ancho con pilares)
            sp.box(0.22, 0.22, 0.78, 0.72, 0, FLOOR_H,
                   top=flat_roof(p["roof"], seed),
                   left=solid((68, 108, 138)), right=solid((52, 86, 114)))
            top = _adm_box(sp, (0.10, 0.14, 0.90, 0.82), 1, p, seed + 3, door_x=None, z0=FLOOR_H)
            # Columnas exteriores perimetrales sosteniendo el voladizo
            for px in (0.14, 0.40, 0.64, 0.86):
                sp.cylinder(px, 0.79, 0, 1.8, FLOOR_H, p["trim"], shadow=False)
            sp.box(0.34, 0.72, 0.66, 0.85, 0, 2.2, top=solid(p["accent"]), left=solid(p["accent"]), right=shade_color(p["accent"], 0.82), ao=False)
            _flagpole(sp, 0.22, 0.46, top, p["flag"])
            _flagpole(sp, 0.78, 0.46, top, p["flag"])
        else:
            # Diseno 3: Pabellon institucional en cruz con lucernario abovedado central
            _adm_box(sp, (0.10, 0.28, 0.90, 0.72), 2, p, seed, door_x=None)
            top = _adm_box(sp, (0.28, 0.14, 0.72, 0.86), 2, p, seed + 3, door_x=0.50)
            # Atrio acristalado longitudinal sobre el crucero
            sp.box(0.24, 0.36, 0.76, 0.64, top, top + 6.5,
                   top=solid((144, 198, 228)), left=solid(p["accent"]), right=solid(shade_color(p["accent"], 0.82)), ao=False, shadow=False)
            _flagpole(sp, 0.50, 0.50, top + 6.5, p["flag"])
    else:
        # 4 plantas: 4 complejos ministeriales claramente distintos a las viviendas Nv.3
        if d_idx == 0:
            # Diseno 1: Gran Ministerio en Puente-Arco (dos torres bajas laterales de 4p unidas por pasarela en p.3-4)
            _adm_box(sp, (0.10, 0.16, 0.40, 0.80), 4, p, seed, door_x=0.50)
            _adm_box(sp, (0.60, 0.16, 0.90, 0.80), 4, p, seed + 2, door_x=0.50)
            top = _adm_box(sp, (0.36, 0.22, 0.64, 0.74), 2, p, seed + 4, door_x=None, z0=2 * FLOOR_H)
            # Plaza de entrada bajo el arco con dos mastiles
            sp.box(0.40, 0.26, 0.60, 0.84, 0, 2.0, top=solid(p["accent"]), left=solid(p["accent"]), right=shade_color(p["accent"], 0.8), ao=False)
            _flagpole(sp, 0.25, 0.46, 4 * FLOOR_H + 4.6, p["flag"])
            _flagpole(sp, 0.75, 0.46, 4 * FLOOR_H + 4.6, p["flag"])
        elif d_idx == 1:
            # Diseno 2: Sede Ministerial en U de 4 plantas con rotunda acristalada frontal de atencion ciudadana
            top_b = _adm_box(sp, (0.10, 0.12, 0.90, 0.48), 4, p, seed, door_x=None)
            _adm_box(sp, (0.10, 0.44, 0.36, 0.82), 3, p, seed + 2, door_x=None)
            _adm_box(sp, (0.64, 0.44, 0.90, 0.82), 3, p, seed + 4, door_x=None)
            # Rotunda cilindrica baja acristalada al frente (atencion al publico)
            sp.cylinder(0.50, 0.68, 0, 18.0, 20.0, p["glass"][1], top_color=p["accent"], band=(15.5, 20.0, p["trim"]), shadow=True)
            _flagpole(sp, 0.50, 0.28, top_b, p["flag"])
        elif d_idx == 2:
            # Diseno 3: Complejo Cruciforme de 4 plantas con pergola civica en cubierta y estandarte
            _adm_box(sp, (0.10, 0.28, 0.90, 0.72), 4, p, seed, door_x=None)
            top = _adm_box(sp, (0.28, 0.12, 0.72, 0.86), 4, p, seed + 3, door_x=0.50)
            # Corona/pergola civica abierta + placa institucional
            sp.box(0.32, 0.22, 0.68, 0.62, top, top + 5.5,
                   top=solid(p["accent"]), left=solid(p["trim"]), right=solid(shade_color(p["trim"], 0.82)), ao=False, shadow=False)
            _flagpole(sp, 0.50, 0.42, top + 5.5, p["flag"])
        else:
            # Diseno 4: Gran Delegacion de 4 plantas con columnata exterior colosal + podio institucional
            sp.box(0.10, 0.14, 0.90, 0.88, 0, 3.0, top=solid(p["trim"]), left=solid(p["accent"]), right=shade_color(p["accent"], 0.8), ao=False)
            top = _adm_box(sp, (0.16, 0.16, 0.84, 0.74), 4, p, seed, door_x=0.50, z0=3.0)
            # 4 pilares civicos colosales delante de la fachada principal
            for px in (0.20, 0.40, 0.60, 0.80):
                sp.cylinder(px, 0.82, 3.0, 2.2, 4 * FLOOR_H + 1.5, p["trim"], top_color=p["accent"], shadow=False)
            sp.box(0.26, 0.26, 0.74, 0.62, top, top + 4.5,
                   top=solid((144, 198, 228)), left=solid(p["accent"]), right=shade_color(p["accent"], 0.82), ao=False, shadow=False)
            _flagpole(sp, 0.36, 0.84, 3.0, p["flag"])
            _flagpole(sp, 0.64, 0.84, 3.0, p["flag"])
    lamp(sp, 0.08, 0.92, 18)
    return sp


def standing_seam_safe(color, seed):
    return shingle(color, 10, 5, seed)


# ==============================================================================
# Registro de las 137 variantes
# ==============================================================================
def all_special_variants():
    out = {}
    for prefix, maker in (
        ("casa_turismo", make_casa_turismo),
        ("casa_green", make_casa_green),
        ("casa_clasica", make_casa_clasica),
    ):
        for lv, n in ((1, 2), (2, 3), (3, 4)):
            for d in range(n):
                for c in range(n):
                    out[f"{prefix}_{lv}_{d + 1}_{c + 1}"] = (
                        lambda mk=maker, l=lv, di=d, ci=c: mk(l, di, ci)
                    )
    for prefix, maker in (
        ("oficina_futurista", make_oficina_futurista),
        ("oficina_admin", make_oficina_admin),
    ):
        for lv, n in ((1, 3), (2, 4)):
            for d in range(n):
                for c in range(n):
                    out[f"{prefix}_{lv}_{d + 1}_{c + 1}"] = (
                        lambda mk=maker, l=lv, di=d, ci=c: mk(l, di, ci)
                    )
    return out
