"""Motor de render isometrico (Pillow + numpy + OpenCV).

Proyeccion identica a la del juego (game_data.gd):
    pantalla_x = (x - y) * 64        pantalla_y = (x + y) * 32 - z
con x, y en casillas y z en pixeles base (casilla = 128x64).
Se renderiza a K = S*SS pixeles por pixel base y se reduce SS veces (antialiasing).
"""
import math
import numpy as np
import cv2
from PIL import Image, ImageDraw

S = 2          # escala final del sprite respecto a la casilla base de 128x64
SS = 3         # supersampling
K = S * SS
TW, TH = 128.0, 64.0
EDGE = math.hypot(TW / 2, TH / 2)     # longitud en pantalla de un lado de casilla (71.55)

LIGHT_TOP = (1.06, 1.05, 1.00)
LIGHT_PY = (0.93, 0.90, 0.85)         # cara que mira a +y (izquierda en pantalla)
LIGHT_PX = (0.68, 0.70, 0.80)         # cara que mira a +x (derecha en pantalla)
SHADOW_DIR = (0.75, 0.32)             # desplazamiento en pantalla de la sombra por px de altura


def noise(w, h, cell, seed=0):
    rng = np.random.default_rng(seed)
    gw, gh = max(2, int(w / cell) + 2), max(2, int(h / cell) + 2)
    g = rng.random((gh, gw)).astype(np.float32)
    return cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)


def to_arr(img):
    return np.asarray(img, dtype=np.float32) / 255.0


