"""'Festival offer' poster: deep red + gold, big OFFER ribbon, hero product on a gold podium,
trust strip, and a footer with the WhatsApp number. Layout idea: store offer posters."""
import math
import random
from PIL import Image, ImageDraw, ImageFilter
from . import config as C, poster
from .adimage import font

W, H, STRIP = 1080, 1350, 190
PH = H - STRIP
GOLD, GOLD2, CREAM = (255, 205, 80), (255, 236, 170), (255, 244, 224)
MAROON, DEEP = (150, 14, 36), (70, 6, 22)


def _bg():
    img = Image.new("RGB", (W, PH))
    d = ImageDraw.Draw(img)
    for y in range(PH):
        t = y / PH
        d.line([(0, y), (W, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip((172, 22, 44), DEEP)))
    img = img.convert("RGBA")
    glow = Image.new("RGBA", (W, PH), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W * .1, 430, W * .9, 1000], fill=(255, 190, 70, 150))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(110)))
    rng = random.Random(7)                      # soft golden dots, like festival lights
    dots = Image.new("RGBA", (W, PH), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dots)
    for _ in range(70):
        x, y, r = rng.randint(0, W), rng.randint(0, PH), rng.randint(3, 9)
        dd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 215, 120, rng.randint(70, 170)))
    return Image.alpha_composite(img, dots.filter(ImageFilter.GaussianBlur(1.5)))


