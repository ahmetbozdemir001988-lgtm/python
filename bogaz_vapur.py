# -*- coding: utf-8 -*-
"""
İstanbul Boğazı'nda Vapur Turu — 60 saniyelik stilize animasyon video.

Kullanım:
    python bogaz_vapur.py              # tam videoyu üretir -> bogaz_vapur_turu.mp4
    python bogaz_vapur.py --still 2,12,28,40,55   # sadece önizleme kareleri -> onizleme/
"""
import math
import os
import random
import subprocess
import sys
import wave
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ----------------------------------------------------------------------------
# Genel ayarlar
# ----------------------------------------------------------------------------
W, H, FPS, DUR = 1280, 720, 30, 60
SS = 2

FONT_SERIF = r"C:\Windows\Fonts\georgia.ttf"
FONT_SERIF_I = r"C:\Windows\Fonts\georgiai.ttf"
FONT_SANS = r"C:\Windows\Fonts\segoeui.ttf"
FONT_SANS_B = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_SANS_L = r"C:\Windows\Fonts\segoeuil.ttf"

# ----------------------------------------------------------------------------
# Küçük yardımcılar
# ----------------------------------------------------------------------------


def clamp(v, a=0.0, b=1.0):
    return a if v < a else b if v > b else v


def smoothstep(e0, e1, x):
    t = clamp((x - e0) / (e1 - e0))
    return t * t * (3 - 2 * t)


def fade_window(t, a0, a1, b0, b1):
    """a0..a1 arası 0->1, b0..b1 arası 1->0."""
    if t <= a0 or t >= b1:
        return 0.0
    if t < a1:
        return smoothstep(a0, a1, t)
    if t > b0:
        return 1.0 - smoothstep(b0, b1, t)
    return 1.0


def rgba(rgb, a=255):
    return (rgb[0], rgb[1], rgb[2], a)


class Pen:
    """Süper örneklemeli (antialiased) çizim kalemi. Koordinatlar 1x'tir."""

    def __init__(self, w, h, scale=SS):
        self.w, self.h, self.s = w, h, scale
        self.img = Image.new("RGBA", (int(w * scale), int(h * scale)), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.img)

    def _p(self, pts):
        return [(x * self.s, y * self.s) for x, y in pts]

    def poly(self, pts, fill):
        self.d.polygon(self._p(pts), fill=fill)

    def rect(self, x0, y0, x1, y1, fill, radius=0):
        if x1 < x0:
            x0, x1 = x1, x0
        if y1 < y0:
            y0, y1 = y1, y0
        box = [x0 * self.s, y0 * self.s, x1 * self.s, y1 * self.s]
        if radius:
            self.d.rounded_rectangle(box, radius=radius * self.s, fill=fill)
        else:
            self.d.rectangle(box, fill=fill)

    def ellipse(self, cx, cy, rx, ry, fill, outline=None, width=1):
        self.d.ellipse(
            [(cx - rx) * self.s, (cy - ry) * self.s, (cx + rx) * self.s, (cy + ry) * self.s],
            fill=fill,
            outline=outline,
            width=max(1, int(width * self.s)),
        )

    def line(self, pts, fill, width=1):
        self.d.line(self._p(pts), fill=fill, width=max(1, int(width * self.s)))

    def arc(self, cx, cy, rx, ry, a0, a1, fill, width=1):
        self.d.arc(
            [(cx - rx) * self.s, (cy - ry) * self.s, (cx + rx) * self.s, (cy + ry) * self.s],
            a0,
            a1,
            fill=fill,
            width=max(1, int(width * self.s)),
        )

    def pieslice(self, cx, cy, rx, ry, a0, a1, fill):
        self.d.pieslice(
            [(cx - rx) * self.s, (cy - ry) * self.s, (cx + rx) * self.s, (cy + ry) * self.s],
            a0,
            a1,
            fill=fill,
        )

    def out(self):
        return self.img.resize((self.w, self.h), Image.LANCZOS)


def paste_alpha(frame, img, x, y, alpha=1.0, center=False):
    if alpha <= 0.004:
        return
    if alpha < 0.999:
        img = img.copy()
        a = img.getchannel("A").point(lambda v: int(v * alpha))
        img.putalpha(a)
    if center:
        x = x - img.width / 2.0
        y = y - img.height / 2.0
    frame.paste(img, (int(round(x)), int(round(y))), img)


# ----------------------------------------------------------------------------
# Gökyüzü / su renkleri
# ----------------------------------------------------------------------------
SUNSET = [(0.0, (24, 30, 82)), (0.32, (78, 46, 106)), (0.58, (186, 82, 98)),
          (0.78, (238, 132, 84)), (0.91, (250, 190, 116)), (1.0, (255, 222, 152))]
NIGHT = [(0.0, (4, 7, 22)), (0.40, (9, 13, 38)), (0.74, (23, 25, 66)), (1.0, (56, 46, 92))]


def k_night(tg):
    return smoothstep(20.0, 50.0, tg)


def sky_grad(tg):
    k = k_night(tg)
    ys = np.linspace(0, 1, H)
    cols = np.zeros((H, 3), dtype=np.float32)
    ps = [p for p, _ in SUNSET]
    pn = [p for p, _ in NIGHT]
    for ch in range(3):
        a = np.interp(ys, ps, [c[ch] for _, c in SUNSET])
        b = np.interp(ys, pn, [c[ch] for _, c in NIGHT])
        cols[:, ch] = a * (1 - k) + b * k
    return cols


