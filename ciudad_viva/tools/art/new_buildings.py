"""Sprites nuevos para Educacion (biblioteca, colegio), Ocio/Turismo (museo, hoteles,
salones de juego, noria, acuario, parque acuatico), Administracion (agencia_turismo)
y Transporte (central_bus, parada_metro). Mantienen la escala de puerta humana."""
import math
from PIL import ImageDraw
from engine import Sprite, K, EDGE, shade_color
from textures import *
from props import *

DOOR_W = 9.5
DOOR_H = 15.0


def _lot(sp, color=(184, 180, 172), seed=0, tile=12.0):
    sp.lot(paving(color, seed, tile), border=(shade_color(color, 0.78), 1.4))


def draw_bus(sp, cx, cy, axis="x", length=0.72, width=0.25,
             body=(54, 136, 214), roof=(244, 248, 252), stripe=(244, 188, 52), z=0.0):
    """Dibuja un autobus urbano alargado con ventanillas corridas, parabrisas, franja y ruedas."""
    lx, ly = (length, width) if axis == "x" else (width, length)
    x0, y0, x1, y1 = cx - lx * 0.5, cy - ly * 0.5, cx + lx * 0.5, cy + ly * 0.5
    wx, wy = (x1 - x0) * EDGE, (y1 - y0) * EDGE
    side_dark = shade_color(body, 0.80)
    win_col = ((78, 120, 158), (44, 72, 104))
    # Ruedas inferiores visibles
    for wf in (-0.30, 0.30):
        rx = cx + (wf * length if axis == "x" else 0.0)
        ry = cy + (wf * length if axis == "y" else 0.0)
        ox = 0.0 if axis == "x" else width * 0.48
        oy = width * 0.48 if axis == "x" else 0.0
        sp.cylinder(rx + ox, ry + oy, z, 3.8, 3.2, (34, 36, 40), top_color=(48, 50, 56), shadow=True)
    # Carroceria alta de autobus (z+2 a z+18)
    h = 16.0
    il = [("band", 0, 2.5, (52, 56, 64)), ("band", 3.5, 6.0, stripe)]
    ir = [("band", 0, 2.5, (42, 46, 54)), ("band", 3.5, 6.0, shade_color(stripe, 0.82))]
    if axis == "x":
        for f in (0.14, 0.32, 0.50, 0.68, 0.86):
            il.append(("win", wx * f, 11.0, wx * 0.14, 6.2, {"glass": win_col, "frame": (210, 224, 236)}))
        ir.append(("win", wy * 0.50, 11.2, wy * 0.72, 6.6, {"glass": win_col, "frame": (210, 224, 236)}))
    else:
        for f in (0.14, 0.32, 0.50, 0.68, 0.86):
            ir.append(("win", wy * f, 11.0, wy * 0.14, 6.2, {"glass": win_col, "frame": (210, 224, 236)}))
        il.append(("win", wx * 0.50, 11.2, wx * 0.72, 6.6, {"glass": win_col, "frame": (210, 224, 236)}))
    sp.box(x0, y0, x1, y1, z + 2.0, z + 2.0 + h,
           top=flat_roof(roof, 2, parapet=False),
           left=facade(solid(body, 0.02, 1), il),
           right=facade(solid(side_dark, 0.02, 2), ir))
    # Cartel de linea / climatizador en el techo
    if axis == "x":
        sp.box(x1 - 0.14, y0 + 0.04, x1 - 0.02, y1 - 0.04, z + 18.0, z + 20.5,
               top=roof, left=roof, right=(246, 204, 72), ao=False, shadow=False)
    else:
        sp.box(x0 + 0.04, y1 - 0.14, x1 - 0.04, y1 - 0.02, z + 18.0, z + 20.5,
               top=roof, left=(246, 204, 72), right=roof, ao=False, shadow=False)


