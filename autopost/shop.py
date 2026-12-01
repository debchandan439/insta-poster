"""'Shop card' poster: bright catalogue look that says "you can buy this": product name, price or
DM-for-price badge, 3 reasons to buy, big ORDER button."""
import math
import random
import re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from . import config as C, poster
from .adimage import font

W, H, STRIP = 1080, 1350, 170
PH = H - STRIP
INK, SOFT, RED = (74, 32, 12), (130, 80, 45), (196, 38, 38)
# 3 short reasons to buy, per product. EDIT these to what is true for your products.
FEATURES = {
    "Mitti Diya": ["Handmade", "Pure mitti (clay)", "Ready for puja"],
    "Mitti Dhunuchi": ["Handmade", "Pure mitti (clay)", "For aarti & puja"],
    "Mitti Panchmukhi Pradip": ["Handmade", "Pure mitti (clay)", "Five-faced lamp"],
    "Mitti Glass": ["Handmade", "Pure mitti (clay)", "Everyday use"],
    "Mitti Tea Cup": ["Handmade", "Pure mitti (clay)", "Chai in mitti"],
    "Laddu Gopal Poshak": ["Handmade", "Made for Laddu Gopal", "Lovely gift"],
    "Wool Thala Posh": ["Handmade", "Wool", "For your puja thali"],
    "Wool God Aasan": ["Handmade", "Wool", "For your puja"],
}
DEFAULT_FEATURES = ["Handmade", "Made with bhakti", "DM to order"]
BUTTON = "ORDER NOW"
BUTTON_SUB = 'DM "HI" TO ORDER'


def price_from_name(path):
    """photo name like diya_rs149.jpg / diya-price-149.png -> '149'"""
    m = re.search(r"(?:rs|inr|price|₹)[-_ ]*(\d{2,5})", Path(path).stem, re.I)
    return m.group(1) if m else ""


def _bg(rng, cx, cy):
    top, bot = (255, 247, 232), (255, 222, 168)
    img = Image.new("RGB", (W, PH), top)
    px = ImageDraw.Draw(img)
    for y in range(PH):
        t = y / PH
        px.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bot)))
    rays = Image.new("RGBA", (W, PH), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rays)
    n = 18
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + .5) / n
        rd.polygon([(cx, cy), (cx + 1800 * math.cos(a0), cy + 1800 * math.sin(a0)),
                    (cx + 1800 * math.cos(a1), cy + 1800 * math.sin(a1))], fill=(255, 255, 255, 70))
    return Image.alpha_composite(img.convert("RGBA"), rays).convert("RGB")


def _chip(img, x, y, w, text, fill=(255, 255, 255)):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x + 3, y + 5, x + w + 3, y + 79], radius=37, fill=(214, 170, 110))   # soft shadow
    d.rounded_rectangle([x, y, x + w, y + 74], radius=37, fill=fill, outline=(238, 200, 140), width=2)
    cx, cy = x + 40, y + 37
    d.ellipse([cx - 17, cy - 17, cx + 17, cy + 17], fill=(46, 140, 70))
    d.line([(cx - 8, cy), (cx - 2, cy + 7), (cx + 9, cy - 7)], fill=(255, 255, 255), width=5, joint="curve")
    d.text((x + 70, cy), text, font=font("Poppins-Bold.ttf", 27), fill=INK, anchor="lm")


