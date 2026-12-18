# -*- coding: utf-8 -*-
"""Başlık ve konum etiketi PNG katmanlarını üretir (1920x1080, saydam)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
TMP = r'C:\Users\AhmetBozdemir\AppData\Local\Temp\opencode\bosphorus'
sys.path.insert(0, os.path.join(TMP, 'pylibs'))
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
FONTS = r'C:\Windows\Fonts'


def tracked_text(draw, x, y, text, font, fill, tracking=0.0, anchor='la'):
    """Harfler arasına tracking ekleyerek metin çizer; toplam genişliği döndürür."""
    cx = x
    for ch in text:
        draw.text((cx, y), ch, font=font, fill=fill, anchor=anchor)
        cx += draw.textlength(ch, font=font) + tracking
    return cx - x - tracking


def tracked_width(text, font, tracking=0.0):
    return sum(font.getlength(ch) for ch in text) + tracking * max(0, len(text) - 1)


def with_shadow(img, blur=14, offset=(0, 5), opacity=150):
    alpha = img.split()[3]
    sh = Image.new('RGBA', img.size, (0, 0, 0, 0))  # siyah, saydam
    sh.putalpha(alpha.point(lambda a: min(255, int(a * opacity / 255))))
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    base = Image.new('RGBA', img.size, (0, 0, 0, 0))
    base.alpha_composite(sh, dest=offset)
    base.alpha_composite(img)
    return base


os.makedirs(HERE, exist_ok=True)

# ---------------- Açılış başlığı ----------------
img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
X = 136
f_title = ImageFont.truetype(os.path.join(FONTS, 'georgiab.ttf'), 128)
f_sub = ImageFont.truetype(os.path.join(FONTS, 'segoeuisl.ttf'), 40)
f_sub_small = ImageFont.truetype(os.path.join(FONTS, 'segoeui.ttf'), 26)

# ince vurgu çizgisi
line_y = 742
d.rectangle([X, line_y, X + 104, line_y + 5], fill=(255, 255, 255, 240))
# ana başlık
tracked_text(d, X - 4, 770, 'İSTANBUL', f_title, (255, 255, 255, 255), tracking=10)
# alt başlık
tracked_text(d, X, 942, 'BOĞAZ TURU', f_sub, (255, 255, 255, 240), tracking=13)
# küçük üst satır
tracked_text(d, X + 2, 700, 'İSTANBUL BOĞAZI', f_sub_small, (255, 255, 255, 215), tracking=9)
img = with_shadow(img, blur=16, offset=(0, 5), opacity=170)
img.save(os.path.join(HERE, 'title.png'))
print('title.png', img.size, os.path.getsize(os.path.join(HERE, 'title.png')))

# ---------------- Kız Kulesi etiketi ----------------
img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
X = 136
f_lab = ImageFont.truetype(os.path.join(FONTS, 'segoeuisl.ttf'), 46)
f_lab_small = ImageFont.truetype(os.path.join(FONTS, 'segoeui.ttf'), 24)
base_y = 900
# dikey çizgi + metin
d.rectangle([X, base_y + 4, X + 5, base_y + 108], fill=(255, 255, 255, 235))
tracked_text(d, X + 28, base_y, 'KIZ KULESİ', f_lab, (255, 255, 255, 250), tracking=7)
tracked_text(d, X + 30, base_y + 66, 'Salacak, İstanbul', f_lab_small, (255, 255, 255, 220), tracking=2)
img = with_shadow(img, blur=12, offset=(0, 4), opacity=180)
img.save(os.path.join(HERE, 'label_kizkulesi.png'))
print('label_kizkulesi.png', img.size, os.path.getsize(os.path.join(HERE, 'label_kizkulesi.png')))