# === EDUCACION ===============================================================
def biblioteca():
    sp = Sprite(1, 1, 68)
    _lot(sp, (214, 208, 196), 41, 8)
    stone = lambda s: concrete((226, 218, 202), s, 10)
    b = (0.12, 0.16, 0.88, 0.78)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(stone(1), [
        ("band", 0, 5, (194, 184, 168)),
        ("band", 31, 35, (244, 238, 224)),
        ("door", wx * 0.50, DOOR_W + 3, DOOR_H + 3, {"color": (92, 60, 42), "frame": (244, 238, 224)}),
        ("win", wx * 0.20, 17, 7.5, 14, {"arch": True, "glass": ((160, 206, 228), (112, 166, 198))}),
        ("win", wx * 0.80, 17, 7.5, 14, {"arch": True, "glass": ((160, 206, 228), (112, 166, 198))}),
    ])
    right = facade(concrete((202, 194, 178), 2, 10), [
        ("band", 0, 5, (172, 162, 148)),
        ("band", 31, 35, (226, 220, 208)),
        *window_row([wy * 0.28, wy * 0.72], 17, 8, 14),
    ])
    # Cuerpo civico con techo plano y cornisas + claraboya central acristalada (sin tejado de casa)
    sp.box(*b, 0, 35, top=flat_roof((174, 172, 168), 3), left=left, right=right)
    sp.box(b[0] - 0.02, b[1] - 0.02, b[2] + 0.02, b[3] + 0.02, 35, 38,
           top=flat_roof((174, 172, 168), 4), left=solid((242, 236, 224)), right=solid((210, 204, 192)),
           ao=False, shadow=False)
    # Linterna / rotunda superior acristalada
    sp.cylinder(0.50, 0.47, 38, 12, 6, (238, 232, 218), top_color=(150, 204, 228), shadow=False)
    sp.cone(0.50, 0.47, 44, 12, 9, (92, 146, 140), shadow=False)
    # Escalinata y columnas clasicas frontales
    sp.box(0.32, 0.76, 0.68, 0.86, 0, 3, top=solid((230, 222, 208)), left=solid((236, 228, 214)), right=solid((200, 192, 178)), ao=False)
    for cx in (0.34, 0.43, 0.57, 0.66):
        sp.cylinder(cx, 0.81, 3, 1.4, 27, (248, 244, 234), shadow=False)
    bush(sp, 0.16, 0.88, 3.6, (72, 152, 74), 1)
    bush(sp, 0.84, 0.88, 3.6, (78, 158, 78), 2)
    return sp


def colegio():
    sp = Sprite(2, 2, 92)
    sp.lot(grass_top((112, 174, 82), 42), border=((88, 140, 66), 1.4))
    sp.path(0.14, 0.14, 1.86, 1.86, paving((196, 192, 184), 7, 12))
    sp.path(0.24, 1.24, 1.76, 1.80, grass_top((112, 174, 82), 9))
    wall = lambda s: brick((192, 148, 86), (236, 228, 214), 12, 6, s)
    wall_r = lambda s: brick((168, 128, 76), (222, 214, 200), 12, 6, s)
    # Diseno en L distinto a la escuela: ala trasera + ala lateral derecha con cubierta plana y atrio
    b_back = (0.18, 0.18, 1.82, 0.96)
    wx, wy = (b_back[2] - b_back[0]) * EDGE, (b_back[3] - b_back[1]) * EDGE
    left1 = facade(wall(1), [
        ("band", 0, 4, (68, 104, 148)),
        ("band", 23, 26, (244, 238, 224)),
        ("band", 45, 48, (68, 104, 148)),
        *window_row([wx * 0.14, wx * 0.30, wx * 0.46, wx * 0.62], 13, 10, 11),
        *window_row([wx * 0.14, wx * 0.30, wx * 0.46, wx * 0.62], 35, 10, 11),
        ("door", wx * 0.36, 14, 17, {"glass": True}),
    ])
    right1 = facade(wall_r(2), [
        ("band", 0, 4, (58, 90, 130)),
        ("band", 23, 26, (224, 218, 206)),
        *window_row([wy * 0.30, wy * 0.70], 13, 10, 11),
        *window_row([wy * 0.30, wy * 0.70], 35, 10, 11),
    ])
    sp.box(*b_back, 0, 50, top=flat_roof((76, 108, 146), 3), left=left1, right=right1)

    b_wing = (1.16, 0.94, 1.82, 1.56)
    wx2, wy2 = (b_wing[2] - b_wing[0]) * EDGE, (b_wing[3] - b_wing[1]) * EDGE
    left2 = facade(wall(3), [
        ("band", 0, 4, (68, 104, 148)),
        ("band", 23, 26, (244, 238, 224)),
        ("door", wx2 * 0.50, 13, 17, {"glass": True}),
        *window_row([wx2 * 0.25, wx2 * 0.75], 34, 9, 10),
    ])
    right2 = facade(wall_r(4), [
        ("band", 0, 4, (58, 90, 130)),
        ("band", 23, 26, (224, 218, 206)),
        *window_row([wy2 * 0.32, wy2 * 0.68], 13, 9, 10),
        *window_row([wy2 * 0.32, wy2 * 0.68], 34, 9, 10),
    ])
    sp.box(*b_wing, 0, 44, top=flat_roof((84, 116, 154), 4), left=left2, right=right2)
    # Lucernario en ala trasera
    sp.box(0.40, 0.36, 1.12, 0.74, 50, 56, top=solid((164, 212, 236)), left=solid((226, 228, 232)), right=solid((194, 198, 204)), ao=False, shadow=False)
    # Jardin escolar sin piscina (solo arboles, flores y bancos)
    tree(sp, 0.40, 1.54, 0.90, 5)
    tree(sp, 0.88, 1.62, 0.82, 7)
    bench(sp, 0.64, 1.44, "x")
    bush(sp, 1.54, 1.72, 4.2, (74, 156, 78), 3)
    return sp


