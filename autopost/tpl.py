"""Seven original layouts (wave, delivery, circle, split, slant, yellow, pastel) for 7 different looking posts.
They use only true promises (COD, 3-day return for broken/wrong item, delivery all over India). No discounts."""
import math
import random
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from . import config as C, poster
from .adimage import font

W, H, STRIP = 1080, 1350, 190
PH = H - STRIP
INK, WHITE = (24, 20, 20), (255, 255, 255)


# ---------------------------------------------------------------- helpers
def _grad(size, c1, c2, angle=0):
    g = Image.linear_gradient("L").resize((max(size), max(size)))
    if angle:
        g = g.rotate(angle, expand=False)
    g = g.resize(size)
    return Image.composite(Image.new("RGB", size, c2), Image.new("RGB", size, c1), g)


def _shapes(fn):
    """draw shapes at 2x, return smooth RGBA layer"""
    big = Image.new("RGBA", (W * 2, PH * 2), (0, 0, 0, 0))
    fn(ImageDraw.Draw(big), 2)
    return big.resize((W, PH), Image.LANCZOS)


def _blob(cx, cy, rx, ry, seed=1, wob=.09, n=140):
    rnd = random.Random(seed)
    a1, a2, a3 = (rnd.uniform(0, 6.28) for _ in range(3))
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        k = 1 + wob * (math.sin(2 * t + a1) + .6 * math.sin(3 * t + a2) + .4 * math.sin(5 * t + a3))
        pts.append((cx + rx * k * math.cos(t), cy + ry * k * math.sin(t)))
    return pts


def _scale(pts, s):
    return [(x * s, y * s) for x, y in pts]


class Ctx:
    def __init__(self, path, headline, product):
        self.prod, _ = poster._product(Image.open(path))
        self.card = self.prod.getchannel("A").getextrema()[0] == 255
        self.name = (product or "BHAKTIBOX").upper()
        self.head = headline or C.OFFER_FALLBACK
        mdir = C.ASSETS / "models"
        ms = sorted(mdir.glob("*.png")) if mdir.exists() else []
        self.model = Image.open(random.choice(ms)).convert("RGBA") if ms else None
        self.logo = Image.open(C.ASSETS / "logo_small.png").convert("RGB")
        self.trust = C.TRUST[:3]

    def lines(self, n=2):
        w = self.name.split()
        if len(w) < 3 or n == 1:
            return [self.name]
        k = len(w) // 2 + len(w) % 2
        return [" ".join(w[:k]), " ".join(w[k:])]


def put_product(img, c, cx, bottom, mw, mh, shadow=True):
    r = min(mw / c.prod.width, mh / c.prod.height)
    p = c.prod.resize((max(1, int(c.prod.width * r)), max(1, int(c.prod.height * r))), Image.LANCZOS)
    if c.card:
        p = poster._rounded(p)
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([cx - p.width * .42, bottom - 22, cx + p.width * .42, bottom + 26], fill=(0, 0, 0, 120))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    img.alpha_composite(p, (int(cx - p.width / 2), int(bottom - p.height)))
    return (int(cx - p.width / 2), int(bottom - p.height), p.width, p.height)


def put_model(img, c, right, bottom, h, dim=0):
    if not c.model:
        return None
    m = c.model.resize((int(c.model.width * h / c.model.height), h), Image.LANCZOS)
    if dim:
        m = Image.blend(m, Image.new("RGBA", m.size, (0, 0, 0, 255)), dim)
        m.putalpha(c.model.resize(m.size).getchannel("A"))
    img.alpha_composite(m, (int(right - m.width), int(bottom - h)))
    return m.width


def text_fit(d, xy, s, maxw, maxsize, fill, anchor="la", bold=True):
    f = poster.fit_font(d, s, maxw, maxsize)
    d.text(xy, s, font=f, fill=fill, anchor=anchor)
    return f


