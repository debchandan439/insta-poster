"""Dark, dramatic 'food-ad' style poster: glowing product, big stacked headline, brush strips, badge, CTA."""
import colorsys
import random
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from . import config as C, poster
from .adimage import font

W, H, STRIP = 1080, 1350, 170
PH = H - STRIP
GOLD, ORANGE = (255, 184, 28), (255, 112, 40)


def _dist(a, b):
    return sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5


def _glow_bg(accent, rng):
    base = Image.new("RGB", (W, PH), (11, 8, 8))
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in accent))
    r, g, b = colorsys.hsv_to_rgb(h, min(1, max(s, .6)), .75)
    tint = Image.new("RGB", (W, PH), (int(r * 255), int(g * 255), int(b * 255)))
    mask = Image.radial_gradient("L").resize((int(W * 1.5), int(PH * 0.95)))
    mask = mask.point(lambda p: int(max(0, 255 - p * 1.45) * 0.62))   # fades to zero before the edge
    full = Image.new("L", (W, PH), 0)
    full.paste(mask, (-(mask.width - W) // 2, int(PH * 0.28)))
    base.paste(tint, (0, 0), full)
    # sparks and soft bokeh
    layer = Image.new("RGBA", (W, PH), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(170):
        x, y = rng.randint(0, W), rng.randint(int(PH * 0.15), PH)
        rr = rng.choice([1, 1, 2, 2, 3, 4])
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=GOLD + (rng.randint(90, 230),))
    layer = layer.filter(ImageFilter.GaussianBlur(0.8))
    bok = Image.new("RGBA", (W, PH), (0, 0, 0, 0))
    d = ImageDraw.Draw(bok)
    for _ in range(14):
        x, y, rr = rng.randint(0, W), rng.randint(300, PH), rng.randint(14, 38)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=GOLD + (rng.randint(25, 60),))
    bok = bok.filter(ImageFilter.GaussianBlur(7))
    base = Image.alpha_composite(base.convert("RGBA"), bok)
    base = Image.alpha_composite(base, layer).convert("RGB")
    vig = Image.radial_gradient("L").resize((int(W * 1.7), int(PH * 1.5))).point(lambda p: int(p * .85))
    shade = Image.new("L", (W, PH), 0)
    shade.paste(vig, (-(vig.width - W) // 2, -(vig.height - PH) // 2))
    base.paste(Image.new("RGB", (W, PH), (0, 0, 0)), (0, 0), shade)
    return base


def _brush(d, x0, y0, x1, y1, fill, rng):
    """A rough brush-stroke band (slanted, ragged ends)."""
    pts_top = [(x0 + rng.randint(-6, 14), y0 + rng.randint(-4, 4)) for _ in range(1)]
    xs = list(range(x0, x1, 40)) + [x1]
    top = [(x + rng.randint(-5, 5), y0 + rng.randint(-5, 5)) for x in xs]
    bot = [(x + rng.randint(-5, 5), y1 + rng.randint(-5, 5)) for x in reversed(xs)]
    top[0] = (x0 + 16, y0 - 4)
    bot[-1] = (x0 - 4, y1 + 4)
    d.polygon(top + bot, fill=fill)
    for _ in range(26):   # dry-brush flecks at the ends
        fx = rng.choice([x0 - rng.randint(0, 24), x1 + rng.randint(0, 24)])
        fy = rng.randint(y0, y1)
        d.rectangle([fx, fy, fx + rng.randint(6, 22), fy + rng.randint(1, 3)], fill=fill)


def _balance(d, text, f, lines, maxw):
    """Same number of lines, but evenly filled (no lonely last word)."""
    n, best = len(lines), lines
    if n < 2:
        return lines
    best_w = max(d.textlength(l, font=f) for l in lines)
    for w in range(int(maxw), int(maxw * 0.5), -20):
        cand = poster._wrap(d, text, f, w)
        if len(cand) == n and max(d.textlength(l, font=f) for l in cand) <= maxw:
            cw = max(d.textlength(l, font=f) for l in cand)
            if cw < best_w:
                best, best_w = cand, cw
    return best


def _shadow_text(d, xy, text, f, fill):
    x, y = xy
    d.text((x + 5, y + 6), text, font=f, fill=(0, 0, 0))
    d.text((x, y), text, font=f, fill=fill)


def build(path, headline, subline="", rng=None):
    """Returns (poster_part, strip_part, full_image) like the other styles."""
    rng = rng or random.Random()
    prod, accent = poster._product(Image.open(path))
    is_card = prod.getchannel("A").getextrema()[0] == 255
    hi = ORANGE if _dist(accent, GOLD) < 90 else GOLD
    img = _glow_bg(accent, rng)
    d = ImageDraw.Draw(img)

    # --- headline (stacked, white with one gold line) ---
    text = headline.upper()
    f, lines, size = poster._fit_headline(d, text, W - 130, 400, 118)
    lines = _balance(d, text, f, lines, W - 130)
    y = 62
    for i, ln in enumerate(lines):
        col = hi if (len(lines) > 1 and i == len(lines) // 2) or (len(lines) == 1) else (255, 255, 255)
        _shadow_text(d, (65, y), ln, f, col)
        y += int(size * 1.16)

    # --- brush strip with the product line ---
    label = (subline or "HANDMADE").upper()
    lf = font("Poppins-Bold.ttf", 40)
    tw = int(d.textlength(label, font=lf))
    sx1 = min(W - 60, 65 + tw + 90)
    _brush(d, 55, y + 14, sx1, y + 88, hi, rng)
    d.text((100, y + 22), label, font=lf, fill=(20, 12, 8))
    top = y + 120

    # --- hero product with glow + floor shadow ---
    area_w, area_h = W - 110, PH - top - 30
    r = min(area_w / prod.width, area_h / prod.height)
    p = prod.resize((max(1, int(prod.width * r)), max(1, int(prod.height * r))), Image.LANCZOS)
    if is_card:
        p = poster._rounded(p)
    x, yy = (W - p.width) // 2, top + (area_h - p.height) // 2
    img = img.convert("RGBA")
    glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = x + p.width // 2, yy + p.height // 2
    gd.ellipse([cx - p.width * .62, cy - p.height * .55, cx + p.width * .62, cy + p.height * .55], fill=hi + (95,))
    glow = glow.filter(ImageFilter.GaussianBlur(70))
    img = Image.alpha_composite(img, glow)
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([cx - p.width * .5, yy + p.height - 26, cx + p.width * .5, yy + p.height + 30], fill=(0, 0, 0, 190))
    img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(16)))
    if not is_card:
        shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        shadow.paste(Image.new("RGBA", p.size, (0, 0, 0, 150)), (x + 10, yy + 18), p.getchannel("A"))
        img = Image.alpha_composite(img, shadow.filter(ImageFilter.GaussianBlur(18)))
    img.paste(p, (x, yy), p)

    # --- round stamp with the BhaktiBox logo ---
    st = Image.new("RGBA", (230, 230), (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    sd.ellipse([4, 4, 226, 226], fill=(253, 252, 248, 255), outline=hi, width=7)
    sd.ellipse([17, 17, 213, 213], outline=hi, width=2)
    lg = Image.open(C.ASSETS / "logo_small.png").convert("RGB")
    k = min(150 / lg.width, 150 / lg.height)
    lg = lg.resize((int(lg.width * k), int(lg.height * k)), Image.LANCZOS)
    st.paste(lg, ((230 - lg.width) // 2, (230 - lg.height) // 2))
    st = st.rotate(-8, resample=Image.BICUBIC)
    st = st.resize((215, 215), Image.LANCZOS)
    img.paste(st, (W - 240, PH - 240), st)
    img = img.convert("RGB")

    # --- bottom call-to-action strip ---
    strip = Image.new("RGB", (W, STRIP), (14, 10, 10))
    sd = ImageDraw.Draw(strip)
    sd.rectangle([0, 0, W, 3], fill=hi)
    bx0 = 45                      # the logo is in the round stamp, so the strip is all call-to-action
    _brush(sd, bx0, 24, W - 45, 100, hi, rng)
    bf = font("Poppins-Bold.ttf", 42)
    sd.text((W // 2, 62), C.AD_BUTTON.upper(), font=bf, fill=(20, 12, 8), anchor="mm")
    tline = "  •  ".join(C.TRUST[:3]).upper()
    sd.text((W // 2, 134), tline, font=poster.fit_font(sd, tline, W - 60, 23), fill=(255, 226, 190), anchor="mm")

    full = Image.new("RGB", (W, H))
    full.paste(img, (0, 0))
    full.paste(strip, (0, PH))
    return img, strip, full
