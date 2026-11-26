#!/usr/bin/env python3
"""Vista previa aproximada del mapa nuevo (cesped continuo, zonas, autopista, calles por nivel,
casas que crecen, coches). Replica el orden de dibujo de city_ground/city_cars/city_renderer.
Uso: python3 tools/art/preview.py [salida.png] [zoom]
"""
import os, sys, re, json, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
A = os.path.join(ROOT, "assets")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "tools", "art", "preview.png")
ZOOM = float(sys.argv[2]) if len(sys.argv) > 2 else 0.8
VW, VH = 1920, 1080
MAP, ZS, ZN = 60, 12, 5
ENTRY = (29, 59)
START_Z = (2, 4)
UNLOCKED = {(2, 4), (1, 4), (2, 3)}
SCALE = 2.0


def iso(x, y):
    return np.array([(x - y) * 64.0, (x + y) * 32.0])


txt = open(os.path.join(ROOT, "scripts", "art_meta.gd"), encoding="utf-8").read()
def grab(name):
    m = re.search(r"const %s := (\{.*?\n\})\n" % name, txt, re.S)
    return json.loads(re.sub(r",(\s*[}\]])", r"\1", m.group(1)))
BM, DM = grab("BUILDINGS"), grab("DECOS")

CX, CY = 29.0, 52.0
cam = iso(CX, CY)
org = cam - np.array([VW, VH]) / (2 * ZOOM)
S = lambda p: (np.asarray(p) - org) * ZOOM

grass = np.asarray(Image.open(os.path.join(A, "world", "grass.png")).convert("RGB"))
ys, xs = np.mgrid[0:VH, 0:VW]
gx_ = (np.floor((xs / ZOOM + org[0]) / 512.0 * 1024.0).astype(int)) % 1024
gy_ = (np.floor((ys / ZOOM + org[1]) / 512.0 * 1024.0).astype(int)) % 1024
canvas = Image.fromarray(grass[gy_, gx_]).convert("RGBA")

def poly_pts(z):
    x0, y0 = z[0] * ZS, z[1] * ZS
    return [tuple(S(iso(a, b))) for a, b in ((x0, y0), (x0 + ZS, y0), (x0 + ZS, y0 + ZS), (x0, y0 + ZS))]

try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", int(26 * ZOOM * 1.2))
except Exception:
    font = ImageFont.load_default()

