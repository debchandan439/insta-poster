"""'Bold' poster: dark textured background, huge grunge headline, yellow sweep at the bottom,
model + hero product, starburst badge, WhatsApp order bar. Layout idea: food-ad posters."""
import math
import random
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from . import config as C, poster
from .adimage import font

W, H, STRIP = 1080, 1350, 190
PH = H - STRIP
YEL, INK = (255, 194, 0), (20, 20, 22)


def _bg(rng):
    base = Image.new("RGB", (W, PH), (26, 26, 28))
    noise = Image.effect_noise((W, PH), 38).convert("RGB")
    img = ImageChops.add(base, noise.point(lambda v: int(v * .16)))
    blot = Image.new("RGBA", (W, PH), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blot)
    for _ in range(14):
        x, y, r = rng.randint(0, W), rng.randint(0, PH), rng.randint(90, 240)
        bd.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, rng.randint(5, 14)))
    img = Image.alpha_composite(img.convert("RGBA"), blot.filter(ImageFilter.GaussianBlur(50)))
    dust = Image.new("RGBA", (W, PH), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dust)
    for _ in range(900):                       # chalk dust on the lower left, like the food-ad look
        x = int(abs(rng.gauss(0, 260)))
        y = int(PH - 330 - abs(rng.gauss(0, 110)))
        r = rng.choice((1, 1, 2, 2, 3))
        dd.ellipse([x - r, y - r, x + r, y + r], fill=(235, 235, 235, rng.randint(40, 160)))
    return Image.alpha_composite(img, dust)


def _grunge_text(img, xy, text, f, fill, shadow, rng, off=9):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.text((xy[0] + off, xy[1] + off), text, font=f, fill=shadow, anchor="mm")
    ld.text(xy, text, font=f, fill=fill, anchor="mm")
    for _ in range(170):                       # worn-print speckles
        x, y = rng.randint(xy[0] - 480, xy[0] + 480), rng.randint(xy[1] - 90, xy[1] + 90)
        r = rng.choice((1, 1, 1, 2))
        ld.ellipse([x - r, y - r, x + r, y + r], fill=(0, 0, 0, 0))
    img.alpha_composite(layer)


def _burst(size, text1, text2, rot=-10):
    s = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    c, n = size / 2, 16
    pts = []
    for i in range(n * 2):
        a = math.pi * i / n
        r = c - 4 if i % 2 == 0 else c - 24
        pts.append((c + r * math.cos(a), c + r * math.sin(a)))
    d.polygon(pts, fill=YEL, outline=INK)
    d.ellipse([c - c * .72, c - c * .72, c + c * .72, c + c * .72], outline=INK, width=3)
    f = font("Poppins-Bold.ttf", 36)
    d.text((c, c - 20), text1, font=f, fill=INK, anchor="mm")
    d.text((c, c + 20), text2, font=f, fill=INK, anchor="mm")
    return s.rotate(rot, resample=Image.BICUBIC)


