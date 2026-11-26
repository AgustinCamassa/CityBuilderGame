"""Texturas procedurales para las caras de los edificios.

Cada fabrica devuelve una funcion tex(w_px, h_px) -> imagen RGBA (en pixeles del lienzo,
es decir K pixeles por pixel base). Las medidas de los parametros estan en pixeles base.
"""
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw
from engine import K, noise


def _arr(w, h, color, grain=0.05, seed=0, cell=3.0):
    n = noise(w, h, cell * K, seed)
    n2 = noise(w, h, 0.9 * K, seed + 3)
    a = np.ones((h, w, 4), np.float32)
    col = np.array(color[:3], np.float32) / 255.0
    f = 1 + grain * (n - 0.5) * 2 + grain * 0.7 * (n2 - 0.5) * 2
    a[..., :3] = np.clip(col * f[..., None], 0, 1)
    return a


def _img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def _mul(a, mask, f):
    a[..., :3] *= (1 + (f - 1) * mask)[..., None]


def solid(color, grain=0.04, seed=0):
    def fn(w, h):
        return _img(_arr(w, h, color, grain, seed))
    return fn


def stucco(color, seed=0):
    def fn(w, h):
        a = _arr(w, h, color, 0.05, seed, 1.6)
        rng = np.random.default_rng(seed + 11)
        sp = rng.random((h, w)).astype(np.float32)
        a[..., :3] *= (1 + 0.05 * (sp - 0.5) * 2)[..., None]
        return _img(a)
    return fn