def build(path, headline, subline="", product="", price="", rng=None):
    """Returns (poster_part, strip_part, full_image)."""
    rng = rng or random.Random()
    price = price or price_from_name(path)
    prod, accent = poster._product(Image.open(path))
    is_card = prod.getchannel("A").getextrema()[0] == 255
    name = (product or "HANDMADE BY BHAKTIBOX").upper()

    area_top, area_bot = 345, 985
    cx, cy = W // 2, (area_top + area_bot) // 2
    img = _bg(rng, cx, cy + 30).convert("RGBA")
    d = ImageDraw.Draw(img)

    # --- top: ribbon + product name + the Excel line ---
    rf = font("Poppins-Bold.ttf", 28)
    rt = "100% HANDMADE"
    rw = int(d.textlength(rt, font=rf)) + 56
    d.rounded_rectangle([(W - rw) // 2, 40, (W + rw) // 2, 94], radius=27, fill=RED)
    d.text((W // 2, 67), rt, font=rf, fill=(255, 255, 255), anchor="mm")
    nf, nlines, nsize = poster._fit_headline(d, name, W - 120, 220, 104)
    y = 110
    for ln in nlines:
        d.text((W // 2 + 3, y + 4), ln, font=nf, fill=(235, 190, 130), anchor="ma")
        d.text((W // 2, y), ln, font=nf, fill=INK, anchor="ma")
        y += int(nsize * 1.12)
    tf = font("Poppins-Medium.ttf", 36)
    for ln in poster._wrap(d, headline, tf, W - 160)[:2]:
        d.text((W // 2, y + 6), ln, font=tf, fill=SOFT, anchor="ma")
        y += 46
    area_top = max(area_top, y + 25)

    # --- hero product ---
    area_w, area_h = W - 150, area_bot - area_top
    r = min(area_w / prod.width, area_h / prod.height)
    p = prod.resize((max(1, int(prod.width * r)), max(1, int(prod.height * r))), Image.LANCZOS)
    if is_card:
        p = poster._rounded(p)
    x, yy = (W - p.width) // 2, area_top + (area_h - p.height) // 2
    halo = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([x - 40, yy - 20, x + p.width + 40, yy + p.height + 20], fill=(255, 255, 255, 170))
    img = Image.alpha_composite(img, halo.filter(ImageFilter.GaussianBlur(45)))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([x + p.width * .08, yy + p.height - 22, x + p.width * .92, yy + p.height + 32], fill=(90, 45, 10, 150))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(16)))
    if not is_card:
        s2 = Image.new("RGBA", img.size, (0, 0, 0, 0))
        s2.paste(Image.new("RGBA", p.size, (90, 45, 10, 110)), (x + 8, yy + 14), p.getchannel("A"))
        img = Image.alpha_composite(img, s2.filter(ImageFilter.GaussianBlur(14)))
    img.paste(p, (x, yy), p)

    # --- price / DM badge ---
    bd = 236
    b = Image.new("RGBA", (bd, bd), (0, 0, 0, 0))
    bdr = ImageDraw.Draw(b)
    bdr.ellipse([4, 4, bd - 4, bd - 4], fill=RED, outline=(255, 214, 120), width=7)
    if price:
        bdr.text((bd // 2, 62), "ONLY", font=font("Poppins-Bold.ttf", 30), fill=(255, 226, 190), anchor="mm")
        bdr.text((bd // 2, 126), f"₹{price}", font=font("Poppins-Bold.ttf", 66), fill=(255, 255, 255), anchor="mm")
        bdr.text((bd // 2, 184), "ORDER NOW", font=font("Poppins-Bold.ttf", 24), fill=(255, 226, 190), anchor="mm")
    else:
        for i, t in enumerate(("DM FOR", "PRICE")):
            bdr.text((bd // 2, 92 + i * 54), t, font=font("Poppins-Bold.ttf", 50), fill=(255, 255, 255), anchor="mm")
        bdr.text((bd // 2, 178), "ORDER TODAY", font=font("Poppins-Bold.ttf", 22), fill=(255, 226, 190), anchor="mm")
    b = b.rotate(8, resample=Image.BICUBIC)
    img.paste(b, (W - bd - 22, area_top - 52), b)
    img = img.convert("RGB")

    # --- three reasons to buy ---
    feats = FEATURES.get(product, DEFAULT_FEATURES)
    cwid = (W - 80 - 2 * 18) // 3
    for i, t in enumerate(feats[:3]):
        _chip(img, 40 + i * (cwid + 18), 1028, cwid, t)
    # trust bar: the promises that make people dare to order
    td = ImageDraw.Draw(img)
    td.rounded_rectangle([40, 1116, W - 40, 1166], radius=25, fill=(74, 32, 12))
    items = C.TRUST[:3]
    weights = [max(len(t), 12) for t in items]          # longer promises get a wider slot
    tot, cur = sum(weights), 40
    tf2 = min((poster.fit_font(td, t, (W - 80) * w / tot - 62, 23) for t, w in zip(items, weights)),
              key=lambda f: f.size)                      # one common size so the row looks even
    for i, t in enumerate(items):
        slot = int((W - 80) * weights[i] / tot)
        ix = cur + 26
        cur += slot
        td.ellipse([ix - 13, 1141 - 13, ix + 13, 1141 + 13], fill=(255, 190, 40))
        td.line([(ix - 6, 1141), (ix - 1, 1147), (ix + 7, 1135)], fill=(74, 32, 12), width=4, joint="curve")
        td.text((ix + 24, 1141), t, font=tf2, fill=(255, 236, 205), anchor="lm")

    # --- order strip ---
    strip = Image.new("RGB", (W, STRIP), (74, 32, 12))
    sd = ImageDraw.Draw(strip)
    logo = Image.open(C.ASSETS / "logo_small.png").convert("RGB")
    lr = (STRIP - 36) / logo.height
    logo = logo.resize((int(logo.width * lr), int(logo.height * lr)), Image.LANCZOS)
    sd.rounded_rectangle([30, 16, 30 + logo.width + 24, STRIP - 16], radius=18, fill=(253, 252, 248))
    strip.paste(logo, (42, 18))
    bx0 = 30 + logo.width + 24 + 36
    sd.rounded_rectangle([bx0, 28, W - 36, STRIP - 28], radius=57, fill=(255, 190, 40))
    mid = (bx0 + W - 36) // 2
    sd.text((mid, 66), BUTTON, font=font("Poppins-Bold.ttf", 44), fill=(60, 24, 6), anchor="mm")
    sd.text((mid, 112), BUTTON_SUB, font=font("Poppins-Bold.ttf", 26), fill=(110, 50, 15), anchor="mm")

    full = Image.new("RGB", (W, H))
    full.paste(img, (0, 0))
    full.paste(strip, (0, PH))
    return img, strip, full