def build(path, headline, subline="", product="", price="", rng=None):
    rng = random.Random()
    prod, _ = poster._product(Image.open(path))
    is_card = prod.getchannel("A").getextrema()[0] == 255
    img = _bg(rng)
    d = ImageDraw.Draw(img)

    # top tag + giant product name
    d.text((W // 2, 62), C.BOLD_TAG, font=font("Poppins-Bold.ttf", 34), fill=(255, 255, 255), anchor="mm")
    yf = poster.fit_font(d, C.BOLD_TOP, W - 200, 118)
    _grunge_text(img, (W // 2, 168), C.BOLD_TOP, yf, YEL, (110, 110, 110), rng, 6)
    name = (product or "BHAKTIBOX").upper()
    words = name.split()
    lines = [name] if len(words) < 3 else [" ".join(words[:len(words) // 2 + len(words) % 2]), " ".join(words[len(words) // 2 + len(words) % 2:])]
    wf = min((poster.fit_font(d, ln, W - 110, 190) for ln in lines), key=lambda f: f.size)
    y = 300
    for ln in lines:
        _grunge_text(img, (W // 2, y), ln, wf, (255, 255, 255), (120, 120, 120), rng, 10)
        y += int(wf.size * 1.02)
    # Excel line
    tf = font("Poppins-Medium.ttf", 34)
    d = ImageDraw.Draw(img)
    ly = y - int(wf.size * .35) + 36
    for ln in poster._wrap(d, headline or C.OFFER_FALLBACK, tf, W - 200)[:2]:
        d.text((W // 2, ly), ln, font=tf, fill=(235, 235, 235), anchor="mm")
        ly += 44

    # yellow sweep at the bottom (continues into the strip)
    sweep = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sweep).ellipse([-420, PH - 380, W + 420, PH + 700], fill=YEL)
    img = Image.alpha_composite(img, sweep)

    # model on the left, hero product on the right
    models = sorted((C.ASSETS / "models").glob("*.png")) if (C.ASSETS / "models").exists() else []
    top_zone = ly + 45
    pcx = 745 if models else W // 2
    if models:
        m = Image.open(rng.choice(models)).convert("RGBA")
        mh = PH - top_zone - 20
        m = m.resize((int(m.width * mh / m.height), mh), Image.LANCZOS)
        img.alpha_composite(m, (-40, PH - mh))
    area_w = 650 if models else 760
    area_h = (PH - 190) - top_zone
    r = min(area_w / prod.width, area_h / prod.height)
    p = prod.resize((max(1, int(prod.width * r)), max(1, int(prod.height * r))), Image.LANCZOS)
    if is_card:
        p = poster._rounded(p)
    px, py = pcx - p.width // 2, PH - 235 - p.height
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([px + p.width * .05, py + p.height - 26, px + p.width * .95, py + p.height + 34], fill=(60, 40, 0, 170))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(16)))
    img.alpha_composite(p, (px, py))
    b = _burst(170, "HAND", "MADE")
    img.alpha_composite(b, (W - 180, max(top_zone - 10, py - 190)))

    # trust line on the yellow
    img = img.convert("RGB")
    d = ImageDraw.Draw(img)
    d.rectangle([0, PH - 74, W, PH], fill=YEL)
    items = C.TRUST[:3]
    txt = "  •  ".join(items)
    tfnt = poster.fit_font(d, txt, W - 70, 27)
    d.text((W // 2, PH - 38), txt, font=tfnt, fill=INK, anchor="mm")

    # strip: logo + WhatsApp order pill
    strip = Image.new("RGB", (W, STRIP), YEL)
    sd = ImageDraw.Draw(strip)
    lg = Image.open(C.ASSETS / "logo_small.png").convert("RGB")
    lr = (STRIP - 40) / lg.height
    lg = lg.resize((int(lg.width * lr), int(lg.height * lr)), Image.LANCZOS)
    sd.rounded_rectangle([26, 12, 26 + lg.width + 20, STRIP - 12], radius=16, fill=(253, 252, 248))
    strip.paste(lg, (36, 20))
    x0 = 26 + lg.width + 20 + 30
    sd.rounded_rectangle([x0, 26, W - 30, STRIP - 26], radius=56, outline=INK, width=5)
    mid = (x0 + W - 30) // 2
    sd.text((mid, 66), "ORDER NOW ON WHATSAPP", font=poster.fit_font(sd, "ORDER NOW ON WHATSAPP", W - 30 - x0 - 50, 34), fill=INK, anchor="mm")
    sd.text((mid, 118), C.WHATSAPP, font=poster.fit_font(sd, C.WHATSAPP, W - 30 - x0 - 60, 58), fill=INK, anchor="mm")

    full = Image.new("RGB", (W, H))
    full.paste(img, (0, 0))
    full.paste(strip, (0, PH))
    return img, strip, full