def brick(color, mortar=(222, 214, 200), bw=13.0, bh=6.0, seed=0):
    def fn(w, h):
        a = _arr(w, h, color, 0.05, seed, 2.0)
        BW, BH = int(bw * K), int(bh * K)
        m = max(1, int(0.9 * K))
        rng = np.random.default_rng(seed + 5)
        mort = np.array(mortar[:3], np.float32) / 255
        rows = h // BH + 2
        for r in range(rows):
            y0 = h - (r + 1) * BH
            off = (BW // 2) if r % 2 else 0
            for cx in range(-1, w // BW + 2):
                x0 = cx * BW - off
                f = 0.90 + 0.18 * rng.random()
                xa, xb = max(0, x0 + m), min(w, x0 + BW)
                ya, yb = max(0, y0 + m), min(h, y0 + BH)
                if xb > xa and yb > ya:
                    a[ya:yb, xa:xb, :3] *= f
                # juntas
                if 0 <= x0 < w:
                    a[max(0, y0):min(h, y0 + BH), x0:min(w, x0 + m), :3] = mort
            if 0 <= y0 < h:
                a[y0:min(h, y0 + m), :, :3] = mort
        return _img(a)
    return fn


def siding(color, board=5.0, seed=0):
    def fn(w, h):
        a = _arr(w, h, color, 0.03, seed, 3.0)
        B = max(3, int(board * K))
        yy = (np.arange(h)[:, None] % B) / B
        shade = np.where(yy < 0.18, 0.80, 1.0 + 0.10 * (1 - yy))
        a[..., :3] *= np.broadcast_to(shade, (h, w))[..., None]
        return _img(a)
    return fn


def concrete(color, seed=0, panel=0.0):
    def fn(w, h):
        a = _arr(w, h, color, 0.06, seed, 2.5)
        if panel:
            P = int(panel * K)
            xs = np.arange(w)
            line = (xs % P) < max(1, int(0.7 * K))
            a[:, line, :3] *= 0.82
        return _img(a)
    return fn


def corrugated(color, rib=4.0, seed=0, vertical=True):
    def fn(w, h):
        a = _arr(w, h, color, 0.03, seed, 4.0)
        R = max(3, int(rib * K))
        xs = np.arange(w)
        ph = (xs % R) / R
        shade = 0.86 + 0.26 * np.sin(ph * math.pi)
        a[..., :3] *= shade[None, :, None]
        return _img(a)
    return fn


def shingle(color, rw=8.0, rh=5.0, seed=0):
    """Tejas escamadas de pizarra/asfalto."""
    def fn(w, h):
        a = _arr(w, h, color, 0.05, seed, 2.5)
        RW, RH = int(rw * K), int(rh * K)
        rng = np.random.default_rng(seed + 9)
        d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
        rows = h // RH + 2
        for r in range(rows):
            y0 = r * RH
            off = (RW // 2) if r % 2 else 0
            for cx in range(-1, w // RW + 2):
                x0 = cx * RW - off
                f = 0.88 + 0.22 * rng.random()
                xa, xb = max(0, x0), min(w, x0 + RW)
                ya, yb = max(0, y0), min(h, y0 + RH)
                if xb > xa and yb > ya:
                    a[ya:yb, xa:xb, :3] *= f
                    # sombra bajo cada hilera + borde vertical
                    sh = max(1, int(1.1 * K))
                    a[max(0, yb - sh):yb, xa:xb, :3] *= 0.62
                    if 0 <= x0 < w:
                        a[ya:yb, x0:min(w, x0 + max(1, int(0.6 * K))), :3] *= 0.72
        return _img(a)
    return fn


def clay_tile(color, rw=7.0, rh=5.5, seed=0):
    """Teja curva ceramica (rayas verticales redondeadas)."""
    def fn(w, h):
        a = _arr(w, h, color, 0.05, seed, 2.5)
        RW, RH = int(rw * K), int(rh * K)
        xs = np.arange(w)
        ph = (xs % RW) / RW
        a[..., :3] *= (0.72 + 0.42 * np.sin(ph * math.pi))[None, :, None]
        yy = (np.arange(h)[:, None] % RH) / RH
        a[..., :3] *= np.broadcast_to(np.where(yy > 0.85, 0.70, 1.0), (h, w))[..., None]
        rng = np.random.default_rng(seed + 2)
        n = noise(w, h, 5 * K, seed + 21)
        a[..., :3] *= (0.92 + 0.16 * n)[..., None]
        return _img(a)
    return fn


def standing_seam(color, rib=9.0, seed=0):
    def fn(w, h):
        a = _arr(w, h, color, 0.03, seed, 5.0)
        R = max(4, int(rib * K))
        xs = np.arange(w)
        ph = (xs % R) / R
        edge = np.where(ph < 0.07, 1.22, np.where(ph < 0.14, 0.78, 1.0))
        a[..., :3] *= edge[None, :, None]
        return _img(a)
    return fn


def flat_roof(color, seed=0, parapet=True):
    """Tapa plana de azotea con grava y un borde (parapeto) mas claro."""
    def fn(w, h):
        a = _arr(w, h, color, 0.06, seed, 1.4)
        if parapet:
            b = max(2, int(2.2 * K))
            a[:b, :, :3] *= 1.12
            a[-b:, :, :3] *= 0.92
            a[:, :b, :3] *= 1.12
            a[:, -b:, :3] *= 0.92
        return _img(a)
    return fn


def grass_top(color=(112, 168, 74), seed=0):
    def fn(w, h):
        a = _arr(w, h, color, 0.09, seed, 2.6)
        return _img(a)
    return fn


def paving(color=(196, 190, 178), seed=0, tile=8.0):
    def fn(w, h):
        a = _arr(w, h, color, 0.05, seed, 2.0)
        T = max(4, int(tile * K))
        m = max(1, int(0.55 * K))
        for x in range(0, w, T):
            a[:, x:x + m, :3] *= 0.84
        for y in range(0, h, T):
            a[y:y + m, :, :3] *= 0.84
        return _img(a)
    return fn


# ---------------------------------------------------------------------------------------
# Elementos de fachada
# ---------------------------------------------------------------------------------------
def _rect_grad(img, x0, y0, x1, y1, top, bot):
    x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
    if x1 <= x0 or y1 <= y0:
        return
    h = y1 - y0
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top = np.array(top[:3], np.float32)
    bot = np.array(bot[:3], np.float32)
    col = (top[None, None, :] * (1 - t) + bot[None, None, :] * t)
    g = np.repeat(col, x1 - x0, axis=1).astype(np.uint8)
    rgba = np.concatenate([g, np.full((h, x1 - x0, 1), 255, np.uint8)], axis=2)
    img.paste(Image.fromarray(rgba, "RGBA"), (x0, y0))


def draw_window(img, cx, top_y, w, h, frame=(246, 242, 232), glass=((150, 205, 235), (86, 140, 190)),
                mullion=True, shutter=None, sill=True, arch=False, warm=0.0):
    """cx/top_y/w/h en pixeles de lienzo (K)."""
    d = ImageDraw.Draw(img)
    x0, x1 = int(cx - w / 2), int(cx + w / 2)
    y0, y1 = int(top_y), int(top_y + h)
    f = max(2, int(0.9 * K))
    if shutter:
        sw = max(3, int(w * 0.34))
        for sx in (x0 - sw - 1, x1 + 1):
            d.rectangle([sx, y0, sx + sw, y1], fill=tuple(shutter[:3]) + (255,))
            for yy in range(y0 + int(1.5 * K), y1, max(3, int(1.7 * K))):
                d.line([sx + 2, yy, sx + sw - 2, yy], fill=(0, 0, 0, 70), width=1)
    # sombra interior / marco
    d.rectangle([x0 - 1, y0 - 1, x1 + 1, y1 + 1], fill=(40, 40, 50, 255))
    d.rectangle([x0, y0, x1, y1], fill=tuple(frame[:3]) + (255,))
    gx0, gy0, gx1, gy1 = x0 + f, y0 + f, x1 - f, y1 - f
    top, bot = glass
    if warm > 0:
        top = tuple(int(top[i] * (1 - warm) + (255, 226, 150)[i] * warm) for i in range(3))
        bot = tuple(int(bot[i] * (1 - warm) + (255, 190, 100)[i] * warm) for i in range(3))
    _rect_grad(img, gx0, gy0, gx1, gy1, top, bot)
    # reflejo diagonal
    refl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    rd = ImageDraw.Draw(refl)
    rd.polygon([(gx0, gy0), (gx0 + (gx1 - gx0) * 0.55, gy0), (gx0 + (gx1 - gx0) * 0.18, gy1), (gx0, gy1)],
               fill=(255, 255, 255, 58))
    clip = Image.new("L", img.size, 0)
    ImageDraw.Draw(clip).rectangle([gx0, gy0, gx1, gy1], fill=255)
    refl.putalpha(Image.fromarray(np.minimum(np.asarray(refl.split()[3]), np.asarray(clip))))
    img.alpha_composite(refl)
    if mullion:
        d.rectangle([cx - f // 2, gy0, cx + f // 2, gy1], fill=tuple(frame[:3]) + (255,))
        my = (gy0 + gy1) // 2
        d.rectangle([gx0, my - f // 2, gx1, my + f // 2], fill=tuple(frame[:3]) + (255,))
    if sill:
        d.rectangle([x0 - int(1.0 * K), y1, x1 + int(1.0 * K), y1 + int(1.4 * K)],
                    fill=(min(255, frame[0] + 6), min(255, frame[1] + 6), min(255, frame[2] + 6), 255))
        d.rectangle([x0 - int(1.0 * K), y1 + int(1.4 * K), x1 + int(1.0 * K), y1 + int(2.0 * K)], fill=(0, 0, 0, 55))


def draw_door(img, cx, bottom_y, w, h, color=(120, 78, 48), frame=(240, 236, 226), glass=False, knob=True):
    d = ImageDraw.Draw(img)
    x0, x1 = int(cx - w / 2), int(cx + w / 2)
    y1 = int(bottom_y)
    y0 = y1 - int(h)
    f = max(2, int(1.0 * K))
    d.rectangle([x0 - f - 1, y0 - f - 1, x1 + f + 1, y1], fill=(36, 30, 30, 255))
    d.rectangle([x0 - f, y0 - f, x1 + f, y1], fill=tuple(frame[:3]) + (255,))
    if glass:
        _rect_grad(img, x0, y0, x1, y1, (150, 205, 235), (90, 140, 185))
        d.line([(x0 + x1) // 2, y0, (x0 + x1) // 2, y1], fill=tuple(frame[:3]) + (255,), width=f)
    else:
        _rect_grad(img, x0, y0, x1, y1, tuple(min(255, int(c * 1.12)) for c in color), tuple(int(c * 0.82) for c in color))
        # paneles
        pw = (x1 - x0) // 2 - f * 2
        for px in (x0 + f * 1.5, x0 + (x1 - x0) // 2 + f * 0.5):
            d.rectangle([px, y0 + f * 2, px + pw, y0 + (y1 - y0) * 0.45], outline=(0, 0, 0, 70), width=1)
            d.rectangle([px, y0 + (y1 - y0) * 0.52, px + pw, y1 - f * 2], outline=(0, 0, 0, 70), width=1)
        if knob:
            kx, ky = x1 - f * 2.4, y0 + (y1 - y0) * 0.55
            r = max(2, int(0.7 * K))
            d.ellipse([kx - r, ky - r, kx + r, ky + r], fill=(236, 200, 100, 255))
    # escalon
    d.rectangle([x0 - f * 2, y1, x1 + f * 2, y1 + int(1.5 * K)], fill=(160, 156, 148, 255))


def draw_awning(img, cx, top_y, w, drop, colors=((214, 66, 54), (250, 244, 232)), stripes=6):
    """Marquesina de rayas (vista de frente, con vuelo)."""
    d = ImageDraw.Draw(img)
    x0, x1 = int(cx - w / 2), int(cx + w / 2)
    y0, y1 = int(top_y), int(top_y + drop)
    sw = (x1 - x0) / stripes
    for i in range(stripes):
        c = colors[i % 2]
        xa, xb = x0 + i * sw, x0 + (i + 1) * sw
        d.polygon([(xa, y0), (xb, y0), (xb + sw * 0.08, y1), (xa - sw * 0.08, y1)], fill=tuple(c[:3]) + (255,))
    # festón
    for i in range(stripes):
        c = colors[i % 2]
        xa, xb = x0 + i * sw - sw * 0.08, x0 + (i + 1) * sw + sw * 0.08
        d.pieslice([xa, y1 - sw * 0.28, xb, y1 + sw * 0.28], 0, 180, fill=tuple(c[:3]) + (255,))
    d.rectangle([x0, y0, x1, y0 + max(2, int(0.8 * K))], fill=(0, 0, 0, 55))
    d.rectangle([x0, y1 + int(sw * 0.28), x1, y1 + int(sw * 0.28) + max(2, int(1.2 * K))], fill=(0, 0, 0, 0))


def draw_sign(img, cx, top_y, w, h, bg=(250, 244, 232), fg=(60, 60, 70), mark=None):
    d = ImageDraw.Draw(img)
    x0, x1 = int(cx - w / 2), int(cx + w / 2)
    y0, y1 = int(top_y), int(top_y + h)
    d.rounded_rectangle([x0, y0, x1, y1], radius=int(1.2 * K), fill=tuple(bg[:3]) + (255,), outline=(0, 0, 0, 120), width=1)
    d.rectangle([x0 + int(1.5 * K), y0 + int(h * 0.38), x1 - int(1.5 * K), y0 + int(h * 0.62)], fill=tuple(fg[:3]) + (255,))


def facade(base, items=None):
    """Envuelve una textura de pared y dibuja encima ventanas, puertas, etc.

    items: lista de tuplas (tipo, x_base, ...) con x medido desde el borde izquierdo de la cara y
    alturas desde el suelo, todo en pixeles base:
      ("win", x, z_centro, ancho, alto, {opciones})
      ("door", x, ancho, alto, {opciones})
      ("awn", x, z_top, ancho, caida, {colores})
      ("sign", x, z_top, ancho, alto, {opciones})
      ("band", z0, z1, color)           franja horizontal de borde a borde
      ("fn", callable(img, w, h))       dibujo libre
    """
    items = items or []

    def fn(w, h):
        img = base(w, h)
        d = ImageDraw.Draw(img)
        for it in items:
            k = it[0]
            if k == "band":
                z0, z1, col = it[1], it[2], it[3]
                d.rectangle([0, int(h - z1 * K), w, int(h - z0 * K)], fill=tuple(col[:3]) + (255,))
                d.rectangle([0, int(h - z1 * K), w, int(h - z1 * K) + max(1, int(0.5 * K))], fill=(255, 255, 255, 70))
                d.rectangle([0, int(h - z0 * K) - max(1, int(0.6 * K)), w, int(h - z0 * K)], fill=(0, 0, 0, 50))
            elif k == "win":
                _, x, zc, ww, wh = it[:5]
                o = it[5] if len(it) > 5 else {}
                draw_window(img, x * K, h - (zc + wh / 2) * K, ww * K, wh * K, **o)
            elif k == "door":
                _, x, dw, dh = it[:4]
                o = it[4] if len(it) > 4 else {}
                draw_door(img, x * K, h, dw * K, dh * K, **o)
            elif k == "awn":
                _, x, zt, aw, drop = it[:5]
                o = it[5] if len(it) > 5 else {}
                draw_awning(img, x * K, h - zt * K, aw * K, drop * K, **o)
            elif k == "sign":
                _, x, zt, sw_, sh_ = it[:5]
                o = it[5] if len(it) > 5 else {}
                draw_sign(img, x * K, h - zt * K, sw_ * K, sh_ * K, **o)
            elif k == "fn":
                it[1](img, w, h)
        return img
    return fn


def window_row(xs, zc, ww, wh, **opts):
    return [("win", x, zc, ww, wh, dict(opts)) for x in xs]