def to_img(arr):
    return Image.fromarray((np.clip(arr, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def shade_color(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3])


def downsample(img, f):
    """Reduce f veces con alfa premultiplicado (sin halos oscuros)."""
    a = to_arr(img)
    a[..., :3] *= a[..., 3:4]
    h, w = a.shape[0] // f, a.shape[1] // f
    a = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
    alpha = a[..., 3:4]
    a[..., :3] = np.where(alpha > 1e-4, a[..., :3] / np.maximum(alpha, 1e-4), 0)
    return to_img(a)


class Sprite:
    """Lienzo de un edificio de sw x sh casillas con altura maxima 'height' (px base)."""

    def __init__(self, sw, sh, height, padx=56, pad_bottom=44, top_extra=46):
        self.sw, self.sh = sw, sh
        self.ox = sh * TW / 2 + padx                   # esquina N de la huella (px base)
        self.oy = height + top_extra
        self.w_base = (sw + sh) * TW / 2 + 2 * padx
        self.h_base = (sw + sh) * TH / 2 + self.oy + pad_bottom
        self.W, self.H = int(self.w_base * K), int(self.h_base * K)
        self.img = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.ground = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.shadows = []            # poligonos (px lienzo)
        self.smoke = []              # puntos (px base relativos al origen) de chimeneas
        self.seed = 1

    # --- proyeccion -----------------------------------------------------------
    def P(self, x, y, z=0.0):
        return np.array([((x - y) * TW / 2 + self.ox) * K, ((x + y) * TH / 2 - z + self.oy) * K])

    def base_xy(self, x, y, z=0.0):
        """Posicion en px base relativa a la esquina N de la huella (para metadatos)."""
        return [round((x - y) * TW / 2, 1), round((x + y) * TH / 2 - z, 1)]

    # --- primitivas ------------------------------------------------------------
    def poly(self, pts, color, target=None):
        t = target or self.img
        ImageDraw.Draw(t).polygon([tuple(p) for p in pts], fill=tuple(color))

    def quad(self, origin, U, V, tex, shade=(1, 1, 1), ao_px=0.0, grad=0.08, mask_pts=None, target=None):
        """Pinta 'tex' sobre el paralelogramo origin, origin+U, origin+U+V, origin+V."""
        t = target or self.img
        tw, th = tex.size
        a = to_arr(tex)
        if grad:
            v = np.linspace(0, 1, th, dtype=np.float32)[:, None]
            a[..., :3] *= (1 + grad * (0.5 - v))[..., None]
        if ao_px > 0:
            v = np.linspace(0, 1, th, dtype=np.float32)[:, None]
            d = (1 - v) * th / K                      # distancia al suelo en px base
            k = np.clip(d / ao_px, 0, 1)
            a[..., :3] *= (0.70 + 0.30 * k * k * (3 - 2 * k))[..., None]
        a[..., :3] *= np.array(shade, dtype=np.float32)
        tex = to_img(a)
        corners = [origin, origin + U, origin + U + V, origin + V]
        xs = [c[0] for c in corners]
        ys = [c[1] for c in corners]
        x0, y0 = max(0, int(math.floor(min(xs))) - 2), max(0, int(math.floor(min(ys))) - 2)
        x1, y1 = min(self.W, int(math.ceil(max(xs))) + 2), min(self.H, int(math.ceil(max(ys))) + 2)
        if x1 <= x0 or y1 <= y0:
            return
        M = np.array([[U[0], V[0]], [U[1], V[1]]], dtype=np.float64)
        Mi = np.linalg.inv(M)
        ox, oy = origin
        co = (Mi[0, 0] * tw, Mi[0, 1] * tw,
              (Mi[0, 0] * (x0 - ox) + Mi[0, 1] * (y0 - oy)) * tw,
              Mi[1, 0] * th, Mi[1, 1] * th,
              (Mi[1, 0] * (x0 - ox) + Mi[1, 1] * (y0 - oy)) * th)
        tf = tex.transform((x1 - x0, y1 - y0), Image.AFFINE, co, resample=Image.BICUBIC)
        outline = mask_pts if mask_pts is not None else corners
        local = [(p[0] - x0, p[1] - y0) for p in outline]
        mask = Image.new("L", tf.size, 0)
        ImageDraw.Draw(mask).polygon(local, fill=255)
        m = to_arr(tf)
        m[..., 3] *= np.asarray(mask, dtype=np.float32) / 255.0
        tf = to_img(m)
        mean = tuple(int(c) for c in (np.asarray(tex.convert("RGB")).reshape(-1, 3).mean(axis=0)))
        base = Image.new("RGBA", tf.size, (0, 0, 0, 0))
        ImageDraw.Draw(base).polygon(local, fill=mean + (255,))
        base = Image.alpha_composite(base, tf)
        region = t.crop((x0, y0, x1, y1))
        t.paste(Image.alpha_composite(region, base), (x0, y0))

    # --- caja con tres caras visibles ---------------------------------------------
    def box(self, x0, y0, x1, y1, z0, z1, top=None, left=None, right=None, ao=True, shadow=True, shades=None):
        """left/right/top: funciones tex(fw_tiles, fh_px) -> Image, o colores RGB."""
        h = z1 - z0
        sp, sx, st = (shades or {}).get("py", LIGHT_PY), (shades or {}).get("px", LIGHT_PX), (shades or {}).get("top", LIGHT_TOP)
        ao_px = 12.0 if (ao and z0 <= 0.01) else 0.0
        # cara izquierda (+y): de W a S
        fw = (x1 - x0) * EDGE
        tex = self._tex(left, fw, h)
        A = self.P(x0, y1, z1)
        self.quad(A, self.P(x1, y1, z1) - A, self.P(x0, y1, z0) - A, tex, sp, ao_px)
        # cara derecha (+x): de S a E
        fw = (y1 - y0) * EDGE
        tex = self._tex(right, fw, h)
        A = self.P(x1, y1, z1)
        self.quad(A, self.P(x1, y0, z1) - A, self.P(x1, y1, z0) - A, tex, sx, ao_px)
        # tapa
        if top is not False:
            tex = self._tex(top, (x1 - x0) * EDGE, (y1 - y0) * EDGE / 1.0, flat=True)
            A = self.P(x0, y0, z1)
            self.quad(A, self.P(x1, y0, z1) - A, self.P(x0, y1, z1) - A, tex, st, 0.0, grad=0.0)
        if shadow and z0 <= 0.01:
            self.add_shadow_box(x0, y0, x1, y1, z1)
        # brillo en el borde superior frontal
        if top is False:
            return
        d = ImageDraw.Draw(self.img)
        p0, p1, p2 = self.P(x0, y1, z1), self.P(x1, y1, z1), self.P(x1, y0, z1)
        d.line([tuple(p0), tuple(p1), tuple(p2)], fill=(255, 255, 255, 70), width=max(2, int(0.7 * K)))

    def _tex(self, spec, fw_tiles_px, fh, flat=False):
        w, h = max(4, int(fw_tiles_px * K)), max(4, int(fh * K))
        if callable(spec):
            return spec(w, h)
        c = tuple(spec[:3]) if spec is not None else (200, 200, 200)
        return Image.new("RGBA", (w, h), c + (255,))

    # --- sombras ----------------------------------------------------------------------
    def add_shadow_box(self, x0, y0, x1, y1, h):
        base = [self.P(x0, y0), self.P(x1, y0), self.P(x1, y1), self.P(x0, y1)]
        off = np.array(SHADOW_DIR) * h * K
        pts = np.array([list(p) for p in base] + [list(p + off) for p in base], dtype=np.float32)
        hull = cv2.convexHull(pts)[:, 0, :]
        self.shadows.append([tuple(p) for p in hull])

    def add_shadow_ellipse(self, cx, cy, rx, ry, h=0.0):
        """Sombra de un objeto redondo: capsula entre la elipse de la base y su proyeccion a altura h."""
        off = np.array(SHADOW_DIR) * h * K * 0.85
        ang = np.linspace(0, 2 * math.pi, 24, endpoint=False)
        base = [(cx + math.cos(a) * rx, cy + math.sin(a) * ry) for a in ang]
        pts = np.array(base + [(x + off[0], y + off[1]) for x, y in base], dtype=np.float32)
        hull = cv2.convexHull(pts)[:, 0, :]
        self.shadows.append([tuple(p) for p in hull])

    # --- formas redondas -----------------------------------------------------------------
    def blob(self, x, y, z, r, color, squash=1.0, seed=0, variation=0.10, shadow=True, specular=0.18):
        """Esfera/elipsoide sombreado (copas de arboles, arbustos, cupulas)."""
        c = self.P(x, y, z)
        R = r * K
        rx, ry = R, R * squash
        x0, x1 = int(c[0] - rx - 2), int(c[0] + rx + 2)
        y0, y1 = int(c[1] - ry - 2), int(c[1] + ry + 2)
        w, h = x1 - x0, y1 - y0
        if w <= 0 or h <= 0:
            return
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        nx = (xx + x0 - c[0]) / rx
        ny = (yy + y0 - c[1]) / ry
        d2 = nx * nx + ny * ny
        inside = d2 <= 1.0
        nz = np.sqrt(np.clip(1 - d2, 0, 1))
        L = np.array([-0.45, -0.55, 0.70], dtype=np.float32)
        L /= np.linalg.norm(L)
        lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
        sh = 0.50 + 0.62 * lam
        sh *= 0.90 + 0.10 * nz
        n = noise(w, h, max(4, R / 4), seed + 7)
        sh = sh * (1 + variation * (n - 0.5) * 2)
        spec = specular * np.clip(lam - 0.8, 0, 1) * 5
        col = np.array(color[:3], dtype=np.float32) / 255.0
        out = np.zeros((h, w, 4), dtype=np.float32)
        out[..., :3] = np.clip(col[None, None, :] * sh[..., None] + spec[..., None], 0, 1)
        out[..., 3] = inside.astype(np.float32)
        px0, py0 = max(0, x0), max(0, y0)
        out = out[py0 - y0: py0 - y0 + min(h, self.H - py0), px0 - x0: px0 - x0 + min(w, self.W - px0)]
        region = self.img.crop((px0, py0, px0 + out.shape[1], py0 + out.shape[0]))
        self.img.paste(Image.alpha_composite(region, to_img(out)), (px0, py0))
        if shadow:
            self.add_shadow_ellipse(self.P(x, y, 0)[0], self.P(x, y, 0)[1], rx * 0.9, ry * 0.45, z)

    def cylinder(self, x, y, z, rpx, hpx, color, top_color=None, band=None, shadow=True):
        """Cilindro vertical: centro de la base en (x,y,z), radio aparente rpx (px base)."""
        c = self.P(x, y, z)
        rx, ry, H = rpx * K, rpx * K * 0.5, hpx * K
        x0, x1 = int(c[0] - rx - 2), int(c[0] + rx + 2)
        y0, y1 = int(c[1] - H - ry - 2), int(c[1] + ry + 2)
        w, h = x1 - x0, y1 - y0
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u = np.clip((xx + x0 - c[0]) / rx, -1, 1)
        ang = np.arcsin(u)
        lam = np.clip(np.cos(ang + 0.55), 0, 1)
        sh = 0.50 + 0.62 * lam
        col = np.array(color[:3], dtype=np.float32) / 255.0
        body = np.zeros((h, w, 4), dtype=np.float32)
        body[..., :3] = col[None, None, :] * sh[..., None]
        if band:
            by = (c[1] - (yy + y0))                   # altura sobre la base
            m = ((by > band[0] * K) & (by < band[1] * K)).astype(np.float32)
            bc = np.array(band[2][:3], dtype=np.float32) / 255.0
            body[..., :3] = body[..., :3] * (1 - m[..., None]) + bc[None, None, :] * sh[..., None] * m[..., None]
        dy = (yy + y0) - c[1]
        in_x = np.abs(xx + x0 - c[0]) <= rx
        bottom = (dy / ry) ** 2 + ((xx + x0 - c[0]) / rx) ** 2 <= 1
        mid = (dy <= 0) & (dy >= -H)
        body[..., 3] = (in_x & (mid | ((dy > 0) & bottom))).astype(np.float32)
        # tapa elíptica
        tc = c + np.array([0, -H])
        top = ((((yy + y0) - tc[1]) / ry) ** 2 + ((xx + x0 - tc[0]) / rx) ** 2) <= 1
        tcol = np.array((top_color or shade_color(color, 1.15))[:3], dtype=np.float32) / 255.0
        grad = 0.92 + 0.14 * (1 - np.clip(((xx + x0 - tc[0]) / rx + 1) / 2, 0, 1))
        body[top, :3] = np.clip(tcol[None, :] * grad[top][:, None], 0, 1)
        body[top, 3] = 1.0
        px0, py0 = max(0, x0), max(0, y0)
        body = body[py0 - y0:, px0 - x0:]
        body = body[:max(0, self.H - py0), :max(0, self.W - px0)]
        region = self.img.crop((px0, py0, px0 + body.shape[1], py0 + body.shape[0]))
        self.img.paste(Image.alpha_composite(region, to_img(body)), (px0, py0))
        if shadow:
            self.add_shadow_ellipse(c[0], c[1], rx, ry, hpx)

    # --- tejados ------------------------------------------------------------------------------
    def _eave_shadow(self, face, x0, y0, x1, y1, zr, depth=7.0):
        """Franja oscura bajo el alero sobre la pared (face 'py' o 'px')."""
        if face == "py":
            A = self.P(x0, y1, zr)
            U = self.P(x1, y1, zr) - A
            V = self.P(x0, y1, zr - depth) - A
        else:
            A = self.P(x1, y1, zr)
            U = self.P(x1, y0, zr) - A
            V = self.P(x1, y1, zr - depth) - A
        w, h = max(4, int(np.hypot(*U))), max(4, int(depth * K))
        a = np.zeros((h, w, 4), np.float32)
        t = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        a[..., 3] = np.broadcast_to(0.42 * (1 - t) ** 1.6, (h, w))
        a[..., 0], a[..., 1], a[..., 2] = 0.05, 0.05, 0.08
        self.quad(A, U, V, to_img(a), (1, 1, 1), 0.0, grad=0.0)

    def gable(self, x0, y0, x1, y1, zr, rise, roof_tex, wall_tex, ridge="x", ov=0.06, shades=None, back=None):
        """Tejado a dos aguas sobre la caja [x0,x1]x[y0,y1] con base a altura zr.
        Dibuja faldon trasero (visible sobre la cumbrera), hastial y faldon frontal."""
        sp = (shades or {}).get("py", (1.0, 0.97, 0.92))
        sx = (shades or {}).get("px", (0.72, 0.75, 0.88))
        bk = back or tuple(v * 0.80 for v in (sp if ridge == "x" else sx))
        gx0, gy0, gx1, gy1 = x0 - ov, y0 - ov, x1 + ov, y1 + ov
        if ridge == "x":
            ym = (y0 + y1) / 2
            L = (gx1 - gx0) * EDGE
            slope = math.hypot((gy1 - ym) * EDGE, rise)
            # faldon trasero (-y)
            A = self.P(gx0, ym, zr + rise)
            self.quad(A, self.P(gx1, ym, zr + rise) - A, self.P(gx0, gy0, zr - 3) - A,
                      self._tex(roof_tex, L, slope), bk, 0, grad=0.10)
            # hastial +x
            tri = [self.P(x1, y1, zr), self.P(x1, y0, zr), self.P(x1, ym, zr + rise)]
            A = self.P(x1, y1, zr + rise)
            self.quad(A, self.P(x1, y0, zr + rise) - A, self.P(x1, y1, zr) - A,
                      self._tex(wall_tex, (y1 - y0) * EDGE, rise), LIGHT_PX, 0, mask_pts=tri)
            self._eave_shadow("py", x0, y0, x1, y1, zr)
            # faldon frontal (+y)
            A = self.P(gx0, ym, zr + rise)
            self.quad(A, self.P(gx1, ym, zr + rise) - A, self.P(gx0, gy1, zr - 3) - A,
                      self._tex(roof_tex, L, slope), sp, 0, grad=0.10)
        else:
            xm = (x0 + x1) / 2
            L = (gy1 - gy0) * EDGE
            slope = math.hypot((gx1 - xm) * EDGE, rise)
            # faldon trasero (-x)
            A = self.P(xm, gy1, zr + rise)
            self.quad(A, self.P(xm, gy0, zr + rise) - A, self.P(gx0, gy1, zr - 3) - A,
                      self._tex(roof_tex, L, slope), bk, 0, grad=0.10)
            # hastial +y
            tri = [self.P(x0, y1, zr), self.P(x1, y1, zr), self.P(xm, y1, zr + rise)]
            A = self.P(x0, y1, zr + rise)
            self.quad(A, self.P(x1, y1, zr + rise) - A, self.P(x0, y1, zr) - A,
                      self._tex(wall_tex, (x1 - x0) * EDGE, rise), LIGHT_PY, 0, mask_pts=tri)
            self._eave_shadow("px", x0, y0, x1, y1, zr)
            # faldon frontal (+x)
            A = self.P(xm, gy1, zr + rise)
            self.quad(A, self.P(xm, gy0, zr + rise) - A, self.P(gx1, gy1, zr - 3) - A,
                      self._tex(roof_tex, L, slope), sx, 0, grad=0.10)
        self.add_shadow_box(x0, y0, x1, y1, zr + rise * 0.5)

    # --- mas formas -------------------------------------------------------------------------
    def pyramid(self, x0, y0, x1, y1, zr, rise, tex, shades=None, ov=0.0, apex=None):
        """Tejado a cuatro aguas (piramide): dibuja las dos caras visibles (+y y +x)."""
        sp = (shades or {}).get("py", (1.0, 0.97, 0.92))
        sx = (shades or {}).get("px", (0.72, 0.75, 0.88))
        x0, y0, x1, y1 = x0 - ov, y0 - ov, x1 + ov, y1 + ov
        xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
        top = self.P(xm, ym, zr + rise)
        t0 = self._tex(tex, 16, 16)
        mean = tuple(int(v * 0.85) for v in np.asarray(t0.convert("RGB")).reshape(-1, 3).mean(axis=0))
        self.poly([self.P(x0, y1, zr), self.P(x1, y1, zr), self.P(x1, y0, zr), top], mean + (255,))
        # cara +y
        slope = math.hypot((y1 - ym) * EDGE, rise)
        A = self.P(x0, y1, zr + rise)
        self.quad(A, self.P(x1, y1, zr + rise) - A, self.P(x0, y1, zr) - A,
                  self._tex(tex, (x1 - x0) * EDGE, slope), sp, 0, grad=0.10,
                  mask_pts=[self.P(x0, y1, zr), self.P(x1, y1, zr), top])
        slope = math.hypot((x1 - xm) * EDGE, rise)
        A = self.P(x1, y1, zr + rise)
        self.quad(A, self.P(x1, y0, zr + rise) - A, self.P(x1, y1, zr) - A,
                  self._tex(tex, (y1 - y0) * EDGE, slope), sx, 0, grad=0.10,
                  mask_pts=[self.P(x1, y1, zr), self.P(x1, y0, zr), top])
        self.add_shadow_box(x0, y0, x1, y1, zr + rise * 0.5)

    def cone(self, x, y, z, r, h, color, shadow=True):
        """Cono liso de dos tonos (abetos, tejados circulares)."""
        c = self.P(x, y, z)
        R, H = r * K, h * K
        d = ImageDraw.Draw(self.img)
        apex = (c[0], c[1] - H)
        lit = shade_color(color, 1.12)
        dark = shade_color(color, 0.72)
        d.polygon([apex, (c[0] - R, c[1]), (c[0], c[1] + R * 0.5)], fill=lit + (255,))
        d.polygon([apex, (c[0], c[1] + R * 0.5), (c[0] + R, c[1])], fill=dark + (255,))
        d.polygon([apex, (c[0] - R, c[1]), (c[0] - R * 0.7, c[1] + R * 0.36), (c[0], c[1] + R * 0.5)],
                  fill=shade_color(color, 1.0) + (255,))
        d.ellipse([c[0] - R, c[1] - R * 0.5, c[0] + R, c[1] + R * 0.5], fill=None)
        # piso del cono (elipse inferior visible)
        d.pieslice([c[0] - R, c[1] - R * 0.5, c[0] + R, c[1] + R * 0.5], 0, 180, fill=shade_color(color, 0.9) + (255,))
        d.polygon([apex, (c[0] - R, c[1]), (c[0] + R, c[1])], fill=None)
        if shadow:
            self.add_shadow_ellipse(c[0], c[1], R * 0.9, R * 0.45, h * 0.7)

    def frustum(self, x, y, z, r0, r1, h, color, profile=None, top_color=None, band=None, shadow=True, shade_k=0.55):
        """Superficie de revolucion (torres de refrigeracion, silos, tanques). r0 base, r1 cima (px base);
        profile(t)->factor de radio multiplicativo opcional."""
        c = self.P(x, y, z)
        rmax = max(r0, r1) * 1.25 * K
        H = h * K
        x0, x1 = int(c[0] - rmax - 3), int(c[0] + rmax + 3)
        y0, y1 = int(c[1] - H - rmax * 0.5 - 3), int(c[1] + rmax * 0.5 + 3)
        w, hh = x1 - x0, y1 - y0
        xx = np.arange(w, dtype=np.float32)[None, :] + x0
        yy = np.arange(hh, dtype=np.float32)[:, None] + y0
        out = np.zeros((hh, w, 4), np.float32)
        col = np.array(color[:3], np.float32) / 255.0
        n = max(40, int(H / 3))
        for i in range(n + 1):
            t = i / n
            r = (r0 + (r1 - r0) * t) * (profile(t) if profile else 1.0) * K
            cy = c[1] - H * t
            m = (((yy - cy) / (r * 0.5)) ** 2 + ((xx - c[0]) / r) ** 2) <= 1.0
            u = np.clip((xx - c[0]) / r, -1, 1)
            lam = np.clip(np.cos(np.arcsin(u) + 0.55), 0, 1)
            sh = 0.50 + 0.62 * lam
            cc = col
            if band and band[0] <= t * h <= band[1]:
                cc = np.array(band[2][:3], np.float32) / 255.0
            rgb = cc[None, None, :] * sh[..., None]
            mm = np.broadcast_to(m, (hh, w))
            out[mm, :3] = np.broadcast_to(rgb, (hh, w, 3))[mm]
            out[mm, 3] = 1.0
        # tapa
        rt = r1 * (profile(1.0) if profile else 1.0) * K
        cy = c[1] - H
        mt = (((yy - cy) / (rt * 0.5)) ** 2 + ((xx - c[0]) / rt) ** 2) <= 1.0
        tc = np.array((top_color or shade_color(color, 1.12))[:3], np.float32) / 255.0
        out[np.broadcast_to(mt, (hh, w)), :3] = tc[None, :] * 0.96
        out[np.broadcast_to(mt, (hh, w)), 3] = 1.0
        # borde interior de la tapa
        ring = mt & ~((((yy - cy) / (rt * 0.5 * 0.82)) ** 2 + ((xx - c[0]) / (rt * 0.82)) ** 2) <= 1.0)
        out[np.broadcast_to(ring, (hh, w)), :3] *= 1.12
        px0, py0 = max(0, x0), max(0, y0)
        out = out[py0 - y0:, px0 - x0:][:max(0, self.H - py0), :max(0, self.W - px0)]
        region = self.img.crop((px0, py0, px0 + out.shape[1], py0 + out.shape[0]))
        self.img.paste(Image.alpha_composite(region, to_img(out)), (px0, py0))
        if shadow:
            self.add_shadow_ellipse(c[0], c[1], max(r0, r1) * K, max(r0, r1) * K * 0.5, h)

    def lot(self, tex, x0=0.0, y0=0.0, x1=None, y1=None, border=None):
        """Suelo del solar (en la capa 'ground'): losa con textura; border=(color, grosor px base)."""
        x1 = self.sw if x1 is None else x1
        y1 = self.sh if y1 is None else y1
        A = self.P(x0, y0)
        U, V = self.P(x1, y0) - A, self.P(x0, y1) - A
        t = self._tex(tex, (x1 - x0) * EDGE, (y1 - y0) * EDGE)
        self.quad(A, U, V, t, (1, 1, 1), 0.0, grad=0.0, target=self.ground)
        if border:
            col, wpx = border
            pts = [tuple(self.P(x0, y0)), tuple(self.P(x1, y0)), tuple(self.P(x1, y1)), tuple(self.P(x0, y1))]
            ImageDraw.Draw(self.ground).line(pts + [pts[0]], fill=tuple(col[:3]) + (255,), width=max(2, int(wpx * K)), joint="curve")

    def path(self, x0, y0, x1, y1, tex, border=None):
        """Camino/losa rectangular sobre el suelo (misma capa que el solar)."""
        A = self.P(x0, y0)
        U, V = self.P(x1, y0) - A, self.P(x0, y1) - A
        t = self._tex(tex, (x1 - x0) * EDGE, (y1 - y0) * EDGE)
        self.quad(A, U, V, t, (1, 1, 1), 0.0, grad=0.0, target=self.ground)
        if border:
            col, wpx = border
            pts = [tuple(self.P(x0, y0)), tuple(self.P(x1, y0)), tuple(self.P(x1, y1)), tuple(self.P(x0, y1))]
            ImageDraw.Draw(self.ground).line(pts + [pts[0]], fill=tuple(col[:3]) + (255,), width=max(1, int(wpx * K)))

    # --- final ----------------------------------------------------------------------------------------
    def finish(self, outline=True, shadow_alpha=0.34, outline_px=1.4):
        out = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        out = Image.alpha_composite(out, self.ground)
        if self.shadows:
            m = Image.new("L", (self.W, self.H), 0)
            d = ImageDraw.Draw(m)
            for pts in self.shadows:
                d.polygon(pts, fill=255)
            ma = cv2.GaussianBlur(np.asarray(m, dtype=np.float32) / 255.0, (0, 0), 3.2 * K)
            sh = np.zeros((self.H, self.W, 4), dtype=np.float32)
            sh[..., 0], sh[..., 1], sh[..., 2] = 0.08, 0.14, 0.10
            sh[..., 3] = ma * shadow_alpha
            out = Image.alpha_composite(out, to_img(sh))
        if outline:
            al = np.asarray(self.img.split()[3], dtype=np.uint8)
            r = max(1, int(outline_px * S * SS / 2))
            ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
            dil = cv2.dilate(al, ker)
            ol = np.zeros((self.H, self.W, 4), dtype=np.float32)
            ol[..., 0], ol[..., 1], ol[..., 2] = 0.16, 0.11, 0.10
            ol[..., 3] = (dil > 0).astype(np.float32) * 0.62
            out = Image.alpha_composite(out, to_img(ol))
        out = Image.alpha_composite(out, self.img)
        return downsample(out, SS)

    def meta(self):
        """Offset de la esquina N de la huella dentro del PNG final (px base) y tamano base."""
        return {"ox": round(self.ox, 2), "oy": round(self.oy, 2)}
