"""Piel de interfaz (9-patch neutros que Godot tiñe) e iconos (2D con degradados + 3D de bienes)."""
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from engine import Sprite, K, shade_color, to_img, to_arr
from textures import solid
from props import *

FONT_BOLD = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
SSU = 4


# ---------------------------------------------------------------------------------------------
# utilidades 2D
# ---------------------------------------------------------------------------------------------
def _canvas(n):
    return Image.new("RGBA", (n * SSU, n * SSU), (0, 0, 0, 0))


def _mask(n, fn):
    m = Image.new("L", (n * SSU, n * SSU), 0)
    fn(ImageDraw.Draw(m), SSU)
    return m


def _grad(size, top, bot, y0=0.0, y1=1.0):
    w, h = size
    t = np.clip((np.linspace(0, 1, h, dtype=np.float32) - y0) / max(1e-6, (y1 - y0)), 0, 1)[:, None, None]
    top, bot = np.array(top[:3], np.float32), np.array(bot[:3], np.float32)
    col = top[None, None, :] * (1 - t) + bot[None, None, :] * t
    col = np.repeat(col, w, axis=1)
    out = np.concatenate([col, np.full((h, w, 1), 255, np.float32)], axis=2)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def paint(canvas, mask, top, bot, outline=None, ow=0, shadow=False):
    """Pinta una forma con degradado vertical; opcionalmente contorno y sombra suave."""
    if shadow:
        sh = mask.filter(ImageFilter.GaussianBlur(3 * SSU))
        sh = sh.point(lambda v: int(v * 0.45))
        black = Image.new("RGBA", canvas.size, (10, 14, 24, 255))
        black.putalpha(sh)
        canvas.alpha_composite(black, (0, int(2.5 * SSU)))
    if outline is not None and ow > 0:
        ker = np.ones((2 * int(ow * SSU) + 1,) * 2, np.uint8)
        dil = Image.fromarray(cv2.dilate(np.asarray(mask), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, ker.shape)))
        o = Image.new("RGBA", canvas.size, tuple(outline[:3]) + (255,))
        o.putalpha(dil)
        canvas.alpha_composite(o)
    g = _grad(canvas.size, top, bot)
    g.putalpha(mask)
    canvas.alpha_composite(g)


def gloss(canvas, mask, strength=110, frac=0.5):
    """Brillo suave en la mitad superior de la forma."""
    w, h = canvas.size
    arr = np.asarray(mask, dtype=np.float32) / 255.0
    ys = np.where(arr.max(axis=1) > 0)[0]
    if len(ys) == 0:
        return
    y0, y1 = ys[0], ys[-1]
    t = np.clip((np.arange(h, dtype=np.float32) - y0) / max(1, (y1 - y0) * frac), 0, 1)
    a = (1 - t) ** 1.4 * strength
    g = np.zeros((h, w, 4), np.float32)
    g[..., :3] = 255
    g[..., 3] = arr * a[:, None]
    canvas.alpha_composite(Image.fromarray(g.astype(np.uint8), "RGBA"))


def finish(canvas, n):
    return canvas.resize((n, n), Image.LANCZOS)


# ---------------------------------------------------------------------------------------------
# piel 9-patch (neutra: Godot la tine con modulate)
# ---------------------------------------------------------------------------------------------
def _rounded(w, h, r):
    def fn(d, s):
        d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=r * s, fill=255)
    return fn


def skin_button(w=96, h=80, r=22):
    """Boton neutro: degradado, brillo superior, canto inferior mas oscuro y borde."""
    c = Image.new("RGBA", (w * SSU, h * SSU), (0, 0, 0, 0))
    m = Image.new("L", c.size, 0)
    _rounded(w, h, r)(ImageDraw.Draw(m), SSU)
    # borde exterior oscuro
    ol = Image.new("RGBA", c.size, (0, 0, 0, 255))
    ol.putalpha(m)
    c.alpha_composite(ol)
    # cuerpo (inset)
    inset = 3 * SSU
    m2 = Image.new("L", c.size, 0)
    ImageDraw.Draw(m2).rounded_rectangle([inset, inset, w * SSU - 1 - inset, (h - 7) * SSU], radius=(r - 3) * SSU, fill=255)
    body = _grad(c.size, (255, 255, 255), (206, 206, 206), 0.0, 0.92)
    body.putalpha(m2)
    # base inferior (canto 3D) mas oscura
    m3 = Image.new("L", c.size, 0)
    ImageDraw.Draw(m3).rounded_rectangle([inset, inset + 6 * SSU, w * SSU - 1 - inset, h * SSU - 1 - inset], radius=(r - 3) * SSU, fill=255)
    base = _grad(c.size, (150, 150, 150), (120, 120, 120))
    base.putalpha(m3)
    c.alpha_composite(base)
    c.alpha_composite(body)
    # brillo superior
    gl = Image.new("L", c.size, 0)
    ImageDraw.Draw(gl).rounded_rectangle([inset + 6 * SSU, inset + 3 * SSU, w * SSU - 1 - inset - 6 * SSU, int(h * 0.46) * SSU],
                                         radius=(r - 10) * SSU, fill=255)
    gl = gl.point(lambda v: int(v * 0.40))
    wh = Image.new("RGBA", c.size, (255, 255, 255, 255))
    wh.putalpha(gl)
    c.alpha_composite(wh)
    return c.resize((w, h), Image.LANCZOS)


def skin_panel(w=128, h=128, r=34):
    """Panel neutro (se tine oscuro): relleno medio + borde claro + sombra interior arriba."""
    c = Image.new("RGBA", (w * SSU, h * SSU), (0, 0, 0, 0))
    m = Image.new("L", c.size, 0)
    _rounded(w, h, r)(ImageDraw.Draw(m), SSU)
    edge = Image.new("RGBA", c.size, (255, 255, 255, 255))
    edge.putalpha(m)
    c.alpha_composite(edge)
    m2 = Image.new("L", c.size, 0)
    ImageDraw.Draw(m2).rounded_rectangle([3 * SSU, 3 * SSU, w * SSU - 1 - 3 * SSU, h * SSU - 1 - 3 * SSU], radius=(r - 3) * SSU, fill=255)
    body = _grad(c.size, (214, 214, 214), (176, 176, 176))
    body.putalpha(m2)
    c.alpha_composite(body)
    # veta clara superior
    gl = Image.new("L", c.size, 0)
    ImageDraw.Draw(gl).rounded_rectangle([8 * SSU, 7 * SSU, w * SSU - 1 - 8 * SSU, 16 * SSU], radius=5 * SSU, fill=255)
    gl = gl.point(lambda v: int(v * 0.18))
    wh = Image.new("RGBA", c.size, (255, 255, 255, 255))
    wh.putalpha(gl)
    c.alpha_composite(wh)
    return c.resize((w, h), Image.LANCZOS)