# === OCIO Y TURISMO ==========================================================
def museo():
    sp = Sprite(2, 2, 92)
    _lot(sp, (216, 210, 198), 43, 12)
    stone = lambda s: concrete((236, 230, 218), s, 10)
    b = (0.24, 0.24, 1.76, 1.36)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(stone(1), [
        ("band", 0, 5, (206, 198, 182)),
        ("band", 38, 42, (248, 244, 234)),
        ("door", wx * 0.50, 18, 22, {"color": (92, 74, 58), "frame": (248, 244, 234)}),
        *window_row([wx * 0.16, wx * 0.30, wx * 0.70, wx * 0.84], 20, 9, 18),
    ])
    right = facade(concrete((216, 210, 198), 2, 10), [
        ("band", 0, 5, (190, 182, 168)),
        ("band", 38, 42, (230, 224, 214)),
        *window_row([wy * 0.22, wy * 0.50, wy * 0.78], 20, 9, 18),
    ])
    sp.box(*b, 0, 44, top=flat_roof((188, 184, 176), 2), left=left, right=right)
    sp.cylinder(1.0, 0.80, 44, 24, 8, (236, 232, 222), top_color=(160, 214, 238), shadow=False)
    sp.cone(1.0, 0.80, 52, 22, 18, (124, 194, 226), shadow=False)
    for cx in (0.64, 0.82, 1.18, 1.36):
        sp.cylinder(cx, 1.40, 0, 2.2, 38, (248, 244, 236), shadow=False)
    tree(sp, 0.24, 1.72, 0.85, 4)
    tree(sp, 1.76, 1.72, 0.85, 7)
    return sp


def hotel_turistico():
    sp = Sprite(2, 2, 118)
    _lot(sp, (210, 206, 198), 44, 12)
    wall = lambda s: stucco((238, 232, 220), s)
    b = (0.28, 0.24, 1.72, 1.24)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    il = [
        ("band", 0, 5, (64, 134, 178)),
        ("door", wx * 0.50, 16, 18, {"glass": True}),
        ("awn", wx * 0.50, 20, 34, 6, {"colors": ((64, 152, 206), (244, 244, 248)), "stripes": 7}),
    ]
    ir = [("band", 0, 5, (52, 114, 156))]
    for fl in range(1, 5):
        z = 22 + (fl - 1) * 14
        il += window_row([wx * f for f in (0.16, 0.36, 0.56, 0.78)], z, 11, 9)
        ir += window_row([wy * f for f in (0.20, 0.50, 0.80)], z, 11, 9)
    sp.box(*b, 0, 78, top=flat_roof((76, 146, 190), 3), left=facade(wall(1), il), right=facade(wall(2), ir))
    sp.path(0.32, 1.40, 1.18, 1.84, solid((70, 192, 222), 0.03, 1), border=((236, 232, 224), 1.4))
    sp.box(1.36, 1.56, 1.54, 1.72, 0, 4, top=(246, 196, 68), left=(226, 176, 56), right=(190, 146, 44), ao=False)
    tree(sp, 1.76, 1.66, 0.85, 5)
    return sp