def base_frame(tg, horizon, bottom=(8, 12, 30)):
    cols = sky_grad(tg)
    arr = np.repeat(cols[:, None, :], W, axis=1).astype(np.uint8).copy()
    # su
    top = cols[horizon].astype(np.float32) * 0.62 + np.array([14, 18, 44], np.float32) * 0.38
    ys = np.linspace(0, 1, H - horizon).astype(np.float32)
    grad = top[None, :] * (1 - ys[:, None]) + np.array(bottom, np.float32)[None, :] * ys[:, None]
    arr[horizon:H] = np.clip(np.repeat(grad[:, None, :], W, axis=1), 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB").convert("RGBA")


# ----------------------------------------------------------------------------
# Işık / metin yardımcıları
# ----------------------------------------------------------------------------
@lru_cache(None)
def glow(radius, rgb, power=2.0):
    n = radius * 2
    x = np.linspace(-1, 1, n)
    xx, yy = np.meshgrid(x, x)
    r = np.sqrt(xx * xx + yy * yy)
    a = np.clip(1 - r, 0, 1) ** power
    arr = np.zeros((n, n, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = rgb
    arr[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")


@lru_cache(None)
def text_img(text, font_path, size, fill=(255, 255, 255, 255), spacing=0, shadow=False):
    font = ImageFont.truetype(font_path, size)
    widths = [font.getlength(ch) for ch in text]
    total = sum(widths) + spacing * max(0, len(text) - 1)
    asc, desc = font.getmetrics()
    pad = 14
    im = Image.new("RGBA", (int(total) + pad * 2, asc + desc + pad * 2 + 6), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ds = ImageDraw.Draw(sh)
        xx = pad
        for ch, wd in zip(text, widths):
            ds.text((xx, pad + 3), ch, font=font, fill=(0, 0, 0, 170))
            xx += wd + spacing
        sh = sh.filter(ImageFilter.GaussianBlur(5))
        im.alpha_composite(sh)
    d = ImageDraw.Draw(im)
    xx = pad
    for ch, wd in zip(text, widths):
        d.text((xx, pad), ch, font=font, fill=fill)
        xx += wd + spacing
    return im


@lru_cache(None)
def caption_img(title, sub, accent=(255, 196, 130, 235)):
    t_img = text_img(title, FONT_SERIF, 42, (255, 246, 236, 255), 1, True)
    s_img = text_img(sub, FONT_SANS_L, 22, (255, 232, 214, 230), 1, True)
    w = max(t_img.width, s_img.width) + 40
    h = t_img.height + s_img.height + 8
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([16, 10, 21, t_img.height - 4], fill=accent)
    im.alpha_composite(t_img, (32, 0))
    im.alpha_composite(s_img, (32, t_img.height + 4))
    return im


def draw_caption(f, tl, dur, title, sub, a0=1.0, b0=None, x=56, y=None, right=False):
    if b0 is None:
        b0 = dur - 1.2
    al = fade_window(tl, a0, a0 + 0.8, b0, b0 + 0.8)
    if al <= 0:
        return
    img = caption_img(title, sub)
    if y is None:
        y = H - img.height - 54
    if right:
        x = W - img.width - x + 10
    paste_alpha(f, img, x, y, al)


# ----------------------------------------------------------------------------
# Su parıltıları / yansımalar
# ----------------------------------------------------------------------------
_r = random.Random(7)
GLINTS = [(_r.random(), _r.random(), _r.uniform(10, 46), _r.uniform(0, 6.28),
           _r.uniform(1.2, 3.0), _r.uniform(0.18, 0.6)) for _ in range(150)]


def draw_glints(f, t, horizon, fxs=None, color=(255, 220, 180), strength=1.0):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for fx, fy, ln, ph, sp, amp in GLINTS:
        x = fx * W + math.sin(t * 0.4 + ph) * 7
        y = horizon + fy * (H - horizon) + 3
        a = amp * strength * (0.5 + 0.5 * math.sin(t * sp + ph))
        if fxs is not None:
            wgt = 0.0
            for xc, ww in fxs:
                wgt = max(wgt, math.exp(-((x - xc) / (ww * (0.35 + fy))) ** 2))
            a *= wgt
        if a < 0.025:
            continue
        a = min(a, 0.85)
        d.line([(x - ln / 2, y), (x + ln / 2, y)], fill=color + (int(a * 255),),
               width=2 if fy < 0.45 else 3)
    f.alpha_composite(ov)


def draw_reflections(f, t, horizon, lights):
    """Gece: kıyı ışıklarının suda titrek dikey yansımaları."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for (lx, tw, col) in lights:
        n = 15
        for i in range(n):
            yy = horizon + 2 + i * 7.5
            if yy > H - 2:
                break
            off = math.sin(t * 1.4 + yy * 0.13 + lx * 0.02) * (1.5 + i * 0.35)
            wd = max(2.0, (7 - i * 0.35) * tw)
            a = 0.42 * (1 - i / n) ** 1.4 * (0.55 + 0.45 * math.sin(t * 2.3 + lx + i))
            if a <= 0.01:
                continue
            d.line([(lx + off - wd, yy), (lx + off + wd, yy)], fill=col + (int(a * 255),), width=2)
    f.alpha_composite(ov)


# ----------------------------------------------------------------------------
# Martı, ay, yıldızlar
# ----------------------------------------------------------------------------
@lru_cache(None)
def gull_sprite(q, size, color=(34, 26, 46, 255)):
    fl = q / 8.0 * 2 - 1
    w, h = int(size * 2.4), int(size * 1.3)
    p = Pen(w, h, 3)
    cx, cy = w / 2, h * 0.58
    tipy = cy - fl * size * 0.45
    pts = [(cx - size * 0.95, tipy + size * 0.08), (cx - size * 0.45, cy - size * 0.14),
           (cx, cy + size * 0.16), (cx + size * 0.45, cy - size * 0.14),
           (cx + size * 0.95, tipy + size * 0.08)]
    p.line(pts, color, width=size * 0.15)
    p.ellipse(cx, cy + size * 0.13, size * 0.11, size * 0.07, color)
    return p.out()


def draw_flock(f, t, gx, gy, n, size, vx, seed, spread=150, color=(34, 26, 46, 255)):
    for i in range(n):
        r = random.Random(seed * 1000 + i)
        ox, oy = r.uniform(-spread, spread), r.uniform(-spread * 0.5, spread * 0.5)
        by = gy + oy + math.sin(t * r.uniform(0.7, 1.6) + r.uniform(0, 6)) * r.uniform(8, 22) - t * r.uniform(0, 5)
        sz = int(size * r.uniform(0.65, 1.15))
        q = int((math.sin(t * r.uniform(5, 8) + r.uniform(0, 6)) * 0.5 + 0.5) * 8)
        spr = gull_sprite(q, sz, color)
        bx = (gx + ox + vx * t + 240) % (W + 480) - 240
        f.paste(spr, (int(bx - spr.width / 2), int(by - spr.height / 2)), spr)


@lru_cache(None)
def moon_sprite(r=38):
    n = r * 4
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = n / 2
    d.ellipse([c - r, c - r, c + r, c + r], fill=(244, 242, 255, 255))
    d.ellipse([c - r + r * 0.42, c - r - r * 0.22, c + r + r * 0.42, c + r - r * 0.22], fill=(0, 0, 0, 0))
    return im


_stars = random.Random(21)
STARS = [(_stars.random() * W, _stars.random() * H * 0.55, _stars.uniform(0.8, 2.0),
          _stars.uniform(0, 6.28), _stars.uniform(1.0, 3.0)) for _ in range(130)]


def draw_stars(f, t, tg):
    k = smoothstep(0.35, 0.9, k_night(tg))
    if k <= 0.01:
        return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for x, y, r, ph, sp in STARS:
        a = k * (0.45 + 0.55 * math.sin(t * sp + ph) ** 2) * (1 - y / (H * 0.62))
        if a < 0.03:
            continue
        d.ellipse([x - r, y - r, x + r, y + r], fill=(235, 238, 255, int(a * 230)))
    f.alpha_composite(ov)


# ----------------------------------------------------------------------------
# Cami, şehir silueti
# ----------------------------------------------------------------------------
def draw_mosque(p, cx, base, s, fill):
    r = 34 * s
    # yan yarım kubbeler
    for off in (-1.0, 1.0):
        p.pieslice(cx + off * r * 0.92, base - r * 0.95, r * 0.55, r * 0.55, 180, 360, fill)
    # ana kubbe
    p.pieslice(cx, base - 4 * s, r, r, 180, 360, fill)
    p.rect(cx - r, base - 5 * s, cx + r, base + 2, fill)
    # alem
    p.line([(cx, base - 4 * s - r), (cx, base - 4 * s - r - 26 * s)], fill, max(1.2, 2.4 * s))
    # minareler
    for off in (-1.62, 1.62):
        mx = cx + off * r
        mh = 158 * s
        wd = 6.5 * s
        p.rect(mx - wd, base - mh, mx + wd, base + 2, fill)
        by = base - mh * 0.74
        p.rect(mx - wd * 1.9, by, mx + wd * 1.9, by + 4.5 * s, fill)
        p.poly([(mx - wd * 1.25, base - mh), (mx + wd * 1.25, base - mh),
                (mx, base - mh - 36 * s)], fill)


@lru_cache(None)
def city_layer(horizon, color, seed, lit=False, scale=1.0):
    p = Pen(W, H)
    r = random.Random(seed)
    back = rgba(tuple(int(c * 0.72 + 42 * 0.28) for c in color[:3]))
    pts = [(-10, horizon + 4)]
    x = -10
    while x < W + 20:
        pts.append((x, horizon - (26 + 26 * math.sin(x * 0.004 + seed) + r.uniform(0, 14))))
        x += 36
    pts += [(W + 10, horizon + 4)]
    p.poly(pts, back)
    x = -10
    while x < W:
        bw = r.uniform(18, 46) * scale
        bh = r.uniform(14, 40) * scale
        p.rect(x, horizon - bh, x + bw, horizon + 3, color)
        if r.random() < 0.35:
            p.poly([(x - 2, horizon - bh), (x + bw + 2, horizon - bh),
                    (x + bw / 2, horizon - bh - r.uniform(8, 16))], color)
        if lit:
            for _ in range(int(bw * bh / 300)):
                wx = x + r.uniform(4, max(5, bw - 4))
                wy = horizon - r.uniform(4, max(5, bh - 2))
                p.rect(wx, wy, wx + r.uniform(2, 3.5), wy + r.uniform(2, 3.5), (255, 214, 140, 220))
        x += bw + r.uniform(-4, 5)
    for mx, s in ((215, 1.52), (1040, 1.22), (585, 0.95)):
        draw_mosque(p, mx, horizon + 3, s, color)
    # Galata benzeri kule
    tx = 748 * scale + (W - W * scale) * 0.5
    p.rect(tx - 15 * scale, horizon - 112 * scale, tx + 15 * scale, horizon + 3, color)
    p.poly([(tx - 19 * scale, horizon - 110 * scale), (tx + 19 * scale, horizon - 110 * scale),
            (tx, horizon - 150 * scale)], color)
    return p.out()


# ----------------------------------------------------------------------------
# Vapur ve tesettürlü yolcu
# ----------------------------------------------------------------------------
@lru_cache(None)
def woman_sprite(h_px=400, coat=(46, 62, 98), scarf=(236, 205, 190), refl=False):
    """Arkadan görünüş, tesettürlü (başörtüsü + uzun palto) yolcu."""
    HH = 400
    WW = 240
    p = Pen(WW, HH, 2)
    coat_d = tuple(int(c * 0.8) for c in coat)
    scarf_d = tuple(int(c * 0.9) for c in scarf)
    skin = (228, 188, 162)
    # ayakkabılar
    p.ellipse(96, 396, 13, 6, (28, 28, 40, 255))
    p.ellipse(144, 396, 13, 6, (28, 28, 40, 255))
    # palto gövdesi (arkadan, genişleyen etek)
    p.poly([(60, 398), (180, 398), (162, 130), (150, 110), (90, 110), (78, 130)], rgba(coat))
    # sağ gölge
    p.poly([(142, 398), (180, 398), (162, 130), (150, 110), (146, 128)], rgba(coat_d))
    # kuşak
    p.rect(66, 204, 174, 216, rgba(coat_d))
    # etek kıvrım çizgileri
    p.line([(106, 230), (98, 396)], rgba(coat_d), 2)
    p.line([(134, 230), (142, 396)], rgba(coat_d), 2)
    # baş (arkadan, başörtüsüyle)
    p.ellipse(120, 72, 26, 45, rgba(scarf))
    p.ellipse(120, 52, 25, 30, rgba(scarf))
    # başörtüsünün omuzlara ve sırta dökülüşü
    p.poly([(92, 108), (148, 108), (170, 128), (180, 192), (160, 244),
            (120, 256), (80, 244), (60, 192), (70, 128)], rgba(scarf))
    # sağ taraf gölgesi
    p.poly([(132, 44), (146, 62), (146, 110), (158, 122), (176, 190), (160, 240),
            (140, 248), (150, 192), (138, 126), (128, 106), (132, 76)], rgba(scarf_d))
    # kıvrım çizgileri
    p.line([(108, 120), (100, 200), (108, 244)], rgba(scarf_d), 2)
    p.line([(124, 122), (126, 200), (120, 250)], rgba(scarf_d), 2)
    p.line([(94, 128), (84, 190)], rgba(scarf_d), 2)
    # kollar (öne, korkuluğa doğru uzanıyor)
    for sx, ex in ((84, 26), (156, 214)):
        p.line([(sx, 138), (ex, 296)], rgba(coat), 22)
        p.line([(sx + (8 if sx < 120 else -8), 140), (ex, 294)], rgba(coat_d), 5)
        p.ellipse(ex, 300, 9, 8, rgba(skin))
    out = p.out()
    if h_px != HH:
        out = out.resize((int(WW * h_px / HH), h_px), Image.LANCZOS)
    return out


@lru_cache(None)
def ferry_sprite(w_px=840):
    """Klasik İstanbul şehir hatları vapuru (yandan, baş kıç sağa doğru)."""
    BW, BH = 1000, 560
    p = Pen(BW, BH, 2)
    white = (244, 240, 232, 255)
    cream = (250, 246, 236, 255)
    red = (194, 50, 60, 255)
    navy = (26, 46, 82, 255)
    slate = (52, 60, 80, 255)
    warm = (255, 210, 128, 255)
    warm2 = (255, 228, 170, 255)
    darkw = (34, 44, 66, 255)

    # baca (arkada kalsın diye önce)
    p.rect(596, 64, 674, 152, (244, 236, 220, 255))
    p.rect(596, 64, 674, 88, red)
    p.rect(590, 140, 680, 154, slate)
    p.line([(600, 66), (600, 150)], (220, 210, 196, 255), 2)

    # direk + Türk bayrağı
    p.line([(252, 150), (252, 36)], slate, 5)
    p.rect(252, 40, 306, 72, (214, 40, 50, 255))
    p.ellipse(272, 56, 9, 9, (255, 255, 255, 255))
    p.ellipse(276, 56, 7, 7, (214, 40, 50, 255))
    p.ellipse(290, 56, 3.5, 3.5, (255, 255, 255, 255))

    # alt güverte (üst yapı)
    p.rect(250, 160, 760, 252, cream)
    p.rect(250, 196, 760, 202, (226, 218, 204, 255))
    for i in range(9):
        wx = 272 + i * 52
        p.rect(wx, 172, wx + 38, 218, darkw, radius=5)
        p.rect(wx + 3, 175, wx + 35, 215, warm2 if i % 3 else warm, radius=3)
    p.rect(238, 148, 772, 164, slate)

    # ana güverte kabini
    p.rect(100, 252, 900, 392, cream)
    p.rect(100, 330, 900, 338, (228, 220, 206, 255))
    for i in range(12):
        wx = 120 + i * 64
        p.rect(wx, 272, wx + 48, 330, darkw, radius=6)
        p.rect(wx + 4, 276, wx + 44, 326, warm if i % 2 else warm2, radius=4)
        p.line([(wx + 24, 276), (wx + 24, 326)], darkw, 3)
    p.rect(88, 238, 912, 254, slate)
    # can simidi
    for lx in (168, 842):
        p.ellipse(lx, 214, 15, 15, (236, 120, 50, 255))
        p.ellipse(lx, 214, 8, 8, cream)
    # isim yazısı yeri (küçük plaka)
    p.rect(430, 344, 570, 362, (232, 226, 214, 255), radius=3)

    # gövde (kıç sol, baş sağ)
    p.poly([(30, 392), (952, 392), (986, 428), (928, 502), (74, 502), (22, 444)], white)
    p.poly([(30, 406), (966, 406), (974, 420), (20, 420)], red)
    p.poly([(66, 470), (936, 470), (928, 502), (74, 502)], navy)
    p.poly([(30, 392), (952, 392), (958, 398), (26, 398)], (214, 208, 196, 255))
    # lumbozlar
    for i in range(15):
        lx = 92 + i * 58
        p.ellipse(lx, 448, 11, 11, (30, 40, 60, 255))
        p.ellipse(lx, 448, 8.5, 8.5, warm if i % 3 else darkw)
        p.ellipse(lx, 448, 11, 11, None, (214, 208, 196, 255), 2.2)
    # baş tarafındaki dalga/korkuluk detayı + çapa
    p.ellipse(918, 430, 5, 5, slate)

    # kıç güvertesinde korkuluk (sol)
    for x in range(40, 104, 16):
        p.line([(x, 392), (x, 344)], (200, 196, 190, 255), 2.5)
    p.line([(36, 344), (104, 344)], (200, 196, 190, 255), 3.5)

    # baş güvertesinde tesettürlü yolcu: ayaklar 392'de, boy 172
    wm = woman_sprite(172)
    p.img.alpha_composite(wm, (int((822 - wm.width / 2) * 2), int((392 - wm.height) * 2)))

    # korkuluk (yolcunun önünde)
    for x in range(790, 950, 16):
        p.line([(x, 392), (x, 332)], (206, 200, 192, 255), 2.5)
    p.line([(786, 332), (956, 332)], (214, 208, 200, 255), 4)
    p.line([(786, 360), (956, 360)], (190, 186, 180, 255), 2)

    out = p.out()
    hh = int(BH * w_px / BW)
    return out.resize((w_px, hh), Image.LANCZOS)


def draw_wake(f, t, x, y, horizon, direction=1, length=260, strength=1.0):
    """Vapurun arkasında, su yüzeyinde köpük izi."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for i in range(16):
        u = i / 16.0
        px = x - direction * u * length
        py = y + math.sin(t * 2.2 + i * 0.9) * (1.5 + u * 4) + u * u * 6
        wd = 18 + u * 70
        a = (1 - u) ** 1.5 * 0.35 * strength
        if a < 0.01:
            continue
        d.ellipse([px - wd, py - 4 - u * 3, px + wd, py + 4 + u * 3],
                  outline=(236, 232, 240, int(a * 255)), width=2)
    f.alpha_composite(ov)


# ----------------------------------------------------------------------------
# Kız Kulesi
# ----------------------------------------------------------------------------
@lru_cache(None)
def kiz_kulesi_sprite(w_px=300):
    BW, BH = 300, 345
    p = Pen(BW, BH, 2)
    stone = (242, 230, 208, 255)
    stone_d = (216, 200, 178, 255)
    dark = (86, 70, 74, 255)
    roof = (158, 56, 50, 255)
    roof_d = (122, 42, 40, 255)
    # kaya / adacık
    p.poly([(10, 305), (52, 278), (118, 266), (200, 270), (256, 284), (292, 305)], (62, 62, 80, 255))
    p.poly([(52, 278), (118, 266), (200, 270), (256, 284), (206, 290), (110, 286)], (104, 98, 104, 255))
    # alt kale duvarı
    p.rect(86, 240, 214, 290, stone)
    p.rect(176, 240, 214, 290, stone_d)
    # galeri
    p.rect(78, 228, 222, 242, (206, 190, 170, 255))
    for x in range(92, 220, 22):
        p.rect(x, 232, x + 10, 237, dark)
    # kule gövdesi
    p.rect(116, 132, 184, 232, stone)
    p.rect(164, 132, 184, 232, stone_d)
    # pencereler
    for wy in (152, 190):
        p.rect(134, wy, 148, wy + 22, dark, radius=5)
        p.rect(136, wy + 2, 146, wy + 20, (255, 208, 120, 255), radius=3)
    # şerefe / balkon
    p.rect(104, 122, 196, 136, (212, 196, 176, 255))
    p.rect(104, 130, 196, 136, (176, 160, 142, 255))
    # külah çatı
    p.poly([(104, 124), (196, 124), (150, 66)], roof)
    p.poly([(150, 66), (196, 124), (150, 124)], roof_d)
    # alem ve bayrak
    p.line([(150, 66), (150, 34)], (210, 196, 178, 255), 3.5)
    p.ellipse(150, 44, 3.5, 3.5, (210, 196, 178, 255))
    p.rect(150, 38, 180, 54, (214, 40, 50, 255))
    p.ellipse(162, 46, 5.5, 5.5, (255, 255, 255, 255))
    p.ellipse(164, 46, 4.3, 4.3, (214, 40, 50, 255))
    out = p.out()
    return out.resize((w_px, int(BH * w_px / BW)), Image.LANCZOS)


# ----------------------------------------------------------------------------
# Boğaz Köprüsü
# ----------------------------------------------------------------------------
@lru_cache(None)
def bridge_layer(horizon=470):
    p = Pen(W, H, 2)
    col = (42, 42, 62, 255)
    col_hi = (74, 74, 100, 255)
    deck_y = 332
    tx1, tx2 = 300, 1010
    top = 64

    def cable_y(x):
        if x < tx1:
            u = x / tx1
            return top + (272 - top) * (1 - u) ** 2
        if x > tx2:
            u = (W - x) / (W - tx2)
            return top + (272 - top) * (1 - u) ** 2
        u = (x - tx1) / (tx2 - tx1)
        # orta açıklık: kenarlarda top, ortada deck'e yakın
        return top + (deck_y - 6 - top) * (1 - (2 * u - 1) ** 2) * 0.0 + (deck_y - 8 - top) * (2 * u - 1) ** 2
    # askılar
    x = 12
    while x < W:
        cy = cable_y(x)
        if cy < deck_y - 2:
            p.line([(x, cy), (x, deck_y)], rgba((42, 42, 62), 190), 1.6)
        x += 22
    # ana kablo
    pts = [(x, cable_y(x)) for x in range(0, W + 1, 8)]
    p.line(pts, col, 6)
    p.line([(x, y - 1.5) for x, y in pts], col_hi, 1.5)
    # kuleler
    for tx in (tx1, tx2):
        for off in (-24, 24):
            p.rect(tx + off - 8, top, tx + off + 8, horizon + 6, col)
            p.rect(tx + off - 8, top, tx + off - 4, horizon + 6, col_hi)
        for by in (128, 226, 318):
            p.rect(tx - 34, by, tx + 34, by + 12, col)
        # tepe
        p.ellipse(tx - 24, top, 9, 9, col)
        p.ellipse(tx + 24, top, 9, 9, col)
    # tabliye
    p.poly([(0, deck_y), (W, deck_y), (W, deck_y + 18), (0, deck_y + 18)], (36, 36, 54, 255))
    p.line([(0, deck_y), (W, deck_y)], col_hi, 2.5)
    p.line([(0, deck_y + 18), (W, deck_y + 18)], (24, 24, 38, 255), 3)
    # ankraj blokları
    p.rect(-10, 262, 40, horizon + 6, (36, 36, 54, 255))
    p.rect(W - 40, 262, W + 10, horizon + 6, (36, 36, 54, 255))
    return p.out()


_cable_lights = []
_r0 = random.Random(13)
for _x in range(16, W, 34):
    _y = None
    # bridge_layer içindeki eğriyle aynı hesap
    _tx1, _tx2, _top, _deck = 300, 1010, 64, 332
    if _x < _tx1:
        _u = _x / _tx1
        _y = _top + (272 - _top) * (1 - _u) ** 2
    elif _x > _tx2:
        _u = (W - _x) / (W - _tx2)
        _y = _top + (272 - _top) * (1 - _u) ** 2
    else:
        _u = (_x - _tx1) / (_tx2 - _tx1)
        _y = _top + (_deck - 8 - _top) * (2 * _u - 1) ** 2
    _cable_lights.append((_x, _y, _r0.random()))


def draw_bridge_lights(f, t):
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for x, y, ph in _cable_lights:
        a = 0.55 + 0.45 * math.sin(t * 2.2 + ph * 6.28)
        r = 3.2 + 1.4 * a
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 224, 160, int((0.5 + 0.5 * a) * 255)))
    # tabliyede hareketli araç ışıkları
    for i in range(14):
        r = random.Random(500 + i)
        sp = r.uniform(40, 90) * (1 if i % 2 else -1)
        x = (r.uniform(0, W) + sp * t) % (W + 60) - 30
        y = 340 if i % 2 else 346
        col = (255, 232, 190) if i % 2 else (255, 90, 80)
        d.ellipse([x - 5, y - 3, x + 5, y + 3], fill=col + (220,))
        d.ellipse([x - 11, y - 6, x + 11, y + 6], fill=col + (40,))
    f.alpha_composite(ov)


# ----------------------------------------------------------------------------
# Sahne 4: Yalılar / kıyı + ön planda korkuluk ve yolcu
# ----------------------------------------------------------------------------
@lru_cache(None)
def shore_layer(horizon=440):
    LW = W + 320
    p = Pen(LW, H, 2)
    r = random.Random(42)
    hill_back = (34, 34, 68, 255)
    hill = (28, 28, 58, 255)
    # arka tepe
    pts = [(-10, horizon + 4)]
    x = -10
    while x < LW + 20:
        pts.append((x, horizon - 150 - 55 * math.sin(x * 0.0037 + 1.2) - 18 * math.sin(x * 0.011)))
        x += 40
    pts += [(LW + 10, horizon + 4)]
    p.poly(pts, hill_back)
    # ön tepe
    pts = [(-10, horizon + 4)]
    x = -10
    while x < LW + 20:
        pts.append((x, horizon - 55 - 42 * math.sin(x * 0.0045 + 0.4) - 14 * math.sin(x * 0.013 + 2)))
        x += 30
    pts += [(LW + 10, horizon + 4)]
    p.poly(pts, hill)

    # ağaç kümeleri
    for i in range(46):
        tx = r.uniform(0, LW)
        ty = horizon - r.uniform(40, 130)
        tr = r.uniform(12, 26)
        p.ellipse(tx, ty, tr, tr * r.uniform(0.75, 1.0), (22, 40, 46, 255))
        p.ellipse(tx - tr * 0.25, ty - tr * 0.25, tr * 0.6, tr * 0.5, (30, 50, 54, 255))

    # yalılar (su kenarında sıra)
    house_cols = [(74, 54, 62), (92, 66, 60), (58, 52, 74), (100, 84, 76), (64, 46, 52), (82, 62, 78)]
    x = 20
    windows = []
    while x < LW - 70:
        bw = r.uniform(76, 128)
        bh = r.uniform(66, 122)
        base = horizon + 4
        col = rgba(house_cols[r.randrange(len(house_cols))])
        p.rect(x, base - bh, x + bw, base, col)
        # çatı
        roof_c = rgba(tuple(int(c * 0.78) for c in col[:3]))
        if r.random() < 0.55:
            p.poly([(x - 6, base - bh), (x + bw + 6, base - bh), (x + bw / 2, base - bh - r.uniform(22, 34))], roof_c)
        else:
            p.rect(x - 6, base - bh - 8, x + bw + 6, base - bh, roof_c)
        # denizlik / temel
        p.rect(x, base - 10, x + bw, base, rgba(tuple(int(c * 0.7) for c in col[:3])))
        # pencereler
        floors = max(1, int(bh // 34))
        cols_n = max(2, int(bw // 28))
        for fl in range(floors):
            for cc in range(cols_n):
                if r.random() < 0.2:
                    continue
                wx = x + 12 + cc * (bw - 24) / max(1, cols_n - 1) - 6
                wy = base - bh + 14 + fl * 32
                lit = r.random() < 0.78
                fill = (255, 214, 130, 255) if lit else (30, 34, 54, 255)
                p.rect(wx, wy, wx + 13, wy + 18, fill, radius=2)
                if lit:
                    windows.append((wx + 6.5, base - bh + 14 + fl * 32 + 9))
        x += bw + r.uniform(6, 26)

    # bir cami (kıyıda, sağ tarafta)
    mx = LW - 380
    draw_mosque(p, mx, horizon + 4, 1.35, (40, 42, 70, 255))
    # caminin sıcak ışıklı pencereleri
    for wx in (-30, -10, 10, 30):
        p.rect(mx + wx - 4, horizon - 18, mx + wx + 4, horizon - 4, (255, 214, 130, 255), radius=2)
    windows.append((mx, horizon - 12))

    # iskele / kazıklar
    for i in range(7):
        px = 120 + i * 22
        p.rect(px, horizon - 6, px + 5, horizon + 22, (30, 24, 34, 255))
    p.rect(112, horizon - 10, 280, horizon - 4, (42, 32, 40, 255))

    layer = p.out()
    lights = [(wx, 1.0, (255, 206, 130)) for wx, wy in windows if wy < horizon]
    return layer, tuple(lights)


@lru_cache(None)
def rail_foreground():
    p = Pen(W, H, 2)
    wood = (30, 22, 32, 255)
    wood_hi = (70, 50, 58, 255)
    # üst korkuluk (hafif eğimli)
    p.poly([(-10, 592), (W + 10, 628), (W + 10, 652), (-10, 614)], wood)
    p.line([(-10, 594), (W + 10, 630)], wood_hi, 3)
    # alt korkuluk
    p.poly([(-10, 664), (W + 10, 686), (W + 10, 700), (-10, 678)], wood)
    # dikmeler
    for x in range(40, W + 40, 310):
        p.rect(x, 600 + x * 0.028, x + 26, H + 10, wood)
        p.rect(x + 3, 602 + x * 0.028, x + 8, H + 10, wood_hi)
    return p.out()


# ----------------------------------------------------------------------------
# Sahne 5: gece kıyıları
# ----------------------------------------------------------------------------
@lru_cache(None)
def night_shore(side, horizon=474):
    p = Pen(W, H, 2)
    r = random.Random(77 if side == "L" else 78)
    hill_c = (16, 18, 44, 255)
    lights = []
    if side == "L":
        x0, x1 = 0, 480
        prof = [(x, horizon - 12 - 150 * (1 - (x / x1)) ** 0.8 - 20 * math.sin(x * 0.03)) for x in range(x0, x1 + 1, 16)]
    else:
        x0, x1 = W - 460, W
        prof = [(x, horizon - 12 - 140 * (1 - ((W - x) / (W - x0))) ** 0.8 - 18 * math.sin(x * 0.028)) for x in range(x0, x1 + 1, 16)]
    pts = prof + [(x1, horizon + 6), (x0, horizon + 6)]
    p.poly(pts, hill_c)

    def ground(x):
        for i in range(len(prof) - 1):
            if prof[i][0] <= x <= prof[i + 1][0]:
                u = (x - prof[i][0]) / max(1, prof[i + 1][0] - prof[i][0])
                return prof[i][1] + (prof[i + 1][1] - prof[i][1]) * u
        return horizon - 20

    # evler / ışıklar
    for i in range(34):
        hx = r.uniform(x0 + 14, x1 - 14)
        gy = ground(hx)
        bw = r.uniform(20, 44)
        bh = r.uniform(14, 30)
        p.rect(hx - bw / 2, gy - bh, hx + bw / 2, gy + 6, (22, 24, 50, 255))
        for _ in range(int(r.uniform(2, 6))):
            lx = hx + r.uniform(-bw / 2 + 4, bw / 2 - 4)
            ly = gy - r.uniform(4, bh - 2)
            col = r.choice([(255, 214, 130), (255, 186, 96), (255, 236, 190), (180, 220, 255)])
            p.rect(lx - 1.8, ly - 2, lx + 1.8, ly + 2, col + (255,))
            if abs(ly - gy) < 26 and r.random() < 0.6:
                lights.append((lx, r.uniform(0.7, 1.25), col))
    # minare silueti + kubbeler
    mx = 150 if side == "L" else W - 170
    gy = ground(mx)
    draw_mosque(p, mx, gy + 4, 0.8, (20, 22, 48, 255))
    # ay ışığında cami hatları
    p.rect(mx - 12, gy - 20, mx - 6, gy - 8, (255, 210, 130, 255), radius=2)
    lights.append((mx - 9, 0.9, (255, 210, 130)))
    # su kenarı ışık dizisi
    for lx in range(x0 + 10, x1 - 6, 26):
        lights.append((lx, 0.55, (255, 196, 120)))
    # sadece su üstüne yansıyacakları seç (y önemli değil; hepsi horizon hizasında varsayılıyor)
    return p.out(), tuple((lx, tw, col) for lx, tw, col in lights)


# ----------------------------------------------------------------------------
# Sahneler
# ----------------------------------------------------------------------------
def scene1(t, tg):
    horizon = 448
    f = base_frame(tg, horizon, bottom=(30, 22, 52))
    u = min(t / 9.0, 1.0)
    sx, sy = W * 0.615, H * (0.46 + 0.10 * u)
    f.alpha_composite(glow(220, (255, 150, 86), 2.2), (int(sx - 220), int(sy - 220)))
    f.alpha_composite(glow(100, (255, 224, 168), 1.4), (int(sx - 100), int(sy - 100)))
    disc = Image.new("RGBA", (150, 150), (0, 0, 0, 0))
    ImageDraw.Draw(disc).ellipse([15, 15, 135, 135], fill=(255, 238, 194, 255))
    f.alpha_composite(disc, (int(sx - 75), int(sy - 75)))

    city = city_layer(horizon, (48, 30, 66, 255), 3)
    paste_alpha(f, city, -4 * t, 0)

    draw_glints(f, t, horizon, None, (255, 188, 146), 0.32)
    draw_glints(f, t, horizon, [(sx, 46)], (255, 228, 178), 1.3)
    draw_flock(f, t, -60, 210, 5, 22, 26, 31, spread=120)

    a = fade_window(t, 0.9, 2.0, 7.0, 8.4)
    paste_alpha(f, text_img("İSTANBUL BOĞAZI'NDA", FONT_SERIF, 30, (255, 236, 214, 255), 12, True),
                W / 2, 160, a, center=True)
    paste_alpha(f, text_img("Vapur Turu", FONT_SERIF_I, 94, (255, 246, 232, 255), 1, True),
                W / 2, 242, a, center=True)
    paste_alpha(f, text_img("gün batımından geceye  •  60 saniyelik bir yolculuk", FONT_SANS_L, 24,
                            (255, 232, 208, 240), 2, True), W / 2, 330, a, center=True)
    return f


def scene2(t, tg):
    horizon = 452
    f = base_frame(tg, horizon, bottom=(36, 26, 56))
    # güneşin son izleri solda
    sx = W * 0.12
    f.alpha_composite(glow(180, (255, 150, 90), 2.4), (int(sx - 180), int(horizon - 180 - 20)))
    city = city_layer(horizon, (44, 28, 62, 255), 5)
    paste_alpha(f, city, -20 - t * 2.0, 0)

    # Kız Kulesi (sağ tarafta, uzakta)
    kk = kiz_kulesi_sprite(300)
    kx = W * 0.615 + t * 2.5
    ky = horizon - kk.height + 14 + math.sin(t * 1.1) * 2
    f.alpha_composite(glow(120, (255, 190, 120), 2.2), (int(kx + 150 - 120), int(ky + 170 - 120)))
    paste_alpha(f, kk, kx, ky)

    draw_glints(f, t, horizon, None, (255, 196, 150), 0.36)
    draw_glints(f, t, horizon, [(W * 0.13, 40), (kx + 150, 46)], (255, 212, 162), 1.0)

    # vapur (soldan sağa, baş sağda)
    fw = 840
    fs = ferry_sprite(fw)
    fx = 36 + t * 9.0
    wy = H - 92 + math.sin(t * 1.6) * 3.5  # su hattı y
    fy = wy - fs.height * 0.8936
    draw_wake(f, t, fx + 70, wy - 6, horizon, direction=1, length=240, strength=1.0)
    paste_alpha(f, fs, fx, fy)

    draw_flock(f, t, 120, 300, 4, 20, 24, 12, spread=130)
    draw_flock(f, t, 880, 300, 3, 26, 30, 19, spread=90)
    draw_caption(f, t, 13, "Kız Kulesi", "Boğaz'ın ortasındaki efsanevi kule")
    return f


def scene3(t, tg):
    horizon = 470
    f = base_frame(tg, horizon, bottom=(10, 14, 38))
    # ufukta güneşin kızıllığı
    f.alpha_composite(glow(300, (230, 100, 90), 2.6), (int(W * 0.5 - 300), int(horizon - 300)))
    city = city_layer(horizon, (42, 36, 74, 255), 11, True, 0.95)
    paste_alpha(f, city, 0, 0)
    draw_glints(f, t, horizon, None, (226, 210, 240), 0.28)
    draw_glints(f, t, horizon, [(W * 0.5, 150)], (255, 180, 150), 0.6)

    br = bridge_layer(horizon)
    paste_alpha(f, br, 0, 0)
    draw_bridge_lights(f, t)

    # köprünün altından geçen vapur (sağdan sola)
    fw = 440
    fs = ferry_sprite(fw)
    fx = W * 0.86 - t * 52
    wy = 606 + math.sin(t * 1.4) * 3
    fy = wy - fs.height * 0.8936
    draw_wake(f, t, fx + fw - 50, wy - 4, horizon, direction=-1, length=180, strength=0.8)
    paste_alpha(f, fs, fx, fy)

    draw_flock(f, t, 300, 200, 4, 18, -22, 41, spread=140)
    draw_caption(f, t, 13, "15 Temmuz Şehitler Köprüsü", "İki kıtayı birbirine bağlayan köprü")
    return f


def scene4(t, tg):
    horizon = 440
    f = base_frame(tg, horizon, bottom=(16, 18, 44))
    f.alpha_composite(glow(340, (210, 96, 110), 2.6), (int(W * 0.30 - 340), int(horizon - 340)))
    sh, lights = shore_layer(horizon)
    paste_alpha(f, sh, -30 - t * 5.0, 0)
    draw_glints(f, t, horizon, [(W * 0.28, 220)], (255, 190, 150), 0.55)
    draw_glints(f, t, horizon, None, (220, 196, 220), 0.22)

    # kıyı ışıklarının suda yansıması (kıyıya göre kayan)
    shift = -30 - t * 5.0
    refl = [((lx + shift), tw, col) for lx, tw, col in lights]
    draw_reflections(f, t, horizon, refl)

    # orta mesafede ilerleyen vapur (sağdan sola)
    fw = 380
    fs = ferry_sprite(fw)
    fx = W * 0.80 - t * 24
    wy = 566 + math.sin(t * 1.5) * 2.5
    fy = wy - fs.height * 0.8936
    paste_alpha(f, fs, fx, fy)
    draw_wake(f, t, fx + fw - 44, wy - 4, horizon, direction=-1, length=150, strength=0.8)

    draw_flock(f, t, 520, 160, 4, 20, -20, 55, spread=130)

    # ön planda: tesettürlü yolcu (arkadan) ve korkuluk
    wm = woman_sprite(438)
    wx = 205 - wm.width / 2
    wy2 = H + 14 - wm.height + math.sin(t * 1.4) * 2.5
    paste_alpha(f, wm, wx, wy2)
    rail = rail_foreground()
    paste_alpha(f, rail, 0, 0)

    draw_caption(f, t, 12, "Yalılar ve kıyı ışıkları", "Boğaz'ın iki yakası akşamın morunda",
                 x=W - 620, y=70)
    return f


def scene5(t, tg):
    horizon = 474
    f = base_frame(tg, horizon, bottom=(4, 6, 18))
    draw_stars(f, t, tg)

    mx, my = W * 0.775, H * 0.155
    f.alpha_composite(glow(130, (190, 200, 255), 2.4), (int(mx - 130), int(my - 130)))
    moon = moon_sprite(38)
    f.alpha_composite(moon, (int(mx - moon.width / 2), int(my - moon.height / 2)))

    shl, lights_l = night_shore("L", horizon)
    shr, lights_r = night_shore("R", horizon)
    paste_alpha(f, shl, 0, 0)
    paste_alpha(f, shr, 0, 0)
    draw_reflections(f, t, horizon, lights_l + lights_r)
    draw_glints(f, t, horizon, [(mx, 60)], (200, 208, 255), 0.6)
    draw_glints(f, t, horizon, None, (150, 160, 220), 0.22)

    # gece vapuru (uzakta, sağdan sola)
    fw = 350
    fs = ferry_sprite(fw)
    fx = W * 0.66 - t * 17
    wy = 588 + math.sin(t * 1.3) * 2.5
    fy = wy - fs.height * 0.8936
    # vapurun suda sıcak yansıması
    vrefl = [(fx + fw * (0.12 + i * 0.075), 1.2, (255, 200, 120)) for i in range(11)]
    draw_reflections(f, t, wy - 6, vrefl)
    paste_alpha(f, fs, fx, fy)
    draw_wake(f, t, fx + fw - 40, wy - 4, horizon, direction=-1, length=140, strength=0.55)

    draw_flock(f, t, 200, 220, 3, 16, 18, 71, spread=90, color=(26, 22, 42, 255))

    # ara başlık
    a1 = fade_window(t, 0.8, 1.8, 6.0, 7.2)
    paste_alpha(f, text_img("Boğaz'da gece", FONT_SERIF_I, 58, (246, 240, 255, 255), 1, True),
                W / 2, 150, a1, center=True)
    paste_alpha(f, text_img("ışıklar suda yankılanır", FONT_SANS_L, 24, (222, 222, 255, 225), 2, True),
                W / 2, 226, a1, center=True)

    # kapanış kartı
    a2 = fade_window(t, 8.6, 9.8, 11.9, 12.9)
    paste_alpha(f, text_img("İyi yolculuklar!", FONT_SERIF_I, 82, (255, 246, 232, 255), 1, True),
                W / 2, 230, a2, center=True)
    paste_alpha(f, text_img("İstanbul Boğazı  •  Vapur Turu", FONT_SERIF, 26, (255, 236, 214, 235), 6, True),
                W / 2, 322, a2, center=True)
    return f


# (başlangıç, bitiş, fonksiyon)
SCENES = [(0, 9, scene1), (9, 22, scene2), (22, 35, scene3), (35, 47, scene4), (47, 60, scene5)]
XF = 1.1  # sahne geçiş süresi (sn)


def render_frame(tg):
    idx = 0
    for i, (a, b, fn) in enumerate(SCENES):
        if a <= tg < b:
            idx = i
            break
    else:
        idx = len(SCENES) - 1
    a, b, fn = SCENES[idx]

    cur = fn(tg - a, tg)
    if tg < a + XF and idx > 0:
        pa, pb, pfn = SCENES[idx - 1]
        prev = pfn(tg - pa, tg)
        w = smoothstep(0.0, 1.0, (tg - a) / XF)
        arr = (np.asarray(prev.convert("RGB"), np.float32) * (1 - w) +
               np.asarray(cur.convert("RGB"), np.float32) * w).astype(np.uint8)
        return Image.fromarray(arr, "RGB")
    if tg > b - XF and idx < len(SCENES) - 1:
        na, nb, nfn = SCENES[idx + 1]
        nxt = nfn(tg - na, tg)
        w = smoothstep(0.0, 1.0, (tg - (b - XF)) / XF)
        arr = (np.asarray(cur.convert("RGB"), np.float32) * (1 - w) +
               np.asarray(nxt.convert("RGB"), np.float32) * w).astype(np.uint8)
        return Image.fromarray(arr, "RGB")
    return cur.convert("RGB")


# ----------------------------------------------------------------------------
# Ses: dalgalar, yumuşak müzik, vapur düdüğü, martı
# ----------------------------------------------------------------------------
def make_audio(path, sr=44100):
    n = int(sr * DUR)
    t = np.arange(n, dtype=np.float32) / sr
    rng = np.random.default_rng(5)

    # --- dalgalar ---
    noise = rng.standard_normal(n).astype(np.float32)
    # yumuşak alçak geçiren (moving average) ile "oşinik" gürültü
    kernel = np.hanning(801).astype(np.float32)
    kernel /= kernel.sum()
    surf = np.convolve(noise, kernel, mode="same")
    surf += 0.35 * np.convolve(rng.standard_normal(n).astype(np.float32), np.hanning(121) / np.hanning(121).sum(), mode="same")
    lfo = 0.55 + 0.25 * np.sin(2 * np.pi * 0.09 * t + 0.4) + 0.2 * np.sin(2 * np.pi * 0.05 * t + 1.7)
    waves = surf * lfo * 3.2
    waves = np.tanh(waves * 1.2) * 0.16

    # --- yumuşak müzik (pad) ---
    chords = [
        (220.0, 261.63, 329.63),   # Am
        (174.61, 220.0, 261.63),   # F
        (261.63, 329.63, 392.0),   # C
        (196.0, 246.94, 293.66),   # G
    ]
    seg = 6.0
    pad = np.zeros(n, dtype=np.float32)
    for i in range(int(DUR / seg) + 1):
        c0 = int(i * seg * sr)
        c1 = min(n, int((i + 1.6) * seg * sr))
        if c0 >= n:
            break
        tt = t[c0:c1] - t[c0]
        env = np.clip(tt / 2.2, 0, 1) * np.clip((c1 - c0) / sr - tt, 0, 1) / 2.2
        env = np.clip(env, 0, 1) ** 1.5
        sig = np.zeros(c1 - c0, dtype=np.float32)
        for j, f in enumerate(chords[i % 4]):
            vib = 1 + 0.002 * np.sin(2 * np.pi * (0.3 + 0.07 * j) * tt + j)
            sig += np.sin(2 * np.pi * f * vib * tt) * (0.5 - 0.08 * j)
            sig += 0.25 * np.sin(2 * np.pi * 2 * f * tt)
            sig += 0.1 * np.sin(2 * np.pi * 0.5 * f * tt)
        pad[c0:c1] += sig * env * 0.045
    # hafif genlik dalgalanması
    pad *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * t)

    # --- vapur düdüğü ---
    horn = np.zeros(n, dtype=np.float32)

    def add_horn(t0, dur=2.3, amp=0.17):
        i0, i1 = int(t0 * sr), min(n, int((t0 + dur) * sr))
        tt = t[i0:i1] - t0
        env = np.clip(tt / 0.18, 0, 1) * np.clip((dur - tt) / 0.55, 0, 1)
        env = np.clip(env, 0, 1) ** 1.2
        vib = 1 + 0.004 * np.sin(2 * np.pi * 4.5 * tt)
        s = (np.sin(2 * np.pi * 110.0 * vib * tt) * 0.55 +
             np.sin(2 * np.pi * 164.81 * vib * tt) * 0.40 +
             np.sin(2 * np.pi * 220.0 * vib * tt) * 0.22 +
             np.sin(2 * np.pi * 329.63 * vib * tt) * 0.10)
        horn[i0:i1] += s * env * amp

    add_horn(1.2)
    add_horn(22.8, dur=2.0)
    add_horn(47.6, dur=2.4)

    # --- martı sesleri ---
    gulls = np.zeros(n, dtype=np.float32)

    def add_gull(t0, amp=0.05, base=1150.0):
        dur = 0.55
        i0, i1 = int(t0 * sr), min(n, int((t0 + dur) * sr))
        tt = t[i0:i1] - t0
        f = base * (1.0 + 0.55 * tt / dur) * (1 + 0.02 * np.sin(2 * np.pi * 22 * tt))
        ph = 2 * np.pi * np.cumsum(f) / sr
        env = np.clip(tt / 0.05, 0, 1) * np.clip((dur - tt) / 0.18, 0, 1)
        s = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph))
        gulls[i0:i1] += s * env * amp

    for gt in (4.2, 4.9, 6.4, 12.0, 12.7, 16.5, 17.3, 25.0, 25.8, 31.0, 38.5, 39.4, 43.2, 50.5, 51.3, 55.0):
        add_gull(gt, amp=0.035, base=1100 + 140 * ((gt * 7) % 3))

    mix = waves + pad + horn + gulls
    # yumuşak başlangıç/bitiş
    fin = np.clip(t / 1.5, 0, 1) * np.clip((DUR - t) / 2.0, 0, 1)
    mix *= fin
    peak = np.max(np.abs(mix)) + 1e-9
    mix = mix / peak * 0.88
    stereo = np.stack([mix, mix], axis=1)
    data = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(data.tobytes())


# ----------------------------------------------------------------------------
# Ana akış
# ----------------------------------------------------------------------------
def main():
    if "--still" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1].split(",")]
        os.makedirs("onizleme", exist_ok=True)
        for tg in ts:
            im = render_frame(tg)
            out = os.path.join("onizleme", f"kare_{tg:05.1f}.jpg")
            im.save(out, quality=90)
            print("yazıldı:", out)
        return

    out_mp4 = "bogaz_vapur_turu.mp4"
    wav = "_bogaz_ses.wav"
    print("Ses üretiliyor...")
    make_audio(wav)

    ffmpeg = "ffmpeg"
    cmd = [
        ffmpeg, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    total = int(DUR * FPS)
    try:
        for i in range(total):
            tg = i / FPS
            frame = render_frame(tg)
            proc.stdin.write(frame.tobytes())
            if i % 60 == 0:
                print(f"kare {i}/{total}  ({tg:5.1f} sn)  %{(i / total) * 100:4.1f}", flush=True)
    finally:
        proc.stdin.close()
        rc = proc.wait()
    if rc != 0:
        print("ffmpeg hata kodu:", rc)
        sys.exit(rc)
    try:
        os.remove(wav)
    except OSError:
        pass
    print("Bitti:", out_mp4)


if __name__ == "__main__":
    main()
