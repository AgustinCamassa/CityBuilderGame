"""Mapa remasterizado de biomas fusionados con relieve topografico 2.5D, sombreado isometrico,
cunetas/taludes en pasos y autopista, y costa oceanica al este.

Genera:
  - world_base.png (3072x3072 RGB): terreno continuo en espacio de casillas [-28, 168]^2
    con altura procedural en margenes no construibles, sombreado direccional (luz calida /
    sombra fria), sombras proyectadas por relieve, oclusion ambiental en cunetas/barrancos
    y batimetria costera rica.
  - water_mask.png (1024x1024 L): mascara de agua oceanica y bahias para oleaje animado.
  - biome_detail.png (512x512 RGBA): micrograno organico repetible para nitidez al hacer zoom.
"""
import numpy as np
from PIL import Image
import cv2
from world import ptile_noise, _fbm

WORLD_MIN = -28.0
WORLD_MAX = 168.0
WORLD_SPAN = WORLD_MAX - WORLD_MIN  # 196 casillas

# Cajas (x0, y0, x1, y1) en casillas de las 9 islas (zona = 12 casillas)
ISLAND_BOXES = {
    "centro":    (36.0, 36.0, 96.0, 96.0),
    "nieve":     (36.0, 0.0,  96.0, 24.0),
    "montana":   (0.0,  36.0, 24.0, 96.0),
    "desierto":  (36.0, 108.0, 96.0, 132.0),
    "playa":     (108.0, 36.0, 132.0, 96.0),
    "indigena":  (0.0,  0.0,  24.0, 24.0),
    "griego":    (108.0, 0.0, 132.0, 24.0),
    "fantasma":  (0.0,  108.0, 24.0, 132.0),
    "cyberpunk": (108.0, 108.0, 132.0, 132.0),
}

# Pasillos de puentes (x0, y0, x1, y1) y autopista sur para esculpir cunetas y pasos naturales
BRIDGE_SEGMENTS = [
    (65.5, 24.0, 65.5, 36.0),
    (65.5, 96.0, 65.5, 108.0),
    (24.0, 65.5, 36.0, 65.5),
    (96.0, 65.5, 108.0, 65.5),
    (24.0, 17.5, 36.0, 17.5),
    (17.5, 24.0, 17.5, 36.0),
    (96.0, 17.5, 108.0, 17.5),
    (113.5, 24.0, 113.5, 36.0),
    (24.0, 113.5, 36.0, 113.5),
    (17.5, 96.0, 17.5, 108.0),
    (96.0, 113.5, 108.0, 113.5),
    (113.5, 96.0, 113.5, 108.0),
    # Autopista de entrada al sur
    (65.5, 95.0, 65.5, 160.0),
]