def salon_juego():
    sp = Sprite(2, 2, 102)
    _lot(sp, (118, 116, 126), 45, 10)
    wall = lambda s: concrete((142, 46, 64), s, 10)
    b = (0.24, 0.24, 1.76, 1.36)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [
        ("band", 0, 6, (44, 38, 48)),
        ("band", 44, 50, (242, 196, 68)),
        ("door", wx * 0.50, 18, 20, {"glass": True}),
        ("awn", wx * 0.50, 25, wx * 0.65, 8, {"colors": ((242, 196, 68), (168, 44, 62)), "stripes": 7}),
        *window_row([wx * 0.16, wx * 0.84], 26, 11, 14),
    ])
    right = facade(concrete((118, 38, 54), 2, 10), [
        ("band", 0, 6, (36, 32, 42)),
        ("band", 44, 50, (214, 170, 56)),
        *window_row([wy * 0.24, wy * 0.50, wy * 0.76], 26, 11, 14),
    ])
    sp.box(*b, 0, 52, top=flat_roof((64, 48, 66), 4), left=left, right=right)
    sp.cylinder(1.0, 0.80, 52, 22, 10, (242, 196, 68), top_color=(250, 220, 110), shadow=False)
    sp.cone(1.0, 0.80, 62, 20, 14, (214, 62, 76), shadow=False)
    car(sp, 0.66, 1.70, "x", (38, 40, 48), roof=(52, 54, 64), length=0.52, width=0.20)
    lamp(sp, 0.24, 1.72, 22)
    lamp(sp, 1.76, 1.72, 22)
    return sp


