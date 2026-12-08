"""'Clean' poster: dark top with the product, brown title band, orange info block, WhatsApp bar.
Layout idea: restaurant flyers. No offer or discount is printed, only true shop promises."""
import random
from PIL import Image, ImageDraw, ImageFilter
from . import config as C, poster
from .adimage import font

W, H, STRIP = 1080, 1350, 170
PH = H - STRIP
ORANGE, BROWN, DARK, WHITE = (240, 142, 48), (47, 31, 28), (16, 11, 10), (255, 255, 255)
BAND_Y, BLOCK_Y = 650, 800


def _top(rng):
    img = Image.new("RGB", (W, BAND_Y), DARK)
    d = ImageDraw.Draw(img)
    for y in range(BAND_Y):
        t = y / BAND_Y
        d.line([(0, y), (W, y)], fill=(int(16 + 30 * t), int(11 + 16 * t), int(10 + 12 * t)))
    img = img.convert("RGBA")
    bokeh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(bokeh)
    for _ in range(9):                         # warm blurred lights in the background
        x, y, r = rng.randint(380, W), rng.randint(0, 420), rng.randint(40, 95)
        bd.ellipse([x - r, y - r, x + r, y + r], fill=(255, rng.randint(120, 190), rng.randint(70, 120), rng.randint(55, 120)))
    return Image.alpha_composite(img, bokeh.filter(ImageFilter.GaussianBlur(26)))