def skin_chip(w=64, h=64, r=16):
    c = Image.new("RGBA", (w * SSU, h * SSU), (0, 0, 0, 0))
    m = Image.new("L", c.size, 0)
    _rounded(w, h, r)(ImageDraw.Draw(m), SSU)
    e = Image.new("RGBA", c.size, (255, 255, 255, 255))
    e.putalpha(m)
    c.alpha_composite(e)
    m2 = Image.new("L", c.size, 0)
    ImageDraw.Draw(m2).rounded_rectangle([2 * SSU, 2 * SSU, w * SSU - 1 - 2 * SSU, h * SSU - 1 - 2 * SSU], radius=(r - 2) * SSU, fill=255)
    b = _grad(c.size, (236, 236, 236), (200, 200, 200))
    b.putalpha(m2)
    c.alpha_composite(b)
    return c.resize((w, h), Image.LANCZOS)


def skin_bar_bg(w=64, h=32):
    r = h // 2
    c = Image.new("RGBA", (w * SSU, h * SSU), (0, 0, 0, 0))
    m = Image.new("L", c.size, 0)
    _rounded(w, h, r)(ImageDraw.Draw(m), SSU)
    e = Image.new("RGBA", c.size, (255, 255, 255, 110))
    e.putalpha(m.point(lambda v: int(v * 0.43)))
    c.alpha_composite(e)
    m2 = Image.new("L", c.size, 0)
    ImageDraw.Draw(m2).rounded_rectangle([2 * SSU, 2 * SSU, w * SSU - 1 - 2 * SSU, h * SSU - 1 - 2 * SSU], radius=(r - 2) * SSU, fill=255)
    b = _grad(c.size, (20, 24, 34), (50, 56, 70))
    b.putalpha(m2.point(lambda v: int(v * 0.85)))
    c.alpha_composite(b)
    return c.resize((w, h), Image.LANCZOS)


def skin_bar_fill(w=64, h=32):
    r = h // 2
    c = Image.new("RGBA", (w * SSU, h * SSU), (0, 0, 0, 0))
    m = Image.new("L", c.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w * SSU - 1, h * SSU - 1], radius=r * SSU, fill=255)
    b = _grad(c.size, (255, 255, 255), (170, 170, 170), 0.0, 1.0)
    b.putalpha(m)
    c.alpha_composite(b)
    gl = Image.new("L", c.size, 0)
    ImageDraw.Draw(gl).rounded_rectangle([5 * SSU, 3 * SSU, w * SSU - 1 - 5 * SSU, int(h * 0.45) * SSU], radius=int(r * 0.6) * SSU, fill=255)
    gl = gl.point(lambda v: int(v * 0.45))
    wh = Image.new("RGBA", c.size, (255, 255, 255, 255))
    wh.putalpha(gl)
    c.alpha_composite(wh)
    return c.resize((w, h), Image.LANCZOS)


def skin_bubble(n=96):
    """Globo de aviso (circulo blanco con borde y pico): se tine con el color del estado."""
    c = _canvas(n)
    d = ImageDraw.Draw(c)
    s = SSU
    d.polygon([(n * 0.34 * s, n * 0.78 * s), (n * 0.5 * s, n * 0.96 * s), (n * 0.66 * s, n * 0.78 * s)], fill=(255, 255, 255, 255))
    m = _mask(n, lambda dd, ss: dd.ellipse([n * 0.04 * ss, n * 0.04 * ss, n * 0.96 * ss, n * 0.80 * ss], fill=255))
    d.polygon([(n * 0.34 * s, n * 0.74 * s), (n * 0.5 * s, n * 0.94 * s), (n * 0.66 * s, n * 0.74 * s)], fill=(255, 255, 255, 255))
    paint(c, m, (255, 255, 255), (214, 214, 214), outline=(60, 60, 70), ow=3, shadow=False)
    gloss(c, m, 90, 0.5)
    return finish(c, n)