def noria():
    sp = Sprite(2, 2, 128)
    _lot(sp, (214, 206, 190), 46, 10)
    sp.box(0.24, 1.44, 0.76, 1.80, 0, 22, top=flat_roof((228, 92, 74), 2),
           left=facade(stucco((248, 240, 222), 1), [("door", 14, 9, 15, {})]),
           right=facade(stucco((226, 218, 200), 2), [("win", 12, 12, 8, 8, {})]))
    d = ImageDraw.Draw(sp.img)
    cx, cy, zc = 1.04, 0.88, 68.0
    hub = sp.P(cx, cy, zc)
    for (fx, fy) in ((0.64, 1.18), (1.44, 0.62)):
        foot = sp.P(fx, fy, 0)
        d.line([tuple(foot), tuple(hub)], fill=(196, 202, 214, 255), width=max(4, int(2.6 * K)))
    wheel_r = 46.0
    pts = []
    cols = [(232, 72, 68), (64, 152, 226), (244, 196, 54), (72, 184, 92),
            (196, 86, 196), (242, 132, 54), (64, 196, 186), (238, 98, 134)]
    for i in range(16):
        a = i * math.tau / 16.0
        px = cx + math.cos(a) * (wheel_r / EDGE) * 0.78
        pz = zc + math.sin(a) * wheel_r
        p_rim = sp.P(px, cy, max(10.0, pz))
        pts.append(tuple(p_rim))
        if i % 2 == 0:
            d.line([tuple(hub), tuple(p_rim)], fill=(224, 230, 238, 255), width=max(2, int(1.0 * K)))
    pts.append(pts[0])
    d.line(pts, fill=(244, 196, 68, 255), width=max(4, int(2.4 * K)))
    for i in range(0, 16, 2):
        a = i * math.tau / 16.0
        px = cx + math.cos(a) * (wheel_r / EDGE) * 0.78
        pz = max(10.0, zc + math.sin(a) * wheel_r)
        gp = sp.P(px, cy, pz)
        rr = 5.5 * K
        c = cols[(i // 2) % len(cols)]
        d.ellipse([gp[0] - rr, gp[1] - rr * 0.7, gp[0] + rr, gp[1] + rr * 1.1],
                  fill=c + (255,), outline=(44, 52, 66, 255), width=max(2, int(0.8 * K)))
    tree(sp, 1.70, 1.66, 0.85, 4)
    bench(sp, 1.24, 1.68, "x")
    return sp


def acuario():
    sp = Sprite(2, 2, 92)
    _lot(sp, (186, 206, 214), 47, 12)
    sp.path(0.24, 1.42, 1.76, 1.84, solid((54, 172, 208), 0.03, 2), border=((228, 234, 238), 1.4))
    wall = lambda s: concrete((228, 238, 242), s, 12)
    b = (0.26, 0.24, 1.74, 1.32)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [
        ("band", 0, 6, (38, 124, 168)),
        ("band", 28, 34, (44, 148, 192)),
        ("door", wx * 0.50, 18, 20, {"glass": True}),
        *window_row([wx * 0.18, wx * 0.82], 18, 13, 14),
    ])
    right = facade(concrete((206, 222, 228), 2, 12), [
        ("band", 0, 6, (32, 108, 148)),
        ("band", 28, 34, (36, 128, 170)),
        *window_row([wy * 0.28, wy * 0.72], 18, 13, 14),
    ])
    sp.box(*b, 0, 36, top=flat_roof((52, 152, 194), 3), left=left, right=right)
    sp.cylinder(1.0, 0.78, 36, 30, 8, (56, 166, 210), top_color=(84, 194, 232), shadow=False)
    sp.cone(1.0, 0.78, 44, 28, 20, (74, 190, 230), shadow=False)
    bush(sp, 0.20, 1.66, 4.5, (72, 160, 86), 3)
    bush(sp, 1.80, 1.66, 4.5, (72, 160, 86), 4)
    return sp


def gran_resort():
    sp = Sprite(3, 3, 142)
    _lot(sp, (218, 212, 198), 48, 14)
    wall = lambda s: stucco((244, 236, 220), s)

    def draw_tower(bx0, bx1, h, seed):
        wx, wy = (bx1 - bx0) * EDGE, 0.96 * EDGE
        il = [("band", 0, 5, (52, 154, 188)), ("door", wx * 0.5, 14, 17, {"glass": True})]
        ir = [("band", 0, 5, (44, 134, 166))]
        for fl in range(1, 6 if h > 80 else 5):
            z = 22 + (fl - 1) * 12
            il += window_row([wx * 0.25, wx * 0.50, wx * 0.75], z, 10, 8)
            ir += window_row([wy * 0.28, wy * 0.72], z, 10, 8)
        sp.box(bx0, 0.28, bx1, 1.24, 0, h, top=flat_roof((64, 164, 198), seed),
               left=facade(wall(seed), il), right=facade(wall(seed + 1), ir))

    # Orden isometrico estricto atras -> adelante: Torre 1 -> Puente -> Torre 2
    draw_tower(0.28, 1.24, 86, 1)
    sp.box(1.24, 0.48, 1.76, 0.96, 36, 56, top=flat_roof((84, 178, 210), 3),
           left=facade(solid((166, 218, 238), 0.03), window_row([0.16 * EDGE, 0.36 * EDGE], 42, 8, 9)),
           right=solid((144, 196, 222), 0.03), ao=False)
    draw_tower(1.76, 2.72, 74, 4)

    sp.path(0.40, 1.56, 2.24, 2.68, solid((64, 198, 226), 0.03, 4), border=((240, 234, 222), 1.6))
    for (ux, uy, col) in ((0.64, 2.78, (236, 94, 82)), (1.16, 2.78, (246, 196, 62)), (1.74, 2.78, (82, 176, 232))):
        sp.cylinder(ux, uy, 0, 1.0, 10, (180, 160, 130), shadow=False)
        sp.cone(ux, uy, 10, 8.5, 5, col, shadow=False)
    tree(sp, 2.66, 1.64, 0.95, 4)
    tree(sp, 2.66, 2.48, 0.95, 7)
    tree(sp, 0.24, 2.48, 0.90, 9)
    return sp


def palacio_juego():
    # Edificio MUY alto estilo gran hotel-palacio de lujo con terraza superior muy decorada
    sp = Sprite(3, 3, 215)
    _lot(sp, (148, 142, 152), 49, 12)
    # 1) Podio lujoso base (z=0..28)
    pod_w = lambda s: concrete((148, 44, 64), s, 10)
    bp = (0.36, 0.32, 2.64, 1.72)
    wxp, wyp = (bp[2] - bp[0]) * EDGE, (bp[3] - bp[1]) * EDGE
    left_p = facade(pod_w(1), [
        ("band", 0, 5, (48, 42, 54)),
        ("band", 23, 28, (242, 196, 68)),
        ("door", wxp * 0.50, 24, 22, {"glass": True}),
        ("awn", wxp * 0.50, 22, wxp * 0.36, 7, {"colors": ((242, 196, 68), (156, 38, 56)), "stripes": 7}),
        *window_row([wxp * f for f in (0.14, 0.26, 0.74, 0.86)], 14, 12, 12),
    ])
    right_p = facade(concrete((122, 36, 54), 2, 10), [
        ("band", 0, 5, (40, 34, 46)),
        ("band", 23, 28, (214, 170, 56)),
        *window_row([wyp * f for f in (0.22, 0.50, 0.78)], 14, 12, 12),
    ])
    sp.box(*bp, 0, 28, top=flat_roof((208, 196, 176), 2), left=left_p, right=right_p)

    # 2) Gran torre alta principal (z=28..148 -> 9 plantas)
    bt = (0.64, 0.46, 2.36, 1.50)
    wxt, wyt = (bt[2] - bt[0]) * EDGE, (bt[3] - bt[1]) * EDGE
    tw_l = lambda s: stucco((242, 228, 200), s)
    tw_r = lambda s: stucco((218, 204, 178), s)
    il = [("band", 0, 4, (242, 196, 68)), ("band", 115, 120, (242, 196, 68))]
    ir = [("band", 0, 4, (214, 170, 56)), ("band", 115, 120, (214, 170, 56))]
    for fl in range(9):
        zf = 12 + fl * 12.5
        il += window_row([wxt * f for f in (0.14, 0.32, 0.50, 0.68, 0.86)], zf, 11, 8.5)
        ir += window_row([wyt * f for f in (0.20, 0.50, 0.80)], zf, 11, 8.5)
    sp.box(*bt, 28, 148, top=flat_roof((196, 178, 152), 4), left=facade(tw_l(1), il), right=facade(tw_r(2), ir))

    # 3) Terraza superior muy decorada (z=148..178)
    # Parapeto dorado alrededor de la terraza
    sp.box(bt[0] - 0.02, bt[1] - 0.02, bt[2] + 0.02, bt[3] + 0.02, 148, 152,
           top=flat_roof((214, 196, 168), 5), left=solid((242, 196, 68)), right=solid((210, 166, 54)),
           ao=False, shadow=False)
    # Piscina VIP en la terraza + sombrilla lounge
    sp.path(0.76, 1.06, 1.38, 1.38, solid((68, 198, 232), 0.03, 2), border=((246, 240, 226), 1.2))
    # Pabellon mirador central + cupula dorada y aguja
    sp.box(1.36, 0.62, 2.08, 1.18, 152, 168, top=flat_roof((244, 200, 72), 6),
           left=facade(solid((164, 48, 68), 0.02), window_row([22, 42], 9, 10, 10)),
           right=facade(solid((138, 40, 58), 0.02), window_row([18, 36], 9, 10, 10)), ao=False, shadow=False)
    sp.cylinder(1.72, 0.90, 168, 18, 7, (246, 202, 74), top_color=(252, 226, 120), shadow=False)
    sp.cone(1.72, 0.90, 175, 16, 18, (226, 168, 46), shadow=False)
    sp.cylinder(1.72, 0.90, 193, 1.2, 14, (250, 224, 110), shadow=False)
    # Jardineras, palmeras/arbustos y farolas en las esquinas de la terraza (z=152)
    for (tx, ty) in ((0.76, 0.60), (2.22, 1.36)):
        sp.cylinder(tx, ty, 152, 4.5, 4, (236, 224, 200), shadow=False)
        sp.blob(tx, ty, 159, 6.5, (72, 162, 82), 0.9, int(tx * 10), shadow=False)
    for (lx, ly) in ((0.70, 1.42), (2.28, 0.56)):
        sp.cylinder(lx, ly, 152, 1.0, 12, (60, 62, 70), shadow=False)
        sp.blob(lx, ly, 164, 3.2, (255, 232, 130), 0.6, 1, shadow=False)

    # 4) Fuente + limusinas en la plaza de entrada
    sp.cylinder(1.50, 2.28, 0, 26, 6, (236, 228, 210), top_color=(84, 194, 234), shadow=True)
    car(sp, 0.68, 2.66, "x", (34, 36, 44), length=0.56, width=0.22)
    car(sp, 2.32, 2.66, "x", (238, 238, 242), roof=(188, 46, 66), length=0.52, width=0.21)
    lamp(sp, 0.34, 2.74, 24)
    lamp(sp, 2.66, 2.74, 24)
    return sp


def parque_acuatico():
    # Parque acuatico mas compacto en el dibujo con atracciones variadas (piscina normal, tobogan helicoidal, chorros)
    sp = Sprite(3, 3, 112)
    sp.lot(grass_top((116, 178, 84), 50), border=((88, 144, 66), 1.4))
    sp.path(0.18, 0.18, 2.82, 2.82, paving((224, 212, 186), 8, 12))
    sp.path(0.24, 1.38, 1.46, 2.68, grass_top((122, 182, 88), 11))

    # 1) Taquilla / vestuarios estilo cabana tropical (esquina NO)
    sp.box(0.32, 0.30, 1.10, 0.88, 0, 24,
           top=shingle((194, 132, 68), 6, 4.5, 2),
           left=facade(siding((240, 222, 186), 4.0, 1), [("door", 18, 11, 16, {}), ("win", 42, 14, 10, 8, {})]),
           right=facade(siding((216, 198, 166), 4.0, 2), [("win", 20, 14, 10, 8, {})]))
    sp.gable(0.28, 0.26, 1.14, 0.92, 24, 10, shingle((204, 138, 70), 6, 4.5, 3), solid((220, 200, 164)), ridge="x", ov=0.04)

    # 2) Piscina rectangular mediana con bordes y sombrillas (no gigante)
    sp.path(0.42, 1.56, 1.32, 2.48, solid((56, 186, 220), 0.03, 2), border=((238, 234, 224), 1.6))
    for (ux, uy, col) in ((0.44, 2.64, (236, 94, 82)), (1.16, 2.64, (246, 196, 62))):
        sp.cylinder(ux, uy, 0, 1.0, 11, (180, 160, 130), shadow=False)
        sp.cone(ux, uy, 11, 8.5, 5, col, shadow=False)

    # 3) Tobogan helicoidal (torre central + espiral 3D de 2 vueltas + pequena poza circular)
    sx, sy = 2.18, 0.96
    sp.cylinder(sx, sy, 0, 30, 5, (236, 230, 216), top_color=(64, 194, 226), shadow=True)
    sp.cylinder(sx, sy, 5, 5.5, 58, (186, 140, 86), top_color=(214, 164, 102), shadow=False)
    sp.cone(sx, sy, 63, 12, 10, (236, 112, 58), shadow=False)
    d = ImageDraw.Draw(sp.img)
    helix = []
    steps = 48
    for i in range(steps + 1):
        t = i / float(steps)
        ang = t * math.tau * 2.1 + 0.4
        rad = 0.24 + 0.14 * t
        px = sx + math.cos(ang) * rad
        py = sy + math.sin(ang) * rad
        pz = 56.0 * (1.0 - t) + 6.0
        helix.append(tuple(sp.P(px, py, pz)))
    d.line(helix, fill=(242, 148, 42, 255), width=max(5, int(4.4 * K)))
    d.line(helix, fill=(252, 212, 92, 255), width=max(2, int(2.0 * K)))

    # 4) Zona infantil de chorros / splash pad + fuentes saltarinas (esquina SE)
    sp.cylinder(2.14, 2.22, 0, 26, 3, (170, 220, 236), top_color=(110, 206, 236), shadow=False)
    sp.cylinder(2.14, 2.22, 3, 4, 14, (242, 88, 96), top_color=(248, 198, 64), shadow=False)
    for ang in (0.0, 1.57, 3.14, 4.71):
        p0 = sp.P(2.14, 2.22, 16)
        p1 = sp.P(2.14 + math.cos(ang) * 0.20, 2.22 + math.sin(ang) * 0.20, 4)
        d.line([tuple(p0), tuple(p1)], fill=(214, 246, 255, 220), width=max(2, int(1.2 * K)))

    tree(sp, 1.48, 0.40, 0.85, 4)
    tree(sp, 2.72, 2.72, 0.85, 6)
    bench(sp, 1.56, 1.52, "y")
    return sp


# === ADMINISTRACION ==========================================================
def agencia_turismo():
    sp = Sprite(2, 2, 92)
    _lot(sp, (206, 212, 216), 51, 12)
    wall = lambda s: concrete((234, 240, 244), s, 12)
    b = (0.26, 0.28, 1.74, 1.32)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    left = facade(wall(1), [
        ("band", 0, 5, (42, 148, 178)),
        ("band", 34, 39, (42, 148, 178)),
        ("door", wx * 0.50, 16, 20, {"glass": True}),
        *window_row([wx * 0.18, wx * 0.82], 18, 13, 15),
    ])
    right = facade(concrete((212, 220, 226), 2, 12), [
        ("band", 0, 5, (34, 124, 152)),
        ("band", 34, 39, (34, 124, 152)),
        *window_row([wy * 0.28, wy * 0.72], 18, 13, 15),
    ])
    sp.box(*b, 0, 42, top=flat_roof((56, 164, 196), 3), left=left, right=right)
    sp.cylinder(1.0, 0.80, 42, 4, 8, (226, 186, 64), shadow=False)
    sp.blob(1.0, 0.80, 58, 16, (62, 168, 216), 0.75, 4, shadow=False)
    draw_bus(sp, 0.76, 1.68, "x", length=0.68, width=0.23, body=(44, 168, 202), stripe=(246, 210, 74))
    tree(sp, 1.68, 1.66, 0.85, 5)
    return sp


# === TRANSPORTE ==============================================================
def central_bus():
    sp = Sprite(2, 2, 82)
    _lot(sp, (142, 148, 156), 52, 12)
    # Edificio terminal moderno con cubierta ondulada y letrero naranja-azul
    b = (0.18, 0.18, 1.82, 0.84)
    wx, wy = (b[2] - b[0]) * EDGE, (b[3] - b[1]) * EDGE
    wall = lambda s: concrete((228, 234, 240), s, 12)
    left = facade(wall(1), [
        ("band", 0, 4, (44, 114, 192)),
        ("band", 25, 30, (238, 146, 44)),
        ("door", wx * 0.50, 20, 18, {"glass": True}),
        *window_row([wx * 0.16, wx * 0.84], 15, 16, 12),
    ])
    right = facade(concrete((202, 210, 218), 2, 12), [
        ("band", 0, 4, (36, 96, 164)),
        ("band", 25, 30, (210, 126, 38)),
    ])
    sp.box(*b, 0, 32, top=flat_roof((54, 122, 194), 3), left=left, right=right)
    # Marquesinas en darsenas separadas y 2 autobuses largos reales
    for bx in (0.58, 1.42):
        sp.box(bx - 0.34, 0.86, bx + 0.34, 1.18, 16, 19, top=solid((238, 148, 48)),
               left=solid((218, 132, 40)), right=solid((184, 110, 34)), ao=False)
        draw_bus(sp, bx, 1.54, "y", length=0.68, width=0.25, body=(52, 134, 212), stripe=(240, 158, 48))
    lamp(sp, 0.18, 1.82, 22)
    lamp(sp, 1.82, 1.82, 22)
    return sp


def parada_metro():
    sp = Sprite(1, 1, 56)
    _lot(sp, (186, 190, 198), 53, 8)
    sp.box(0.22, 0.24, 0.78, 0.68, 0, 18, top=flat_roof((44, 96, 178), 2),
           left=facade(solid((164, 212, 236), 0.03), [("door", 18, 14, 16, {"glass": True}), ("band", 15, 18, (44, 96, 178))]),
           right=facade(solid((144, 194, 222), 0.03), [("band", 15, 18, (36, 80, 150))]))
    sp.cylinder(0.20, 0.80, 0, 1.2, 26, (68, 76, 90), shadow=False)
    sp.box(0.14, 0.76, 0.26, 0.84, 24, 32, top=(48, 108, 196), left=(44, 96, 178), right=(34, 76, 144), ao=False, shadow=False)
    lamp(sp, 0.82, 0.82, 20)
    return sp


NEW_BUILDINGS = [
    biblioteca, colegio,
    museo, hotel_turistico, salon_juego, noria, acuario, gran_resort, palacio_juego, parque_acuatico,
    agencia_turismo, central_bus, parada_metro,
]