def _smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / np.maximum(edge1 - edge0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _n(w, h, freq_tiles, seed):
    """Ruido periodico suave evaluado sobre WORLD_SPAN."""
    cell_px = max(4, int(w * (freq_tiles / WORLD_SPAN)))
    return ptile_noise(w, h, cell_px, seed)


def _fbm_world(w, h, tiles_list, weights, seed):
    out = np.zeros((h, w), np.float32)
    tot = 0.0
    for i, (t, wt) in enumerate(zip(tiles_list, weights)):
        out += wt * (_n(w, h, t, seed + i * 19) - 0.5) * 2.0
        tot += wt
    return out / tot


def _ridged_world(w, h, tiles_list, weights, seed):
    """Ruido de crestas afiladas (1 - |n|)^2 para cordilleras, glaciares y riscos."""
    out = np.zeros((h, w), np.float32)
    tot = 0.0
    for i, (t, wt) in enumerate(zip(tiles_list, weights)):
        r = 1.0 - np.abs((_n(w, h, t, seed + i * 23) - 0.5) * 2.0)
        out += wt * (r * r)
        tot += wt
    return out / tot


def _seg_dist(tx, ty, x0, y0, x1, y1):
    """Distancia euclidea desde cada casilla (tx, ty) a un segmento axis-aligned."""
    if x0 == x1:
        dx = np.abs(tx - x0)
        dy = np.maximum(0.0, np.maximum(y0 - ty, ty - y1))
    else:
        dx = np.maximum(0.0, np.maximum(x0 - tx, tx - x1))
        dy = np.abs(ty - y0)
    return np.sqrt(dx * dx + dy * dy).astype(np.float32)


def _compute_relief_and_corridors(tx, ty, w, h):
    """Calcula distancia a islas construibles y mascara de relieve/cunetas en margenes."""
    # Deformacion organica suave para que los pies de montana no parezcan cajas rectas
    jw_x = _fbm_world(w, h, [14.0, 5.5], [1.0, 0.45], 611) * 1.15
    jw_y = _fbm_world(w, h, [14.0, 5.5], [1.0, 0.45], 619) * 1.15

    d_build = np.full((h, w), 1e9, np.float32)
    d_build_warp = np.full((h, w), 1e9, np.float32)
    for x0, y0, x1, y1 in ISLAND_BOXES.values():
        dx = np.maximum(0.0, np.maximum(x0 - tx, tx - x1))
        dy = np.maximum(0.0, np.maximum(y0 - ty, ty - y1))
        d = np.sqrt(dx * dx + dy * dy)
        d_build = np.minimum(d_build, d)

        dxw = np.maximum(0.0, np.maximum(x0 - (tx + jw_x), (tx + jw_x) - x1))
        dyw = np.maximum(0.0, np.maximum(y0 - (ty + jw_y), (ty + jw_y) - y1))
        dw = np.sqrt(dxw * dxw + dyw * dyw)
        d_build_warp = np.minimum(d_build_warp, dw)

    # Distancia a pasillos de puentes y autopista
    d_road = np.full((h, w), 1e9, np.float32)
    for seg in BRIDGE_SEGMENTS:
        d_road = np.minimum(d_road, _seg_dist(tx, ty, *seg))

    # Mascara de relieve: 0 dentro de las islas construibles, sube suavemente en los margenes
    # (garantiza que nunca invada el suelo plano construible: d_build == 0 => 0)
    island_clear = _smoothstep(0.15, 3.8, d_build) * _smoothstep(0.0, 2.8, d_build_warp)
    # Paso despejado para puentes y autopista
    road_clear = _smoothstep(1.35, 4.4, d_road)
    relief_mask = (island_clear * road_clear).astype(np.float32)

    # Cunetas / taludes junto a puentes, autopista y borde inmediato de las islas
    road_ditch = np.exp(-((d_road - 2.05) ** 2) / (2.0 * 0.58 ** 2)) * _smoothstep(0.1, 1.4, d_build)
    road_berm = np.exp(-((d_road - 3.65) ** 2) / (2.0 * 0.95 ** 2)) * _smoothstep(0.4, 2.2, d_build)
    # Suave cuneta/reborde de transicion alrededor de los perimetros de isla (efecto meseta sutil)
    island_rim = np.exp(-((d_build - 1.35) ** 2) / (2.0 * 0.65 ** 2)) * road_clear

    return d_build, d_road, relief_mask, road_ditch.astype(np.float32), road_berm.astype(np.float32), island_rim.astype(np.float32)


def _biome_layers(tx, ty, w, h, relief_mask):
    """Genera colores base (albedo), altura de relieve H_k y color de roca/pendiente por bioma."""
    # Formas geologicas amplias (evitan "gusanos" de alta frecuencia) + micrograno fino
    n_xl = _fbm_world(w, h, [42.0, 20.0], [1.0, 0.55], 101)
    n_lg = _fbm_world(w, h, [26.0, 12.0, 5.5], [1.0, 0.60, 0.28], 131)
    n_md = _fbm_world(w, h, [16.0, 7.5], [1.0, 0.45], 202)
    n_sm = _fbm_world(w, h, [6.5, 2.8], [1.0, 0.45], 257)
    n_hue = _fbm_world(w, h, [34.0, 14.0], [1.0, 0.55], 303)

    ridge_lg = _ridged_world(w, h, [26.0, 12.5, 6.0], [1.0, 0.55, 0.25], 401)
    ridge_md = _ridged_world(w, h, [16.0, 7.5], [1.0, 0.45], 419)
    # Barrancos y cunetas naturales suaves (anchas y legibles, no hilos estrechos)
    gully = np.clip(1.0 - np.abs(n_md) * 2.2, 0.0, 1.0) ** 2.0

    tex = {}
    heights = {}
    rock_cols = {}

    # 1. Centro: pradera templada viva con colinas suaves y hondonadas herbosas
    c = np.empty((h, w, 3), np.float32)
    c[..., 0] = 0.36 + 0.050 * n_lg + 0.030 * n_hue + 0.018 * n_sm
    c[..., 1] = 0.60 + 0.080 * n_lg + 0.030 * n_md + 0.018 * n_sm
    c[..., 2] = 0.25 + 0.032 * n_lg - 0.018 * n_hue
    tex["centro"] = np.clip(c, 0, 1)
    heights["centro"] = np.clip(0.24 + 0.42 * (0.5 + 0.5 * n_xl) + 0.22 * ridge_md - 0.20 * gully + 0.04 * n_sm, 0.0, 1.1)
    rock_cols["centro"] = np.array((0.46, 0.52, 0.41), np.float32)

    # 2. Nieve y Glaciares: picos glaciares amplios, grietas azuladas y laderas suaves
    glacier = np.clip((n_hue + 0.15) * 1.3, -1.0, 1.0)
    c = np.empty((h, w, 3), np.float32)
    c[..., 0] = 0.85 + 0.08 * n_lg - 0.16 * np.clip(-glacier, 0, 1) - 0.14 * gully * relief_mask
    c[..., 1] = 0.93 + 0.05 * n_lg - 0.05 * np.clip(-glacier, 0, 1) - 0.05 * gully * relief_mask
    c[..., 2] = 0.98 + 0.02 * n_md
    tex["nieve"] = np.clip(c, 0, 1)
    heights["nieve"] = np.clip(0.28 + 0.82 * ridge_lg + 0.24 * (0.5 + 0.5 * n_xl) - 0.32 * gully + 0.04 * n_sm, 0.0, 1.45)
    rock_cols["nieve"] = np.array((0.58, 0.80, 0.92), np.float32)

    # 3. Montanas: cordillera escarpada, roca alpina, barrancos y cumbres nevadas altas
    h_mtn = np.clip(0.30 + 0.96 * ridge_lg + 0.32 * ridge_md - 0.36 * gully + 0.05 * n_sm, 0.0, 1.60)
    snow_cap = _smoothstep(0.95, 1.32, h_mtn) * _smoothstep(0.25, 0.75, relief_mask)
    c = np.empty((h, w, 3), np.float32)
    c[..., 0] = 0.50 + 0.08 * n_lg - 0.05 * np.abs(n_md) + 0.025 * n_sm
    c[..., 1] = 0.41 + 0.06 * n_lg - 0.04 * np.abs(n_md) + 0.020 * n_sm
    c[..., 2] = 0.30 + 0.05 * n_hue - 0.03 * np.abs(n_md)
    c = c * (1.0 - snow_cap[..., None] * 0.68) + np.array((0.92, 0.95, 0.98), np.float32)[None, None, :] * (snow_cap[..., None] * 0.68)
    tex["montana"] = np.clip(c, 0, 1)
    heights["montana"] = h_mtn
    rock_cols["montana"] = np.array((0.40, 0.36, 0.32), np.float32)

    # 4. Desierto Colorado: mesetas escalonadas amplias (terraced mesas) con estratos rojos y arroyos secos
    raw_des = np.clip(0.20 + 0.78 * (0.5 + 0.5 * n_xl) + 0.26 * (0.5 + 0.5 * n_lg) - 0.28 * gully, 0.0, 1.25)
    steps = 3.2
    st_floor = np.floor(raw_des * steps)
    st_frac = raw_des * steps - st_floor
    h_des = (st_floor + _smoothstep(0.26, 0.74, st_frac)) / steps + 0.03 * n_sm
    strata = np.sin((h_des * 12.0 + ty * 0.18 + tx * 0.10) + n_xl * 1.2) * 0.5 + 0.5
    c = np.empty((h, w, 3), np.float32)
    c[..., 0] = 0.77 + 0.11 * strata + 0.04 * n_sm
    c[..., 1] = 0.38 + 0.14 * strata + 0.035 * n_lg
    c[..., 2] = 0.23 + 0.06 * strata + 0.025 * n_hue
    tex["desierto"] = np.clip(c, 0, 1)
    heights["desierto"] = h_des
    rock_cols["desierto"] = np.array((0.62, 0.28, 0.18), np.float32)

    # 5. Playa: dunas doradas suaves esculpidas por el viento y cabos calizos junto a la costa
    dune_wave = np.sin((tx * 0.42 + ty * 0.22) + n_xl * 2.0) * 0.5 + 0.5
    dune_fine = np.sin((tx * 1.0 - ty * 0.4) + n_lg * 1.2) * 0.5 + 0.5
    c = np.empty((h, w, 3), np.float32)
    c[..., 0] = 0.93 + 0.04 * dune_wave + 0.02 * n_sm
    c[..., 1] = 0.82 + 0.045 * dune_wave + 0.02 * n_lg
    c[..., 2] = 0.50 + 0.045 * dune_wave + 0.025 * dune_fine
    tex["playa"] = np.clip(c, 0, 1)
    heights["playa"] = np.clip(0.14 + 0.34 * dune_wave + 0.18 * (0.5 + 0.5 * n_xl) + 0.08 * dune_fine - 0.12 * gully, 0.0, 0.85)
    rock_cols["playa"] = np.array((0.78, 0.70, 0.54), np.float32)

    # 6. Tribus Indigenas: sabana ocre dorada y mesetas de arenisca calida (sin tonos morados)
    moss = np.clip(n_hue * 1.30 - 0.08, 0, 1)
    raw_ind = np.clip(0.22 + 0.72 * (0.5 + 0.5 * n_xl) + 0.24 * ridge_md - 0.24 * gully, 0.0, 1.20)
    st_i = np.floor(raw_ind * 2.8)
    h_ind = (st_i + _smoothstep(0.25, 0.75, raw_ind * 2.8 - st_i)) / 2.8 + 0.03 * n_sm
    c = np.empty((h, w, 3), np.float32)
    c[..., 0] = 0.77 - 0.19 * moss + 0.055 * n_lg + 0.025 * n_sm
    c[..., 1] = 0.56 + 0.045 * moss + 0.045 * n_md + 0.020 * n_sm
    c[..., 2] = 0.24 + 0.035 * moss + 0.025 * n_lg
    tex["indigena"] = np.clip(c, 0, 1)
    heights["indigena"] = h_ind
    rock_cols["indigena"] = np.array((0.59, 0.40, 0.22), np.float32)

    # 7. Dioses Griegos Celestial: marmol marfil y acropolis caliza mediterranea con vetas doradas (sin morados)
    vein = np.clip(1.0 - np.abs(n_md) * 2.6, 0, 1)
    olive = np.clip(n_hue * 1.15 - 0.22, 0, 1) * relief_mask
    raw_gr = np.clip(0.24 + 0.68 * (0.5 + 0.5 * n_xl) + 0.28 * ridge_lg - 0.18 * gully, 0.0, 1.25)
    st_g = np.floor(raw_gr * 3.0)
    h_gr = (st_g + _smoothstep(0.22, 0.78, raw_gr * 3.0 - st_g)) / 3.0 + 0.03 * n_sm
    c = np.empty((h, w, 3), np.float32)
    c[..., 0] = 0.92 + 0.04 * n_lg - 0.06 * vein - 0.24 * olive
    c[..., 1] = 0.89 + 0.04 * n_lg - 0.03 * vein - 0.13 * olive
    c[..., 2] = 0.79 + 0.05 * n_md + 0.07 * vein - 0.20 * olive
    tex["griego"] = np.clip(c, 0, 1)
    heights["griego"] = h_gr
    rock_cols["griego"] = np.array((0.84, 0.82, 0.76), np.float32)

    # 8. Fantasmas y Espiritus: paramo sombrio de pizarra y bruma verde-azulada en hondonadas (sobrio, no morado)
    mist = np.clip(gully * 1.1 + (0.45 - 0.5 * n_xl) * 0.42, 0, 1)
    c = np.empty((h, w, 3), np.float32)
    c[..., 0] = 0.22 + 0.045 * n_lg + 0.06 * mist + 0.02 * n_sm
    c[..., 1] = 0.27 + 0.055 * n_lg + 0.11 * mist + 0.02 * n_sm
    c[..., 2] = 0.32 + 0.065 * n_md + 0.12 * mist
    tex["fantasma"] = np.clip(c, 0, 1)
    heights["fantasma"] = np.clip(0.24 + 0.78 * ridge_lg + 0.26 * ridge_md - 0.38 * gully + 0.04 * n_sm, 0.0, 1.40)
    rock_cols["fantasma"] = np.array((0.19, 0.24, 0.29), np.float32)

    # 9. Cyberpunk Futurista: basalto/hormigon escalonado grafito con trazas cian sutiles (sin morado)
    gx = np.abs((tx * 0.5) % 1.0 - 0.5) > 0.474
    gy = np.abs((ty * 0.5) % 1.0 - 0.5) > 0.474
    grid = (gx | gy).astype(np.float32) * (1.0 - 0.58 * relief_mask)
    raw_cy = np.clip(0.24 + 0.62 * (0.5 + 0.5 * n_xl) + 0.22 * ridge_md - 0.30 * gully, 0.0, 1.20)
    st_c = np.floor(raw_cy * 3.2)
    h_cy = (st_c + _smoothstep(0.20, 0.80, raw_cy * 3.2 - st_c)) / 3.2 + 0.025 * n_sm
    trench_glow = np.clip(gully * 1.05 * relief_mask, 0.0, 1.0)
    c = np.empty((h, w, 3), np.float32)
    c[..., 0] = 0.17 + 0.030 * n_lg + 0.018 * n_sm + grid * 0.04 + trench_glow * 0.02
    c[..., 1] = 0.21 + 0.035 * n_lg + 0.018 * n_sm + grid * 0.25 + trench_glow * 0.20
    c[..., 2] = 0.26 + 0.040 * n_md + 0.018 * n_sm + grid * 0.33 + trench_glow * 0.26
    tex["cyberpunk"] = np.clip(c, 0, 1)
    heights["cyberpunk"] = h_cy
    rock_cols["cyberpunk"] = np.array((0.15, 0.18, 0.24), np.float32)

    return tex, heights, rock_cols


def _raymarch_shadows(h_map, sun_dx_px, sun_dy_px, steps=22, step_len=1.55, height_scale=28.0):
    """Calcula sombras suaves proyectadas sin bandas sobre el terreno."""
    sh_size = 1024
    h_small = cv2.resize(h_map, (sh_size, sh_size), interpolation=cv2.INTER_AREA)
    scale_ratio = sh_size / float(h_map.shape[0])
    dx = sun_dx_px * scale_ratio
    dy = sun_dy_px * scale_ratio

    yy, xx = np.mgrid[0:sh_size, 0:sh_size].astype(np.float32)
    occ = np.zeros((sh_size, sh_size), np.float32)
    slope_per_step = 0.038
    for s in range(1, steps + 1):
        sx = np.clip(xx + dx * step_len * s, 0, sh_size - 1)
        sy = np.clip(yy + dy * step_len * s, 0, sh_size - 1)
        sampled = cv2.remap(h_small, sx, sy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        diff = (sampled - h_small) * (height_scale * 0.026) - slope_per_step * s
        occ = np.maximum(occ, np.clip(diff * 2.4, 0.0, 1.0))

    occ = cv2.GaussianBlur(occ, (0, 0), 3.4)
    return cv2.resize(occ, (h_map.shape[1], h_map.shape[0]), interpolation=cv2.INTER_CUBIC)


def generate_world_biome_maps(size=3072):
    """Genera world_base.png (RGB 3072x3072) y water_mask.png (L 1024x1024) remasterizados."""
    w = h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    tx = WORLD_MIN + (xx + 0.5) / w * WORLD_SPAN
    ty = WORLD_MIN + (yy + 0.5) / h * WORLD_SPAN

    d_build, d_road, relief_mask, road_ditch, road_berm, island_rim = _compute_relief_and_corridors(tx, ty, w, h)
    tex, heights, rock_cols = _biome_layers(tx, ty, w, h, relief_mask)

    # Deformacion organica (domain warp) para evitar cortes rectos entre biomas
    wx = tx + _fbm_world(w, h, [26.0, 10.0], [1.0, 0.5], 501) * 4.8
    wy = ty + _fbm_world(w, h, [26.0, 10.0], [1.0, 0.5], 509) * 4.8

    # Pesos gaussianos suaves por distancia a cada caja de isla
    sigma = 4.6
    inv_2s2 = 1.0 / (2.0 * sigma * sigma)
    d2_map = {}
    d2_min = np.full((h, w), 1e12, np.float32)
    for k, (x0, y0, x1, y1) in ISLAND_BOXES.items():
        dx = np.maximum(0.0, np.maximum(x0 - wx, wx - x1))
        dy = np.maximum(0.0, np.maximum(y0 - wy, wy - y1))
        d2 = (dx * dx + dy * dy).astype(np.float32)
        d2_map[k] = d2
        d2_min = np.minimum(d2_min, d2)

    weights = {}
    w_sum = np.zeros((h, w), np.float32)
    for k, d2 in d2_map.items():
        wk = np.exp(-np.minimum((d2 - d2_min) * inv_2s2, 50.0)).astype(np.float32)
        weights[k] = wk
        w_sum += wk

    albedo = np.zeros((h, w, 3), np.float32)
    rock_blend = np.zeros((h, w, 3), np.float32)
    h_biome = np.zeros((h, w), np.float32)
    for k, wk in weights.items():
        wn = wk / w_sum
        albedo += tex[k] * wn[..., None]
        rock_blend += rock_cols[k][None, None, :] * wn[..., None]
        h_biome += heights[k] * wn

    # Altura final:
    # - Dentro de islas construibles: casi plano (micro-ondulacion 0.04 para dar vida sin deformar)
    # - En margenes no construibles: relieve completo + taludes/cunetas junto a puentes y autopista
    micro_h = _fbm_world(w, h, [9.0, 3.5], [1.0, 0.5], 701) * 0.035
    h_field = (
        micro_h
        + h_biome * (0.04 + 0.96 * relief_mask)
        - 0.24 * road_ditch
        + 0.20 * road_berm
        - 0.08 * island_rim
    ).astype(np.float32)

    # Linea de costa oriental (oceano azul donde termina el mapa a la derecha)
    # + borde costero suave en el perimetro lejano N/O/S para evitar cortes cuadrados al alejar mucho
    coast_noise = _fbm_world(w, h, [24.0, 9.0, 3.5], [1.0, 0.6, 0.3], 777) * 2.1
    shore_e = 134.4 + coast_noise
    cove = np.zeros((h, w), np.float32)
    for gy_c in (30.0, 102.0):
        cove += np.exp(-((ty - gy_c) ** 2) / (2.0 * 3.8 ** 2)) * np.clip((tx - 121.0) / 11.0, 0.0, 1.0)
    sd_east = shore_e - cove * 8.2 - tx

    # Perimetro lejano N/O/S con esquinas redondeadas organicas (sin esquinas de 90 grados)
    perim_n = _fbm_world(w, h, [32.0, 13.0, 5.5], [1.0, 0.55, 0.25], 811) * 3.8
    # Caja redondeada centrada en (60, 68) con radio de esquina R = 24 casillas
    rx = np.maximum(np.abs(tx - 60.0) - 56.0, 0.0)
    ry = np.maximum(np.abs(ty - 68.0) - 64.0, 0.0)
    sd_round = 24.0 - np.sqrt(rx * rx + ry * ry) + perim_n
    # Asegurar que la autopista sur no se corte con agua
    hw_bridge_keep = np.exp(-((tx - 65.5) ** 2) / (2.0 * 4.2 ** 2)) * 14.0
    land_sd = np.minimum(sd_east, sd_round + hw_bridge_keep)

    # Aplanar suavemente el relieve al acercarse al nivel del mar
    sea_atten = _smoothstep(-0.5, 5.2, land_sd)
    h_field = h_field * sea_atten

    # --- Sombreado isometrico 2.5D mate y pictorico (sin aspecto plastico) ---
    px_per_tile = w / WORLD_SPAN
    h_smooth = cv2.GaussianBlur(h_field, (0, 0), 2.2)
    gy_h, gx_h = np.gradient(h_smooth)
    slope_amp = 1.75 * px_per_tile
    dh_dx = gx_h * slope_amp
    dh_dy = gy_h * slope_amp
    slope_mag = np.sqrt(dh_dx * dh_dx + dh_dy * dh_dy)

    inv_n = 1.0 / np.sqrt(dh_dx * dh_dx + dh_dy * dh_dy + 1.0)
    nx = -dh_dx * inv_n
    ny = -dh_dy * inv_n
    nz = inv_n

    # Sol isometrico desde arriba-izquierda (NW en pantalla)
    lx, ly, lz = -0.76, -0.28, 0.58
    ln = float(np.sqrt(lx * lx + ly * ly + lz * lz))
    lx, ly, lz = lx / ln, ly / ln, lz / ln
    ndotl = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    hemi = 0.5 + 0.5 * nz

    # Sombras proyectadas suaves sin bandas
    cast_sh = _raymarch_shadows(h_smooth, lx * px_per_tile, ly * px_per_tile)

    # Oclusion ambiental local (oscurece cunetas, barrancos y pies de ladera de forma natural)
    h_blur_loc = cv2.GaussianBlur(h_smooth, (0, 0), max(5.0, px_per_tile * 1.8))
    cavity = np.clip((h_smooth - h_blur_loc) * 1.65, -0.32, 0.28)
    ao = np.clip(0.96 + cavity * 0.42 - road_ditch * 0.22 - island_rim * 0.07, 0.66, 1.10)

    # Exponer roca/acantilado mate en pendientes pronunciadas de los margenes no construibles
    rock_mask = _smoothstep(0.28, 0.92, slope_mag) * _smoothstep(0.10, 0.50, relief_mask)
    base_col = albedo * (1.0 - rock_mask[..., None] * 0.55) + rock_blend * (rock_mask[..., None] * 0.55)

    # Curvas de nivel / estratos muy sutiles en laderas
    contour = np.abs(np.sin(h_smooth * np.pi * 8.0))
    contour_line = (1.0 - _smoothstep(0.0, 0.12, contour)) * _smoothstep(0.18, 0.55, relief_mask) * _smoothstep(0.16, 0.60, slope_mag)
    base_col *= (1.0 - 0.07 * contour_line[..., None])

    # Composicion mate: luz solar calida + sombra ambiental fria (sin brillos plasticos)
    sun_vis = ndotl * (1.0 - cast_sh * 0.34)
    sun_tint = np.array((1.12, 1.09, 1.01), np.float32)[None, None, :]
    sh_tint = np.array((0.76, 0.81, 0.91), np.float32)[None, None, :]
    light = sh_tint * (0.50 + 0.30 * hemi[..., None]) + sun_tint * (sun_vis[..., None] * 0.54)
    lit_land = np.clip(base_col * light * ao[..., None], 0.0, 1.0)

    # --- Costa, arena mojada, doble espuma de oleaje y batimetria oceanica rica ---
    n_sea = _fbm_world(w, h, [18.0, 7.0, 2.8], [1.0, 0.6, 0.35], 888)
    wet_sand = np.clip(1.0 - (land_sd / 1.55), 0.0, 1.0) * (land_sd > 0.0)
    lit_land *= (1.0 - 0.18 * wet_sand[..., None])

    # Espuma principal en la orilla + segunda ola suave mar adentro
    foam1 = np.exp(-((land_sd + 0.12) ** 2) / (2.0 * 0.36 ** 2))
    foam2 = np.exp(-((land_sd + 1.45 + n_sea * 0.45) ** 2) / (2.0 * 0.32 ** 2)) * 0.42
    foam = np.clip(foam1 + foam2, 0.0, 1.0)

    water_t1 = np.clip(-land_sd / 4.2, 0.0, 1.0)
    water_t2 = np.clip((-land_sd - 3.5) / 10.0, 0.0, 1.0)
    turquoise = np.array((0.20, 0.72, 0.80), np.float32)[None, None, :]
    cerulean = np.array((0.15, 0.52, 0.74), np.float32)[None, None, :]
    deep = np.array((0.11, 0.37, 0.64), np.float32)[None, None, :]
    sea_col = turquoise * (1.0 - water_t1[..., None]) + cerulean * water_t1[..., None]
    sea_col = sea_col * (1.0 - water_t2[..., None]) + deep * water_t2[..., None]
    sea_col *= (1.0 + 0.12 * n_sea[..., None])
    sea_col += np.clip((n_sea - 0.30) * 0.28, 0.0, 0.16)[..., None]

    is_sea = np.clip(-land_sd / 0.75 + 0.5, 0.0, 1.0)
    final_rgb = lit_land * (1.0 - is_sea[..., None]) + sea_col * is_sea[..., None]
    foam_col = np.array((0.94, 0.98, 1.00), np.float32)[None, None, :]
    final_rgb = np.clip(final_rgb * (1.0 - foam[..., None] * 0.78) + foam_col * (foam[..., None] * 0.78), 0.0, 1.0)

    rgb_img = Image.fromarray((final_rgb * 255.0 + 0.5).astype(np.uint8), "RGB")

    # Mascara de agua (1024x1024 L) para oleaje animado y transicion suave al oceano exterior
    mask_arr = (is_sea * 255.0 + 0.5).astype(np.uint8)
    mask_img = Image.fromarray(mask_arr, "L").resize((1024, 1024), Image.LANCZOS)
    return rgb_img, mask_img


def generate_biome_detail(size=512, seed=91):
    """Textura repetible de grano organico fino (valor centrado en 0.5) para el shader de terreno."""
    f = _fbm(size, size, [64, 24, 9, 4], [0.9, 0.85, 0.65, 0.45], seed)
    v = np.clip(0.5 + 0.38 * f, 0.0, 1.0)
    g = (v * 255.0 + 0.5).astype(np.uint8)
    rgba = np.stack([g, g, g, np.full_like(g, 255)], axis=-1)
    return Image.fromarray(rgba, "RGBA")