def para(d, xy, s, f, fill, maxw, anchor="la", gap=1.28, maxlines=3):
    x, y = xy
    for ln in poster._wrap(d, s, f, maxw)[:maxlines]:
        d.text((x, y), ln, font=f, fill=fill, anchor=anchor)
        y += int(f.size * gap)
    return y


def trust_lines(d, x, y, f, fill, dot, anchor="la", maxw=520):
    for t in (s for s in ("COD: Cash on Delivery" if False else None, ) if s) or []:
        pass
    for t in C.TRUST[:3]:
        d.ellipse([x, y + f.size * .35, x + 12, y + f.size * .35 + 12], fill=dot) if anchor == "la" else None
        d.text((x + (24 if anchor == "la" else 0), y), t, font=f, fill=fill, anchor=anchor)
        y += int(f.size * 1.6)
    return y


def strip(bg, pill_fill, pill_text, label, outline=None, pill_w=None):
    st = Image.new("RGB", (W, STRIP), bg)
    sd = ImageDraw.Draw(st)
    lg = Image.open(C.ASSETS / "logo_small.png").convert("RGB")
    lr = (STRIP - 44) / lg.height
    lg = lg.resize((int(lg.width * lr), int(lg.height * lr)), Image.LANCZOS)
    sd.rounded_rectangle([26, 14, 26 + lg.width + 24, STRIP - 14], radius=16, fill=(253, 252, 248))
    st.paste(lg, (38, 22))
    x0 = 26 + lg.width + 24 + 28
    sd.rounded_rectangle([x0, 28, W - 28, STRIP - 28], radius=50, fill=None if outline else pill_fill, outline=outline, width=5)
    mid = (x0 + W - 28) // 2
    sd.text((mid, 70), label, font=poster.fit_font(sd, label, W - 28 - x0 - 50, 30), fill=pill_text, anchor="mm")
    sd.text((mid, 120), C.WHATSAPP, font=poster.fit_font(sd, C.WHATSAPP, W - 28 - x0 - 60, 56), fill=pill_text, anchor="mm")
    return st


def finish(img, st):
    img = img.convert("RGB")
    full = Image.new("RGB", (W, H))
    full.paste(img, (0, 0))
    full.paste(st, (0, PH))
    return img, st, full


def logo_chip(img, c, x, y, h=70, pad=14, radius=16):
    lg = c.logo.resize((int(c.logo.width * h / c.logo.height), h), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x, y, x + lg.width + 2 * pad, y + h + 2 * pad], radius=radius, fill=(253, 252, 248))
    img.paste(lg, (x + pad, y + pad))


# ---------------------------------------------------------------- 1. wave (red + white blobs)
def wave(path, headline, subline="", product=""):
    c = Ctx(path, headline, product)
    img = _grad((W, PH), (205, 30, 38), (130, 10, 26), 30).convert("RGBA")
    wa, wb = _blob(800, 230, 560, 300, 3, .07), _blob(370, 650, 390, 270, 5, .1)
    wr = _blob(370, 650, 420, 300, 5, .1)
    img.alpha_composite(_shapes(lambda d, s: (d.polygon(_scale(wa, s), fill=WHITE), d.polygon(_scale(wb, s), fill=WHITE),
                                              d.line(_scale(wr + wr[:1], s), fill=WHITE, width=7 * s, joint="curve"))))
    put_model(img, c, W + 10, PH, 520)
    put_product(img, c, 370, 790, 560, 330)
    d = ImageDraw.Draw(img)
    logo_chip(img, c, 40, 36, 52, 10)
    y = 60
    for ln in c.lines():
        f = poster.fit_font(d, ln, 560, 108)
        d.text((W - 40, y), ln, font=f, fill=INK, anchor="ra")
        y += int(f.size * 1.02)
    text_fit(d, (W - 40, y + 4), C.CLEAN_SUB, 520, 40, (190, 130, 10), "ra")
    para(d, (W - 40, y + 72), c.head, font("Poppins-Bold.ttf", 32), INK, 470, "ra")
    d.ellipse([890 - 98, 470 - 98, 890 + 98, 470 + 98], fill=(20, 16, 16), outline=WHITE, width=5)
    d.text((890, 450), "CASH ON", font=font("Poppins-Bold.ttf", 34), fill=WHITE, anchor="mm")
    d.text((890, 492), "DELIVERY", font=font("Poppins-Bold.ttf", 34), fill=(255, 205, 60), anchor="mm")
    trust_lines(d, 44, 1030, font("Poppins-Bold.ttf", 26), WHITE, (255, 205, 60))
    return finish(img, strip((110, 8, 22), (255, 255, 255), INK, "ORDER ON WHATSAPP"))


