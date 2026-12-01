#!/usr/bin/env python3
"""Genera TODOS los PNG del juego y scripts/art_meta.gd.

Uso (desde la raiz del proyecto):   python3 tools/art/build_all.py
Requisitos: Python 3, Pillow, numpy, opencv-python (cv2).
Los PNG se escriben en assets/ y los metadatos de anclaje en scripts/art_meta.gd.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)

from PIL import Image
import numpy as np

import engine
import buildings_a, buildings_b, buildings_c, offices, prod_tiers, new_buildings, special_variants
import biome_houses_parks, biome_prod_art, transit_landmarks
import world
import biomes
import ui

ASSETS = os.path.join(ROOT, "assets")
for sub in ("buildings", "world", "ui", "goods"):
    os.makedirs(os.path.join(ASSETS, sub), exist_ok=True)


def bleed(img, iters=6):
    """Rellena el color de los pixeles transparentes con el del vecino opaco mas cercano
    (evita halos oscuros al filtrar/mipmapear en Godot)."""
    import cv2
    a = np.asarray(img.convert("RGBA"), dtype=np.float32)
    alpha = a[..., 3:4] / 255.0
    rgb = a[..., :3]
    filled = (alpha > 0.5).astype(np.float32)
    cur = rgb * filled
    for _ in range(iters):
        num = cv2.dilate(cur, np.ones((3, 3), np.uint8))
        w = cv2.blur(filled[..., 0], (3, 3)) > 0
        s = cv2.blur(cur, (3, 3)) * 9.0
        n = cv2.blur(filled[..., 0], (3, 3)) * 9.0
        avg = s / np.maximum(n[..., None], 1e-6)
        new = (filled[..., 0] < 0.5) & (n > 0.01)
        cur = np.where(new[..., None], avg, cur)
        filled = np.where(new, 1.0, filled[..., 0])[..., None]
    out = a.copy()
    mask = (a[..., 3] < 255)
    out[..., :3] = np.where((alpha[..., 0] < 0.02)[..., None], cur, rgb)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def save(img, rel, do_bleed=False):
    p = os.path.join(ASSETS, rel)
    if do_bleed:
        img = bleed(img)
    img.save(p, optimize=True)
    return p


def crop_sprite(sp, img, margin=2):
    """Recorta el sprite al contenido y devuelve (imagen, meta) con el ancla (esquina N de la huella) en px de imagen."""
    bb = img.getbbox()
    x0, y0 = max(0, bb[0] - margin), max(0, bb[1] - margin)
    x1, y1 = min(img.width, bb[2] + margin), min(img.height, bb[3] + margin)
    out = img.crop((x0, y0, x1, y1))
    ox = sp.ox * engine.S - x0
    oy = sp.oy * engine.S - y0
    return out, {"ox": round(ox, 1), "oy": round(oy, 1), "w": out.width, "h": out.height,
                 "smoke": [[round(p[0], 1), round(p[1], 1)] for p in sp.smoke]}


def gd(v, ind=0):
    """Serializa a literal GDScript (dict/array/float/int/str)."""
    pad = "\t" * ind
    if isinstance(v, dict):
        if not v:
            return "{}"
        rows = [f'{pad}\t"{k}": {gd(x, ind + 1)}' for k, x in v.items()]
        return "{\n" + ",\n".join(rows) + f",\n{pad}}}"
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(gd(x, ind) for x in v) + "]"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return repr(round(v, 2))
    if isinstance(v, int):
        return str(v)
    return '"' + str(v).replace('"', '\\"') + '"'


def main():
    t0 = time.time()
    meta_b = {}
    builders = {}
    builders.update(buildings_a.all_house_variants())
    builders.update(offices.all_office_variants())
    builders.update(special_variants.all_special_variants())
    builders.update(biome_houses_parks.all_biome_houses_and_parks())
    builders.update(biome_prod_art.all_biome_prod_buildings())
    for fn in (buildings_b.SHOPS + buildings_b.SERVICES + buildings_c.INDUSTRY
               + buildings_c.UTILITIES + buildings_c.PARKS + buildings_c.OBRAS
               + new_buildings.NEW_BUILDINGS + transit_landmarks.TRANSIT_LANDMARKS
               + world.CARS + world.BUSES + world.TRAMS + world.TRAINS):
        builders[fn.__name__] = fn
    builders.update(prod_tiers.all_prod_sprites())
    for name, fn in builders.items():
        sp = fn()
        img, m = crop_sprite(sp, sp.finish())
        save(img, f"buildings/{name}.png", True)
        meta_b[name] = m
        print(f"  edificio {name:20s} {img.size}")

    meta_d = {}
    for fn in world.DECOS:
        sp = fn()
        img, m = crop_sprite(sp, sp.finish())
        save(img, f"world/{fn.__name__}.png", True)
        meta_d[fn.__name__] = m
    print("  adornos:", len(meta_d))

    save(world.grass_texture(1024).convert("RGB"), "world/grass.png")
    save(world.water_texture(512).convert("RGB"), "world/water.png")
    save(world.cliff_texture().convert("RGB"), "world/cliff.png")
    world_rgb, water_mask = biomes.generate_world_biome_maps(3072)
    save(world_rgb, "world/world_base.png")
    save(water_mask, "world/water_mask.png")
    save(biomes.generate_biome_detail(512), "world/biome_detail.png")
    save(world.road_atlas(1), "world/roads.png", True)
    save(world.road_atlas(2), "world/roads_2.png", True)
    save(world.road_atlas(3), "world/roads_3.png", True)
    save(world.road_atlas(4), "world/roads_4.png", True)
    save(world.road_atlas(5), "world/roads_5.png", True)
    save(world.highway_tile(), "world/highway.png", True)
    save(world.rail_atlas(), "world/rails.png", True)
    save(world.rail_crossing_atlas(), "world/rail_crossing.png", True)
    print("  terreno, agua, acantilado, carreteras y vias")

    save(ui.skin_button(), "ui/btn.png")
    save(ui.skin_panel(), "ui/panel.png")
    save(ui.skin_chip(), "ui/chip.png")
    for k, fn in ui.ICONS_2D.items():
        save(fn(), f"ui/icon_{k}.png", True)
    for k, fn in ui.GOOD_ICONS.items():
        save(ui._tile(fn), f"goods/{k}.png", True)
    print("  interfaz e iconos")

    code = ["# GENERADO por tools/art/build_all.py - no editar a mano.",
            "extends RefCounted",
            "## Anclajes de los sprites: (ox, oy) = esquina N de la huella dentro del PNG (px del PNG).",
            "## Se dibuja el PNG en iso(x, y) - Vector2(ox, oy) / SCALE con tamano Vector2(w, h) / SCALE.",
            "",
            f"const SCALE := {engine.S}.0",
            "",
            "const BUILDINGS := " + gd(meta_b),
            "",
            "const DECOS := " + gd(meta_d),
            ""]
    with open(os.path.join(ROOT, "scripts", "art_meta.gd"), "w", encoding="utf-8") as f:
        f.write("\n".join(code))
    print(f"Listo en {time.time() - t0:.1f}s -> assets/ y scripts/art_meta.gd")


if __name__ == "__main__":
    main()