def build(path, headline, subline="", product="", price="", rng=None):
    rng = random.Random()
    prod, _ = poster._product(Image.open(path))
    is_card = prod.getchannel("A").getextrema()[0] == 255
    img = Image.new("RGB", (W, PH), BROWN)
    top = _top(rng)

    models = sorted((C.ASSETS / "models").glob("*.png")) if (C.ASSETS / "models").exists() else []
    wm = bool(models)                          # model on the right, product on the left
    # hero product, bottom-left of the dark area, spilling a little onto the brown band
    area_w, area_h = (540 if wm else 620), 470
    r = min(area_w / prod.width, area_h / prod.height)
    p = prod.resize((max(1, int(prod.width * r)), max(1, int(prod.height * r))), Image.LANCZOS)
    if is_card:
        p = poster._rounded(p)
    px, py = 30, BAND_Y - p.height + (22 if wm else 38)
    sh = Image.new("RGBA", top.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([px + p.width * .05, BAND_Y - 20, px + p.width * .95, BAND_Y + 40], fill=(0, 0, 0, 190))
    top = Image.alpha_composite(top, sh.filter(ImageFilter.GaussianBlur(14)))
    top.alpha_composite(p, (px, py))
    img.paste(top.convert("RGB").crop((0, 0, W, BAND_Y)), (0, 0))
    # the part of the product that spills over the band
    spill = Image.new("RGBA", (W, PH), (0, 0, 0, 0))
    if py + p.height > BAND_Y:
        spill.alpha_composite(p, (px, py))
    d = ImageDraw.Draw(img)

    # logo circle (top-left)
    lg = Image.open(C.ASSETS / "logo_small.png").convert("RGB")
    cs = 190
    d.ellipse([48, 40, 48 + cs, 40 + cs], fill=WHITE, outline=(40, 25, 22), width=6)
    lr = (cs - 56) / max(lg.width, lg.height)
    lg = lg.resize((int(lg.width * lr), int(lg.height * lr)), Image.LANCZOS)
    img.paste(lg, (48 + (cs - lg.width) // 2, 40 + (cs - lg.height) // 2))

    # title (top-right): product name white, small orange line, underline
    name = (product or "BHAKTIBOX").upper()
    words = name.split()
    lines = [name] if len(words) < 3 else [" ".join(words[:2]), " ".join(words[2:])]
    tf = min((poster.fit_font(d, ln, 620, 100) for ln in lines), key=lambda f: f.size)
    y = 70
    for ln in lines:
        d.text((W - 48, y), ln, font=tf, fill=WHITE, anchor="ra")
        y += int(tf.size * 1.08)
    d.text((W - 48, y + 4), C.CLEAN_SUB, font=poster.fit_font(d, C.CLEAN_SUB, 560, 42), fill=ORANGE, anchor="ra")
    d.line([(W - 48 - 190, y + 74), (W - 48, y + 74)], fill=WHITE, width=5)
    # the Excel line, right aligned, like the deal list
    lf = font("Poppins-Bold.ttf", 34)
    ly = y + 110
    if wm:                                     # keep the right side free for the model
        ly = 270
    for ln in poster._wrap(d, headline or C.OFFER_FALLBACK, lf, 470 if not wm else 480)[:3]:
        d.text((48 if wm else W - 48, ly), ln, font=lf, fill=WHITE, anchor="la" if wm else "ra")
        ly += 46

    # brown title band
    d.rectangle([0, BAND_Y, W, BLOCK_Y], fill=BROWN)
    img.paste(spill.convert("RGBA").crop((0, BAND_Y - 60, W, BAND_Y + 80)).convert("RGB"), (0, BAND_Y - 60),
              spill.crop((0, BAND_Y - 60, W, BAND_Y + 80)).getchannel("A"))
    d = ImageDraw.Draw(img)
    bx, ba = (48, "lm") if wm else (W - 48, "rm")
    d.text((bx, BAND_Y + 62), "ORDER ON WHATSAPP", font=poster.fit_font(d, "ORDER ON WHATSAPP", 520 if wm else 600, 62), fill=WHITE, anchor=ba)
    d.text((bx, BAND_Y + 124), 'Message "HI" to start', font=font("Poppins-Bold.ttf", 36), fill=ORANGE, anchor=ba)
    if wm:                                     # model: head under the title, body goes behind the orange block
        m = Image.open(rng.choice(models)).convert("RGBA")
        mh = BLOCK_Y - 300
        m = m.resize((int(m.width * mh / m.height), mh), Image.LANCZOS)
        img.paste(m.convert("RGB"), (W - m.width + 20, 300), m.getchannel("A"))

    d = ImageDraw.Draw(img)
    # orange info block: how to order (left) + promises (right)
    d.rectangle([0, BLOCK_Y, W, PH], fill=ORANGE)
    d.text((56, BLOCK_Y + 40), "HOW TO ORDER", font=font("Poppins-Bold.ttf", 44), fill=WHITE, anchor="lm")
    steps = ["1. WhatsApp par HI likhein", "2. Product aur address bhejein", "3. Ghar par delivery"]
    sf = min((poster.fit_font(d, s, 480, 36) for s in steps), key=lambda f: f.size)
    for i, s in enumerate(steps):
        d.text((56, BLOCK_Y + 112 + i * 66), s, font=sf, fill=BROWN, anchor="lm")
    d.line([(600, BLOCK_Y + 36), (600, PH - 36)], fill=WHITE, width=5)
    pf = min((poster.fit_font(d, t.upper(), 400, 34) for t in C.TRUST[:3]), key=lambda f: f.size)
    for i, t in enumerate(C.TRUST[:3]):
        for j, ln in enumerate(poster._wrap(d, t.upper(), pf, 400)[:2]):
            d.text((635, BLOCK_Y + 74 + i * 100 + j * 40), ln, font=pf, fill=BROWN if j else WHITE, anchor="lm")

    # strip: big number
    strip = Image.new("RGB", (W, STRIP), DARK)
    sd = ImageDraw.Draw(strip)
    sd.text((W // 2, 46), "WHATSAPP", font=font("Poppins-Bold.ttf", 32), fill=ORANGE, anchor="mm")
    sd.text((W // 2, 114), C.WHATSAPP, font=poster.fit_font(sd, C.WHATSAPP, W - 120, 78), fill=WHITE, anchor="mm")

    full = Image.new("RGB", (W, H))
    full.paste(img, (0, 0))
    full.paste(strip, (0, PH))
    return img, strip, full