ov = Image.new("RGBA", (VW, VH), (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
for zx in range(ZN):
    for zy in range(ZN):
        z = (zx, zy)
        pts = poly_pts(z)
        if z in UNLOCKED:
            d.polygon(pts, fill=(204, 255, 115, 52))
            d.line(pts + [pts[0]], fill=(255, 247, 191, 217), width=4)
        else:
            d.polygon(pts, fill=(13, 41, 20, 77))
            d.line(pts + [pts[0]], fill=(13, 36, 18, 140), width=3)
canvas.alpha_composite(ov)

# autopista
hw = Image.open(os.path.join(A, "world", "highway.png")).convert("RGBA")
def put_tile(img, x, y):
    tl = S(iso(x, y) + np.array([-64.0, 0.0])) - 0.5
    t = img.resize((int(round(129 * ZOOM)), int(round(65 * ZOOM))), Image.LANCZOS)
    canvas.alpha_composite(t, (int(round(tl[0])), int(round(tl[1]))))
for i in range(26):
    put_tile(hw, ENTRY[0], MAP + i)

# carreteras (nivel por tramo)
roads = {}
for y in range(44, 60): roads[(29, y)] = 2 if y > 50 else 1
for x in range(24, 36): roads[(x, 54)] = 1
for x in range(24, 36): roads[(x, 49)] = 1
for y in range(49, 55): roads[(25, y)] = 1
roads[ENTRY] = 3
atlas = {l: Image.open(os.path.join(A, "world", "roads.png" if l == 1 else "roads_%d.png" % l)).convert("RGBA") for l in (1, 2, 3)}
def tile_of(l, i):
    return atlas[l].crop(((i % 4) * 256, (i // 4) * 128, (i % 4) * 256 + 256, (i // 4) * 128 + 128))
isr = lambda c: c in roads or (c[0] == ENTRY[0] and c[1] >= MAP)
for (x, y) in sorted(roads, key=lambda c: c[0] + c[1]):
    mask = (1 if isr((x, y - 1)) else 0) | (2 if isr((x + 1, y)) else 0) | (4 if isr((x, y + 1)) else 0) | (8 if isr((x - 1, y)) else 0)
    t = hw if (x, y) == ENTRY and mask in (5, 4, 1) else tile_of(roads[(x, y)], mask)
    if (x, y) in ((29, 52), (29, 53)):          # tramo "congestionado" para ver el color
        arr = np.asarray(t).astype(np.float32); arr[..., 0] *= 1.0; arr[..., 1] *= 0.48; arr[..., 2] *= 0.42
        t = Image.fromarray(arr.clip(0, 255).astype(np.uint8), "RGBA")
    put_tile(t, x, y)

# edificios, coches y arboles
B = [("casa_1", 28, 55, 1), ("casa_2", 28, 56, 1), ("casa_3", 30, 55, 1), ("casa_4", 30, 56, 1), ("casa_5", 28, 57, 1),
     ("casa_3", 30, 50, 1), ("casa_4", 28, 50, 1), ("casa_5", 30, 51, 1), ("casa_5", 28, 51, 1), ("casa_2", 26, 55, 1),
     ("casa_1", 27, 55, 1), ("casa_2", 24, 55, 1), ("comisaria", 31, 57, 2), ("planta_electrica", 32, 55, 2),
     ("torre_agua", 31, 55, 1), ("clinica", 26, 51, 2), ("casa_1", 24, 50, 1), ("casa_1", 26, 50, 1), ("parque", 27, 57, 1),
     ("tienda_ferreteria", 32, 50, 1), ("casa_3", 31, 52, 1), ("casa_2", 33, 52, 1)]
occ = {(x + i, y + j) for (_, x, y, s) in B for i in range(s) for j in range(s)}
items = [(x + y + 2 * s, 1, "b", k, x, y) for (k, x, y, s) in B]
cars = [("car_0_y", 29.58, 57.2), ("car_3_y", 28.42, 52.4), ("car_1_x", 27.5, 54.58), ("car_2_y", 29.58, 63.0), ("car_4_y", 28.42, 66.5),
        ("car_5_x", 31.0, 49.58), ("car_3_y", 29.58, 47.0)]
for k, cx, cy in cars:
    items.append((cx + cy, 0.5, "c", k, cx - 0.5, cy - 0.5))
keys = list(DM.keys())
for gx in range(-20, MAP + 20):
    for gy in range(-12, MAP + 12):
        inside = 0 <= gx < MAP and 0 <= gy < MAP
        if inside and (gx // ZS, gy // ZS) in UNLOCKED: continue
        if not inside and gy >= MAP and abs(gx - ENTRY[0]) <= 2: continue
        h = abs((gx * 73856093) ^ (gy * 19349663)) % 1000
        if h < (170 if inside else 130):
            items.append((gx + gy + 2, 0, "d", keys[(gx * 31 + gy * 57 + h) % len(keys)], gx, gy))
items.sort(key=lambda t: (t[0], t[1]))
for _, _, kind, key, x, y in items:
    if not (-300 < S(iso(x, y))[0] < VW + 300 and -300 < S(iso(x, y))[1] < VH + 300): continue
    meta = (DM if kind == "d" else BM)[key]
    img = Image.open(os.path.join(A, "world" if kind == "d" else "buildings", key + ".png")).convert("RGBA")
    pos = S(iso(x, y) - np.array([meta["ox"], meta["oy"]]) / SCALE)
    sz = (max(1, int(round(meta["w"] / SCALE * ZOOM))), max(1, int(round(meta["h"] / SCALE * ZOOM))))
    canvas.alpha_composite(img.resize(sz, Image.LANCZOS), (int(round(pos[0])), int(round(pos[1]))))

# etiquetas de zonas bloqueadas
d = ImageDraw.Draw(canvas)
for zx, zy in ((1, 4), (3, 4), (2, 3), (2, 2), (1, 3), (3, 3)):
    if (zx, zy) in UNLOCKED: continue
    c = S(iso((zx + 0.5) * ZS, (zy + 0.5) * ZS))
    w, h = 150 * ZOOM * 1.2, 46 * ZOOM * 1.2
    dist = abs(zx - START_Z[0]) + abs(zy - START_Z[1])
    d.rectangle([c[0] - w, c[1] - h, c[0] + w, c[1] + h], fill=(26, 36, 31, 210), outline=(255, 255, 255, 130), width=2)
    d.text((c[0], c[1] - h * 0.42), "Zona bloqueada", font=font, fill=(255, 255, 255, 230), anchor="mm")
    d.text((c[0], c[1] + h * 0.42), "Nivel %d" % [0, 3, 5, 8, 11][dist], font=font, fill=(155, 227, 166, 255), anchor="mm")
c = S(iso(ENTRY[0] + 0.5, MAP + 4.0))
d.rectangle([c[0] - 190 * ZOOM, c[1] - 34 * ZOOM, c[0] + 190 * ZOOM, c[1] + 34 * ZOOM], fill=(26, 77, 41, 230), outline="white", width=2)
d.text(tuple(c), "AUTOPISTA  ·  Entrada", font=font, fill="white", anchor="mm")

canvas.convert("RGB").save(OUT)
print("guardado", OUT)