def _ribbon(img, y, h, text_small, text_big):
    d = ImageDraw.Draw(img)
    x0, x1, n = 70, W - 70, 46
    d.polygon([(x0, y + 10), (x0 + n, y), (x1 - n, y), (x1, y + 10), (x1 - 14, y + h / 2), (x1, y + h - 10),
               (x1 - n, y + h), (x0 + n, y + h), (x0, y + h - 10), (x0 + 14, y + h / 2)], fill=GOLD)
    m = 9
    d.polygon([(x0 + m, y + 10 + m), (x0 + n, y + m), (x1 - n, y + m), (x1 - m, y + 10 + m), (x1 - 22, y + h / 2),
               (x1 - m, y + h - 10 - m), (x1 - n, y + h - m), (x0 + n, y + h - m), (x0 + m, y + h - 10 - m),
               (x0 + 22, y + h / 2)], fill=(190, 20, 40))
    d.text((W // 2, y + 40), text_small, font=font("Poppins-Bold.ttf", 34), fill=GOLD2, anchor="mm")
    f = poster.fit_font(d, text_big, W - 340, 128)
    d.text((W // 2 + 4, y + h - 62 + 5), text_big, font=f, fill=(90, 8, 20), anchor="mm")
    d.text((W // 2, y + h - 62), text_big, font=f, fill=(255, 255, 255), anchor="mm")


def build(path, headline, subline="", product="", price="", rng=None):
    prod, _ = poster._product(Image.open(path))
    is_card = prod.getchannel("A").getextrema()[0] == 255
    img = _bg()
    d = ImageDraw.Draw(img)
    models = sorted((C.ASSETS / "models").glob("*.png")) if (C.ASSETS / "models").exists() else []
    cx, pw = W // 2, 400                       # product centre and half-width of the podium
    if models:                                  # model on the left, product on the right
        m = Image.open(random.choice(models)).convert("RGBA")
        mh = PH - 430
        m = m.resize((int(m.width * mh / m.height), mh), Image.LANCZOS)
        img.alpha_composite(m, (-30, 430))
        cx, pw = 790, 250

    # brand chip
    logo = Image.open(C.ASSETS / "logo_small.png").convert("RGB")
    lr = 74 / logo.height
    logo = logo.resize((int(logo.width * lr), 74), Image.LANCZOS)
    d.rounded_rectangle([(W - logo.width) // 2 - 22, 26, (W + logo.width) // 2 + 22, 116], radius=22, fill=(253, 252, 248))
    img.paste(logo, ((W - logo.width) // 2, 34))

    _ribbon(img, 138, 190, C.OFFER_SMALL, C.OFFER_BIG)

    # Excel line on a cream banner
    d = ImageDraw.Draw(img)
    lines = poster._wrap(d, headline or C.OFFER_FALLBACK, font("Poppins-Bold.ttf", 40), W - 220)[:2]
    bh = 40 + 52 * len(lines)
    by = 348
    d.rounded_rectangle([90, by, W - 90, by + bh], radius=26, fill=CREAM, outline=GOLD, width=5)
    for i, ln in enumerate(lines):
        d.text((W // 2, by + 20 + 26 + i * 52), ln, font=font("Poppins-Bold.ttf", 40), fill=(120, 14, 30), anchor="mm")

    # podium + hero
    area_top, area_bot = by + bh + 25, 930
    area_h = area_bot - area_top
    r = min((2 * pw - 40) / prod.width, area_h / prod.height)
    p = prod.resize((max(1, int(prod.width * r)), max(1, int(prod.height * r))), Image.LANCZOS)
    if is_card:
        p = poster._rounded(p)
    base = area_bot + 8
    pod = Image.new("RGBA", img.size, (0, 0, 0, 0))
    pd = ImageDraw.Draw(pod)
    pd.ellipse([cx - pw, base - 40, cx + pw, base + 70], fill=(120, 70, 10, 255))
    pd.ellipse([cx - pw, base - 60, cx + pw, base + 40], fill=GOLD)
    pd.ellipse([cx - pw + 60, base - 55, cx + pw - 60, base + 22], fill=(255, 226, 140))
    img = Image.alpha_composite(img, pod)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([cx - p.width * .4, base - 34, cx + p.width * .4, base + 6], fill=(70, 30, 0, 170))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(10)))
    img.paste(p, (cx - p.width // 2, base - 20 - p.height), p)

    # product name pill
    d = ImageDraw.Draw(img)
    name = (product or "HANDMADE BY BHAKTIBOX").upper()
    nf = poster.fit_font(d, name, 2 * pw - 90, 40)
    nw = int(d.textlength(name, font=nf)) + 90
    d.rounded_rectangle([cx - nw // 2, base + 52, cx + nw // 2, base + 118], radius=33, fill=(255, 255, 255), outline=GOLD, width=4)
    d.text((cx, base + 85), name, font=nf, fill=(120, 14, 30), anchor="mm")

    # trust strip
    img = img.convert("RGB")
    d = ImageDraw.Draw(img)
    ty = PH - 76
    d.rounded_rectangle([40, ty, W - 40, ty + 62], radius=31, fill=(40, 4, 14), outline=GOLD, width=3)
    items = C.TRUST[:3]
    tf = min((poster.fit_font(d, t, (W - 80) / 3 - 50, 23) for t in items), key=lambda f: f.size)
    slot = (W - 80) / 3
    for i, t in enumerate(items):
        ix = int(40 + slot * i + 30)
        d.ellipse([ix - 12, ty + 31 - 12, ix + 12, ty + 31 + 12], fill=GOLD)
        d.line([(ix - 6, ty + 31), (ix - 1, ty + 37), (ix + 7, ty + 25)], fill=(90, 8, 20), width=4, joint="curve")
        d.text((ix + 20, ty + 31), t, font=tf, fill=CREAM, anchor="lm")

    # footer: logo + WhatsApp number
    strip = Image.new("RGB", (W, STRIP), (253, 250, 242))
    sd = ImageDraw.Draw(strip)
    sd.rectangle([0, 0, W, 8], fill=GOLD)
    lg = Image.open(C.ASSETS / "logo_small.png").convert("RGB")
    lr = (STRIP - 50) / lg.height
    lg = lg.resize((int(lg.width * lr), int(lg.height * lr)), Image.LANCZOS)
    strip.paste(lg, (36, 25))
    x0 = 36 + lg.width + 30
    sd.rounded_rectangle([x0, 30, W - 36, STRIP - 24], radius=44, fill=(30, 150, 70))
    mid = (x0 + W - 36) // 2
    sd.text((mid, 68), C.WHATSAPP_LABEL, font=font("Poppins-Bold.ttf", 28), fill=(220, 255, 230), anchor="mm")
    nf2 = poster.fit_font(sd, C.WHATSAPP, W - 36 - x0 - 40, 62)
    sd.text((mid, 123), C.WHATSAPP, font=nf2, fill=(255, 255, 255), anchor="mm")

    full = Image.new("RGB", (W, H))
    full.paste(img, (0, 0))
    full.paste(strip, (0, PH))
    return img, strip, full