# ---------------------------------------------------------------------------------------------
# iconos 2D
# ---------------------------------------------------------------------------------------------
def _font(sz):
    size = int(sz * SSU)
    for candidate in (FONT_BOLD, "arialbd.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


def icon_coin(n=128):
    c = _canvas(n)
    ring = _mask(n, lambda d, s: d.ellipse([n * .06 * s, n * .06 * s, n * .94 * s, n * .94 * s], fill=255))
    paint(c, ring, (255, 224, 110), (214, 148, 20), outline=(120, 76, 8), ow=2.5, shadow=True)
    inner = _mask(n, lambda d, s: d.ellipse([n * .16 * s, n * .16 * s, n * .84 * s, n * .84 * s], fill=255))
    paint(c, inner, (255, 206, 70), (236, 168, 28), outline=(184, 118, 12), ow=1.6)
    gloss(c, ring, 120, 0.45)
    d = ImageDraw.Draw(c)
    f = _font(n * 0.56)
    d.text((n * SSU / 2, n * SSU * 0.53), "$", font=f, fill=(150, 92, 8, 255), anchor="mm")
    d.text((n * SSU / 2 - 2, n * SSU * 0.53 - 3), "$", font=f, fill=(255, 238, 160, 150), anchor="mm")
    return finish(c, n)


def icon_simcash(n=128):
    c = _canvas(n)
    cx = n / 2
    pts = lambda s: [(cx * s, n * .04 * s), (n * .90 * s, n * .38 * s), (cx * s, n * .97 * s), (n * .10 * s, n * .38 * s)]
    m = _mask(n, lambda d, s: d.polygon(pts(s), fill=255))
    paint(c, m, (170, 242, 255), (28, 152, 224), outline=(12, 72, 128), ow=2.5, shadow=True)
    d = ImageDraw.Draw(c)
    s = SSU
    # facetas de diamante celeste
    d.polygon([(cx * s, n * .04 * s), (n * .90 * s, n * .38 * s), (cx * s, n * .40 * s)], fill=(224, 252, 255, 225))
    d.polygon([(cx * s, n * .04 * s), (n * .10 * s, n * .38 * s), (cx * s, n * .40 * s)], fill=(175, 240, 255, 230))
    d.polygon([(n * .10 * s, n * .38 * s), (cx * s, n * .40 * s), (cx * s, n * .97 * s)], fill=(54, 182, 242, 255))
    d.polygon([(n * .90 * s, n * .38 * s), (cx * s, n * .40 * s), (cx * s, n * .97 * s)], fill=(24, 134, 206, 255))
    d.line([(n * .10 * s, n * .38 * s), (n * .90 * s, n * .38 * s)], fill=(12, 72, 128, 140), width=int(1.5 * s))
    d.polygon([(n * .30 * s, n * .26 * s), (n * .42 * s, n * .12 * s), (n * .46 * s, n * .18 * s), (n * .34 * s, n * .32 * s)], fill=(255, 255, 255, 190))
    return finish(c, n)


def icon_pop(n=128):
    c = _canvas(n)
    for (cx, cy, k, top, bot) in ((0.66, 0.46, 0.82, (150, 200, 250), (80, 140, 214)), (0.36, 0.52, 1.0, (190, 224, 255), (100, 162, 232))):
        head = _mask(n, lambda d, s: d.ellipse([(cx - .17 * k) * n * s, (cy - .36 * k) * n * s, (cx + .17 * k) * n * s, (cy - .02 * k) * n * s], fill=255))
        body = _mask(n, lambda d, s: d.pieslice([(cx - .30 * k) * n * s, (cy + .02 * k) * n * s, (cx + .30 * k) * n * s, (cy + .62 * k) * n * s], 180, 360, fill=255)
                     if False else d.rounded_rectangle([(cx - .27 * k) * n * s, (cy + .04 * k) * n * s, (cx + .27 * k) * n * s, (cy + .50 * k) * n * s], radius=int(.2 * n * s * k), fill=255))
        paint(c, body, top, bot, outline=(30, 60, 110), ow=2.2, shadow=True)
        paint(c, head, top, bot, outline=(30, 60, 110), ow=2.2)
        gloss(c, head, 130, 0.5)
    return finish(c, n)


def icon_power(n=128):
    c = _canvas(n)
    p = [(.58, .03), (.18, .56), (.43, .56), (.30, .97), (.84, .38), (.55, .38), (.74, .03)]
    m = _mask(n, lambda d, s: d.polygon([(x * n * s, y * n * s) for x, y in p], fill=255))
    paint(c, m, (255, 240, 110), (255, 170, 20), outline=(140, 80, 4), ow=2.6, shadow=True)
    gloss(c, m, 150, 0.5)
    return finish(c, n)


def icon_water(n=128):
    c = _canvas(n)

    def draw(d, s):
        d.ellipse([n * .18 * s, n * .40 * s, n * .82 * s, n * .96 * s], fill=255)
        d.polygon([(n * .5 * s, n * .02 * s), (n * .21 * s, n * .56 * s), (n * .79 * s, n * .56 * s)], fill=255)
    m = _mask(n, draw)
    paint(c, m, (150, 220, 255), (40, 128, 214), outline=(16, 64, 130), ow=2.6, shadow=True)
    d = ImageDraw.Draw(c)
    s = SSU
    d.ellipse([n * .30 * s, n * .56 * s, n * .42 * s, n * .80 * s], fill=(255, 255, 255, 170))
    return finish(c, n)


def icon_star(n=128):
    c = _canvas(n)
    pts = lambda s: [(n * (0.5 + (0.48 if i % 2 == 0 else 0.21) * math.cos(-math.pi / 2 + i * math.pi / 5)) * s,
                      n * (0.54 + (0.48 if i % 2 == 0 else 0.21) * math.sin(-math.pi / 2 + i * math.pi / 5)) * s) for i in range(10)]
    m = _mask(n, lambda d, s: d.polygon(pts(s), fill=255))
    paint(c, m, (255, 238, 120), (250, 176, 20), outline=(150, 84, 4), ow=2.6, shadow=True)
    gloss(c, m, 150, 0.45)
    return finish(c, n)


def icon_smile(n=128):
    c = _canvas(n)
    m = _mask(n, lambda d, s: d.ellipse([n * .05 * s, n * .05 * s, n * .95 * s, n * .95 * s], fill=255))
    paint(c, m, (255, 236, 110), (250, 170, 24), outline=(150, 84, 4), ow=2.6, shadow=True)
    d = ImageDraw.Draw(c)
    s = SSU
    for ex in (0.34, 0.66):
        d.ellipse([(ex - .06) * n * s, .30 * n * s, (ex + .06) * n * s, .50 * n * s], fill=(90, 50, 10, 255))
    d.arc([.26 * n * s, .30 * n * s, .74 * n * s, .80 * n * s], 20, 160, fill=(90, 50, 10, 255), width=int(.055 * n * s))
    gloss(c, m, 110, 0.4)
    return finish(c, n)


def icon_level(n=128):
    c = _canvas(n)
    pts = lambda s: [(n * (0.5 + 0.47 * math.cos(math.pi / 6 + i * math.pi / 3)) * s, n * (0.5 + 0.47 * math.sin(math.pi / 6 + i * math.pi / 3)) * s) for i in range(6)]
    m = _mask(n, lambda d, s: d.polygon(pts(s), fill=255))
    paint(c, m, (110, 176, 255), (36, 90, 190), outline=(16, 40, 96), ow=3, shadow=True)
    inner = _mask(n, lambda d, s: d.polygon([(n * (0.5 + 0.36 * math.cos(math.pi / 6 + i * math.pi / 3)) * s, n * (0.5 + 0.36 * math.sin(math.pi / 6 + i * math.pi / 3)) * s) for i in range(6)], fill=255))
    paint(c, inner, (70, 130, 226), (30, 76, 168), outline=(150, 200, 255), ow=1.4)
    gloss(c, m, 110, 0.45)
    return finish(c, n)


def icon_rail(n=128):
    """Icono 2D de ferrocarril: traviesas, rieles en perspectiva y frontal de locomotora."""
    c = _canvas(n)
    # Traviesas inferiores en perspectiva
    ties = _mask(n, lambda d, s: [
        d.polygon([(n * (0.18 - i * 0.05) * s, n * (0.70 + i * 0.09) * s),
                   (n * (0.82 + i * 0.05) * s, n * (0.70 + i * 0.09) * s),
                   (n * (0.84 + i * 0.05) * s, n * (0.75 + i * 0.09) * s),
                   (n * (0.16 - i * 0.05) * s, n * (0.75 + i * 0.09) * s)], fill=255)
        for i in range(3)
    ])
    paint(c, ties, (150, 108, 72), (92, 62, 42), outline=(48, 32, 20), ow=1.8, shadow=True)
    # Rieles convergentes
    rails = _mask(n, lambda d, s: [
        d.polygon([(n * .32 * s, n * .64 * s), (n * .38 * s, n * .64 * s), (n * .24 * s, n * .96 * s), (n * .12 * s, n * .96 * s)], fill=255),
        d.polygon([(n * .62 * s, n * .64 * s), (n * .68 * s, n * .64 * s), (n * .88 * s, n * .96 * s), (n * .76 * s, n * .96 * s)], fill=255),
    ])
    paint(c, rails, (236, 244, 252), (144, 158, 176), outline=(44, 54, 68), ow=2.0)
    # Cuerpo frontal de la locomotora
    body = _mask(n, lambda d, s: d.rounded_rectangle([n * .22 * s, n * .08 * s, n * .78 * s, n * .72 * s], radius=n * .14 * s, fill=255))
    paint(c, body, (226, 68, 72), (148, 32, 44), outline=(54, 20, 28), ow=2.6, shadow=True)
    # Parabrisas azul oscuro y faros dorados
    glass = _mask(n, lambda d, s: d.rounded_rectangle([n * .29 * s, n * .18 * s, n * .71 * s, n * .44 * s], radius=n * .06 * s, fill=255))
    paint(c, glass, (150, 212, 248), (48, 104, 158), outline=(24, 48, 78), ow=1.6)
    lights = _mask(n, lambda d, s: [
        d.ellipse([n * .28 * s, n * .51 * s, n * .41 * s, n * .64 * s], fill=255),
        d.ellipse([n * .59 * s, n * .51 * s, n * .72 * s, n * .64 * s], fill=255),
    ])
    paint(c, lights, (255, 246, 156), (242, 186, 48), outline=(120, 78, 14), ow=1.5)
    gloss(c, body, 110, 0.42)
    return finish(c, n)


def icon_gear(n=128):
    """Icono 2D de engranaje metalico de 8 dientes con centro hueco."""
    c = _canvas(n)
    r_outer, r_body, r_hole = 0.46, 0.35, 0.14
    r_root, w_root, w_tip = 0.31, 0.075, 0.058

    def draw(d, s):
        for i in range(8):
            ang = i * math.pi / 4
            ux, uy = math.cos(ang), math.sin(ang)
            tx, ty = -uy, ux
            pts = [
                (n * (0.5 + r_root * ux - w_root * tx) * s, n * (0.5 + r_root * uy - w_root * ty) * s),
                (n * (0.5 + r_outer * ux - w_tip * tx) * s, n * (0.5 + r_outer * uy - w_tip * ty) * s),
                (n * (0.5 + r_outer * ux + w_tip * tx) * s, n * (0.5 + r_outer * uy + w_tip * ty) * s),
                (n * (0.5 + r_root * ux + w_root * tx) * s, n * (0.5 + r_root * uy + w_root * ty) * s),
            ]
            d.polygon(pts, fill=255)
        d.ellipse([n * (0.5 - r_body) * s, n * (0.5 - r_body) * s, n * (0.5 + r_body) * s, n * (0.5 + r_body) * s], fill=255)
        d.ellipse([n * (0.5 - r_hole) * s, n * (0.5 - r_hole) * s, n * (0.5 + r_hole) * s, n * (0.5 + r_hole) * s], fill=0)

    m = _mask(n, draw)
    paint(c, m, (234, 240, 248), (146, 158, 174), outline=(38, 46, 58), ow=2.5, shadow=True)
    ring = _canvas(n)
    rd = ImageDraw.Draw(ring)
    s = SSU
    for r_ring, col, w in ((0.245, (48, 58, 74, 75), 0.028), (0.232, (246, 250, 255, 130), 0.020)):
        rd.ellipse(
            [n * (0.5 - r_ring) * s, n * (0.5 - r_ring) * s, n * (0.5 + r_ring) * s, n * (0.5 + r_ring) * s],
            outline=col,
            width=max(1, int(w * n * s)),
        )
    c.alpha_composite(ring)
    gloss(c, m, 115, 0.42)
    return finish(c, n)


ICONS_2D = {"coin": icon_coin, "simcash": icon_simcash, "pop": icon_pop, "power": icon_power,
            "water": icon_water, "star": icon_star, "smile": icon_smile, "level": icon_level,
            "rail": icon_rail, "gear": icon_gear}


# ---------------------------------------------------------------------------------------------
# iconos de bienes (miniaturas 3D con el motor isometrico)
# ---------------------------------------------------------------------------------------------
def _tile(fn, n=128, height=40):
    sp = Sprite(1, 1, height, padx=10, pad_bottom=10, top_extra=8)
    fn(sp)
    im = sp.finish(outline=True, shadow_alpha=0.0, outline_px=1.8)
    bb = im.getbbox()
    im = im.crop(bb)
    side = max(im.size) + 8
    out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    out.alpha_composite(im, ((side - im.width) // 2, (side - im.height) // 2))
    return out.resize((n, n), Image.LANCZOS)


def _bx(sp, cx, cy, hx, hy, z0, z1, col, k=1.0):
    t, l, r = shade_color(col, 1.12 * k), shade_color(col, 1.0 * k), shade_color(col, 0.74 * k)
    sp.box(cx - hx, cy - hy, cx + hx, cy + hy, z0, z1, top=solid(t, 0.03), left=solid(l, 0.03), right=solid(r, 0.03), ao=False, shadow=False)


def g_metal(sp):
    for i, z in enumerate((0, 6, 12)):
        _bx(sp, 0.5, 0.5, 0.30 - i * 0.03, 0.12, z, z + 6, (150, 164, 180))
    _bx(sp, 0.5, 0.5, 0.20, 0.12, 18, 24, (190, 202, 216))


def g_madera(sp):
    for i, (cy, z) in enumerate(((0.34, 0), (0.5, 0), (0.66, 0), (0.42, 8), (0.58, 8))):
        _bx(sp, 0.5, cy, 0.30, 0.07, z, z + 8, (176, 124, 66) if i % 2 else (160, 110, 56))


def g_plastico(sp):
    sp.cylinder(0.5, 0.5, 0, 14, 26, (232, 110, 50), band=(9, 12, (210, 90, 40)), top_color=(246, 150, 90), shadow=False)


def g_minerales(sp):
    sp.blob(0.40, 0.5, 8, 11, (176, 82, 78), 0.8, 2, variation=0.2, shadow=False)
    sp.blob(0.62, 0.56, 6, 9, (204, 112, 96), 0.8, 3, variation=0.2, shadow=False)
    sp.blob(0.54, 0.40, 14, 7, (140, 60, 60), 0.8, 4, variation=0.2, shadow=False)


def g_quimicos(sp):
    sp.cylinder(0.5, 0.5, 0, 6, 10, (200, 230, 220), top_color=(210, 240, 230), shadow=False)
    sp.blob(0.5, 0.5, 11, 12, (96, 210, 110), 0.95, 5, shadow=False, specular=0.4)
    sp.cylinder(0.5, 0.5, 20, 3.6, 10, (220, 240, 236), top_color=(240, 250, 246), shadow=False)


def g_semillas(sp):
    sp.blob(0.5, 0.5, 11, 15, (214, 188, 90), 0.9, 6, shadow=False, variation=0.12)
    sp.cylinder(0.5, 0.5, 20, 6, 3, (168, 130, 60), top_color=(190, 156, 80), shadow=False)
    sp.blob(0.5, 0.5, 26, 4, (150, 190, 70), 0.8, 7, shadow=False)


def g_textiles(sp):
    sp.cylinder(0.40, 0.5, 0, 9, 22, (84, 132, 214), top_color=(120, 164, 236), shadow=False)
    sp.cylinder(0.64, 0.56, 0, 8, 18, (232, 96, 130), top_color=(246, 140, 168), shadow=False)


def g_martillo(sp):
    _bx(sp, 0.5, 0.5, 0.05, 0.05, 0, 26, (176, 122, 62))
    _bx(sp, 0.5, 0.5, 0.22, 0.07, 26, 36, (150, 158, 170))


def g_escalera(sp):
    for cy in (0.38, 0.62):
        _bx(sp, 0.5, cy, 0.30, 0.025, 0, 6, (200, 140, 70))
    for cx in (0.30, 0.42, 0.54, 0.66):
        _bx(sp, cx, 0.5, 0.025, 0.14, 1, 5, (222, 164, 90))


def g_pala(sp):
    _bx(sp, 0.5, 0.5, 0.045, 0.045, 10, 36, (176, 122, 62))
    _bx(sp, 0.5, 0.5, 0.16, 0.10, 0, 11, (154, 168, 182))


def g_ladrillos(sp):
    for i, (cx, cy, z) in enumerate(((0.36, 0.40, 0), (0.64, 0.40, 0), (0.36, 0.60, 0), (0.64, 0.60, 0), (0.5, 0.5, 7))):
        _bx(sp, cx, cy, 0.13, 0.08, z, z + 7, (206, 92, 62) if i % 2 else (190, 80, 54))


def g_cemento(sp):
    _bx(sp, 0.5, 0.5, 0.26, 0.17, 0, 14, (176, 176, 170))
    _bx(sp, 0.5, 0.5, 0.20, 0.10, 14, 18, (196, 196, 190))


def g_pintura(sp):
    sp.cylinder(0.5, 0.5, 0, 13, 20, (206, 210, 216), band=(7, 14, (60, 160, 224)), top_color=(236, 240, 244), shadow=False)
    sp.cylinder(0.5, 0.5, 20, 9, 1.5, (60, 160, 224), top_color=(96, 190, 248), shadow=False)


def g_cesped(sp):
    sp.cylinder(0.5, 0.5, 0, 11, 26, (96, 176, 70), top_color=(130, 206, 90), shadow=False, band=(3, 5, (140, 100, 60)))


def g_arbustos(sp):
    sp.blob(0.40, 0.5, 9, 11, (56, 140, 70), 0.9, 8, shadow=False)
    sp.blob(0.62, 0.52, 8, 10, (76, 164, 80), 0.9, 9, shadow=False)
    sp.blob(0.52, 0.46, 16, 8, (96, 180, 86), 0.9, 10, shadow=False)


def g_maceta(sp):
    sp.cylinder(0.5, 0.5, 0, 11, 14, (206, 118, 82), top_color=(120, 82, 56), shadow=False, band=(10, 14, (226, 140, 100)))
    sp.blob(0.5, 0.5, 20, 11, (84, 170, 80), 0.9, 11, shadow=False)
    sp.blob(0.52, 0.5, 26, 4.5, (240, 120, 150), 0.9, 12, shadow=False)


def g_sofa(sp):
    _bx(sp, 0.5, 0.5, 0.32, 0.18, 2, 10, (150, 98, 190))
    _bx(sp, 0.5, 0.40, 0.32, 0.05, 10, 22, (136, 86, 176))
    _bx(sp, 0.20, 0.5, 0.06, 0.18, 10, 17, (136, 86, 176))
    _bx(sp, 0.80, 0.5, 0.06, 0.18, 10, 17, (136, 86, 176))


def g_mesa(sp):
    _bx(sp, 0.5, 0.5, 0.32, 0.22, 16, 20, (200, 152, 98))
    for cx, cy in ((0.22, 0.34), (0.78, 0.34), (0.22, 0.66), (0.78, 0.66)):
        _bx(sp, cx, cy, 0.03, 0.03, 0, 16, (156, 112, 66))


def g_cortinas(sp):
    _bx(sp, 0.5, 0.5, 0.34, 0.02, 30, 33, (120, 80, 50))
    for i, cx in enumerate((0.26, 0.38, 0.50, 0.62, 0.74)):
        _bx(sp, cx, 0.5, 0.06, 0.03, 4, 30, (226, 96, 136) if i % 2 else (206, 76, 118))


def g_excavadora(sp):
    _bx(sp, 0.5, 0.5, 0.28, 0.18, 0, 7, (60, 64, 70))
    _bx(sp, 0.52, 0.5, 0.22, 0.16, 7, 20, (242, 182, 50))
    _bx(sp, 0.24, 0.5, 0.06, 0.22, 2, 16, (210, 150, 36))


def g_apisonadora(sp):
    sp.cylinder(0.32, 0.5, 0, 10, 14, (140, 146, 156), top_color=(170, 176, 186), shadow=False)
    _bx(sp, 0.58, 0.5, 0.20, 0.15, 4, 20, (224, 116, 60))


def g_hormigonera(sp):
    _bx(sp, 0.5, 0.5, 0.26, 0.18, 0, 6, (90, 96, 106))
    sp.blob(0.5, 0.5, 16, 14, (164, 174, 186), 0.9, 3, shadow=False)


def g_camara(sp):
    _bx(sp, 0.5, 0.5, 0.24, 0.16, 8, 22, (96, 108, 122))
    sp.cylinder(0.32, 0.5, 10, 6, 8, (46, 52, 60), top_color=(90, 170, 230), shadow=False)


def g_candado(sp):
    _bx(sp, 0.5, 0.5, 0.22, 0.12, 0, 18, (218, 166, 64))
    _bx(sp, 0.38, 0.5, 0.04, 0.04, 18, 30, (170, 178, 188))
    _bx(sp, 0.62, 0.5, 0.04, 0.04, 18, 30, (170, 178, 188))
    _bx(sp, 0.5, 0.5, 0.16, 0.04, 28, 32, (190, 198, 208))


def g_viga(sp):
    _bx(sp, 0.5, 0.5, 0.34, 0.16, 0, 5, (126, 142, 164))
    _bx(sp, 0.5, 0.5, 0.34, 0.05, 5, 17, (110, 126, 148))
    _bx(sp, 0.5, 0.5, 0.34, 0.16, 17, 22, (144, 160, 182))


def g_harina(sp):
    _bx(sp, 0.5, 0.5, 0.24, 0.18, 0, 18, (238, 228, 200))
    _bx(sp, 0.5, 0.5, 0.24, 0.18, 12, 16, (196, 94, 62))


def g_cacao(sp):
    sp.blob(0.42, 0.50, 10, 13, (120, 68, 44), 0.75, 1, shadow=False)
    sp.blob(0.62, 0.55, 8, 10, (144, 84, 54), 0.75, 2, shadow=False)


def g_silicio(sp):
    _bx(sp, 0.5, 0.5, 0.28, 0.24, 2, 7, (64, 126, 174))
    _bx(sp, 0.5, 0.5, 0.14, 0.14, 7, 13, (46, 54, 68))


def g_bateria(sp):
    _bx(sp, 0.5, 0.5, 0.18, 0.14, 0, 22, (58, 178, 124))
    _bx(sp, 0.5, 0.5, 0.18, 0.14, 16, 22, (48, 56, 64))
    _bx(sp, 0.5, 0.5, 0.07, 0.07, 22, 26, (214, 218, 224))


def g_arcilla(sp):
    sp.blob(0.45, 0.52, 9, 13, (198, 114, 80), 0.85, 4, shadow=False)
    sp.blob(0.60, 0.44, 14, 10, (176, 96, 66), 0.85, 5, shadow=False)


def g_pigmento(sp):
    for i, (cx, col) in enumerate(((0.32, (232, 76, 116)), (0.50, (242, 198, 56)), (0.68, (76, 152, 232)))):
        sp.cylinder(cx, 0.52, 0, 7, 18, col, top_color=(244, 244, 246), shadow=False)


def g_pan(sp):
    sp.blob(0.5, 0.5, 9, 16, (214, 156, 78), 0.72, 6, shadow=False)
    _bx(sp, 0.5, 0.5, 0.18, 0.05, 16, 18, (240, 206, 136))


def g_pastel(sp):
    sp.cylinder(0.5, 0.5, 0, 16, 16, (236, 146, 166), band=(6, 10, (250, 242, 234)), top_color=(250, 242, 234), shadow=False)
    sp.blob(0.5, 0.5, 19, 4.5, (214, 48, 62), 0.9, 1, shadow=False)


def g_bombones(sp):
    _bx(sp, 0.5, 0.5, 0.28, 0.20, 0, 8, (186, 62, 76))
    for cx in (0.36, 0.50, 0.64):
        _bx(sp, cx, 0.50, 0.05, 0.08, 8, 14, (108, 62, 42))


def g_pizza(sp):
    sp.cylinder(0.5, 0.5, 0, 17, 4, (226, 174, 96), top_color=(236, 196, 84), shadow=False)
    for (px, py) in ((0.40, 0.44), (0.60, 0.48), (0.48, 0.62)):
        sp.blob(px, py, 5, 3.2, (206, 62, 52), 0.6, 2, shadow=False)


def g_batido(sp):
    sp.cylinder(0.5, 0.5, 0, 9, 22, (168, 108, 76), top_color=(244, 236, 226), shadow=False)
    _bx(sp, 0.54, 0.50, 0.02, 0.02, 22, 32, (230, 84, 96))


def g_menu_gourmet(sp):
    sp.cylinder(0.5, 0.5, 0, 17, 4, (244, 244, 248), top_color=(250, 250, 252), shadow=False)
    sp.blob(0.5, 0.5, 7, 10, (196, 138, 64), 0.7, 3, shadow=False)
    sp.cylinder(0.5, 0.5, 16, 3.5, 3.5, (214, 218, 224), shadow=False)


def g_telefono(sp):
    _bx(sp, 0.5, 0.5, 0.14, 0.24, 0, 5, (48, 54, 66))
    _bx(sp, 0.5, 0.5, 0.11, 0.20, 5, 7, (86, 172, 236))


def g_dron(sp):
    _bx(sp, 0.5, 0.5, 0.14, 0.14, 6, 12, (226, 230, 236))
    for (cx, cy) in ((0.26, 0.26), (0.74, 0.26), (0.26, 0.74), (0.74, 0.74)):
        sp.cylinder(cx, cy, 10, 8, 2, (76, 172, 230), shadow=False)


def g_consola(sp):
    _bx(sp, 0.5, 0.5, 0.26, 0.18, 0, 10, (56, 60, 74))
    _bx(sp, 0.5, 0.5, 0.26, 0.18, 7, 9, (110, 96, 226))


def g_escultura(sp):
    _bx(sp, 0.5, 0.5, 0.18, 0.18, 0, 8, (140, 136, 128))
    sp.cylinder(0.5, 0.5, 8, 9, 18, (224, 214, 194), shadow=False)
    sp.blob(0.5, 0.5, 29, 7, (232, 222, 202), 1.0, 1, shadow=False)


def g_cuadro(sp):
    _bx(sp, 0.5, 0.5, 0.24, 0.04, 2, 28, (168, 120, 66))
    _bx(sp, 0.5, 0.5, 0.19, 0.05, 5, 25, (236, 130, 156))


def g_ceramica(sp):
    sp.cylinder(0.5, 0.5, 0, 11, 18, (74, 168, 186), band=(6, 11, (240, 232, 206)), top_color=(120, 206, 220), shadow=False)
    sp.cylinder(0.5, 0.5, 18, 6, 5, (74, 168, 186), top_color=(56, 120, 136), shadow=False)


def g_hielo_puro(sp):
    _bx(sp, 0.44, 0.50, 0.20, 0.18, 0, 18, (118, 214, 246), 1.05)
    _bx(sp, 0.44, 0.50, 0.16, 0.14, 18, 23, (196, 242, 255))
    sp.cone(0.68, 0.56, 0, 7, 22, (148, 230, 255), shadow=False)


def g_piel_artica(sp):
    sp.blob(0.50, 0.52, 7, 16, (156, 118, 84), 0.55, 2, variation=0.14, shadow=False)
    sp.blob(0.50, 0.48, 13, 14, (238, 230, 218), 0.62, 3, variation=0.14, shadow=False)
    sp.blob(0.46, 0.44, 18, 9, (250, 246, 240), 0.70, 4, variation=0.10, shadow=False)


def g_abrigo_polar(sp):
    _bx(sp, 0.50, 0.50, 0.24, 0.12, 3, 24, (54, 118, 198))
    _bx(sp, 0.24, 0.50, 0.06, 0.09, 7, 22, (46, 104, 178))
    _bx(sp, 0.76, 0.50, 0.06, 0.09, 7, 22, (46, 104, 178))
    _bx(sp, 0.50, 0.50, 0.25, 0.13, 0, 3.5, (242, 240, 236))
    sp.blob(0.50, 0.50, 26, 9.5, (246, 244, 240), 0.78, 5, shadow=False)


def g_chocolate_caliente(sp):
    sp.cylinder(0.48, 0.50, 0, 12, 20, (196, 62, 56), band=(6, 10, (246, 236, 214)), top_color=(102, 54, 32), shadow=False)
    sp.blob(0.48, 0.50, 22, 8.5, (248, 244, 236), 0.70, 6, shadow=False)
    _bx(sp, 0.70, 0.50, 0.05, 0.03, 6, 16, (214, 72, 66))
    _bx(sp, 0.54, 0.48, 0.02, 0.02, 22, 31, (154, 90, 48))


def g_granito(sp):
    _bx(sp, 0.44, 0.54, 0.22, 0.18, 0, 13, (124, 128, 136))
    _bx(sp, 0.54, 0.46, 0.18, 0.15, 13, 23, (164, 170, 178))


def g_cobre(sp):
    for (cx, cy, z) in ((0.38, 0.56, 0), (0.62, 0.56, 0), (0.50, 0.44, 8)):
        _bx(sp, cx, cy, 0.14, 0.08, z, z + 8, (212, 118, 66))
        _bx(sp, cx, cy, 0.11, 0.06, z + 8, z + 10, (238, 154, 96))


def g_campana_bronce(sp):
    _bx(sp, 0.50, 0.50, 0.28, 0.05, 25, 30, (132, 86, 48))
    sp.frustum(0.50, 0.50, 4, 13.5, 7.5, 19, (212, 156, 66), top_color=(240, 194, 98), shadow=False)
    sp.cylinder(0.50, 0.50, 1, 3.0, 4, (146, 104, 42), shadow=False)


def g_queso_curado(sp):
    sp.cylinder(0.50, 0.50, 0, 17, 13, (238, 188, 54), band=(0, 2.5, (198, 140, 38)), top_color=(250, 212, 86), shadow=False)
    sp.blob(0.62, 0.44, 14, 3.2, (218, 160, 42), 0.7, 1, shadow=False)
    sp.blob(0.42, 0.58, 14, 2.6, (218, 160, 42), 0.7, 2, shadow=False)


def g_arenisca(sp):
    _bx(sp, 0.46, 0.52, 0.26, 0.18, 0, 11, (198, 108, 62))
    _bx(sp, 0.54, 0.46, 0.20, 0.15, 11, 21, (222, 138, 84))


def g_agave(sp):
    sp.blob(0.50, 0.52, 9, 10, (66, 144, 128), 0.85, 3, shadow=False)
    for (cx, cy, h) in ((0.30, 0.50, 18), (0.70, 0.50, 18), (0.50, 0.30, 18), (0.50, 0.70, 18), (0.50, 0.50, 26)):
        sp.cone(cx, cy, 4, 5.5, h, (86, 176, 154), shadow=False)


def g_vasija_adobe(sp):
    sp.frustum(0.50, 0.50, 0, 7.5, 13.0, 13, (198, 102, 64), top_color=(198, 102, 64), shadow=False)
    sp.frustum(0.50, 0.50, 13, 13.0, 6.5, 9, (198, 102, 64), band=(2, 5, (68, 176, 186)), top_color=(102, 54, 36), shadow=False)
    sp.cylinder(0.50, 0.50, 22, 7.5, 3, (238, 222, 192), top_color=(96, 50, 34), shadow=False)


def g_elixir_agave(sp):
    sp.cylinder(0.50, 0.50, 0, 11, 16, (214, 146, 48), band=(5, 11, (64, 168, 148)), top_color=(238, 176, 74), shadow=False)
    sp.cylinder(0.50, 0.50, 16, 4.5, 9, (222, 158, 56), top_color=(244, 192, 94), shadow=False)
    sp.cylinder(0.50, 0.50, 25, 3.8, 4, (162, 106, 56), top_color=(190, 132, 76), shadow=False)


def g_coral_marino(sp):
    _bx(sp, 0.50, 0.52, 0.22, 0.16, 0, 4, (226, 206, 164))
    sp.cylinder(0.42, 0.50, 4, 4.5, 17, (242, 100, 108), top_color=(252, 140, 146), shadow=False)
    sp.cylinder(0.60, 0.54, 4, 4.0, 14, (246, 142, 82), top_color=(254, 176, 118), shadow=False)
    sp.blob(0.42, 0.48, 22, 5.5, (246, 118, 126), 0.9, 4, shadow=False)
    sp.blob(0.60, 0.54, 19, 5.0, (250, 156, 98), 0.9, 5, shadow=False)


def g_perla(sp):
    sp.cylinder(0.50, 0.52, 0, 16, 6, (230, 194, 210), top_color=(246, 226, 236), shadow=False)
    sp.blob(0.50, 0.50, 12, 9.5, (250, 246, 252), 0.95, 7, shadow=False, specular=0.55)


def g_tabla_surf(sp):
    _bx(sp, 0.50, 0.50, 0.11, 0.04, 2, 30, (56, 196, 212))
    _bx(sp, 0.50, 0.50, 0.04, 0.045, 2, 30, (246, 102, 88))
    _bx(sp, 0.50, 0.50, 0.07, 0.042, 28, 34, (248, 214, 72))


def g_coctel_coco(sp):
    sp.blob(0.50, 0.52, 10, 13, (124, 82, 48), 0.85, 8, shadow=False)
    sp.cylinder(0.50, 0.52, 16, 8.5, 3, (246, 242, 230), top_color=(252, 250, 244), shadow=False)
    _bx(sp, 0.58, 0.48, 0.025, 0.025, 18, 32, (242, 74, 98))
    _bx(sp, 0.36, 0.52, 0.05, 0.03, 18, 25, (248, 210, 56))


def g_jade_ancestral(sp):
    _bx(sp, 0.50, 0.52, 0.20, 0.16, 0, 7, (214, 168, 72))
    sp.cone(0.50, 0.50, 7, 10.5, 22, (46, 214, 128), shadow=False)
    _bx(sp, 0.50, 0.50, 0.12, 0.10, 7, 16, (72, 236, 152))


def g_ambrosia(sp):
    sp.frustum(0.50, 0.50, 0, 6.5, 11.0, 16, (238, 188, 56), band=(6, 10, (206, 146, 38)), top_color=(254, 236, 120), shadow=False)
    sp.blob(0.50, 0.50, 19, 7.0, (255, 242, 146), 0.75, 9, shadow=False, specular=0.5)


def g_alma_espectral(sp):
    _bx(sp, 0.50, 0.50, 0.16, 0.14, 0, 5, (76, 82, 98))
    _bx(sp, 0.50, 0.50, 0.14, 0.12, 22, 26, (176, 142, 78))
    sp.blob(0.50, 0.50, 14, 10.5, (72, 244, 232), 1.0, 10, shadow=False, specular=0.55)


def g_chip_cuantico(sp):
    _bx(sp, 0.50, 0.50, 0.28, 0.24, 2, 7, (50, 58, 74))
    _bx(sp, 0.50, 0.50, 0.30, 0.04, 1, 4, (232, 184, 56))
    _bx(sp, 0.50, 0.50, 0.04, 0.26, 1, 4, (232, 184, 56))
    _bx(sp, 0.50, 0.50, 0.14, 0.12, 7, 13, (44, 232, 252))


GOOD_ICONS = {"metal": g_metal, "madera": g_madera, "plastico": g_plastico, "minerales": g_minerales, "quimicos": g_quimicos,
              "semillas": g_semillas, "textiles": g_textiles, "harina": g_harina, "cacao": g_cacao,
              "silicio": g_silicio, "bateria": g_bateria, "arcilla": g_arcilla, "pigmento": g_pigmento,
              "martillo": g_martillo, "escalera": g_escalera, "pala": g_pala,
              "ladrillos": g_ladrillos, "cemento": g_cemento, "pintura": g_pintura, "cesped": g_cesped, "arbustos": g_arbustos,
              "maceta": g_maceta, "sofa": g_sofa, "mesa": g_mesa, "cortinas": g_cortinas,
              "pan": g_pan, "pastel": g_pastel, "bombones": g_bombones, "pizza": g_pizza, "batido": g_batido, "menu_gourmet": g_menu_gourmet,
              "telefono": g_telefono, "dron": g_dron, "consola": g_consola, "escultura": g_escultura, "cuadro": g_cuadro, "ceramica": g_ceramica,
              "excavadora": g_excavadora, "apisonadora": g_apisonadora, "hormigonera": g_hormigonera,
              "camara": g_camara, "candado": g_candado, "viga": g_viga,
              "hielo_puro": g_hielo_puro, "piel_artica": g_piel_artica, "abrigo_polar": g_abrigo_polar, "chocolate_caliente": g_chocolate_caliente,
              "granito": g_granito, "cobre": g_cobre, "campana_bronce": g_campana_bronce, "queso_curado": g_queso_curado,
              "arenisca": g_arenisca, "agave": g_agave, "vasija_adobe": g_vasija_adobe, "elixir_agave": g_elixir_agave,
              "coral_marino": g_coral_marino, "perla": g_perla, "tabla_surf": g_tabla_surf, "coctel_coco": g_coctel_coco,
              "jade_ancestral": g_jade_ancestral, "ambrosia": g_ambrosia, "alma_espectral": g_alma_espectral, "chip_cuantico": g_chip_cuantico}