# ---------------------------------------------------------------- 2. delivery (red gradient, product on white base)
def delivery(path, headline, subline="", product=""):
    c = Ctx(path, headline, product)
    img = _grad((W, PH), (212, 0, 6), (110, 0, 14)).convert("RGBA")
    img.alpha_composite(_shapes(lambda d, s: d.polygon(_scale([(0, 920), (300, 740), (780, 740), (1080, 920), (1080, PH), (0, PH)], s), fill=(240, 240, 242))))
    d = ImageDraw.Draw(img)
    for x0, dirn in ((60, 1), (W - 60, -1)):                # arrow rows like the sample's header
        for k in range(5):
            x = x0 + dirn * k * 34
            d.polygon([(x, 38), (x + dirn * 14, 52), (x, 66), (x + dirn * 6, 52)], fill=(255, 230, 0))
    d.text((W // 2, 52), "DELIVERY ALL OVER INDIA", font=poster.fit_font(d, "DELIVERY ALL OVER INDIA", 560, 32), fill=WHITE, anchor="mm")
    f = text_fit(d, (W // 2, 190), c.name, W - 120, 160, (255, 232, 0), "mm")
    para(d, (W // 2, 320), c.head, font("Poppins-Medium.ttf", 42), WHITE, 880, "ma")
    d.text((70, 470), "CASH ON", font=font("Poppins-Medium.ttf", 36), fill=WHITE, anchor="lm")
    d.text((70, 530), "DELIVERY", font=font("Poppins-Bold.ttf", 66), fill=(255, 232, 0), anchor="lm")
    pcx = 370 if c.model else 540
    put_product(img, c, pcx, 940, 760 if not c.model else 620, 420)
    put_model(img, c, W + 20, PH, 560)
    d = ImageDraw.Draw(img)
    trust_lines(d, 50, 1020, font("Poppins-Bold.ttf", 27), (170, 10, 20), (200, 20, 30))
    return finish(img, strip((90, 0, 12), (255, 232, 0), INK, "ORDER NOW ON WHATSAPP"))


# ---------------------------------------------------------------- 3. circle (white + brown/orange)
def circle(path, headline, subline="", product=""):
    c = Ctx(path, headline, product)
    BR = (176, 84, 24)
    img = Image.new("RGBA", (W, PH), (253, 250, 246, 255))
    img.alpha_composite(_shapes(lambda d, s: (
        d.ellipse([-300 * s, (PH - 250) * s, (W + 300) * s, (PH + 700) * s], fill=BR),
        d.ellipse([20 * s, 20 * s, 220 * s, 220 * s], fill=(252, 206, 166)),
        d.ellipse([(640 - 320) * s, (560 - 320) * s, (640 + 320) * s, (560 + 320) * s], outline=BR, width=6 * s))))
    d = ImageDraw.Draw(img)
    img.paste(c.logo.resize((150, int(c.logo.height * 150 / c.logo.width))), (45, 95 - int(c.logo.height * 150 / c.logo.width) // 2 + 30))
    y = 40
    for ln in c.lines():
        f = poster.fit_font(d, ln, 700, 110)
        d.text((260, y), ln, font=f, fill=BR, anchor="la")
        y += int(f.size * 1.02)
    d.text((262, y + 2), C.CLEAN_SUB, font=poster.fit_font(d, C.CLEAN_SUB, 640, 38), fill=INK, anchor="la")
    para(d, (790, 420), c.head, font("Poppins-Bold.ttf", 34), BR, 400, "ma", maxlines=3)
    # order-now burst (dots around a brown disc)
    for k in range(18):
        a = 2 * math.pi * k / 18
        d.ellipse([110 + 90 * math.cos(a) - 8, 880 + 90 * math.sin(a) - 8, 110 + 90 * math.cos(a) + 8, 880 + 90 * math.sin(a) + 8], fill=BR)
    d.ellipse([50, 820, 170, 940], fill=BR)
    d.text((110, 864), "ORDER", font=font("Poppins-Bold.ttf", 26), fill=WHITE, anchor="mm")
    d.text((110, 898), "NOW", font=font("Poppins-Bold.ttf", 34), fill=WHITE, anchor="mm")
    put_model(img, c, W + 30, PH, 470)
    put_product(img, c, 440 if c.model else 600, 800, 620 if c.model else 720, 380)
    d = ImageDraw.Draw(img)
    trust_lines(d, 240, 1010, font("Poppins-Bold.ttf", 26), WHITE, (255, 226, 170))
    return finish(img, strip((120, 52, 12), WHITE, BR, "ORDER ON WHATSAPP"))


# ---------------------------------------------------------------- 4. split (dark | orange)
def split(path, headline, subline="", product=""):
    c = Ctx(path, headline, product)
    img = _grad((W, PH), (230, 100, 20), (180, 60, 8), 20).convert("RGBA")
    img.paste(_grad((420, PH), (58, 40, 30), (24, 16, 12)), (0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([410, 0, 426, PH], fill=(236, 232, 226))
    for i in range(4):
        d.ellipse([40, 40 + i * 44, 62, 62 + i * 44], fill=WHITE)
    logo_chip(img, c, 690, 36, 40, 8, 12)
    d.text((W - 44, 160), "HAND MADE COLLECTION", font=font("Poppins-Bold.ttf", 32), fill=WHITE, anchor="ra")
    y = 190
    for ln in c.lines():
        f = poster.fit_font(d, ln, 585, 130)
        d.text((W - 44, y), ln, font=f, fill=(255, 168, 70), anchor="ra")
        y += int(f.size * 1.0)
    y = para(d, (W - 44, y + 20), c.head, font("Poppins-Medium.ttf", 30), WHITE, 520, "ra", maxlines=3)
    d.text((W - 44, y + 24), "COD  •  3-DAY RETURN*  •  ALL INDIA", font=poster.fit_font(d, "COD  •  3-DAY RETURN*  •  ALL INDIA", 560, 24), fill=(255, 226, 190), anchor="ra")
    d.rounded_rectangle([W - 44 - 300, y + 70, W - 44, y + 134], radius=32, fill=(255, 168, 70))
    d.text((W - 44 - 150, y + 102), "ORDER NOW", font=font("Poppins-Bold.ttf", 34), fill=WHITE, anchor="mm")
    put_model(img, c, W + 10, PH, 560)
    put_product(img, c, 360 if c.model else 480, 1060, 650 if c.model else 820, 500)
    d = ImageDraw.Draw(img)
    d.text((44, 1130), "*Return: broken / wrong item only", font=font("Poppins-Medium.ttf", 20), fill=(230, 220, 210), anchor="lm")
    return finish(img, strip((24, 16, 12), (255, 168, 70), WHITE, "WHATSAPP ORDER", outline=(255, 168, 70)))


# ---------------------------------------------------------------- 5. slant (black + red diagonal)
def slant(path, headline, subline="", product=""):
    c = Ctx(path, headline, product)
    img = _grad((W, PH), (80, 12, 16), (205, 56, 60), 40).convert("RGBA")
    img.alpha_composite(_shapes(lambda d, s: (
        d.polygon(_scale([(500, 0), (W, 0), (W, PH), (860, PH)], s), fill=(236, 226, 212)),
        d.polygon(_scale([(0, 0), (560, 0), (440, 300), (0, 300)], s), fill=(12, 12, 14)),
        d.polygon(_scale([(0, 300), (650, 300), (880, PH), (0, PH)], s), fill=(166, 30, 40, 235)))))
    d = ImageDraw.Draw(img)
    logo_chip(img, c, 50, 110, 70, 14)
    d.text((60, 340), C.CLEAN_SUB, font=poster.fit_font(d, C.CLEAN_SUB, 520, 40), fill=WHITE, anchor="la")
    y = 400
    for ln in c.lines():
        f = poster.fit_font(d, ln, 560, 120)
        d.text((60, y), ln, font=f, fill=WHITE, anchor="la")
        y += int(f.size * 1.05)
    d.line([(60, y + 14), (260, y + 14)], fill=WHITE, width=5)
    para(d, (60, y + 40), c.head, font("Poppins-Medium.ttf", 28), WHITE, 460, "la")
    d.rectangle([60, 860, 430, 930], fill=(12, 12, 14))
    d.text((200, 895), "Order Now", font=font("Poppins-Bold.ttf", 34), fill=WHITE, anchor="mm")
    d.polygon([(350, 878), (350, 912), (382, 895)], fill=WHITE)
    trust_lines(d, 60, 975, font("Poppins-Bold.ttf", 22), WHITE, (255, 206, 120))
    put_model(img, c, W + 20, PH, 600)
    put_product(img, c, 770 if c.model else 600, 1130 if not c.model else 1090, 430, 300)
    return finish(img, strip((12, 12, 14), (166, 30, 40), WHITE, "ORDER ON WHATSAPP"))


# ---------------------------------------------------------------- 6. yellow (dark top, yellow wave, grey base, circle window)
def yellow(path, headline, subline="", product=""):
    c = Ctx(path, headline, product)
    img = Image.new("RGBA", (W, PH), (232, 232, 232, 255))
    top = _grad((W, 860), (52, 46, 40), (22, 20, 18)).convert("RGBA")
    if c.model:
        put_model(top, c, 560, 860, 840, dim=.6)
    img.alpha_composite(top, (0, 0))

    def wavef(d, s):
        pts = [(x, 770 + 70 * math.sin(x / 170 + 1)) for x in range(0, W + 20, 20)]
        d.polygon(_scale(pts + [(W, 1000), (0, 1000)], s), fill=(250, 190, 28))
        d.polygon(_scale([(x, y + 90) for x, y in pts] + [(W, PH), (0, PH)], s), fill=(232, 232, 232))
        d.ellipse([60 * s, 520 * s, 640 * s, 1100 * s], fill=WHITE)
        d.ellipse([84 * s, 544 * s, 616 * s, 1076 * s], fill=(236, 241, 246))
    img.alpha_composite(_shapes(wavef))
    put_product(img, c, 350, 900, 460, 300)
    d = ImageDraw.Draw(img)
    logo_chip(img, c, 44, 36, 56, 10)
    ls = c.lines()
    y = 90
    for i, ln in enumerate(ls):
        f = poster.fit_font(d, ln, 560, 108)
        d.text((W - 44, y), ln, font=f, fill=(255, 255, 255) if i < len(ls) - 1 or len(ls) == 1 else (250, 190, 28), anchor="ra")
        y += int(f.size * 1.02)
    text_fit(d, (W - 44, y + 4), C.CLEAN_SUB, 500, 36, (250, 190, 28), "ra")
    para(d, (W - 44, 1020), c.head, font("Poppins-Medium.ttf", 34), INK, 520, "ra", maxlines=2)
    d.rounded_rectangle([W - 44 - 270, 1100, W - 44, 1156], radius=14, fill=(30, 30, 30))
    d.text((W - 44 - 135, 1128), "ORDER NOW", font=font("Poppins-Bold.ttf", 32), fill=(250, 190, 28), anchor="mm")
    d.text((50, 1130), "COD  •  ALL INDIA DELIVERY", font=font("Poppins-Bold.ttf", 26), fill=INK, anchor="lm")
    return finish(img, strip((30, 30, 30), (250, 190, 28), INK, "ORDER ON WHATSAPP"))


# ---------------------------------------------------------------- 7. pastel (memphis blobs)
def pastel(path, headline, subline="", product=""):
    c = Ctx(path, headline, product)
    NAVY, CORAL, YEL = (54, 70, 124), (244, 104, 100), (255, 214, 64)
    img = Image.new("RGBA", (W, PH), (246, 252, 252, 255))
    win = _blob(400, 400, 340, 290, 7, .1)

    def sh(d, s):
        d.ellipse([560 * s, -330 * s, 1300 * s, 400 * s], fill=NAVY)
        d.ellipse([-380 * s, 880 * s, 560 * s, 1500 * s], fill=CORAL)
        d.polygon(_scale(win, s), fill=(176, 182, 198))
        for (x, y, col) in ((120, 130, CORAL), (700, 560, CORAL), (560, 980, NAVY), (900, 660, NAVY)):
            d.polygon([(x * s, (y + 38) * s), ((x + 44) * s, (y + 38) * s), ((x + 22) * s, y * s)], outline=col, width=5 * s)
        for (x, y) in ((820, 340), (100, 960), (700, 720)):
            d.line([(x * s + k * 28 * s, (y + (22 if k % 2 else 0)) * s) for k in range(5)], fill=YEL, width=7 * s, joint="curve")
    img.alpha_composite(_shapes(sh))
    mask = Image.new("L", (W * 2, PH * 2), 0)
    ImageDraw.Draw(mask).polygon(_scale(win, 2), fill=255)
    mask = mask.resize((W, PH), Image.LANCZOS)
    inner = Image.new("RGBA", (W, PH), (0, 0, 0, 0))
    if c.model:
        put_model(inner, c, 640, 700, 560)
    else:
        put_product(inner, c, 400, 600, 520, 380)
    img.paste(inner, (0, 0), ImageChops_mul(inner.getchannel("A"), mask))
    d = ImageDraw.Draw(img)
    logo_chip(img, c, 700, 510, 78, 12)
    d.rectangle([640, 690, W - 50, 750], fill=NAVY)
    d.text((W - 50 - (W - 50 - 640) // 2, 720), "DELIVERY ALL OVER INDIA", font=poster.fit_font(d, "DELIVERY ALL OVER INDIA", W - 50 - 640 - 24, 28), fill=WHITE, anchor="mm")
    f = poster.fit_font(d, "ORDER NOW!", 460, 90)
    d.text((W - 46, 800 + 5), "ORDER NOW!", font=f, fill=(190, 205, 210), anchor="ra")
    d.text((W - 50, 800), "ORDER NOW!", font=f, fill=NAVY, anchor="ra")
    para(d, (W - 50, 905), c.head, font("Poppins-Medium.ttf", 28), (70, 74, 86), 430, "ra", maxlines=3)
    if c.model:
        put_product(img, c, 330, 1100, 520, 340)
    d = ImageDraw.Draw(img)
    d.text((W - 50, 1090), "COD  •  3-DAY RETURN*  •  ALL INDIA", font=poster.fit_font(d, "COD  •  3-DAY RETURN*  •  ALL INDIA", 480, 22), fill=NAVY, anchor="ra")
    d.text((W - 50, 1122), "*only if broken / wrong item", font=font("Poppins-Medium.ttf", 20), fill=(110, 116, 140), anchor="ra")
    return finish(img, strip(NAVY, WHITE, NAVY, "ORDER ON WHATSAPP"))


def ImageChops_mul(a, b):
    from PIL import ImageChops
    return ImageChops.multiply(a, b)


BUILDERS = {"wave": wave, "delivery": delivery, "circle": circle, "split": split,
            "slant": slant, "yellow": yellow, "pastel": pastel}
